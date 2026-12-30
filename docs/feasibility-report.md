# Technical feasibility report: Fantech peripherals on Linux

Version 0.1 - 2026-12-30
Author: Ohe (DDRX7GR), lead maintainer of VOTUSTEL Linux
Status: first-pass research and design. **No Fantech hardware was tested.**

---

## 1. Executive summary

Linux already makes Fantech peripherals *work* as standard input and audio devices
through the kernel HID, USB video and USB audio drivers. What is missing is
**configuration**: DPI, polling rate, button mapping, macros, RGB, device profiles and
vendor audio features.

Feasibility by area:

| Area | Feasibility | Why |
| --- | --- | --- |
| Basic mouse / keyboard input | **High (already works)** | Standard `usbhid` + evdev. |
| Host-side key and button remapping | **High** | keyd / evdev + uinput. Needs no vendor protocol. |
| Host-side macros | **High** | Same mechanism as remapping; runs on the PC. |
| Host-side profiles and persistence | **High** | Own config files; apply when a device connects. |
| USB camera and USB audio input/output | **High** | Standard UVC and USB Audio Class kernel drivers. |
| Mouse DPI, polling rate, button config | **Medium** | hidraw feature reports. libratbag already has a Sinowealth driver for `258a:0027`; other models need protocol work. |
| Keyboard device-side key assignments and macros | **Low to Medium** | No verified public protocol for most models. May be practical for Sinowealth `258a` keyboards. |
| RGB lighting (mice and keyboards) | **Low to Medium** | OpenRGB has Sinowealth controllers but no Fantech entry. Community tools show protocols exist per model. |
| Headset vendor features (EQ, sidetone, ANC, RGB) | **Low / Unknown** | No public Fantech protocol found. Standard audio controls work without it. |
| Device-stored profiles | **Medium** | Possible only after the configuration protocol is proven and writes are safe. |

Recommended approach: build a **unified, source-cited device database and detection
layer** first (done in this pass as a read-only prototype), then deliver value that
needs no reverse engineering (host-side remapping and profiles), then integrate with
existing projects (libratbag, OpenRGB, keyd, PipeWire) and add small, separately
proven protocol modules only where a real gap remains.

## 2. Scope and assumptions

- Target: Ubuntu and Debian-based systems, first test environment VOTUSTEL Linux.
- The maintainer does not own Fantech hardware yet. All device claims must be
  verified through public sources or by contributors with hardware.
- "Fantech" covers mice, keyboards, headsets and other USB peripherals sold under the
  Fantech brand. Products are OEM devices, so vendor IDs vary (`258a`, `30fa`, `25a7`,
  `18f8`, `1d6c` were seen in public sources).
- Existing tools should be reused rather than replaced.

## 3. Existing support and gaps (short form)

Full details and sources: [research.md](research.md).

- **OpenRGB**: no Fantech entry in its supported-device CSV or master controller
  tree. It has Sinowealth controllers for related `258a` hardware from other brands.
- **libratbag / Piper**: the Sinowealth driver handles `258a:0027`; no Fantech model
  is in the released device files. Issue #1565 (Helios UX3 V2) is open: buttons can
  be enabled with a manual device entry, LED control does not work. Issue #1521
  (THOR X9) is closed as not planned.
- **linux-hardware.org**: two Fantech probes only (Luminous C30 camera `1d6c:1278`,
  Kanata S VX9S mouse `30fa:1201`).
- **Community projects**: at least a dozen single-model Linux tools exist. None shares
  a database. Some use vendor IDs that are not unique to Fantech.
- **Missing**: a shared device database, a common detection layer, verified protocol
  documentation, and test hardware coverage.

## 4. Feature feasibility by device class

Legend: **High** = can be built with current public knowledge and standard Linux
interfaces. **Medium** = needs hidraw protocol work and test hardware. **Low** = needs
reverse engineering of an unknown protocol and carries risk. **Unknown** = no public
information.

### 4.1 Mice

| Feature | Feasibility | Plan and reuse |
| --- | --- | --- |
| Basic movement, clicks, wheel | High - already works | Kernel HID input. No action needed. |
| DPI stages and current DPI | Medium | Read/write HID feature reports through hidraw. Study libratbag `src/driver-sinowealth.c` and `data/devices/sinowealth-*.device`. For `258a:0027` a manual entry already works in part according to issue #1565; verify DPI specifically with hardware. |
| Polling rate | Medium | Often an HID report or firmware setting, sometimes limited by the USB endpoint interval. Must be verified per model with `usbmon` captures. Not safe to guess report layouts. |
| Programmable buttons | Medium | Device-side remapping uses hidraw feature reports; libratbag supports button mapping for Sinowealth. Host-side alternative: remap via evdev/uinput when the vendor mapping is not needed. |
| Macros | Medium | Two options: (a) host-side macros through keyd or a small uinput tool - works now and is model-independent; (b) device-stored macros - requires the macro report layout (libratbag Sinowealth has macro structures, but they are not verified for Fantech). |
| RGB and lighting | Low to Medium | libratbag's Sinowealth backend supports only the main LED for some devices, and UX3 V2 LEDs did not work. OpenRGB Sinowealth controllers are the best reference. Community tools exist for X9, X16 V2, XD3. Expect per-model differences. Contribute to OpenRGB when a protocol is proven. |
| Profiles and persistence | High for host profiles; Medium for device profiles | Host: store TOML profiles and apply them when the device appears. Device: only after read/write of the configuration block is proven, with backup and rollback. |
| Battery level (wireless) | Unknown | May be in a HID input report or vendor feature report. Not researched. |

Notes on the Sinowealth platform: the Helios UX3 V2 uses `258a:0027`, sensor PMW3389,
and firmware V131 was not recognized by older libratbag. This shows that firmware
versions matter and that a device record needs a firmware field when known.

### 4.2 Keyboards

| Feature | Feasibility | Plan and reuse |
| --- | --- | --- |
| Basic typing, media keys | High - already works | Kernel HID input / evdev. |
| Key assignments (host-side) | High | Use keyd or generate keyd configs. Works on all keyboards and does not need vendor protocols. |
| Key assignments (device-side, stored in keyboard) | Low to Medium | The MK853 community tool shows a Sinowealth `258a` HID protocol exists for lighting, not for key mapping. Key remap reports are unknown. |
| Macros | Medium host-side, Low device-side | Host-side via keyd or a uinput helper; device-stored macros need protocol work and flash-write caution. |
| RGB and lighting | Low to Medium | OpenRGB has `SinowealthKeyboard10cController`, `SinowealthKeyboard90Controller` and `SinowealthKeyboardController`; no Fantech model is listed. MK853 lighting is community-supported at `258a:002a`. Per-key RGB on Fantech boards is not verified. |
| Profiles | High host-side | Remember lighting/remap choices locally and apply on connect. Device persistence is already reported to work for MK853 lighting once written. |

Keyboards are where host-side features give the most value with the least risk: keyd
already solves remapping and layers for all boards.

### 4.3 Headsets

| Feature | Feasibility | Plan and reuse |
| --- | --- | --- |
| Audio playback and microphone | High | USB headsets normally use the standard USB Audio Class driver, which exposes ALSA devices; PipeWire/PulseAudio handle routing. No vendor tool is needed for basic use. 3.5 mm headsets use the motherboard codec. |
| Volume, mute, default sink | High | PipeWire, PulseAudio, ALSA and desktop settings. |
| Sidetone, EQ, ANC, surround, RGB | Low / Unknown | Would require a vendor protocol over hidraw or USB control transfers. No public Fantech protocol was found. Do not assume these devices expose HID interfaces. |
| Wireless headset battery | Unknown | Not researched. |

No Fantech headset USB ID was found in a public hardware database in this pass. The
USB topology matters: some wireless headsets present separate USB audio and HID
interfaces for a receiver dongle. A device report from a real headset owner is needed
before designing anything here.

### 4.4 Other peripherals

- **Cameras** (for example Luminous C30 `1d6c:1278`): standard UVC, already works.
  No configuration needed.
- **Gamepads** (community mentions of Revolver III, EOS Pro II): mostly Xbox-style
  controllers handled by the kernel `xpad` driver. Out of scope for the first phases.
- **Wired keyboards and mice without RGB**: standard HID, already work. Only
  remapping applies.

## 5. Recommended architecture

Goals: modular, safe by default, easy to add devices, and built on existing tools.

```text
                 +-------------------------------------------+
                 |                Frontends                  |
                 |  fantechctl CLI   |  future GTK/Qt GUI   |
                 +-------------------------------------------+
                                   |
                 +-------------------------------------------+
                 |             Core library                  |
                 |  database  |  detection  |  capabilities |
                 |  profiles  |  apply/rollback             |
                 +-------------------------------------------+
                    |            |            |            |
        +-----------+   +--------+---+  +-----+------+  +--+-------------+
        | Host      |   | Mouse      |  | Lighting   |  | Audio          |
        | input     |   | backend    |  | backend    |  | backend        |
        | adapter   |   |            |  |            |  |                |
        | keyd /    |   | libratbag  |  | OpenRGB    |  | PipeWire /     |
        | evdev +   |   | D-Bus, or  |  | SDK, or    |  | ALSA           |
        | uinput    |   | hidraw     |  | hidraw     |  |                |
        +-----------+   +------------+  +------------+  +----------------+
             |                |               |               |
        evdev / uinput   ratbagd D-Bus    OpenRGB SDK     PipeWire / ALSA
                              \               /
                           /dev/hidraw  (only after a protocol is proven)
                                   |
                              kernel usbhid / hid-generic / uvcvideo / snd-usb-audio
```

### 5.1 Layers

1. **Data layer** - TOML files, one per USB ID, with sources, verification level,
   device class and feature status. Already implemented in
   `src/fantech_linux/data/devices/`.
2. **Detection layer** - read-only scan of sysfs (`/sys/bus/usb/devices`, hidraw
   names, input names, interface classes). Matches exact IDs; vendor-only matches are
   candidates, never identified devices. Already implemented.
3. **Capability layer** (next) - answers "what can this device do on this system?"
   by combining the database record, detected interfaces, kernel drivers and the
   backends that are actually installed.
4. **Backends** - each covers one job and one protocol family:
   - **Host input adapter**: generates keyd configs or uses evdev/uinput. No vendor
     protocol, no risk. First backend to build.
   - **Mouse config**: first try libratbag (`ratbagd` D-Bus) for supported Sinowealth
     devices, and contribute device entries upstream. A small native hidraw backend is
     added only for gaps.
   - **Lighting**: use the OpenRGB SDK when OpenRGB supports the device; contribute
     controllers upstream where possible. A native hidraw backend only for gaps.
   - **Audio**: use PipeWire/ALSA controls; vendor protocol only if a verified one
     exists.
   - **Profiles**: local files under `~/.config/fantech-linux/`; apply on connect
     with an explicit user command or an optional user service.
5. **Frontends** - CLI first. A GUI later, reusing Piper for libratbag devices and a
   simple GTK/Qt window for the rest.

### 5.2 Technology choices

- **Python 3.11+ standard library** for the core, matching the prototype. It is
  available on Ubuntu 23.04+/24.04+ and Debian 12+. Ubuntu 22.04 ships Python 3.10
  and needs a newer Python for `fantechctl`. This keeps contributors close to the
  data files. Optional dependencies (`pyudev`, `hidapi`, `dbus-python`) are added only to
  backends that need them.
- **TOML** for the device database: readable in diffs, standard reader in Python 3.11.
- **No kernel module** in the first phases. Out-of-tree modules raise the maintenance
  and secure-boot cost. hidraw is enough for the known mouse platform.
- **No daemon at first.** `fantechctl` runs on demand. A small user service is
  optional later for "apply profile on connect".
- **Packaging**: a `.deb` is the natural target for Ubuntu/Debian and VOTUSTEL Linux,
  after the CLI stabilizes. Nothing is packaged now.

### 5.3 Safety rules

- Read-only by default. Every write command must be explicit (`--apply` / dedicated
  write subcommand), show a diff first, and offer a backup.
- Only open the hidraw node of a device whose exact `vendor:product` is in the
  database with a proof source for each command.
- Never send firmware/DFU commands. Never flash devices. Never send an unknown report
  length or guessed report ID.
- Capture and read the HID report descriptor and the current configuration before any
  write. Prefer reversible fields (DPI, lighting mode) over complex ones.
- Do not detach `usbhid` for normal input. Use hidraw while the input driver stays
  bound. Use libusb only when a proven protocol requires it.
- Udev rules: the tool does not install them. A commented template is provided in
  `udev/60-fantech-linux.rules.example`. Changes are explained in that file.
- Keep raw dumps user-local and ask contributors to remove serial numbers before
  posting.

## 6. Roadmap

Each phase ends with a check that needs no hardware where possible, and a hardware
check where needed.

| Phase | Goal | Main work | Done when |
| --- | --- | --- | --- |
| **0. Foundation** (this pass) | Structure, docs, read-only detection | Research document, device database, `fantechctl scan/list/info`, synthetic-sysfs tests, validation tool, hardware report script, [hardware test plan](test-plan.md) | Tests pass; database validated; docs reviewed by Ohe |
| **1. Verified knowledge** | Confirm IDs with the community | Publish `collect_hardware_info.sh`; collect reports from Fantech owners; resolve conflicts (`30fa:1201` vs `30fa:1040`); add firmware fields; confirm or drop community records | At least 3 devices confirmed with owner logs; every record has a source |
| **2. Host-side value** | Features that work now, for every model | Generate keyd configs from a profile; host-side button mapping notes; local profile store and `fantechctl profile` (dry-run first) | A user can remap keys/buttons and keep profiles without any vendor write |
| **3. Mouse integration** | Use and improve libratbag | `ratbagd` D-Bus adapter for supported mice; contribute verified Fantech entries to libratbag; test UX3 V2 buttons/DPI on real hardware; document firmware V131 | UX3 V2 basic configuration through Piper/libratbag with no manual file edit, or a documented reason why not |
| **4. Lighting and macros** | Close the biggest gaps | Capture lighting protocols for one mouse and one keyboard (for example MK853); add OpenRGB controllers or device entries upstream; prototype device-side macros only if host-side macros are not enough | One keyboard and one mouse with lighting control in OpenRGB or a maintained plugin |
| **5. Packaging and audio** | Make it easy to install and cover headsets | `.deb` package; test on VOTUSTEL Linux and stock Ubuntu/Debian; collect headset reports; add audio capability detection (USB Audio Class, ALSA cards) | Install and scan work on a clean VOTUSTEL Linux image |
| **6. Fantech collaboration** | Official cooperation | Present the database, community projects and gap list to Fantech; ask for protocol documentation, SDK access and sample units | A documented reply and, ideally, shared protocol information |

No dates are promised. Phases 3-4 are blocked on hardware access and safe protocol
documentation.

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Wrong protocol command writes bad data to a device | Device misconfiguration or brick | Read-only first; exact-ID gate; backup; no DFU; one field at a time on test hardware |
| Vendor IDs are shared with other brands | False "Fantech" identification | Exact VID:PID match; candidates clearly marked; product strings as hints only |
| Firmware versions change behavior | A working tool breaks | Store firmware in records; report firmware in scan; version-specific notes |
| Duplicate community effort | Wasted work, fragmentation | Link community projects from the research doc; offer them a common database; contribute fixes upstream |
| Licensing mismatch when reusing code | Legal problem | Project is GPL-3.0-or-later (compatible with OpenRGB's GPL-2.0-or-later; check each source before copying; libratbag is MIT, attribution kept) |
| Hardware access is limited | Unverified features | Community reports; sample requests to Fantech; clear "unverified" labels everywhere |
| Users expect all features at once | Disappointment | README and `scan` output show per-feature status and verification level |

## 8. What is verified and what is not

Verified from public sources on 2026-12-30 (URLs in the database and
[research.md](research.md)):

- `258a:0027` appears as the Helios UX3 V2 in a libratbag report with a raw device
  log (`vendor 0x258a product 0x27`, firmware V131, PMW3389).
- `30fa:1201` Kanata S VX9S and `1d6c:1278` Luminous C30 appear in linux-hardware
  probes with their USB classes.
- OpenRGB has no Fantech device in the checked CSV/source tree; libratbag has no
  Fantech record in `data/devices/`.
- Community projects exist for several models and claim the IDs listed in the README.

Not verified:

- Any behavior on real hardware by this project.
- DPI, polling rate, LED and macro behavior for any Fantech model, except what users
  reported in libratbag issue comments.
- The conflicting Kanata S ID (`30fa:1040`).
- Any Fantech headset ID or headset vendor protocol.
- Community project protocols and code quality.

## 9. What is needed from the maintainer

1. **Decisions taken (2026-12-30):** project name `fantech-linux`, CLI name
   `fantechctl`, license `GPL-3.0-or-later`.
2. **Hardware plan (decided):** the first pair is the **Helios UX3 V2 mouse**
   (`258a:0027`, confirmed ID) and the **MK894 Maxpower II keyboard** (`36ae:fe9c`,
   community-reported). The MK894 keyboard tests start only after the physical unit
   passes the identity gate (test A0) in [test-plan.md](test-plan.md). The model ID
   table and the borrowing shortlist are in [hardware-models.md](hardware-models.md).
   A USB headset is a later step to identify its USB descriptors and audio class.
3. **Owners with hardware**: recruit a few Fantech users to run
   `tools/collect_hardware_info.sh` and post results. This is the fastest way to
   confirm IDs without buying devices.
4. **VOTUSTEL Linux test image**: a clean environment to check packaging later.
5. **Decision on upstream-first policy**: fix libratbag/OpenRGB first and keep
   `fantech-linux` as detection/glue, or also host native backends. The recommended
   default is upstream-first.

## 10. References

Kernel and interface documentation:

- hidraw: <https://docs.kernel.org/hid/hidraw.html>
- uhid: <https://docs.kernel.org/hid/uhid.html>
- input subsystem: <https://docs.kernel.org/input/input.html>
- sound subsystem index: <https://docs.kernel.org/sound/index.html>

Projects and databases:

- OpenRGB: <https://github.com/CalcProgrammer1/OpenRGB>,
  supported device CSV: <https://openrgb.org/data/supported_devices_1.0rc3.csv>
- libratbag: <https://github.com/libratbag/libratbag>,
  issues <https://github.com/libratbag/libratbag/issues/1565>,
  <https://github.com/libratbag/libratbag/issues/1521>
- Piper: <https://github.com/libratbag/piper>
- keyd: <https://github.com/rvaiya/keyd>
- linux-hardware.org probes: <https://linux-hardware.org/?id=usb:30fa-1201>,
  <https://linux-hardware.org/?id=usb:1d6c-1278>
- usb.ids: <http://www.linux-usb.org/usb.ids>

Community Fantech projects: listed with links in [research.md](research.md) section 4.
