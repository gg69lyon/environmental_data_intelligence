#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree.ElementTree import VERSION

import pyarrow as pa
import pyarrow.parquet as pq

SOURCE_ID = "broyles_concrete_epd"
SOURCE_VERSION = "5"
EXPECTED_COLUMNS = 148
EXPECTED_ROWS = 47_413
EXTRA_COLUMNS = ("source_dataset_id", "source_dataset_version", "source_file_sha256", "source_row_number", "source_record_id", "source_row_hash", "ingestion_ts")

def sha256_file(path: Path, block_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fin:
        for block in iter(lambda: fin.read(block_size),b""):
            digest.update(block)
    return digest.hexdigest()

def normalize_fieldnames(header: list[str]) -> list[str]:
    if not header:
        raise ValueError("Header name missing")
    
    # byte order mark possible at first column (remove it)
    header[0] = header[0].removeprefix("\ufeff")

    if any(not name.strip() for name in header):
        raise ValueError("Name of column is empty")
    if len(set(header)) != len(header):
        raise ValueError("Names of columns dupicated")
    if set(header).intersection(EXTRA_COLUMNS):
        raise ValueError("At least one column name already exists")
    return header

def ingest(input_path: Path, output_dir: Path, batch_size: int, expected_rows:int | None) -> Path:
    input_path = input_path.resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"CSV file not found : {input_path}")
    if batch_size <= 0:
        raise ValueError("--batche-size must be positif")
    
    file_hash = sha256_file(input_path)
    target_parent = output_dir.resolve() / f"source={SOURCE_ID}" / f"version={SOURCE_VERSION}"
    target_parent.mkdir(parents=True, exist_ok=True)
    target = target_parent / f"sha256={file_hash}"
    if target.exists():
        manifest_path = target / "manifest.json"
        parquet_path = target / "epd_raw.parquet"
        if not manifest_path.is_file() or not parquet_path.is_file():
            raise RuntimeError(f"One of files is not here")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        observed = pq.ParquetFile(parquet_path).metadata.num_rows
        if (manifest.get("source_file_sha256") != file_hash
            or manifest.get("row_count") != observed
            or (expected_rows is not None and observed != expected_rows)
        ):
            raise RuntimeError(f"Problem in output files : {target}")
        print(f"SKIP : dataset already ingested ({observed} rows) : {target}")
        return target
        
