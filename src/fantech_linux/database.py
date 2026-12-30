"""Load and validate the local device database (TOML files).

The database is the single place where knowledge about Fantech device IDs
lives. Every record must cite at least one public source. Records are never
inferred from guesses.
"""

from __future__ import annotations

import re
import tomllib
from collections import defaultdict
from pathlib import Path

from .models import (
    DEVICE_CLASSES,
    FEATURE_STATUSES,
    TRANSPORTS,
    VERIFICATION_LEVELS,
    DeviceRecord,
    Feature,
    Source,
)

DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data" / "devices"
ID_PATTERN = re.compile(r"^[0-9a-f]{4}:[0-9a-f]{4}$")
URL_PATTERN = re.compile(r"^https?://\S+$")
REQUIRED_FIELDS = (
    "id",
    "name",
    "vendor",
    "class",
    "transport",
    "verification",
)


class DataError(ValueError):
    """Raised when a device database file is malformed."""


def _require_choice(value: object, allowed: tuple[str, ...], where: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise DataError(f"{where}: {value!r} is not one of {', '.join(allowed)}")
    return value


def _parse_record(raw: object, where: str) -> DeviceRecord:
    if not isinstance(raw, dict):
        raise DataError(f"{where}: device entry must be a table")
    for key in REQUIRED_FIELDS:
        if key not in raw:
            raise DataError(f"{where}: missing required field {key!r}")

    device_id = raw["id"]
    if not isinstance(device_id, str) or not ID_PATTERN.match(device_id):
        raise DataError(f"{where}: id must look like 'vvvv:pppp' in lowercase hex")
    where = f"{where} [{device_id}]"

    verification = _require_choice(raw["verification"], VERIFICATION_LEVELS, where)
    device_class = _require_choice(raw["class"], DEVICE_CLASSES, where)
    transport = _require_choice(raw["transport"], TRANSPORTS, where)

    raw_sources = raw.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise DataError(f"{where}: at least one source is required")
    sources = []
    for index, item in enumerate(raw_sources):
        if not isinstance(item, dict) or not isinstance(item.get("url"), str):
            raise DataError(f"{where}: sources[{index}] needs a 'url' string")
        if not URL_PATTERN.match(item["url"]):
            raise DataError(f"{where}: sources[{index}].url must start with http:// or https://")
        sources.append(Source(url=item["url"], note=str(item.get("note", ""))))
    if verification == "confirmed" and not any(
        "linux-hardware.org" in s.url or "github.com" in s.url for s in sources
    ):
        # Not an error, but keeps the rule visible in code review.
        pass

    features = []
    raw_features = raw.get("features", [])
    if not isinstance(raw_features, list):
        raise DataError(f"{where}: 'features' must be a list")
    for index, item in enumerate(raw_features):
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise DataError(f"{where}: features[{index}] needs a 'name' string")
        status = _require_choice(item.get("status"), FEATURE_STATUSES, f"{where} features[{index}]")
        features.append(
            Feature(name=item["name"], status=status, note=str(item.get("note", "")))
        )

    tags = raw.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        raise DataError(f"{where}: 'tags' must be a list of strings")

    for key in ("name", "vendor", "summary", "oem_vendor"):
        if key in raw and not isinstance(raw[key], str):
            raise DataError(f"{where}: {key!r} must be a string")

    return DeviceRecord(
        id=device_id,
        name=raw["name"],
        vendor=raw["vendor"],
        device_class=device_class,
        transport=transport,
        verification=verification,
        summary=raw.get("summary", ""),
        oem_vendor=raw.get("oem_vendor", ""),
        sources=tuple(sources),
        features=tuple(features),
        tags=tuple(tags),
    )


def load_database(data_dir: Path | str | None = None) -> dict[str, list[DeviceRecord]]:
    """Load all *.toml device files and return records grouped by USB ID."""

    root = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    if not root.is_dir():
        raise DataError(f"device data directory not found: {root}")

    grouped: dict[str, list[DeviceRecord]] = defaultdict(list)
    seen_names: set[tuple[str, str]] = set()

    for path in sorted(root.glob("*.toml")):
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except tomllib.TOMLDecodeError as exc:
            raise DataError(f"{path.name}: invalid TOML: {exc}") from exc

        if data.get("schema") != 1:
            raise DataError(f"{path.name}: schema must be 1")

        raw_devices = data.get("devices")
        if not isinstance(raw_devices, list) or not raw_devices:
            raise DataError(f"{path.name}: needs a non-empty [[devices]] array")

        for index, raw in enumerate(raw_devices):
            record = _parse_record(raw, f"{path.name} devices[{index}]")
            expected_file = record.id.replace(":", "-") + ".toml"
            if path.name != expected_file:
                raise DataError(
                    f"{path.name}: file name must match the USB ID ({expected_file})"
                )
            key = (record.id, record.name)
            if key in seen_names:
                raise DataError(f"{path.name}: duplicate record {record.id} {record.name!r}")
            seen_names.add(key)
            grouped[record.id].append(record)

    return dict(sorted(grouped.items()))


def all_records(db: dict[str, list[DeviceRecord]]) -> list[DeviceRecord]:
    """Return every record in a stable order (ID, then name)."""

    records = [record for records in db.values() for record in records]
    return sorted(records, key=lambda r: (r.id, r.name))


def records_for_vendor(db: dict[str, list[DeviceRecord]], vid: str) -> list[DeviceRecord]:
    """Return all records whose vendor ID matches ``vid``."""

    return [record for record in all_records(db) if record.vid == vid]
