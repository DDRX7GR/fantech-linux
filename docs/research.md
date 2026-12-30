# Existing Linux support for Fantech peripherals, and the HID interfaces we can use

Research date: **2026-12-30**. All sources below were fetched directly on that date.
This document separates what was checked from what was not.

## 1. Summary of findings

Fantech hardware has **no first-party Linux support** and almost no coverage in the
large Linux peripheral projects. The knowledge that exists is scattered across small,
single-model community projects and a few bug reports.

| Project | What was checked | Result |
| --- | --- | --- |
| OpenRGB | Supported-device CSV `supported_devices_1.0rc3.csv`; master `Controllers/` tree; GitHub issue search for "fantech" | **No Fantech device.** 0 CSV rows contain "fantech". No "fantech" file or string in `Controllers/`. Issue search returned 0 results. |
| libratbag | master tree (`data/devices/`, `src/`), issues #1565 and #1521 | **No Fantech model in the device files.** The Sinowealth driver handles USB `258a:0027` generically and has a code comment about the Fantech Helios UX3 V2. Issue #1565 (UX3 V2) is open. Issue #1521 (THOR X9) is closed as not planned. |
| Piper | master README | Frontend only. Device support comes entirely from libratbag through the `ratbagd` D-Bus daemon. |
| linux-hardware.org | Vendor search "Fantech" | **2 devices:** `1d6c:1278` Fantech Luminous C30 (camera) and `30fa:1201` FANTECH Kanata S VX9S (input/mouse). |
| usb.ids (linux-usb.org) | Full `usb.ids` file | **No "Fantech" vendor or product entry.** |
| GitHub repository search | `fantech linux`, `fantech in:name,description,readme`, `fantechctl` | 16 repositories for "fantech linux". Several single-model configuration tools (see section 4). No repository named `fantechctl`. No shared database or framework. |

## 2. OpenRGB

Sources:

- Supported-device list: <https://openrgb.org/data/supported_devices_1.0rc3.csv>
  (linked from <https://openrgb.org/devices.html>, which redirects to the 1.0rc3 page)
- Source tree: <https://github.com/CalcProgrammer1/OpenRGB> (master branch)
- Issue search: <https://api.github.com/search/issues?q=fantech+repo:CalcProgrammer1/OpenRGB>

Details:

- The CSV has 0 rows that mention Fantech.
- The master `Controllers/` tree has no Fantech controller and no "Fantech" text.
- OpenRGB **does** have Sinowealth controllers:
  `Controllers/SinowealthController/` contains `SinowealthController`,
  `SinowealthKeyboard10cController`, `SinowealthKeyboard90Controller` and
  `SinowealthKeyboardController`.
- The CSV lists Sinowealth `258A` devices for other brands, for example
  `258A:0036` (Glorious Model O/O-), `258A:0033` (Glorious Model D/D-) and
  `258A:0029` (Everest GT-100 RGB).

Implication: some Fantech devices use the same Sino Wealth OEM platform (`258a:0027`
for the Helios UX3 V2, and a community report of `258a:002a` for the MK853). The
Sinowealth controllers in OpenRGB and libratbag are therefore the most useful code to
study, but **no Fantech model is currently claimed or tested by OpenRGB**.

## 3. libratbag and Piper

Sources:

- Repository: <https://github.com/libratbag/libratbag> (master branch)
- Issue #1565: <https://github.com/libratbag/libratbag/issues/1565>
- Issue #1521: <https://github.com/libratbag/libratbag/issues/1521>
- Piper: <https://github.com/libratbag/piper>

What the source tree shows:

- `data/devices/` has no file named after Fantech, and no Fantech device name in its
  files.
- `src/driver-sinowealth.c` has one Fantech mention: a code comment that a flag bit
  "was 0 on Fantech Helios UX3 V2".
- `data/devices/sinowealth-0027.device` matches `usb:258a:0027` and contains device
  sections for other brands only: DreamMachines DM5 Blink, G-Wolves Hati HT-M Wired,
  Genesys Xenon 770, Glorious Model O (old firmware).
- `data/devices/sinowealth-0029.device` matches `usb:258a:0029` with Machenike M620
  and Mad Dog GM905 sections.

### Issue #1565 - Fantech Helios UX3 V2

- Title: "Fantech Helios UX3 V2 firmware V131 not supported
  (258a:0027 SINOWEALTH Fantech Helios UX3)".
- State: open. Created 2023-12-05, last updated 2026-07-31.
- The raw `ratbagd` log in the report shows:
  - `device assigned driver sinowealth`
  - `hidraw info: bus 0x03 vendor 0x258a product 0x27`
  - `SINOWEALTH Fantech Helios UX3 is device '/dev/hidraw0'`
- Firmware `V131` was rejected as unsupported by libratbag 0.17.
- In comments, a maintainer gave a `[Driver/sinowealth/devices/V131]` configuration
  snippet with `DeviceName=Fantech Helios UX3 V2` and sensor PMW3389. The reporter
  added it manually and got the device recognized; button configuration worked on git
  master after a key rename (`Buttons`, not `ButtonCount`).
- LED control did **not** work through libratbag. The reporter later used a Windows VM
  to change LED settings and posted results. This suggests the LED protocol differs
  from what the libratbag Sinowealth backend supports.

This is the strongest verified data point: the mouse is a Sinowealth `258a:0027`
device with a PMW3389 sensor, and libratbag can drive at least some of it, but the
config for this firmware is not in the released device files.

### Issue #1521 - Fantech THOR X9

- Title: "Add Support for Fantech THOR X9 Macro RGB Gaming Mouse".
- State: closed, reason "not planned". Created and closed in September 2023.
- The reporter asked to merge <https://github.com/muharamdani/FantechX9ThorDriver>.
- That community driver (Python, `libusb`) uses vendor ID `0x18f8` and product ID
  `0x0fc0` by default and tells users to edit them if `lsusb` shows something else.
  Its README shows an example `lsusb` line `18f8:0fc0 [Maxxter] USB GAMING MOUSE`. So
  this ID is shared with other products and is not a reliable "it is a Fantech" marker.

### Piper

Piper's README states it is a GTK frontend to the `ratbagd` D-Bus daemon and that the
supported device list depends on libratbag. Any libratbag improvement (for example,
adding a verified Fantech Sinowealth device entry) becomes visible in Piper without a
Piper change.

## 4. Community Linux projects found

GitHub search for "fantech linux" returned 16 repositories on 2026-12-30. The table
lists projects found in that search or linked from the sources above. **All are
community work. We did not test any of them and did not audit their protocols.**

| Project | Model | Claimed USB ID | Approach (from README) |
| --- | --- | --- | --- |
| [muharamdani/FantechX9ThorDriver](https://github.com/muharamdani/FantechX9ThorDriver) | THOR X9 | `18f8:0fc0` (default) | Python, `libusb` control transfers |
| [GitterBois/fantech-helios-xd3-linux](https://github.com/GitterBois/fantech-helios-xd3-linux) | Helios XD3 | `25a7:fa55` (2.4 GHz), `25a7:fa56` (wired) | hidraw CLI + GUI |
| [froyoandroid/Fantech-Kanata-S-VX9S-RE](https://github.com/froyoandroid/Fantech-Kanata-S-VX9S-RE) | Kanata S (VX9S) | `30fa:1040` | Reverse-engineering notes + libratbag patch |
| [RajanDhamala/fantech-thor-ii-x16v2-linux](https://github.com/RajanDhamala/fantech-thor-ii-x16v2-linux) | THOR II X16 V2 | `30fa:1440` | Reverse-engineered USB protocol |
| [pamuduchat/thorctl](https://github.com/pamuduchat/thorctl) | THOR II X16 V2 | not checked | DPI, RGB, buttons, polling rate |
| [tabbyyyyyyy/mk853-rgb](https://github.com/tabbyyyyyyy/mk853-rgb) | MaxPower MK853 | `258a:002a` | Single-file Python HID lighting control |
| [serieh/FantasTech](https://github.com/serieh/FantasTech) | MK894 Maxpower II | `36ae:fe9c` | Rust driver and RGB/OpenRGB daemon; README also names a bootloader PID `36ae:feab` (out of scope, never target) |
| [brunobmello25/fantech-driver](https://github.com/brunobmello25/fantech-driver) | Aria XD7 | not checked | CLI, reverse-engineered HID captures |
| [fhrrrzy/fantech-mouse-control](https://github.com/fhrrrzy/fantech-mouse-control) | YARI E (WG14E) | not checked | GTK4 app |
| [w0palphotos/x17blake-linux](https://github.com/w0palphotos/x17blake-linux) | X17 Blake | not checked | Linux driver |
| [Reinazhard/FantechXD3v3Linux](https://github.com/Reinazhard/FantechXD3v3Linux) | Helios II XD3v3 | not checked | Linux driver |
| [JackieYON/WG9S-Fantech-Driver-Linux](https://github.com/JackieYON/WG9S-Fantech-Driver-Linux) | WG9S | not checked | Experimental driver |
| [Nylord5578ygt/fantech-revolver-iii-linux](https://github.com/Nylord5578ygt/fantech-revolver-iii-linux) | Revolver III (WGP12S) | not checked | Fix for X-Input mode, triggers, polling, rumble |
| [Zihad550/fantech-revolver-gp12-driver](https://github.com/Zihad550/fantech-revolver-gp12-driver) | Revolver GP12 | not checked | Rumble driver |
| [Naikelin/device-hub](https://github.com/Naikelin/device-hub) | several brands, including Fantech | not checked | Battery status daemon and tray |
| [madmonki/xpad-zhixu-fix](https://github.com/madmonki/xpad-zhixu-fix) | EOS Pro II controller | not checked | Patch for the kernel `xpad` driver |

Note on the MK894: linux-hardware has a probe at `36ae:fe9c` named "XHWMicro
XHWKeyboard" (class 03-01-01), not Fantech. The ID exists, but the tie to the Fantech
model is community-reported only. See [hardware-models.md](hardware-models.md) for the
full model mapping and candidate model checks.

Key observation: every project is model-specific, with its own protocol code and no
shared device database. Several use small or inconsistent code names for the same
model. For example, the Kanata S VX9S appears as `30fa:1201` in linux-hardware and as
`30fa:1040` in one community project. This conflict is recorded in the database and
left unresolved until hardware is checked.

Community projects found **only as search results**, not opened: the remaining
repositories in the table with "not checked". Their existence is confirmed, their
claims are not.

## 5. linux-hardware.org probes

- Vendor search: <https://linux-hardware.org/?view=search&vendor=Fantech>
  - `usb:1d6c-1278` - Fantech Luminous C30 - class `0e-01-00` (video) - UVC driver.
    Page: <https://linux-hardware.org/?id=usb:1d6c-1278>
  - `usb:30fa-1201` - FANTECH Kanata S VX9S - class `03-01-02` (input/mouse),
    supported by generic kernel HID drivers per the page's LKDDb table.
    Page: <https://linux-hardware.org/?id=usb:30fa-1201>
- `usb:36ae-fe9c` - XHWMicro XHWKeyboard - class `03-01-01` (input/keyboard),
    vendor name not Fantech. Page: <https://linux-hardware.org/?id=usb:36ae-fe9c>
    This page was found through a community Fantech MK894 report, not through the
    Fantech vendor search.
- Only these two devices came back for the vendor name "Fantech". The database is
  based on user-submitted probes, so it is incomplete by nature.

No Fantech headset or keyboard appeared in this vendor search. That does not mean none
exist; it means there is no public probe under the vendor name "Fantech".

## 6. USB vendor IDs are not unique to Fantech

Fantech devices are OEM products. The public evidence shows at least five vendor IDs:

| Vendor ID | Seen on | Source |
| --- | --- | --- |
| `1d6c` | Luminous C30 camera | linux-hardware probe |
| `30fa` | Kanata S VX9S, THOR II X16 V2 (community) | linux-hardware probe; community project |
| `258a` | Helios UX3 V2 (SINOWEALTH product string), MK853 (community) | libratbag #1565; community project |
| `25a7` | Helios XD3 (community) | community project |
| `18f8` | THOR X9 (community; shared with Maxxter mice) | community project README |

Consequences for design:

- Detection must match the full `vendor:product` pair, never the vendor ID alone.
- A "Fantech" vendor ID does not exist as a single stable value.
- A device with vendor ID `258a` and an unknown product ID is **not** assumed to be
  Fantech. The prototype shows it only as a shared-vendor candidate.
- Product strings can help (the UX3 string starts with `SINOWEALTH`), but they can be
  changed by firmware and are not reliable as the only key.

## 7. Linux HID interfaces: how these devices are reached

### 7.1 hidraw - raw HID reports

Source: kernel documentation <https://docs.kernel.org/hid/hidraw.html>.

- hidraw is a raw interface to USB and Bluetooth HID devices. Udev creates device
  nodes such as `/dev/hidraw0`. The documentation says the location is distribution-
  and rule-dependent and recommends that applications use libudev to locate devices.
- It passes HID reports to and from userspace without parsing them. The kernel doc
  says it is useful "when making userspace drivers for custom HID devices" and for
  non-conformant devices that are inconsistent with their report descriptors.
- Key ioctls (from the same page):
  - `HIDIOCGRAWINFO` - returns a `hidraw_devinfo` struct with bus type, vendor ID and
    product ID.
  - `HIDIOCGRAWNAME` - returns the vendor and product strings.
  - `HIDIOCGRDESCSIZE` / `HIDIOCGRDESC` - read the HID report descriptor.
  - `HIDIOCGFEATURE(len)` / `HIDIOCSFEATURE(len)` - get and send a **feature report**
    through the control endpoint. The first byte of the buffer is the report number.
- Permission: the kernel creates the node; who can open it is set by udev rules. The
  common patterns in peripheral projects are a `uaccess` tag (grants the locally
  logged-in user) or `GROUP="plugdev", MODE="0660"` (requires group membership).
  Debian/Ubuntu have a `plugdev` group; other distributions may not.
- Important for this project: opening hidraw does **not** take the device away from
  the normal keyboard/mouse input driver. Input keeps working through evdev while a
  tool sends configuration reports on the side.

### 7.2 evdev and uinput - input events and virtual devices

- Normal input (motion, clicks, key presses) arrives as evdev events on
  `/dev/input/event*`. This is why a Fantech mouse or keyboard works on Linux without
  any vendor software: the kernel `usbhid` / `hid-generic` path turns standard HID
  usages into input events.
- uinput lets a userspace daemon create a virtual input device. It can remap keys or
  buttons without touching the physical device or its vendor protocol.
- Verified example: keyd's README describes a system-wide remapping daemon that uses
  "kernel level input primitives (evdev, uinput)". Source:
  <https://github.com/rvaiya/keyd> (README checked via
  <https://raw.githubusercontent.com/rvaiya/keyd/master/README.md>).
- This is the basis for host-side button and key remapping, which works for every
  model and needs no reverse engineering.

### 7.3 uhid - virtual HID devices

Source: <https://docs.kernel.org/hid/uhid.html>.

uhid is a user-space I/O driver for the HID subsystem. A process can create a virtual
HID device by describing its report descriptor, then feed input events and answer
control requests. It is the opposite direction from hidraw: it is used for emulation
or for splitting/forwarding a device, not for configuring a physical one. It is a
possible future building block for a custom remapper, but it is not needed for the
first phases.

### 7.4 USB control transfers through libusb

Some vendor protocols (for example the THOR X9 community driver) use `libusb`
control transfers instead of HID feature reports. This path opens `/dev/bus/usb/...`
and can require detaching the kernel driver for an interface. Detaching `usbhid` stops
normal input from that interface. Use it only when hidraw cannot do the job, and only
with verified commands.

### 7.5 Audio devices

USB headsets normally use the standard USB Audio Class, so the kernel exposes them as
ALSA cards and PipeWire/PulseAudio handles them without vendor software. Vendor-only
controls (sidetone, EQ, ANC, RGB on a headset) would need a separate protocol that
this research did not find. The kernel documentation index for sound is at
<https://docs.kernel.org/sound/index.html> (the old `sound/usb.html` URL returned 404
on the check date).

## 8. How existing projects structure device support

These patterns were inspected in this pass where noted, and are the basis for our
architecture:

- **OpenRGB** - one controller class per device family under `Controllers/`. Each
  controller detects its devices by VID/PID and implements a common RGB interface.
  Vendor code is grouped (for example `Controllers/SinowealthController/`).
  Inspected: repository tree and Sinowealth controller directory.
- **libratbag** - a C daemon (`ratbagd`) with one driver per protocol family under
  `src/` (`driver-sinowealth.c`, `driver-hidpp20.c`, ...). Per-model data lives in
  text `.device` files in `data/devices/`. Drivers talk to devices through hidraw
  (feature reports) and expose a D-Bus API. **Piper** is a pure frontend on that
  D-Bus API. Inspected: source tree, Sinowealth driver, `sinowealth-0027.device`,
  Piper README.
- **keyd** - evdev in, uinput out. No vendor knowledge. Inspected: README.
- **Solaar** (Logitech) and **OpenRazer** (Razer) are useful reference
  implementations for protocol-heavy ecosystems, but their internals were **not
  re-checked** in this pass. Repositories:
  <https://github.com/pwr-Solaar/Solaar>,
  <https://github.com/openrazer/openrazer>.

The common pattern: a thin, well-tested **detection and data layer**, small
**protocol drivers** per family, and **frontends** that only use a stable API. Fantech
has none of the middle layer, which is where this project can add value.

## 9. Real gaps

1. **No source-cited Fantech device database.** Knowledge lives in issue comments
   and single-model repositories. IDs conflict between sources.
2. **No unified detection.** Each community tool looks for its own model, sometimes
   with a default ID that is not Fantech-specific.
3. **Mouse support is partial and fragile.** libratbag's Sinowealth driver works for
   `258a:0027` only after manual configuration in the reported case, and LED control
   did not work for the UX3 V2.
4. **Keyboard RGB is unsupported by OpenRGB.** The MK853 community tool shows a
   protocol exists, but OpenRGB has no Fantech entry and Sinowealth keyboard
   controllers cover other boards.
5. **Key assignment and macros have no Linux story** except per-model community
   work and host-side remapping through evdev.
6. **Headsets have no known vendor protocol.** Standard USB audio should work; vendor
   extras are unresearched.
7. **No shared test setup.** Nobody has a list of confirmed IDs and owners willing to
   test, so fixes cannot be verified across models.
8. **No contact with Fantech.** No public Linux SDK, protocol documentation or
   statement of support was found. A later goal is to ask Fantech for documentation
   and sample units, using this project and its data as a basis.

## 10. What was not verified

- No Fantech device was connected or tested. Nothing in this document is a test
  result from our own hardware.
- OpenRGB's "1.1" and pipeline device lists were not checked; only the 1.0rc3 CSV and
  the master source tree.
- libratbag issue comments were read for #1565; exact LED behavior may have changed
  since the last comment (2026-06-30/2026-07-31).
- Community project protocols were not audited or executed.
- Solaar and OpenRazer internals were not checked in this pass.
- No Fantech headset or keyboard USB ID was confirmed from a public source. The MK853
  keyboard ID is community-reported.
