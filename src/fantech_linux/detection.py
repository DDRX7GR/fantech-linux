"""Match scanned USB devices against the local device database.

Matching is strict on purpose:

* ``matched``    - exact USB vendor:product match in the database.
* ``candidates`` - same vendor ID as a database entry, different product ID.
                   Many Fantech models share vendor IDs with other OEM
                   products, so a candidate is NOT identified as Fantech.
* ``others``     - no relation to any database entry.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .database import records_for_vendor
from .models import DeviceRecord, UsbDevice


@dataclass
class MatchedDevice:
    device: UsbDevice
    records: list[DeviceRecord]


@dataclass
class ScanResult:
    matched: list[MatchedDevice] = field(default_factory=list)
    candidates: list[MatchedDevice] = field(default_factory=list)
    others: list[UsbDevice] = field(default_factory=list)

    def to_dict(self) -> dict:
        def matched_entry(item: MatchedDevice) -> dict:
            device = item.device
            return {
                "id": device.id,
                "sysname": device.sysname,
                "product": device.product,
                "manufacturer": device.manufacturer,
                "hidraw": list(device.hidraw),
                "inputs": list(device.inputs),
                "interfaces": list(device.interfaces),
                "records": [
                    {
                        "name": record.name,
                        "class": record.device_class,
                        "transport": record.transport,
                        "verification": record.verification,
                        "oem_vendor": record.oem_vendor,
                        "summary": record.summary,
                        "features": [
                            {"name": f.name, "status": f.status, "note": f.note}
                            for f in record.features
                        ],
                        "sources": [{"url": s.url, "note": s.note} for s in record.sources],
                    }
                    for record in item.records
                ],
            }

        return {
            "matched": [matched_entry(m) for m in self.matched],
            "candidates": [matched_entry(c) for c in self.candidates],
            "others": [
                {"id": d.id, "sysname": d.sysname, "product": d.product}
                for d in self.others
            ],
        }


def match_devices(
    usb_devices: list[UsbDevice], db: dict[str, list[DeviceRecord]]
) -> ScanResult:
    result = ScanResult()

    for device in usb_devices:
        exact = db.get(device.id)
        if exact:
            result.matched.append(MatchedDevice(device=device, records=list(exact)))
            continue
        # Same vendor ID, different product ID: show as an unverified candidate.
        same_vendor = records_for_vendor(db, device.vid)
        if same_vendor:
            result.candidates.append(
                MatchedDevice(device=device, records=same_vendor)
            )
        else:
            result.others.append(device)

    return result
