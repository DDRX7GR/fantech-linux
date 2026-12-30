"""Read-only sysfs scanner.

Reads USB devices, HID raw node names, interface drivers, input devices and
their capability bitmaps from a sysfs tree. It only uses normal file reads. It
does not open device nodes, call ioctl, or write anything.

The scan root can be changed, which lets tests and the demo use a synthetic
directory tree instead of real hardware.
"""

from __future__ import annotations

from pathlib import Path

from .models import UsbDevice

INTERFACE_CLASS_NAMES = {
    "01": "audio",
    "02": "communications",
    "03": "HID",
    "07": "printer",
    "08": "mass-storage",
    "0e": "video",
    "ff": "vendor-specific",
}

EV_BITS = {0: "syn", 1: "key", 2: "rel", 3: "abs", 4: "msc", 17: "led", 18: "snd"}
REL_BITS = {0: "x", 1: "y", 6: "hwheel", 7: "wheel", 8: "wheel-hi-res", 11: "hwheel-hi-res"}
ABS_BITS = {0: "x", 1: "y"}
MOUSE_BUTTONS = {
    0x110: "left",
    0x111: "right",
    0x112: "middle",
    0x113: "side",
    0x114: "extra",
    0x115: "forward",
    0x116: "back",
    0x117: "task",
}
KEY_BITS = range(1, 249)  # Linux KEY_* codes 1..248


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _read_bitmap(path: Path) -> int | None:
    text = _read_text(path)
    if not text:
        return None
    try:
        return int(text, 16)
    except ValueError:
        return None


def _norm_id(value: str) -> str:
    value = value.strip().lower()
    if value.startswith("0x"):
        value = value[2:]
    return value.zfill(4) if value else ""


def _interface_label(raw: str) -> str:
    value = raw.strip().lower()
    if not value:
        return "unknown"
    try:
        number = int(value, 16)
    except ValueError:
        return value
    code = f"{number:02x}"
    name = INTERFACE_CLASS_NAMES.get(code, "class-0x" + code)
    return f"{code} ({name})"


def _driver_name(path: Path) -> str:
    """Return the bound kernel driver name for a sysfs device, if any."""

    link = path / "driver"
    if not link.is_symlink():
        return ""
    try:
        target = link.resolve(strict=True)
    except OSError:
        return ""
    return target.name


def _collect_hidraw(root: Path) -> list[tuple[str, str]]:
    """Return (node name, resolved real path) for every /sys/class/hidraw node."""

    found: list[tuple[str, str]] = []
    hidraw_root = root / "class" / "hidraw"
    if not hidraw_root.is_dir():
        return found
    for node in sorted(hidraw_root.iterdir()):
        try:
            found.append((node.name, str(node.resolve())))
        except OSError:
            continue
    return found


def _input_capabilities(node: Path) -> str:
    """Describe input capabilities from sysfs bitmaps. Facts only, no tests."""

    parts: list[str] = []
    ev = _read_bitmap(node / "capabilities" / "ev")
    if ev is not None:
        names = [name for bit, name in EV_BITS.items() if ev & (1 << bit)]
        if names:
            parts.append("events: " + ",".join(names))
    rel = _read_bitmap(node / "capabilities" / "rel")
    if rel is not None:
        names = [name for bit, name in REL_BITS.items() if rel & (1 << bit)]
        if names:
            parts.append("relative: " + ",".join(names))
    abs_bits = _read_bitmap(node / "capabilities" / "abs")
    if abs_bits is not None:
        names = [name for bit, name in ABS_BITS.items() if abs_bits & (1 << bit)]
        if names:
            parts.append("absolute: " + ",".join(names))
    key = _read_bitmap(node / "capabilities" / "key")
    if key is not None:
        buttons = [name for bit, name in MOUSE_BUTTONS.items() if key & (1 << bit)]
        if buttons:
            parts.append("mouse buttons: " + ",".join(buttons))
        key_count = sum(1 for bit in KEY_BITS if key & (1 << bit))
        if key_count:
            parts.append(f"keyboard key codes: {key_count}")
    return "; ".join(parts)


def _collect_inputs(root: Path) -> list[tuple[str, str, str, str, str]]:
    """Return (name, vendor, product, human name, capability summary)."""

    found: list[tuple[str, str, str, str, str]] = []
    input_root = root / "class" / "input"
    if not input_root.is_dir():
        return found
    for node in sorted(input_root.iterdir()):
        if not node.name.startswith("input"):
            continue
        vid = _norm_id(_read_text(node / "id" / "vendor"))
        pid = _norm_id(_read_text(node / "id" / "product"))
        if not vid or not pid:
            continue
        found.append(
            (
                node.name,
                vid,
                pid,
                _read_text(node / "name"),
                _input_capabilities(node),
            )
        )
    return found


def scan_sysfs(root: Path | str = "/sys") -> list[UsbDevice]:
    """Scan a sysfs root and return all USB devices as read-only snapshots."""

    root = Path(root)
    usb_root = root / "bus" / "usb" / "devices"
    if not usb_root.is_dir():
        return []

    hidraw_nodes = _collect_hidraw(root)
    input_nodes = _collect_inputs(root)
    entries = sorted(usb_root.iterdir())
    devices: list[UsbDevice] = []

    for entry in entries:
        if not entry.is_dir():
            continue
        vid = _norm_id(_read_text(entry / "idVendor"))
        pid = _norm_id(_read_text(entry / "idProduct"))
        if not vid or not pid:
            continue

        try:
            real_path = str(entry.resolve())
        except OSError:
            continue

        interfaces = []
        prefix = entry.name + ":"
        for child in entries:
            if not child.name.startswith(prefix) or not child.is_dir():
                continue
            label = _interface_label(_read_text(child / "bInterfaceClass"))
            driver = _driver_name(child)
            if driver:
                label += f" [driver: {driver}]"
            interfaces.append(f"{child.name.rsplit(':', 1)[-1]}: {label}")

        # A HID raw node sits below the USB device (real sysfs) or below an
        # interface sibling named "<usb-device>:<config>.<iface>" (fixtures).
        hidraw = tuple(
            node_name
            for node_name, node_real in hidraw_nodes
            if node_real == real_path
            or node_real.startswith(real_path + "/")
            or node_real.startswith(real_path + ":")
        )
        inputs = tuple(
            name or input_name
            for name, in_vid, in_pid, input_name, _caps in input_nodes
            if in_vid == vid and in_pid == pid
        )
        input_caps = tuple(
            f"{name or input_name}: {caps}"
            for name, in_vid, in_pid, input_name, caps in input_nodes
            if in_vid == vid and in_pid == pid and caps
        )

        devices.append(
            UsbDevice(
                sysname=entry.name,
                syspath=str(entry),
                vid=vid,
                pid=pid,
                manufacturer=_read_text(entry / "manufacturer"),
                product=_read_text(entry / "product"),
                serial=_read_text(entry / "serial"),
                bcd_device=_read_text(entry / "bcdDevice"),
                interfaces=tuple(sorted(interfaces)),
                hidraw=hidraw,
                inputs=inputs,
                input_caps=input_caps,
            )
        )

    return devices
