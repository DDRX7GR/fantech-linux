"""Data model for device records, scan results and feature capabilities."""

from __future__ import annotations

from dataclasses import dataclass, field

# Allowed values are validated by database.load_database().
VERIFICATION_LEVELS = ("confirmed", "community-reported")
DEVICE_CLASSES = ("mouse", "keyboard", "headset", "camera", "gamepad", "other", "unknown")
TRANSPORTS = ("usb", "usb-wireless", "bluetooth", "unknown")
FEATURE_STATUSES = (
    "kernel-default",      # Works with stock kernel drivers (HID input, UVC, USB audio).
    "via-libratbag",       # Supported or partly supported by libratbag/ratbagd.
    "via-openrgb",         # Supported by OpenRGB for a related model or controller.
    "via-community-tool",  # A public community project reports this feature.
    "prototype-needed",    # Plausible, but no verified Linux implementation yet.
    "unknown",             # Not researched or not knowable from public sources.
    "not-supported",       # Public evidence says it does not work on Linux.
)


@dataclass(frozen=True)
class Source:
    """A public source that supports one or more claims about a device."""

    url: str
    note: str = ""


@dataclass(frozen=True)
class Feature:
    """One capability of a device, with its Linux status."""

    name: str
    status: str
    note: str = ""


@dataclass(frozen=True)
class DeviceRecord:
    """One model entry in the device database."""

    id: str
    name: str
    vendor: str
    device_class: str
    transport: str
    verification: str
    summary: str = ""
    oem_vendor: str = ""
    sources: tuple[Source, ...] = field(default_factory=tuple)
    features: tuple[Feature, ...] = field(default_factory=tuple)
    tags: tuple[str, ...] = field(default_factory=tuple)

    @property
    def vid(self) -> str:
        return self.id.split(":")[0]

    @property
    def pid(self) -> str:
        return self.id.split(":")[1]

    @property
    def is_confirmed(self) -> bool:
        return self.verification == "confirmed"


@dataclass(frozen=True)
class UsbDevice:
    """A USB device found in sysfs. Read-only snapshot."""

    sysname: str
    syspath: str
    vid: str
    pid: str
    manufacturer: str = ""
    product: str = ""
    serial: str = ""
    bcd_device: str = ""
    interfaces: tuple[str, ...] = ()
    hidraw: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()
    input_caps: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return f"{self.vid}:{self.pid}"

    @property
    def title(self) -> str:
        return self.product or self.manufacturer or "unnamed USB device"
