"""AQI computation helpers using EPA breakpoints."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Optional


@dataclass(frozen=True)
class AQIBreakpoint:
    pollutant: str
    concentration_low: float
    concentration_high: float
    aqi_low: int
    aqi_high: int

    def contains(self, value: float) -> bool:
        return self.concentration_low <= value <= self.concentration_high

    def interpolate(self, value: float) -> float:
        if self.concentration_high == self.concentration_low:
            return float(self.aqi_high)
        scale = (value - self.concentration_low) / (self.concentration_high - self.concentration_low)
        return self.aqi_low + scale * (self.aqi_high - self.aqi_low)


BREAKPOINT_TABLE: Dict[str, Iterable[AQIBreakpoint]] = {
    "pm25": [
        AQIBreakpoint("pm25", 0.0, 12.0, 0, 50),
        AQIBreakpoint("pm25", 12.1, 35.4, 51, 100),
        AQIBreakpoint("pm25", 35.5, 55.4, 101, 150),
        AQIBreakpoint("pm25", 55.5, 150.4, 151, 200),
        AQIBreakpoint("pm25", 150.5, 250.4, 201, 300),
        AQIBreakpoint("pm25", 250.5, 350.4, 301, 400),
        AQIBreakpoint("pm25", 350.5, 500.4, 401, 500),
    ],
    "pm10": [
        AQIBreakpoint("pm10", 0, 54, 0, 50),
        AQIBreakpoint("pm10", 55, 154, 51, 100),
        AQIBreakpoint("pm10", 155, 254, 101, 150),
        AQIBreakpoint("pm10", 255, 354, 151, 200),
        AQIBreakpoint("pm10", 355, 424, 201, 300),
        AQIBreakpoint("pm10", 425, 504, 301, 400),
        AQIBreakpoint("pm10", 505, 604, 401, 500),
    ],
}

AQI_CATEGORIES = [
    (0, 50, "Good"),
    (51, 100, "Moderate"),
    (101, 150, "Unhealthy for Sensitive Groups"),
    (151, 200, "Unhealthy"),
    (201, 300, "Very Unhealthy"),
    (301, 500, "Hazardous"),
]


def compute_individual_aqi(pollutant: str, value: Optional[float]) -> Optional[float]:
    """Return the AQI for a single pollutant measurement."""

    if value is None:
        return None
    for bp in BREAKPOINT_TABLE.get(pollutant, []):
        if bp.contains(value):
            return round(bp.interpolate(value), 2)
    return None


def categorize_aqi(aqi_value: Optional[float]) -> str:
    if aqi_value is None:
        return "Unknown"
    for lower, upper, label in AQI_CATEGORIES:
        if lower <= aqi_value <= upper:
            return label
    return "Hazardous"


def summarize_aqi(values: Dict[str, Optional[float]]) -> Dict[str, Optional[float]]:
    filtered = {k: v for k, v in values.items() if v is not None}
    if not filtered:
        return {"max_aqi": None, "driver": None}
    driver = max(filtered, key=filtered.get)
    return {"max_aqi": filtered[driver], "driver": driver}


__all__ = [
    "AQIBreakpoint",
    "BREAKPOINT_TABLE",
    "AQI_CATEGORIES",
    "compute_individual_aqi",
    "categorize_aqi",
    "summarize_aqi",
]
