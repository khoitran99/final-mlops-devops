"""OpenAQ API client utilities for the MVP ingestion flow."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Optional

import time
import requests


@dataclass
class MeasurementWindow:
    """Simple descriptor for the ingestion window."""

    date_from: datetime
    date_to: datetime

    def to_params(self) -> Dict[str, str]:
        # v3 uses different param names for some endpoints, but let's stick to standard ISO
        return {
            "datetime_from": self.date_from.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "datetime_to": self.date_to.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }


class OpenAQClient:
    """Lightweight API wrapper for OpenAQ v3 with pagination and normalization."""

    def __init__(self, api_key: str, base_url: str = "https://api.openaq.org/v3", timeout: int = 60):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.api_key = api_key
        self._session = requests.Session()
        self._session.headers.update({"X-API-Key": api_key})

    def fetch_measurements(
        self,
        city: str,
        window: MeasurementWindow,
        pollutants: Optional[Iterable[str]] = None,
        limit: int = 1000,
        max_pages: int = 100,
    ) -> List[Dict]:
        """Download measurements for the provided window using v3 API."""
        
        # 1. Find locations for the city (using Country ISO + Coordinate Filter for Hanoi)
        # Note: v3 'locations' endpoint doesn't support fuzzy city search well.
        # We use ISO=VN and filter by coordinates for Hanoi.
        locations = self._get_locations_by_iso("VN")
        hanoi_locations = [
            loc for loc in locations 
            if self._is_in_hanoi(loc.get("coordinates", {}))
        ]
        
        print(f"DEBUG: Found {len(hanoi_locations)} locations in Hanoi.")

        # 2. Collect Sensor IDs from these locations
        sensor_ids = []
        sensor_map = {} # ID -> Parameter Name
        target_params = set(pollutants) if pollutants else None
        
        for loc in hanoi_locations:
            for sensor in loc.get("sensors", []):
                param_name = sensor.get("parameter", {}).get("name")
                if not target_params or param_name in target_params:
                    sensor_ids.append(sensor["id"])
                    sensor_map[sensor["id"]] = param_name

        print(f"DEBUG: Found {len(sensor_ids)} sensors matching pollutants {pollutants}.")
        
        # 3. Fetch measurements for each sensor
        all_measurements = []
        for sid in sensor_ids:
            # v3 requires querying per sensor or batched? 
            # /sensors/{id}/measurements
            measurements = self._fetch_sensor_measurements(sid, window, limit, max_pages)
            # Use the map to fix parameter
            current_param = sensor_map.get(sid, "unknown")
            all_measurements.extend(self._normalize_v3_measurements(measurements, sid, current_param))
            time.sleep(0.5) # Rate limit protection

        return all_measurements

    def _get_locations_by_iso(self, iso: str) -> List[Dict]:
        endpoint = f"{self.base_url}/locations"
        params = {
            "iso": iso,
            "limit": 100, # Max locations to scan
            "page": 1
        }
        # Simplify: just get first page or 100 locations for MVP
        response = self._session.get(endpoint, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json().get("results", [])

    def _is_in_hanoi(self, coords: Dict) -> bool:
        if not coords or "latitude" not in coords or "longitude" not in coords:
            return False
        lat = coords["latitude"]
        lon = coords["longitude"]
        # Approx Hanoi BBox
        return 20.5 <= lat <= 21.5 and 105.0 <= lon <= 106.5

    def _fetch_sensor_measurements(self, sensor_id: int, window: MeasurementWindow, limit: int, max_pages: int) -> List[Dict]:
        endpoint = f"{self.base_url}/sensors/{sensor_id}/measurements"
        params = {
            "limit": limit,
            **window.to_params(),
            # v3 sorting might be different, default is fine
        }
        
        rows = []
        page = 1
        
        while True:
            page_params = {**params, "page": page}
            
            # Robust retry loop
            max_retries = 5
            for attempt in range(max_retries):
                try:
                    response = self._session.get(endpoint, params=page_params, timeout=self.timeout)
                    if response.status_code == 429:
                        wait = 2 ** attempt
                        # Check header if available
                        if "Retry-After" in response.headers:
                            try:
                                wait = int(response.headers["Retry-After"])
                            except ValueError:
                                pass
                        time.sleep(wait) 
                        continue
                    break
                except requests.exceptions.ReadTimeout:
                    if attempt == max_retries - 1: raise
                    time.sleep(2)

            if response.status_code == 404:
                # Sensor might have no data
                break 
            response.raise_for_status()
            payload = response.json()
            results = payload.get("results", [])
            
            # JUST RETURN RAW RESULTS HERE, NORMALIZE IN CALLER where we have context
            rows.extend(results)

            meta = payload.get("meta", {})
            found = meta.get("found", len(rows))
            
            # v3 meta found might be total count
            if len(results) < limit:
                break
            
            page += 1
            if page > max_pages:
                break
                
        return rows

    def _normalize_v3_measurements(self, results: List[Dict], sensor_id: int, parameter: str) -> List[Dict]:
        # transform v3 record -> v2 flat dict format used by the rest of the pipeline
        normalized = []
        for r in results:
            # v3 structure: {value: 10, period: {start, end}, parameter: {name...}}
            # BUT /sensors/{id}/measurements results are just: {value, period: {datetimeFrom, datetimeTo}}
            # We need to reconstruct context.
            
            # Note: We are losing some context (city name, coords) in the measurement object 
            # unless we attach it. For MVP ingestion, simpler is better.
            
            # Construct a flattened dict compatible with records_to_dataframe
            period = r.get("period", {})
            normalized.append({
                "location": f"sensor-{sensor_id}", # Placeholder
                "parameter": parameter,
                "value": r.get("value"),
                "unit": "unknown",
                "city": "Hanoi",
                "country": "VN",
                "longitude": None,
                "latitude": None,
                "datetime_utc": period.get("datetimeTo", {}).get("utc"), # Use end time
                "datetime_local": period.get("datetimeTo", {}).get("local"),
            })
        return normalized

    @staticmethod
    def _flatten_measurements(records: Iterable[Dict]) -> List[Dict]:
        # Legacy v2 flattener, kept if needed but v3 logic replaces it
        return []


def records_to_dataframe(records: List[Dict]):
    """Convert API response into a pandas DataFrame."""

    import pandas as pd

    if not records:
        return pd.DataFrame(columns=[
            "location",
            "parameter",
            "value",
            "unit",
            "city",
            "country",
            "longitude",
            "latitude",
            "datetime_utc",
            "datetime_local",
        ])

    df = pd.DataFrame.from_records(records)
    df["datetime_utc"] = pd.to_datetime(df["datetime_utc"], utc=True)
    df["datetime_local"] = pd.to_datetime(df["datetime_local"], utc=False)
    return df


__all__ = ["OpenAQClient", "MeasurementWindow", "records_to_dataframe"]
