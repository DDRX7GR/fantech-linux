# Device database and evidence guide

The device database is the core asset of fantech-linux. It is a set of small TOML
files, one per USB ID, under `src/fantech_linux/data/devices/`.

The rule is simple: **no source, no record. No proof, no command.**

## 1. Verification levels

| Level | Meaning | Example |
| --- | --- | --- |
| `confirmed` | The exact USB vendor:product ID appears in a public source with logs or a hardware database: a public probe database, a bug report that includes `lsusb`, `hidraw info` or sysfs output. | `258a:0027` from libratbag issue #1565 raw log. |
| `community-reported` | A public community project or a user claims the ID for a model, but this project has not independently confirmed it. Conflicts are possible. | `30fa:1040` vs `30fa:1201` for the Kanata S VX9S. |

Both levels are useful. Never upgrade `community-reported` to `confirmed` without a
source that actually shows the ID. A file name inside a repository is weak evidence;
a device log is strong evidence.

Per-feature status values (validated by the loader):

| Status | Meaning |
| --- | --- |
| `kernel-default` | Works with stock kernel drivers (HID input, UVC, USB audio). |
| `via-libratbag` | Supported or partly supported by libratbag / ratbagd. |
| `via-openrgb` | Supported by OpenRGB for a related model or controller. |
| `via-community-tool` | A public community project reports this feature. |
| `prototype-needed` | Plausible, but no verified Linux implementation yet. |
| `unknown` | Not researched. |
| `not-supported` | Public evidence says it does not work on Linux. |

## 2. File format

One file per USB ID. The file name is the ID with a dash instead of a colon:
`258a:0027` -> `258a-0027.toml`.

```toml
schema = 1

[[devices]]
id = "258a:0027"                 # lowercase 4 hex digits : 4 hex digits
name = "Fantech Helios UX3 V2"
vendor = "Fantech"
oem_vendor = "Sino Wealth (product string: SINOWEALTH Fantech Helios UX3)"
class = "mouse"                  # mouse | keyboard | headset | camera | gamepad | other | unknown
transport = "usb"                # usb | usb-wireless | bluetooth | unknown
verification = "confirmed"       # confirmed | community-reported
summary = "Short, factual description."
sources = [
  { url = "https://github.com/libratbag/libratbag/issues/1565", note = "What this source shows" },
]
features = [
  { name = "buttons", status = "via-libratbag", note = "What exactly is known" },
]
tags = ["sinowealth", "mouse"]
```

Rules checked by `tools/validate_data.py` and the test suite:

- `schema` must be `1`.
- The file name must match the ID.
- IDs are lowercase hex, for example `1d6c:1278`, never `0x1D6C`.
- Every record needs at least one `sources` entry with an `http://` or `https://` URL.
- `class`, `transport`, `verification` and feature `status` must use the allowed values.
- Duplicate `(id, name)` records are rejected.

More than one `[[devices]]` table may appear in one file when several models share
one USB ID. Put the model name in every record.

## 3. Adding a device

1. Get the IDs from a public source, or from a hardware report you can link to.
2. Search for existing occurrences of the ID:
   ```sh
   grep -rn "<vid>:<pid>" src/fantech_linux/data/devices/
   ```
   Also check for the same model under a different ID (conflicts).
3. Create `src/fantech_linux/data/devices/<vid>-<pid>.toml`.
4. Set each feature status honestly. `unknown` is a valid and useful answer.
5. Validate:
   ```sh
   PYTHONPATH=src python3 tools/validate_data.py
   PYTHONPATH=src python3 -m unittest discover -s tests
   ```
6. Open a pull request or issue with the source link.

### Evidence checklist

Good evidence for an ID:

- `lsusb` output plus `/sys/bus/hid/devices/.../uevent` or `hidraw info` log that
  shows vendor and product, posted in a public issue;
- a public hardware probe page (for example linux-hardware.org);
- a public upstream issue where a maintainer or user reports the device.

Weak evidence (use `community-reported`, not `confirmed`):

- a project README that says "my mouse uses this ID" with no log;
- a default ID in code that the README tells users to change;
- a vendor ID that is also used by other brands.

When two sources conflict, keep both records with `community-reported`, add a
`sources` entry for each side, add the tag `id-conflict`, and explain the conflict in
`summary`. Do not delete a conflicting entry until someone with the hardware checks it.

## 4. Hardware reports and privacy

`tools/collect_hardware_info.sh` prints a read-only report: kernel, distribution,
`lsusb`, USB IDs, HID raw node names and HID_ID lines, input devices, and ALSA card
names. It uses no `sudo` and opens no device node.

Before posting a report publicly, remove:

- serial numbers (`serial` in sysfs, some USB descriptors);
- machine-specific USB paths if that matters to you;
- the host name if you add one.

## 5. Protocol capture rules

These rules apply before anyone writes a new backend or adds a device-side feature.

1. **Reading is allowed first.** HID report descriptors, `HIDIOCGRAWINFO`, feature
   report reads and `usbmon` captures of the official software in a test environment
   are research.
2. **No blind writes.** Never send a guessed report ID, length or command byte to a
   device. A wrong write can corrupt stored settings or leave the device in a bad
   state.
3. **No firmware or DFU commands.** Do not implement flashing, bootloader entry or
   DFU. This is out of scope.
4. **One field at a time.** When testing on real hardware, change one value, verify
   it, and record the original value so it can be restored.
5. **Keep input working.** Use hidraw while `usbhid` stays bound. Do not detach the
   kernel driver unless a proven protocol requires it.
6. **Link the evidence.** Protocol notes must point to a public capture, an upstream
   source file (for example a libratbag or OpenRGB driver), or a community project
   with a clear license. Do not copy code from a project without a compatible
   license.
7. **Mark firmware versions.** A protocol that works on firmware V131 may fail on
   another version. Add the firmware to the record and to test notes.

## 6. Code structure for contributors

- `src/fantech_linux/sysfs.py` - reads sysfs only. Keep it read-only.
- `src/fantech_linux/database.py` - loads and validates TOML. Add new validated fields
  here, with a test.
- `src/fantech_linux/detection.py` - matching rules. Exact match and shared-vendor
  candidate must stay separate.
- `src/fantech_linux/cli.py` - presentation only. No device I/O.
- `src/fantech_linux/drivers/` - empty on purpose in 0.1.0. Future backends go here,
  one module per protocol family, following the `Backend` shape in `base.py`.
- `tests/` - all tests must run without hardware, using a synthetic sysfs tree.

Definition of done for a backend feature: tests with synthetic data, a database record
with sources, a documented safety note, and a report from at least one hardware test.
