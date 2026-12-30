#!/usr/bin/env python3
"""Validate the device database and print a short summary.

Run from the repository root:
    PYTHONPATH=src python3 tools/validate_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fantech_linux.database import DataError, all_records, load_database  # noqa: E402


def main() -> int:
    try:
        db = load_database()
    except DataError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    records = all_records(db)
    confirmed = sum(1 for r in records if r.verification == "confirmed")
    community = sum(1 for r in records if r.verification == "community-reported")
    print(f"OK: {len(records)} record(s), {confirmed} confirmed, {community} community-reported")
    for record in records:
        print(f"  {record.id}  {record.verification:<19} {record.device_class:<8} {record.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
