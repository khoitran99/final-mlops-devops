"""Helpers for persisting files locally or to S3."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def dataframe_to_file(df, output_path: Path, file_format: str = "parquet") -> Path:
    ensure_directory(output_path.parent)
    file_format = file_format.lower()
    if file_format == "parquet":
        df.to_parquet(output_path, index=False)
    elif file_format == "csv":
        df.to_csv(output_path, index=False)
    elif file_format == "jsonl":
        ensure_directory(output_path.parent)
        with output_path.open("w", encoding="utf-8") as fp:
            for _, row in df.iterrows():
                fp.write(json.dumps(row.to_dict(), default=str) + "\n")
    else:
        raise ValueError(f"Unsupported format: {file_format}")
    return output_path


def upload_file_to_s3(
    local_path: Path,
    bucket: str,
    key: str,
    profile: Optional[str] = None,
) -> None:
    import boto3

    session = boto3.Session(profile_name=profile) if profile else boto3.Session()
    client = session.client("s3")
    client.upload_file(str(local_path), bucket, key)


__all__ = ["dataframe_to_file", "upload_file_to_s3", "ensure_directory"]
