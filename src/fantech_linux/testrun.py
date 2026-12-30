"""Create a private-by-default folder for one hardware test run.

The helper:
- creates a new timestamped folder and never overwrites an earlier run;
- records OS, kernel, architecture and Python/tool versions;
- records detected USB devices with vendor and product IDs;
- saves the device detection JSON, a results template and a logs folder.

The helper does not:
- use sudo, run shell commands, open device nodes, or use the network;
- collect the host name, user name, home directory, network names, browser data
  or USB serial numbers;
- send anything to a device.

All data comes from sysfs, /etc/os-release and Python's own platform values.
"""

from __future__ import annotations

import json
import os
import platform
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .database import load_database
from .detection import ScanResult, match_devices
from .models import DeviceRecord, UsbDevice
from .sysfs import scan_sysfs

ENVIRONMENTS = ("physical", "vm")
OS_RELEASE_KEYS = (
    "ID",
    "NAME",
    "PRETTY_NAME",
    "VERSION",
    "VERSION_ID",
    "VERSION_CODENAME",
    "ID_LIKE",
)
VIRTUAL_MARKERS = (
    ("vmware", "vmware"),
    ("virtualbox", "virtualbox"),
    ("innotek", "virtualbox"),
    ("qemu", "kvm-qemu"),
    ("kvm", "kvm-qemu"),
    ("xen", "xen"),
    ("hyper-v", "hyper-v"),
    ("virtual machine", "virtual-machine"),
)

RESULTS_TEMPLATE = """# Test run results

Fill this file during and after the test session. Put command output and other
evidence in `logs/`. Remove serial numbers and personal data before sharing.

Safety: no firmware flashing, no recovery, no guessed writes. For the MK894,
test A0 must pass first. Never send commands to `36ae:feab`.

## Run header

- Date (UTC):
- Tester (initials or handle are enough):
- Environment: {environment}
- Device model as printed on the unit:
- USB ID (from lsusb):
- Firmware version (if readable):
- Test PC and USB port:
- Distribution and version:
- Kernel:
- fantechctl version: {tool_version}
- Tool versions (libratbag, Piper, OpenRGB, keyd, ...):

## Notes about this environment

{environment_note}

## Results

Use PASS, FAIL, BLOCKED or SKIP. Explain BLOCKED. Record evidence file names.

| Test | Device | Result | Notes / evidence |
| --- | --- | --- | --- |
| A0 Identity gate | MK894 |  |  |
| A1 Identity | UX3 V2 |  |  |
| A2 fantechctl detection | both |  |  |
| A3 evtest mouse | UX3 V2 |  |  |
| A4 desktop/hotplug/suspend | UX3 V2 |  |  |
| A5 basic keyboard | MK894 |  |  |
| A6 kernel log/boot | both |  |  |
| B1 DPI read | UX3 V2 |  |  |
| B2 DPI set | UX3 V2 |  |  |
| B3 DPI persistence | UX3 V2 |  |  |
| B4 Polling rate | UX3 V2 |  |  |
| B5 Button mapping | UX3 V2 |  |  |
| B6 Mouse lighting | UX3 V2 |  |  |
| B7 Other mouse features | UX3 V2 |  |  |
| B8 keyd remap | MK894 |  |  |
| B9 Keyboard RGB | MK894 |  |  |
| B10 Device key map/macros | MK894 |  |  |
| B11 Configuration persistence | both |  |  |
| B12 Suspend/hotplug after config | both |  |  |
| C1 Descriptor capture | both |  |  |
| C2 usbmon capture | both |  |  |
| C3 udev rule (VM) | both |  |  |
| C4 Firmware read | both |  |  |
| C5 Device profiles/macros | both |  |  |
| C6 Timing under load | UX3 V2 |  |  |
| C7 Live session | both |  |  |
| Compatibility matrix | both |  |  |
"""

LOGS_README = """Put command output, captures and notes from this test run in this folder.

Suggested names: <test-id>-<mouse|keyboard>-<short-name>.txt
Examples: A0-keyboard-identity.txt, B2-mouse-dpi.txt

Remove serial numbers, host names and other personal data before sharing.
Never store firmware files or vendor software here.
"""


@dataclass(frozen=True)
class TestRun:
    """Result of creating one test-run folder."""

    path: Path
    created_utc: str
    environment: str
    virtualization: str
    environment_warning: str = ""


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _sanitize_label(label: str | None) -> str:
    if not label:
        return ""
    cleaned = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
    return cleaned[:24].strip("-")


def _parse_os_release(path: Path) -> dict[str, str]:
    """Read only a fixed set of OS identity keys from os-release."""

    info: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return info
    for line in lines:
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key not in OS_RELEASE_KEYS:
            continue
        value = value.strip().strip('"').strip("'")
        info[key] = value
    return info


def _detect_virtualization(sysfs_root: Path) -> str:
    """Detect common hypervisors from DMI strings. No external commands."""

    dmi = sysfs_root / "class" / "dmi" / "id"
    sys_vendor = _read_text(dmi / "sys_vendor")
    product_name = _read_text(dmi / "product_name")
    if not sys_vendor and not product_name:
        return "unknown"
    haystack = f"{sys_vendor} {product_name}".lower()
    for marker, name in VIRTUAL_MARKERS:
        if marker in haystack:
            return name
    return "none detected"


def _clean_field(value: str) -> str:
    return re.sub(r"[\t\r\n]+", " ", value).strip()


def _usb_table(devices: list[UsbDevice]) -> str:
    lines = [
        "sysname\tvid\tpid\tmanufacturer\tproduct\tinterfaces\thidraw\tinput_devices"
    ]
    for device in devices:
        fields = [
            device.sysname,
            device.vid,
            device.pid,
            device.manufacturer,
            device.product,
            ", ".join(device.interfaces),
            ", ".join(device.hidraw),
            ", ".join(device.inputs),
        ]
        # Serial numbers are intentionally never written.
        lines.append("\t".join(_clean_field(field) for field in fields))
    return "\n".join(lines) + "\n"


def _system_info(
    os_info: dict[str, str],
    kernel: dict[str, str],
    environment: str,
) -> str:
    lines = [
        f"OS_ID={os_info.get('ID', '')}",
        f"OS_NAME={os_info.get('NAME', '')}",
        f"OS_PRETTY_NAME={os_info.get('PRETTY_NAME', '')}",
        f"OS_VERSION={os_info.get('VERSION', '')}",
        f"OS_VERSION_ID={os_info.get('VERSION_ID', '')}",
        f"OS_VERSION_CODENAME={os_info.get('VERSION_CODENAME', '')}",
        f"ARCHITECTURE={kernel.get('machine', '')}",
        f"KERNEL_SYSNAME={kernel.get('sysname', '')}",
        f"KERNEL_RELEASE={kernel.get('release', '')}",
        f"KERNEL_VERSION={kernel.get('version', '')}",
        f"PYTHON_VERSION={platform.python_version()}",
        f"FANTECHCTL_VERSION={__version__}",
        f"TEST_ENVIRONMENT={environment}",
    ]
    return "\n".join(lines) + "\n"


def _create_unique_dir(base_dir: Path, stem: str) -> Path:
    """Create a new directory. Never reuse or overwrite an existing one."""

    base_dir.mkdir(parents=True, exist_ok=True)
    attempt = 1
    while True:
        name = stem if attempt == 1 else f"{stem}-{attempt}"
        candidate = base_dir / name
        try:
            candidate.mkdir()
            return candidate
        except FileExistsError:
            attempt += 1


def create_test_run(
    base_dir: Path | str = "test-runs",
    *,
    label: str | None = None,
    note: str = "",
    environment: str = "physical",
    sysfs_root: Path | str = "/sys",
    os_release_path: Path | str = "/etc/os-release",
    now: datetime | None = None,
    kernel: dict[str, str] | None = None,
    db: dict[str, list[DeviceRecord]] | None = None,
    devices: list[UsbDevice] | None = None,
    result: ScanResult | None = None,
) -> TestRun:
    """Create and fill a new test-run folder. Return information about it.

    Tests inject ``now``, ``kernel``, ``sysfs_root`` and ``os_release_path`` to
    avoid real hardware and to make folder names repeatable.
    """

    if environment not in ENVIRONMENTS:
        raise ValueError(f"environment must be one of: {', '.join(ENVIRONMENTS)}")

    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    created_utc = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stamp = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    clean_label = _sanitize_label(label)
    stem = f"{stamp}-{environment}" + (f"-{clean_label}" if clean_label else "")
    run_dir = _create_unique_dir(Path(base_dir), stem)

    sysfs = Path(sysfs_root)
    if devices is None:
        devices = scan_sysfs(sysfs)
    if db is None:
        db = load_database()
    if result is None:
        result = match_devices(devices, db)

    virtualization = _detect_virtualization(sysfs)
    warning = ""
    if environment == "physical" and virtualization not in ("none detected", "unknown"):
        warning = (
            f"Virtualization ({virtualization}) was detected, but this run is marked "
            "physical. VM results are separate from physical hardware results. "
            "Use --environment vm for virtual machine runs."
        )
    elif environment == "vm" and virtualization == "none detected":
        warning = (
            "This run is marked vm, but no hypervisor was detected. Check the "
            "environment value."
        )

    if kernel is None:
        uname = os.uname()
        # utsname.nodename is the host name and is intentionally not collected.
        kernel = {
            "sysname": uname.sysname,
            "release": uname.release,
            "version": uname.version,
            "machine": uname.machine,
        }
    os_info = _parse_os_release(Path(os_release_path))

    run_info = {
        "schema": 1,
        "created_utc": created_utc,
        "tool": "fantechctl",
        "tool_version": __version__,
        "environment": environment,
        "virtualization_detected": virtualization,
        "label": clean_label,
        "note": note,
    }
    if warning:
        run_info["environment_warning"] = warning

    environment_note = (
        "Run type: virtual machine (VM). VM results are separate from physical "
        "hardware results. Do not combine them in one conclusion."
        if environment == "vm"
        else "Run type: physical hardware."
    )
    if warning:
        environment_note += f"\n\nWarning: {warning}"

    (run_dir / "run-info.json").write_text(
        json.dumps(run_info, indent=2) + "\n", encoding="utf-8"
    )
    (run_dir / "system-info.txt").write_text(
        _system_info(os_info, kernel, environment), encoding="utf-8"
    )
    (run_dir / "usb-devices.tsv").write_text(_usb_table(devices), encoding="utf-8")
    (run_dir / "detection.json").write_text(
        json.dumps(result.to_dict(), indent=2) + "\n", encoding="utf-8"
    )
    (run_dir / "RESULTS.md").write_text(
        RESULTS_TEMPLATE.format(
            environment=environment,
            tool_version=__version__,
            environment_note=environment_note,
        ),
        encoding="utf-8",
    )
    logs_dir = run_dir / "logs"
    logs_dir.mkdir()
    (logs_dir / "README.txt").write_text(LOGS_README, encoding="utf-8")

    return TestRun(
        path=run_dir,
        created_utc=created_utc,
        environment=environment,
        virtualization=virtualization,
        environment_warning=warning,
    )
