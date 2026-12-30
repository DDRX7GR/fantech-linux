# fantech-linux (experimental)

**Experimental, independent and unofficial.** This is an early research prototype, not
a finished product.

An independent, **unofficial** open-source project for Fantech peripherals on Linux.
It helps us learn how Fantech mice, keyboards, headsets and other devices work on
Linux, without proprietary Windows-only software.

> **fantech-linux is not affiliated with, sponsored by, or endorsed by Fantech.**
> Fantech has not reviewed, approved or contributed to this project. Product names are
> used only to describe devices. All work is community work.
>
> **No physical Fantech hardware has been tested yet. No Linux compatibility is
> claimed for any Fantech device.** The device list separates confirmed IDs from
> community-reported IDs. The tool is read-only.

The project targets Ubuntu and Debian-based distributions, with
[VOTUSTEL Linux](https://github.com/DDRX7GR) as the first test environment.

**Status: pre-alpha research prototype (0.1.0). No physical Fantech hardware has been
tested by this project yet. The tool is read-only. No Linux compatibility is claimed
for any model before physical testing.**

Chosen hardware pair for the first tests: Helios UX3 V2 mouse (`258a:0027`) and
MK894 Maxpower II keyboard (`36ae:fe9c`, Fantech association unverified until the
identity test in [docs/test-plan.md](docs/test-plan.md) passes). Primary test target:
VOTUSTEL Linux v1.1.0 live ISO. Secondary environment: VMware VM, for separate
persistence tests only.

---

## What this project does today

`fantechctl` reads the Linux sysfs tree, finds connected USB devices, and matches their
USB vendor and product IDs against a small, source-cited device database. For a match it
shows what is known about the model: device class, OEM vendor, Linux support status of
each feature, and the public sources for every claim. It also reads the input capability
bitmaps and interface driver names from sysfs.

It does this with **no dependencies beyond Python 3.11+** (standard library only).

What it does **not** do yet:

- it does not send commands to any device;
- it does not open `/dev/hidraw` or `/dev/bus/usb`;
- it does not change drivers, udev rules or system settings;
- it does not configure DPI, buttons, macros, RGB or audio.

Those features need verified device protocols and real hardware testing. See
[docs/feasibility-report.md](docs/feasibility-report.md).

## Quick start

Requirements: Linux with `/sys` mounted (any normal Ubuntu/Debian system), Python 3.11+.

```sh
git clone <your-fork-url> fantech-linux
cd fantech-linux

# Option A: run from the source tree, no install
PYTHONPATH=src python3 -m fantech_linux scan

# Option B: install in a virtual environment (adds the `fantechctl` command)
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
fantechctl scan
```

### Commands

| Command | What it does |
| --- | --- |
| `fantechctl scan` | Scan connected USB devices and match exact USB IDs in the database. |
| `fantechctl scan --json` | Same, as JSON for scripts. |
| `fantechctl scan --all` | Also list unrelated USB devices. |
| `fantechctl scan --strict` | Exit with code 1 when no exact match is found. |
| `fantechctl scan --sysfs PATH` | Read another sysfs root (used by tests and demos). |
| `fantechctl list` | List every record in the database, with confirmed and community-reported IDs in separate groups. |
| `fantechctl list --markdown` | Print the two groups as Markdown tables. |
| `fantechctl info 258a:0027` | Show everything known about one USB ID, with sources. |
| `fantechctl testrun` | Create a new, timestamped test-run folder for one hardware test session (see below). |

### Example output

This example uses a **synthetic sysfs tree** from the test suite, not real hardware:

```text
$ fantechctl scan --sysfs /tmp/fake-sys
Read-only scan of /tmp/fake-sys

Matched devices (exact USB ID in database): 1

Confirmed IDs: 1

[258a:0027] Fantech Helios UX3  (sysfs: 1-2)
  Manufacturer string: SINOWEALTH
  HID raw nodes: /dev/hidraw0
  Input devices: input0
  Input capabilities from sysfs (not a test result):
    input0: events: key,rel; relative: x,y,wheel; mouse buttons: left,right,middle
  USB interfaces: 1.0: 03 (HID) [driver: usbhid]
  Known model: Fantech Helios UX3 V2
    Class: mouse | Transport: usb | Verification: confirmed (public source)
    OEM vendor string: Sino Wealth (product string: SINOWEALTH Fantech Helios UX3)
    Features (database knowledge, not a test result from this tool):
      basic-input: kernel-default - ...
      buttons: via-libratbag - ...
      dpi: prototype-needed - ...
      lighting: prototype-needed - ...
      profiles: prototype-needed - ...
    Sources:
      https://github.com/libratbag/libratbag/issues/1565 (...)

Shared-vendor candidates (same vendor ID, different product ID - NOT identified as Fantech):
  [258a:9999] Unknown Sinowealth mouse - vendor ID is also used by: Fantech Helios UX3 V2, Fantech MaxPower MK853
```

**Important:** a "shared-vendor candidate" is not a Fantech device. Many brands use
OEM vendor IDs such as `258a` (Sino Wealth), so the tool only reports an exact
vendor:product match as identified. A vendor-only match stays a candidate.

## Hardware testing workflow

Read [docs/test-plan.md](docs/test-plan.md) before you touch the hardware. No Linux
compatibility is claimed for any model until a physical test run has passed.

Primary test target: **VOTUSTEL Linux v1.1.0 live ISO**. Secondary environment: a
**VMware VM** for the persistence tests. **VM results are separate from physical
hardware results** and never count as a physical pass.

Start every session with the run-folder helper:

```sh
# physical hardware (primary target booted from the VOTUSTEL Linux v1.1.0 live ISO)
fantechctl testrun --environment physical --label votustel-1.1.0

# virtual machine (persistence tests only, results stay separate)
fantechctl testrun --environment vm --label persistence

# from the source tree without install
PYTHONPATH=src python3 -m fantech_linux testrun --environment physical --label mouse
```

The helper:

- creates a new folder under `test-runs/`, for example
  `test-runs/20261230T120000Z-physical-mouse`. If that name exists, it adds `-2`,
  `-3`, and so on. It never overwrites an earlier run;
- writes `run-info.json`, `system-info.txt` (distribution, kernel, architecture,
  tool versions), `usb-devices.tsv` (all detected USB devices with vendor and
  product IDs), `detection.json`, `RESULTS.md` (result template) and `logs/`;
- detects a hypervisor from system firmware strings and warns if a run marked
  `physical` looks like a VM;
- does not collect the host name, user name, home directory, network names,
  browser data or USB serial numbers. It uses no sudo, no shell commands and no
  network, and does not open device nodes.

Then:

1. Run the tests in the plan. For the MK894 keyboard, run **A0 first** and stop all
   keyboard tests if the unit shows the bootloader ID `36ae:feab` or fails the
   identity check.
2. Put command output and captures in the run's `logs/` folder.
3. Fill `RESULTS.md` with PASS, FAIL, BLOCKED or SKIP and the evidence file names.
4. Remove serial numbers and personal data before you share any file.

Never flash firmware, never try recovery, and never send guessed commands. See the
safety rules in [docs/test-plan.md](docs/test-plan.md).

## Device database

The database is a set of small TOML files in
[`src/fantech_linux/data/devices/`](src/fantech_linux/data/devices/). Each record
cites its public sources. Two verification levels exist:

- **confirmed** - the exact USB ID appears in a public source (a public hardware probe
  database or a public bug report with device logs) and is tied to the model.
- **community-reported** - a community project claims the ID for the model; this
  project has not independently confirmed it.

The two levels are always listed separately. The tool output (`scan`, `list`), this
README and the docs keep them apart.

### Confirmed IDs

| USB ID | Model | Device type | Source |
| --- | --- | --- | --- |
| `258a:0027` | Fantech Helios UX3 V2 | mouse | [libratbag #1565](https://github.com/libratbag/libratbag/issues/1565) |
| `30fa:1201` | Fantech Kanata S VX9S | mouse | [linux-hardware](https://linux-hardware.org/?id=usb:30fa-1201) |
| `1d6c:1278` | Fantech Luminous C30 | camera | [linux-hardware](https://linux-hardware.org/?id=usb:1d6c-1278) |

### Community-reported IDs (not independently confirmed)

| USB ID | Model | Device type | Source |
| --- | --- | --- | --- |
| `258a:002a` | Fantech MaxPower MK853 | keyboard | [mk853-rgb](https://github.com/tabbyyyyyyy/mk853-rgb) |
| `25a7:fa55` | Fantech Helios XD3 (2.4 GHz) | mouse | [helios-xd3-linux](https://github.com/GitterBois/fantech-helios-xd3-linux) |
| `25a7:fa56` | Fantech Helios XD3 (wired) | mouse | [helios-xd3-linux](https://github.com/GitterBois/fantech-helios-xd3-linux) |
| `30fa:1440` | Fantech THOR II X16 V2 | mouse | [fantech-thor-ii-x16v2-linux](https://github.com/RajanDhamala/fantech-thor-ii-x16v2-linux) |
| `18f8:0fc0` | Fantech THOR X9 | mouse | [FantechX9ThorDriver](https://github.com/muharamdani/FantechX9ThorDriver) |
| `30fa:1040` | Fantech Kanata S VX9S (conflicting ID) | mouse | [Kanata-S-VX9S-RE](https://github.com/froyoandroid/Fantech-Kanata-S-VX9S-RE) |
| `36ae:fe9c` | Fantech MK894 Maxpower II | keyboard | [FantasTech](https://github.com/serieh/FantasTech) |

No Fantech headset ID has been verified yet. The list is partial on purpose. Do not add
an ID without a public source. See [docs/device-database.md](docs/device-database.md).

The model mapping, candidate model checks and a hardware borrowing shortlist are in
[docs/hardware-models.md](docs/hardware-models.md).

## Research in one page

Checked on 2026-12-30. Details and links: [docs/research.md](docs/research.md).

- **OpenRGB**: no Fantech device is listed in the supported device CSV or named in the
  master `Controllers/` tree. OpenRGB has Sinowealth controllers for other brands.
- **libratbag / Piper**: the Sinowealth driver handles `258a:0027` in general, but no
  Fantech model is in the device files. The Helios UX3 V2 report (issue #1565) is open;
  buttons work after manual setup, LED control does not.
- **linux-hardware.org**: only two Fantech USB devices appear in its public probe
  database (the camera and the Kanata S mouse above).
- **Community projects**: several small, single-model Linux tools exist (X9, XD3,
  X16 V2, MK853, MK894, and others). None shares a device database or a common
  framework.
- **The gap**: there is no unified, source-cited Fantech device database, no shared
  detection layer, and no maintained place that connects these scattered projects.

## How this project works

```text
src/fantech_linux/
  cli.py         command line (scan, list, info)
  database.py    loads and validates the TOML device database
  detection.py   exact match vs shared-vendor candidate matching
  models.py      data classes for records, sources, features and USB devices
  sysfs.py       read-only sysfs scanner (USB, hidraw names, drivers, input caps)
  drivers/       empty placeholder for future, separately proven backends
  data/devices/  one TOML file per USB ID, every record with sources
tests/           tests against a synthetic sysfs tree (no hardware needed)
tools/           database validator and a read-only hardware report script
docs/            research, feasibility report, model table, data guide
```

Design rules:

1. **Do not invent IDs, protocols or commands.** Every fact cites a public source.
2. **Read before write.** No backend may send a command until a public source or a
   captured HID trace proves it is safe and correct.
3. **Host-side features first.** Key remapping and profiles can work without touching
   vendor protocols.
4. **Reuse existing tools.** libratbag/Piper for mice, OpenRGB for lighting, keyd for
   key remapping, PipeWire/ALSA for audio. This project adds detection, the device
   database, glue code and missing protocols - not replacements.
5. **Explain every system change.** Optional udev rules are provided as a template and
   are never installed by the tool.
6. **Do not claim untested behavior.** Feature status in the database is knowledge from
   sources, not a test result by this project.

## Documentation

- [docs/research.md](docs/research.md) - existing Linux support, gaps, and how Linux
  HID interfaces work.
- [docs/feasibility-report.md](docs/feasibility-report.md) - per-class feature
  feasibility, recommended architecture, roadmap and risks.
- [docs/hardware-models.md](docs/hardware-models.md) - ID-to-model table, candidate
  model checks and hardware borrowing shortlist.
- [docs/device-database.md](docs/device-database.md) - how to add a device, evidence
  rules, and protocol capture safety.
- [docs/test-plan.md](docs/test-plan.md) - physical hardware test plan for the chosen
  Helios UX3 V2 mouse and MK894 Maxpower II keyboard (basic, advanced, experimental),
  the `fantechctl testrun` workflow, and the compatibility matrix (VOTUSTEL Linux
  v1.1.0 live ISO first, VMware VM results kept separate).
- [CONTRIBUTING.md](CONTRIBUTING.md) - development setup and contribution workflow.

## Contributing

Contributions are welcome, especially:

- **hardware reports** from Fantech owners: run `tools/collect_hardware_info.sh` and
  open an issue with the output (check it for personal data first);
- **confirmed USB IDs** with a public source;
- **protocol notes** for a specific model, with analysis of captured traffic.

Do not attach firmware files or vendor software. Do not send undocumented commands to a
device and publish the result as a working feature.

## License

GPL-3.0-or-later, chosen by the project maintainer. See [LICENSE](LICENSE). This license
is compatible with OpenRGB (GPL-2.0-or-later) and with MIT-licensed projects such as
libratbag for combining or reusing code, with attribution kept.

Fantech and product names are trademarks of their owners. This project is independent,
unofficial and not affiliated with Fantech.
