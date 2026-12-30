"""Planned interface for future configuration backends.

This file is documentation in code. It is not used yet, and nothing imports
it. Keeping the shape here helps contributors design small, separate
backends instead of one monolith.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from ..models import DeviceRecord, UsbDevice


@dataclass(frozen=True)
class Capability:
    """One thing a backend can do for a device."""

    name: str
    read_only: bool = True
    requires_root: bool = False
    requires_udev_rule: bool = False
    notes: str = ""


@dataclass(frozen=True)
class DeviceState:
    """A snapshot read from a device, or from host configuration."""

    values: dict = field(default_factory=dict)


class Backend(Protocol):
    """A configuration backend for one protocol family.

    Backends must:
    - declare the USB IDs they handle, matching database records;
    - list capabilities before any write is allowed;
    - implement read() before write();
    - never write to an unknown device.
    """

    name: str

    def supports(self, device: UsbDevice, record: DeviceRecord) -> bool: ...

    def capabilities(self, device: UsbDevice) -> list[Capability]: ...

    def read(self, device: UsbDevice) -> DeviceState: ...

    def write(self, device: UsbDevice, changes: dict) -> None: ...
