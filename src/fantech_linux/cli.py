"""Command line interface for fantech-linux.

Commands are read-only. Nothing in this file opens a device node or writes to
system configuration.

Confirmed IDs and community-reported IDs are always shown in separate groups.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .database import DEFAULT_DATA_DIR, DataError, all_records, load_database
from .detection import ScanResult, match_devices
from .models import DeviceRecord
from .sysfs import scan_sysfs
from .testrun import ENVIRONMENTS, create_test_run

VERIFICATION_LABELS = {
    "confirmed": "confirmed (public source)",
    "community-reported": "community-reported (not independently confirmed)",
}


def _records_by_verification(records: list[DeviceRecord]) -> tuple[list[DeviceRecord], list[DeviceRecord]]:
    confirmed = [r for r in records if r.verification == "confirmed"]
    community = [r for r in records if r.verification == "community-reported"]
    return confirmed, community


def _sources_text(record: DeviceRecord) -> str:
    return ", ".join(source.url for source in record.sources)


def _print_record(record: DeviceRecord, indent: str = "  ") -> None:
    print(f"{indent}Known model: {record.name}")
    print(
        f"{indent}  Class: {record.device_class} | Transport: {record.transport} | "
        f"Verification: {VERIFICATION_LABELS.get(record.verification, record.verification)}"
    )
    if record.oem_vendor:
        print(f"{indent}  OEM vendor string: {record.oem_vendor}")
    if record.summary:
        print(f"{indent}  Summary: {record.summary}")
    if record.features:
        print(f"{indent}  Features (database knowledge, not a test result from this tool):")
        for feature in record.features:
            note = f" - {feature.note}" if feature.note else ""
            print(f"{indent}    {feature.name}: {feature.status}{note}")
    if record.sources:
        print(f"{indent}  Sources:")
        for source in record.sources:
            note = f" ({source.note})" if source.note else ""
            print(f"{indent}    {source.url}{note}")


def _print_matched(item, indent: str = "") -> None:
    device = item.device
    print(f"{indent}[{device.id}] {device.title}  (sysfs: {device.sysname})")
    print(f"{indent}  Manufacturer string: {device.manufacturer or '(none)'}")
    if device.hidraw:
        print(f"{indent}  HID raw nodes: {', '.join('/dev/' + h for h in device.hidraw)}")
    if device.inputs:
        print(f"{indent}  Input devices: {', '.join(device.inputs)}")
    if device.input_caps:
        print(f"{indent}  Input capabilities from sysfs (not a test result):")
        for line in device.input_caps:
            print(f"{indent}    {line}")
    if device.interfaces:
        print(f"{indent}  USB interfaces: {', '.join(device.interfaces)}")
    for record in item.records:
        _print_record(record, indent + "  ")


def _render_scan(result: ScanResult, root: str, show_all: bool) -> None:
    print(f"Read-only scan of {root}")
    print()
    if result.matched:
        confirmed = [m for m in result.matched if any(r.is_confirmed for r in m.records)]
        community = [m for m in result.matched if not any(r.is_confirmed for r in m.records)]
        print(f"Matched devices (exact USB ID in database): {len(result.matched)}")
        print()
        if confirmed:
            print(f"Confirmed IDs: {len(confirmed)}")
            print()
            for item in confirmed:
                _print_matched(item)
                print()
        if community:
            print(
                f"Community-reported IDs (not independently confirmed): {len(community)}"
            )
            print()
            for item in community:
                _print_matched(item)
                print()
    else:
        print("Matched devices (exact USB ID in database): 0")
        print("No connected USB device has an exact ID in the database.")
        print()

    if result.candidates:
        print(
            "Shared-vendor candidates (same vendor ID, different product ID - "
            "NOT identified as Fantech):"
        )
        for item in result.candidates:
            device = item.device
            names = ", ".join(sorted({r.name for r in item.records}))
            print(
                f"  [{device.id}] {device.title} - vendor ID is also used by: {names}"
            )
        print()

    if show_all and result.others:
        print(f"Other USB devices ({len(result.others)}):")
        for device in result.others:
            print(f"  [{device.id}] {device.title}  (sysfs: {device.sysname})")
        print()


def cmd_scan(args: argparse.Namespace) -> int:
    try:
        db = load_database(args.data_dir)
    except DataError as exc:
        print(f"error: device database is invalid: {exc}", file=sys.stderr)
        return 2

    devices = scan_sysfs(args.sysfs)
    result = match_devices(devices, db)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        _render_scan(result, str(args.sysfs), args.all)

    if args.strict and not result.matched:
        return 1
    return 0


def _markdown_table(records: list[DeviceRecord]) -> list[str]:
    lines = [
        "| USB ID | Model | Device type | Verification | Source |",
        "| --- | --- | --- | --- | --- |",
    ]
    for record in records:
        lines.append(
            f"| `{record.id}` | {record.name} | {record.device_class} | "
            f"{record.verification} | {_sources_text(record)} |"
        )
    return lines


def _render_list_text(records: list[DeviceRecord]) -> None:
    confirmed, community = _records_by_verification(records)
    print(f"Confirmed IDs (public source): {len(confirmed)}")
    print()
    if confirmed:
        print(f"{'USB ID':<10} {'CLASS':<9} NAME")
        for record in confirmed:
            print(f"{record.id:<10} {record.device_class:<9} {record.name}")
    else:
        print("(none)")
    print()
    print(f"Community-reported IDs (not independently confirmed): {len(community)}")
    print()
    if community:
        print(f"{'USB ID':<10} {'CLASS':<9} NAME")
        for record in community:
            print(f"{record.id:<10} {record.device_class:<9} {record.name}")
    else:
        print("(none)")
    print()
    print(f"Total: {len(records)} record(s)")
    print("confirmed = ID found in a public source; community-reported = claimed by a community project.")


def cmd_list(args: argparse.Namespace) -> int:
    try:
        db = load_database(args.data_dir)
    except DataError as exc:
        print(f"error: device database is invalid: {exc}", file=sys.stderr)
        return 2

    records = all_records(db)
    if args.json:
        data = [
            {
                "id": r.id,
                "name": r.name,
                "class": r.device_class,
                "transport": r.transport,
                "verification": r.verification,
                "sources": [s.url for s in r.sources],
            }
            for r in records
        ]
        print(json.dumps(data, indent=2))
        return 0

    if args.markdown:
        confirmed, community = _records_by_verification(records)
        print("### Confirmed IDs")
        print()
        print("\n".join(_markdown_table(confirmed)))
        print()
        print("### Community-reported IDs")
        print()
        print("\n".join(_markdown_table(community)))
        return 0

    if not records:
        print("The device database is empty.")
        return 0
    _render_list_text(records)
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    try:
        db = load_database(args.data_dir)
    except DataError as exc:
        print(f"error: device database is invalid: {exc}", file=sys.stderr)
        return 2

    device_id = args.id.lower()
    records = db.get(device_id)
    if not records:
        print(
            f"No database record for {device_id}. The ID is not tied to a Fantech model "
            "by any source in this database.",
            file=sys.stderr,
        )
        return 1

    if args.json:
        data = [
            {
                "id": r.id,
                "name": r.name,
                "vendor": r.vendor,
                "class": r.device_class,
                "transport": r.transport,
                "verification": r.verification,
                "oem_vendor": r.oem_vendor,
                "summary": r.summary,
                "features": [
                    {"name": f.name, "status": f.status, "note": f.note}
                    for f in r.features
                ],
                "sources": [{"url": s.url, "note": s.note} for s in r.sources],
            }
            for r in records
        ]
        print(json.dumps(data, indent=2))
        return 0

    print(f"USB ID {device_id} ({len(records)} record(s))")
    for index, record in enumerate(records, start=1):
        print()
        print(f"Model {index}: {record.name}")
        _print_record(record)
    return 0


def cmd_testrun(args: argparse.Namespace) -> int:
    try:
        db = load_database(args.data_dir)
    except DataError as exc:
        print(f"error: device database is invalid: {exc}", file=sys.stderr)
        return 2

    devices = scan_sysfs(args.sysfs)
    run = create_test_run(
        args.base_dir,
        label=args.label,
        note=args.note,
        environment=args.environment,
        sysfs_root=args.sysfs,
        db=db,
        devices=devices,
    )
    print(f"Created test run folder: {run.path}")
    print(f"Environment: {run.environment}")
    print(f"Virtualization detected: {run.virtualization}")
    print("Files: run-info.json, system-info.txt, usb-devices.tsv, detection.json, RESULTS.md, logs/")
    if run.environment_warning:
        print(f"Warning: {run.environment_warning}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fantechctl",
        description=(
            "Read-only detection and device knowledge for Fantech peripherals on Linux. "
            "This unofficial tool never sends commands to devices and never changes system settings."
        ),
    )
    parser.add_argument("--version", action="version", version=f"fantech-linux {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="scan connected USB devices and match the database")
    scan.add_argument("--sysfs", default="/sys", help="sysfs root to read (default: /sys)")
    scan.add_argument("--data-dir", default=None, help="device database directory")
    scan.add_argument("--json", action="store_true", help="print machine-readable JSON")
    scan.add_argument(
        "--all", action="store_true", help="also list USB devices unrelated to the database"
    )
    scan.add_argument(
        "--strict",
        action="store_true",
        help="exit with code 1 when no exact match is found",
    )
    scan.set_defaults(func=cmd_scan)

    listing = sub.add_parser("list", help="list all known device records, grouped")
    listing.add_argument("--data-dir", default=None, help="device database directory")
    listing.add_argument("--json", action="store_true", help="print machine-readable JSON")
    listing.add_argument(
        "--markdown", action="store_true", help="print two Markdown tables (confirmed, community)"
    )
    listing.set_defaults(func=cmd_list)

    info = sub.add_parser("info", help="show everything known about one USB ID")
    info.add_argument("id", help="USB ID in vvvv:pppp form, for example 258a:0027")
    info.add_argument("--data-dir", default=None, help="device database directory")
    info.add_argument("--json", action="store_true", help="print machine-readable JSON")
    info.set_defaults(func=cmd_info)

    testrun = sub.add_parser(
        "testrun",
        help="create a new, private-by-default folder for one hardware test run",
    )
    testrun.add_argument(
        "--base-dir",
        default="test-runs",
        help="parent folder for run folders (default: ./test-runs)",
    )
    testrun.add_argument(
        "--environment",
        choices=ENVIRONMENTS,
        default="physical",
        help="physical hardware or vm (VM results stay separate)",
    )
    testrun.add_argument("--label", default=None, help="short label, for example mouse or keyboard")
    testrun.add_argument(
        "--note",
        default="",
        help="short note; do not put personal data in it",
    )
    testrun.add_argument("--sysfs", default="/sys", help="sysfs root to read (default: /sys)")
    testrun.add_argument("--data-dir", default=None, help="device database directory")
    testrun.set_defaults(func=cmd_testrun)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
