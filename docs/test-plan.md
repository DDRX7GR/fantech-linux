# Hardware test plan: Fantech Helios UX3 V2 and Fantech MK894 Maxpower II

Version 0.1 - 2026-12-30
Status: **plan only. No test in this document has been run. No Linux compatibility
is claimed for either device before physical testing.**

Hardware pair chosen by the maintainer:

1. **Fantech Helios UX3 V2 mouse** - `258a:0027` - ID confirmed by
   [libratbag issue #1565](https://github.com/libratbag/libratbag/issues/1565).
2. **Fantech MK894 Maxpower II keyboard** - claimed `36ae:fe9c` -
   **unverified Fantech association.** This keyboard is tested only if test A0
   confirms that the physical unit is a Fantech MK894 with that USB ID.

Test environments:

- **Primary target:** **VOTUSTEL Linux v1.1.0 live ISO**. Run the first physical tests here.
- **Secondary environment:** a **VMware virtual machine** (with USB pass-through),
  used for the persistence tests (B3, B11, B12). **VM results are separate from
  physical hardware results.** A result from the VM is never a pass for physical
  hardware, and a VM run is recorded with `--environment vm`.

Related documents: [hardware-models.md](hardware-models.md),
[device-database.md](device-database.md), [feasibility-report.md](feasibility-report.md).

---

## 1. Safety rules for all tests

1. **Read before write.** Group A is fully read-only. Group B starts read-only and
   uses only documented tools or protocols from public sources. Group C is
   experimental and runs in a virtual machine or on a live USB when possible.
2. **No commands to the MK894 bootloader.** A community source reports an IAP
   bootloader at `36ae:feab`. Never send commands, reset requests or firmware data
   to `36ae:feab`. If a unit enumerates as `36ae:feab`, stop the keyboard tests and
   record it as BLOCKED. See [serieh/FantasTech](https://github.com/serieh/FantasTech).
3. **No firmware updates, no DFU, no flashing, no recovery.** Do not attempt
   firmware flashing or bootloader recovery. Read the firmware version only if a
   documented read command exists.
4. **No guessed writes.** Do not send a report ID, length or command that is not
   documented in a public source or a reviewed capture. Do not detach `usbhid`.
5. **One change at a time.** Record the original value before a write. Keep a
   restore step for every test that writes to a device.
6. **System changes are explained first.** Tool installation and udev rule tests
   are marked. The template in `udev/60-fantech-linux.rules.example` is not
   installed by `fantechctl`.
7. **Protect private data.** Remove serial numbers and host names from evidence
   before you post it. Keep raw evidence in `test-runs/` (ignored by git).
8. **Stop on a fault.** On a hang, reset loop, missing input device, or kernel
   error, unplug the device, record the last step, and stop that test.

## 2. Result recording

Every test has a result code:

| Code | Meaning |
| --- | --- |
| `PASS` | All pass criteria are met, with evidence. |
| `FAIL` | The step ran and a pass criterion was not met. Record the observed behavior. |
| `BLOCKED` | The test could not run (missing tool, unsupported protocol, safety gate, no hardware). Say why. |
| `SKIP` | The test does not apply to this unit or this distribution. |

Record this header for each test run:

```text
Date (UTC):
Tester:
Device and model as printed on the unit:
USB ID (from lsusb):
Firmware version (if readable):
Test PC and USB port:
Distribution and version:
Kernel (uname -srmo):
fantechctl version:
Tool versions (libratbag, Piper, OpenRGB, keyd, ...):
```

### Run-folder helper (`fantechctl testrun`)

Start every test session with the helper. It creates one new folder for the run:

```sh
# installed command
fantechctl testrun --environment physical --label mouse
fantechctl testrun --environment vm --label persistence

# or from the source tree
PYTHONPATH=src python3 -m fantech_linux testrun --environment physical --label mouse
```

What the helper does:

- creates a new folder under `test-runs/` named with the UTC time, the environment
  and the optional label, for example `20261230T120000Z-physical-mouse`;
- if that name already exists, it adds `-2`, `-3`, and so on. It never overwrites
  or changes an earlier run;
- writes `run-info.json`, `system-info.txt` (distribution, kernel, architecture,
  Python and tool versions), `usb-devices.tsv` (all USB devices with vendor and
  product IDs), `detection.json`, `RESULTS.md` (result template) and `logs/`;
- records whether a hypervisor was detected from system firmware strings. A run
  marked `physical` that looks like a VM gets a warning;
- does **not** collect the host name, user name, home directory, network names,
  browser data or USB serial numbers. It does not use sudo, run shell commands or
  open device nodes.

VM runs must use `--environment vm`. Keep VM results separate from physical
hardware results in `RESULTS.md` and in any report. Do not copy VM evidence into a
physical run folder.

After the helper finishes, open the printed folder:

- put command output and captures in `logs/` with names like
  `logs/A0-keyboard-identity.txt` or `logs/B2-mouse-dpi.txt`;
- fill `RESULTS.md` with PASS, FAIL, BLOCKED or SKIP and the evidence file names;
- check every file for serial numbers and personal data before sharing.

Example for the primary target (booted from the VOTUSTEL Linux v1.1.0 live ISO):

```sh
fantechctl testrun --environment physical --label votustel-1.1.0
```

A result is not complete without the command output or a clear observation note.

Useful read-only commands for evidence:

```sh
lsusb
lsusb -t
lsusb -v -d 258a:0027        # descriptors; some fields need root
udevadm info --query=all --name=/dev/hidrawN
udevadm info --attribute-walk --name=/dev/hidrawN
dmesg | grep -iE 'usb|hid|input' | tail -n 60
PYTHONPATH=src python3 -m fantech_linux scan --json > scan.json
```

These commands only read information. `lsusb -v` reads descriptors and does not
configure the device.

---

## 3. Group A - Basic functionality (read-only)

No configuration writes are allowed in this group.

### A0. MK894 identity gate (keyboard) - FIRST TEST, BLOCKING

**Goal:** prove that the physical keyboard is a Fantech MK894 and that its USB ID is
`36ae:fe9c`. Until this test passes, the database tie stays `community-reported` and
no keyboard configuration test (B or C) may start. Basic keyboard typing in A5 is
also held until this gate passes.

**Steps:**

1. Read the label on the keyboard and its box. Write down the exact model text
   (for example "MK894 Maxpower II") and any serial number. Do not post the serial.
2. Connect the keyboard directly to the test PC, not through a hub.
3. Run `lsusb`. Look for `36ae:fe9c`. Also check that **no** device shows
   `36ae:feab`.
4. Run `udevadm info --query=all --name=/dev/hidrawN` for each HID raw node of the
   keyboard and `udevadm info --attribute-walk --name=/dev/hidrawN`. Record
   `idVendor`, `idProduct`, manufacturer string, product string, interface class.
5. Run `dmesg | grep -iE 'usb|hid' | tail -n 40` after plug-in.
6. Run `fantechctl scan` and `fantechctl info 36ae:fe9c`.
7. Optionally test the keyboard on a second computer or a live USB to confirm the
   ID is stable.

**Pass:** the unit label says Fantech MK894 (Maxpower II), `lsusb` shows
`36ae:fe9c`, `udevadm` agrees, and the ID is stable on a second port or computer.
Then update the record from `community-reported` to `confirmed` with the evidence
link (keep the linux-hardware note that the database also lists this ID as
"XHWMicro XHWKeyboard").

**Fail:** the unit is a different model, or the ID is different from `36ae:fe9c`.
Record the real ID. Do not add it as a Fantech record until a source or owner log
supports it; do not run keyboard B/C tests.

**Blocked:** the unit shows `36ae:feab` (bootloader) or any `36ae:feab` node
appears. Do not send anything to it. Unplug, record, and stop keyboard tests.

### A1. Helios UX3 V2 identity (mouse)

**Goal:** confirm `258a:0027` on the physical unit and record product strings.

**Steps:** same as A0 steps 1-7, with `lsusb` filtered for `258a:0027`, `udevadm`
on the mouse hidraw node, and `fantechctl info 258a:0027`. Record the firmware
string from the product or from a documented read (see C4). Do not open the device
node.

**Pass:** label says Helios UX3 V2, `lsusb` and `udevadm` show `258a:0027`, and
the product string matches the public report (for example a string containing
"SINOWEALTH" and "Fantech Helios").

**Fail:** ID or model differs. Record the real values and stop mouse B tests that
depend on the Sinowealth `258a:0027` platform.

### A2. Detection with fantechctl (both devices)

**Goal:** check that `fantechctl` identifies both connected devices correctly.

**Steps:**

1. Connect one device at a time first, then both.
2. Run `fantechctl scan` and `fantechctl scan --json`.
3. Check the group heading for each match: "Confirmed IDs" for the mouse, and
   "Community-reported IDs" for the keyboard until A0 passes.
4. Check that the reported `/dev/hidrawN` names, input names, driver name (for
   example `usbhid`) and sysfs input capabilities match `/sys` and `evtest -l`.
5. Run `fantechctl scan --all` and check that unrelated devices are not matched.
6. Run `fantechctl scan --strict` with both devices connected.

**Pass:** both exact matches appear in the right group, hidraw and input names
match the system, no unrelated device is a match, and `--strict` exits with code 0.

**Fail:** a wrong match, a missing match, a crash, or wrong sysfs data. Save the
JSON output and the `lsusb` output.

### A3. Mouse basic input (evtest)

**Goal:** check normal mouse input without any configuration.

**Steps:**

1. Run `sudo evtest` (it lists devices). Select the event node for the mouse.
2. Move the mouse left, right, up and down; press every button; turn the wheel up
   and down; press the wheel button if present.
3. Note any missing button or extra event. Some buttons may send keyboard events.
4. Check with `libinput debug-events` if available to see how the desktop reads it.

**Pass:** motion events on X and Y, wheel events, and an event for each physical
button. Every action is reported once.

**Fail:** a button gives no event, an axis is stuck, events are doubled, or the
device disconnects. Record the `evtest` output for the failing input.

### A4. Mouse in the desktop, hot-plug, suspend (UX3 V2)

**Goal:** check normal daily use on the desktop.

**Steps:**

1. Use the mouse for pointer movement, clicks, drag, wheel scroll and side
   buttons in a text editor and a browser.
2. Unplug and replug the mouse 3 times. It must return within a few seconds.
3. Run `systemctl suspend`, wake the system, and use the mouse.
4. Repeat with the mouse on a USB 2.0 port and a USB 3.0 port if available.

**Pass:** all actions work, the mouse reconnects every time, and it works after
resume on each port.

**Fail:** lost input after resume, slow or missing reconnect, or errors in `dmesg`.
Save the last 40 `dmesg` lines and the time of the event.

### A5. Keyboard basic input (MK894, only after A0 passes)

**Goal:** check normal keyboard input.

**Steps:**

1. Run `sudo evtest` and select the keyboard event node.
2. Press every key in groups: letters, numbers, symbols, F1-F12, arrows,
   modifiers, Enter, Backspace, Esc, Tab, Space, navigation keys, and the numeric
   keypad if the unit has one. Check for stuck keys by pressing three keys at the
   same time.
3. Test media keys and volume keys if present. Record which event codes they send.
4. Test in a text editor and a terminal. Check that LED indicators (Caps Lock,
   Num Lock) work if present.
5. Unplug/replug 3 times, then test suspend and resume as in A4.

**Pass:** every key sends the expected key code, rollover works for common key
combinations, media keys send a code, no key is stuck, and reconnect and resume
work.

**Fail:** a key is missing, wrong, stuck, repeated, or the keyboard is lost after
resume. Record the event code or `dmesg` output.

### A6. Kernel log and boot check (both devices)

**Goal:** check for driver problems in normal operation.

**Steps:**

1. Boot with the device connected and with it disconnected.
2. After login, read `dmesg` for `usb`, `hid`, `input` messages related to the
   device.
3. Check that only expected kernel drivers bind: `usbhid` / `hid-generic` for HID
   input, plus any audio or video driver if present.
4. Check that no process keeps a hidraw node open when the desktop is idle, unless
   a known tool (libratbag, OpenRGB) does so by design.

**Pass:** the device binds to the standard driver, there are no errors, resets,
or repeated disconnect messages, and input is ready after boot.

**Fail:** errors, reset loops, or the device is missing after boot. Record the full
related `dmesg` block.

---

## 4. Group B - Advanced configuration

Before every test in this group: finish A0 and A1, record the current settings
(read-only), and keep a restore step. Use only backends and commands that are
documented. A feature stays `unknown` or `prototype-needed` in the database until
its test result is recorded.

### Mouse tests (UX3 V2, `258a:0027`)

### B1. DPI: read current state (read-only)

**Goal:** see which tools detect the mouse and can read DPI stages.

**Steps:**

1. Install or run libratbag (`ratbagd` + `ratbagctl`) and Piper. Confirm whether
   the released package detects the UX3 V2. Expect a possible "no devices" state:
   the issue report needed a manual device entry.
2. Run `ratbagctl list` and `ratbagctl <device> info`. Record DPI stages, button
   count and LED count.
3. Do not edit `/usr/share/libratbag` files as part of this test. A temporary
   manual device entry from issue #1565 is a separate experiment and must be
   recorded with the exact file diff and restored after.
4. Open Piper and check whether it shows the mouse.

**Pass:** libratbag and Piper detect the mouse and show correct DPI values (or the
test records a clear, reproducible "not detected" result as a reference).

**Fail:** a tool crashes or shows wrong model data. Save the `ratbagctl info`
output. Note: "not detected" by a released package is an expected possible result
and counts as a finding, not a tool bug.

### B2. DPI: change a value and verify

**Goal:** check that a DPI change is applied and visible.

**Steps (only if B1 gave a working, documented path):**

1. Record current DPI for each stage.
2. Set stage 1 to two different values, for example 800 and 1600, using Piper or
   `ratbagctl`.
3. After each change, check the pointer speed. A simple check: move the mouse
   across a fixed mouse pad distance and compare the pointer travel. Use a script
   or a screenshot ruler for a repeatable note. Record whether the change is
   clearly visible.
4. Read the DPI back from the tool.
5. Restore the original values.

**Pass:** the tool accepts the value, reads back the same value, and pointer
travel changes in the expected direction between the two values, with no
disconnect or error.

**Fail:** the value is rejected, unchanged, or pointer behavior does not change.
Record both DPI values, the readback, and the travel notes. Do not try guessed
commands.

### B3. DPI persistence

**Goal:** check whether DPI stages are stored in the mouse or only in the host tool.

**Steps:**

1. Set a known, safe DPI stage value (record the original first).
2. Unplug and replug the mouse. Read the DPI back in a fresh tool session and
   check pointer speed.
3. Reboot the PC and check again.
4. Connect the mouse to a second Linux machine (without the tool settings) and
   check the pointer speed or readback.
5. Restore the original value.

**VM note:** the second environment may be the VMware VM with USB pass-through.
Mark that run `--environment vm`. VM results are separate from physical hardware
results; report them in their own line.

**Pass:** the value survives replug and reboot, and the second-machine result
tells you where it is stored. Record "stored in device", "stored in host tool",
or "not persisted".

**Fail:** the setting is lost in an unexpected place, or the mouse resets to bad
values. Record the steps that caused it.

### B4. Polling rate

**Goal:** set and measure the report rate.

**Steps:**

1. Measure the baseline rate while moving the mouse. Use `evtest` timestamps,
   `libinput debug-events`, or `usbmon` report counts over 1 second. Record the
   method and the result. A simple count of HID reports in 1 second from a usbmon
   capture is enough.
2. Check whether Piper, `ratbagctl` or a documented upstream source can set the
   polling rate for this model. If no documented path exists, mark the set step
   `BLOCKED` (protocol needed) and keep the baseline measurement.
3. If a documented path exists, set 125 Hz, 500 Hz and 1000 Hz in turn. Measure
   each value. Restore the original.
4. Repeat 1000 Hz on a USB 2.0 port and a USB 3.0 port.

**Pass:** the tool reports the new value, the measured rate is close to the target
(record the measured value and tolerance), and the setting does not break input.

**Fail:** the setting is ignored, measured rate does not change, or input drops
events. Record the measured rates per setting and port. Note: kernel or USB
controller limits can cap the rate; record that too.

### B5. Button mapping

**Goal:** change a mouse button and verify the result.

**Steps:**

1. From B1, record the current button map if readable.
2. Using Piper or `ratbagctl` (only the documented button map path), remap one
   side button to a safe action, for example "Back" or a keyboard key.
3. Run `evtest` or `xev` (or `libinput debug-events`) and press the button.
   Record the event.
4. Check the action in the desktop. Restore the original map.
5. If the button map cannot be read or written by a documented tool, mark
   `BLOCKED` and record the tool message. Do not write guessed reports.

**Pass:** the button sends the new event, the desktop performs the new action, and
the original map restores cleanly.

**Fail:** no change, wrong action, or lost button. Save the button map before/after
and the event output.

### B6. Mouse lighting

**Goal:** test RGB/lighting control. Known gap from issue #1565: LED control did
not work through libratbag. Treat any success as new information.

**Steps:**

1. Read-only first: open OpenRGB and libratbag/Piper, list devices, and record
   whether the mouse is detected. Save tool versions and the device list.
2. Check for documented paths only: libratbag Sinowealth LED controls, an OpenRGB
   controller, or a documented upstream issue comment for this exact ID/firmware.
3. If a documented path exists, record the current mode and colors, change one
   simple field (brightness or a static color), verify by eye and by readback, and
   restore. Take before/after photos if possible.
4. If no documented path exists, mark `BLOCKED` (protocol not available) and
   record the OpenRGB/libratbag detection result. Do not replay unproven writes.

**Pass:** the tool detects the device, a documented change is visible and reads
back, and restore works.

**Fail:** the device is detected but a documented change has no effect, or it
disconnects. Record firmware, tool version and exact step. (The open issue says
this is likely for the UX3 V2; a FAIL here is a valid, useful result.)

### B7. Other mouse features (sensor, debounce, angle snapping, LOD, macros)

**Goal:** record what exists; test only what is documented.

**Steps:**

1. From `ratbagctl info` or public protocol notes, list which extra features the
   tool exposes for this device: debounce time, angle snapping, lift-off distance,
   button macros, onboard profiles.
2. For each exposed feature, read the current value (read-only).
3. Test a write only if the tool supports it for this exact device and firmware.
   Change one value at a time, verify readback and behavior, and restore.
4. Record every feature as `PASS`, `FAIL`, `BLOCKED` (not exposed / no protocol),
   or `NOT PRESENT` (the tool says the hardware lacks it).

**Pass/fail:** one result line per feature, with readback and the observed
behavior. No write without a documented path.

### Keyboard tests (MK894, only after A0 passes)

### B8. Host-side key remapping with keyd (no vendor protocol)

**Goal:** test key remapping that does not depend on the keyboard firmware.

**Steps:**

1. Install keyd only on the test system (explain the install to the owner). This
   changes system input configuration; record the package version and keep the
   default config backup.
2. Create a small test config for the MK894 (for example remap Caps Lock to Ctrl
   in a layer, and one key combo).
3. Test in a terminal and in a browser. Check that the original keys return when
   keyd is stopped and the config is removed.
4. Record whether the remap works with the device's USB ID or by keyboard name.

**Pass:** the remap works, the original behavior returns after removal, and normal
typing in A5 is not affected.

**Fail:** keys stick, the remap does not apply, or the keyboard is not usable.
Stop keyd, restore the backup, and record the logs.

### B9. Keyboard RGB and lighting

**Goal:** test lighting control, read-only detection first.

**Steps:**

1. Open OpenRGB and list devices. Record whether the keyboard appears. (OpenRGB
   has no Fantech entry in the checked device list.)
2. Check the community project [serieh/FantasTech](https://github.com/serieh/FantasTech)
   for its documented protocol and supported model/firmware. Treat it as
   unverified reference material, not a proven command set.
3. Do not run vendor Windows software in this test. Do not write raw HID reports
   that are not reviewed.
4. If a reviewed, documented path exists and the owner accepts the write test,
   record the current mode first, change one simple setting (static color or
   brightness), verify by eye, and restore.
5. Otherwise mark `BLOCKED` (no verified Linux path) and record the detection
   results and the reference links. `BLOCKED` is the expected outcome before
   protocol work is done.

**Pass:** the tool detects the device, a documented lighting change is visible,
and restore works.

**Fail:** a documented change has no effect, lights stay off, or the device
disconnects. **Never** send anything to `36ae:feab`.

### B10. Device-side key mapping and macros

**Goal:** record whether the keyboard can store remaps or macros in firmware.

**Steps:**

1. Look for documented Linux paths (OpenRGB, libratbag, upstream projects). In
   the current research, none is verified for this keyboard.
2. Test host-side macros only through keyd (documented, reversible) if useful.
3. Do not test device-stored macros or key remaps until a protocol is reviewed
   under group C. Mark `BLOCKED` (protocol needed) and list the open questions.

**Pass:** only if a documented path exists and works, with restore.

**Fail:** a documented path fails; record the tool and message.

### Persistence and profiles (both devices)

### B11. Configuration persistence

**Goal:** find out where each setting lives and whether it survives.

**Steps (for each working setting from B2-B10):**

1. Record whether the setting is stored in the device or in the host tool.
2. Test in this order: unplug/replug, PC reboot, different USB port, second Linux
   machine without your local tool config.
3. For host-only settings (for example keyd configs), record the file and path so
   a future `fantechctl profile` can reproduce it.
4. Record one line per setting: setting name, stored where, survives replug/reboot/
   port/machine (yes/no), evidence file. If a persistence check runs in the VMware
   VM, keep it in a separate VM line and do not count it as a physical result.

**Pass:** behavior is known and documented for each setting. "Not persisted" is a
valid result, not a tool failure.

**Fail:** a setting is lost in a way that breaks the device, or a restore fails.
Record how to recover.

### B12. Suspend, resume and hot-plug after configuration

**Goal:** check that configured state survives suspend and rapid replug.

**Steps:**

1. Apply one working configuration setting.
2. Run `systemctl suspend`, wake, and check input and the setting.
3. Unplug and replug 5 times without waiting; check input and the setting.
4. Check `dmesg` for errors.

**Pass:** input returns each time and the setting is still active or is clearly
known to be host-only.

**Fail:** lost input, lost setting without explanation, or kernel errors. Save
logs.

---

## 5. Group C - Experimental features

Run these on a test system, a virtual machine with USB pass-through, or a live
USB session. Keep the working system safe. No experimental write is required for
the project to make progress.

### C1. HID report descriptor and interface capture (read-only)

**Goal:** collect the data needed for future drivers.

**Steps:**

1. Save `lsusb -v -d <vid>:<pid>` output for each device (descriptors only).
2. Save `udevadm info --attribute-walk --name=/dev/hidrawN`.
3. Use hidraw tools such as `hid-recorder` / `hid-decode` (from hid-tools) or
   `usbhid-dump` to read the HID report descriptor and record it. These tools read
   descriptors and reports; do not use them to write.
4. Record the HID report descriptor length, report IDs, feature reports and input
   report sizes.
5. Remove serial numbers and personal data before sharing.

**Pass:** files saved and decoded without errors, and the report IDs/feature
reports are listed. Evidence: descriptor files in `test-runs/`.

**Fail:** tools cannot open the node (permission) or the descriptor is invalid.
Record the error; do not change permissions on the main system just for this test.

### C2. usbmon / Wireshark protocol capture (observe only)

**Goal:** understand vendor control transfers, without replaying them.

**Steps:**

1. Load `usbmon` (explain: this enables kernel USB capture) and capture traffic
   with Wireshark or `tshark` while using a documented tool or while the device
   is idle and in use.
2. Filter for control transfers and interrupt reports of the target device.
3. Write notes: which report IDs or control requests are reads, which appear to
   be writes, and which tool action caused them.
4. **Do not replay** captured vendor writes to the device in this phase. A capture
   is not proof that a write is safe.

**Pass:** a readable capture file and notes with the request types, lengths and
direction. Failure: capture has no target device traffic; record the interface.

### C3. Optional udev rule test for future write access (VM only)

**Goal:** check a user-access rule in a throwaway environment.

**Steps (VM or live USB only):**

1. Read `udev/60-fantech-linux.rules.example`. It adds `TAG+="uaccess"` to
   matching hidraw nodes. This changes device permissions for the logged-in user.
   It does not load modules or change drivers.
2. Copy the example to `/etc/udev/rules.d/60-fantech-linux.rules`, uncomment only
   the exact IDs under test, reload rules (`udevadm control --reload-rules`), and
   replug the device.
3. Check that the logged-in user can open the hidraw node, and that another user
   cannot. Check that `fantechctl scan` needs no rule at all.
4. Remove the file and reload rules. Record the before/after permissions.

**Pass:** the rule gives access to the exact device only; removal restores the
state. **Fail:** any other device changes permission, or input stops. Restore
immediately and record.

### C4. Firmware version and model reporting (read-only)

**Goal:** record firmware differences that affect support (issue #1565 mentions
firmware V131).

**Steps:**

1. Use only read operations exposed by documented tools (for example the firmware
   line in `ratbagctl info`, or a read-only feature report documented upstream).
2. Record the firmware string for each device.
3. Do not run any update, bootloader, or flash step.

**Pass:** firmware string recorded with the command used. **Blocked:** no
documented read path exists.

### C5. Device-stored profiles and macros (write, high risk)

**Goal:** test stored profiles only after a protocol is fully reviewed.

**Steps:**

1. Preconditions: a documented protocol, a reviewed capture, a backup method for
   the current configuration, and a restore path. Without all four, mark
   `BLOCKED`.
2. Change one field, verify, unplug/replug, and verify persistence.
3. Restore the original configuration and verify the restore.

**Pass:** change, persistence and restore all work. **Fail:** any step fails; stop
at once, restore the backup, and record the exact sequence. Never use the MK894
bootloader ID.

### C6. Polling-rate and timing under different ports/load (mouse)

**Goal:** check whether measured rate depends on the USB controller or CPU load.

**Steps:** repeat the B4 measurement at 1000 Hz on each available USB controller
and under light CPU load. Record the method, rate and port. This is measurement
only; no new writes.

**Pass:** results are repeatable and documented. **Fail:** unstable or dropped
input; record and stop the write test.

### C7. Different kernel and live session (both devices)

**Goal:** check basic behavior on a clean live environment.

**Steps:**

1. Boot VOTUSTEL Linux from a live USB (no install, no persistent changes).
2. Run A2 (detection), A3/A5 (basic input), and A6 (kernel log) only.
3. Record the kernel version and whether the device works without any extra
   package or rule.

**Pass:** detection and input work in the live session, or the difference from
the installed system is recorded clearly. **Fail:** device missing or errors;
record the live environment details.

---

## 6. Cross-distribution compatibility matrix

No compatibility is claimed for any distribution before these runs. Test the
installed test system first, then a live USB. Do not repeat write tests on every
distribution; repeat read-only tests first.

| Distribution / environment | Version to test | Boot type | Tests to run | Result |
| --- | --- | --- | --- | --- |
| **VOTUSTEL Linux (primary target)** | **v1.1.0** | live ISO, physical hardware | A0-A6, B1, B8, C1, C7 | Not run |
| VMware VM (secondary environment) | with USB pass-through | virtual machine | persistence tests B3, B11, B12 only | Not run - VM results are separate from physical hardware |
| Ubuntu | 24.04 LTS (Python 3.12 present) | live USB / installed | A2, A3, A5, A6 | Not run |
| Ubuntu | 22.04 LTS | live USB / installed | A2, A3, A5, A6 | Not run - known limit: stock Python is 3.10, while `fantechctl` needs Python 3.11+ |
| Debian | 12 "bookworm" (Python 3.11) | live / installed | A2, A3, A5, A6 | Not run |
| Debian | 13 "trixie" if available | live / installed | A2, A3, A5, A6 | Not run |

Rules for the matrix:

- Start each run with `fantechctl testrun --environment physical` on physical
  hardware, or `--environment vm` in the VMware VM.
- **VM results are separate from physical hardware results.** The VMware VM is only
  a secondary environment for persistence checks. A pass in the VM does not count
  as a pass on physical hardware.
- Record the run folder name (for example `20261230T120000Z-physical-votustel-1.1.0`)
  in the result cell so every result links to its evidence.

For each cell, record: distribution version, kernel, whether `fantechctl` ran
(PATH or `python3 -m`), device detected, basic input result, suspend result, and
any extra package needed. A missing dependency or old Python is a finding, not a
failure of the device.

---

## 7. Hardware, cables and software needed

### Hardware

- [ ] Fantech **Helios UX3 V2** mouse (`258a:0027`).
- [ ] Fantech **MK894 Maxpower II** keyboard (candidate `36ae:fe9c`; run A0 first).
- [ ] The original USB cables for both devices.
- [ ] A USB-C to USB-A adapter if a device uses USB-C and the test PC has USB-A.
- [ ] A test PC with at least one USB 2.0 port and one USB 3.0 port (for polling-rate
      and port tests). Direct connection, no hub, for measurements.
- [ ] A second Linux machine or a second clean user account (for persistence and
      ID checks).
- [ ] A known-good spare wired mouse and keyboard (recovery if input is lost).
- [ ] One USB flash drive for the VOTUSTEL Linux live image (8 GB or larger), and
      a second one if you want to keep test evidence separate.
- [ ] Optional: a closed test Windows PC only for reference observations (for
      example reading firmware through vendor software). Not required for any
      Linux test. Do not attach vendor software to the project.

### Software on the test Linux system

Install only on the test machine; this adds test programs, it does not configure
the devices:

```sh
sudo apt update
sudo apt install usbutils evtest libinput-tools usbhid-dump \
                 wireshark gir1.2-ratbag-1.0 ratbagd piper \
                 python3 python3-venv git
```

The exact package names can differ between distributions. If a package is missing,
record it and continue with the others.

| Tool | Purpose in this plan | Notes |
| --- | --- | --- |
| `lsusb` (usbutils) | USB IDs, descriptors, tree | Read-only. Needed for A0/A1. |
| `udevadm` | Device properties, attributes, rule reload | Read-only except C3. |
| `dmesg` | Kernel USB/HID messages | Read-only. |
| `evtest` | Raw input events and list of input nodes | Read-only. |
| `libinput debug-events` (libinput-tools) | Desktop input events | Read-only. |
| `xev` / `xinput` (X11 only) | Check events and devices on X11 | Not for Wayland. |
| `usbhid-dump` / hid-tools (`hid-recorder`, `hid-decode`) | HID report descriptors and captures | Read-only capture. Do not use write modes. |
| `usbmon` + Wireshark / `tshark` | USB traffic capture | C2 only; observe, do not replay. |
| `ratbagd` + `ratbagctl` (libratbag) | Read/configure supported mice | Mouse tests B1-B7. Released package may not detect UX3 V2. |
| Piper | GUI for libratbag | Mouse tests. |
| OpenRGB | Check lighting detection/control | Read-only detection first; no Fantech entry expected. |
| keyd | Host-side key remapping | Keyboard test B8; changes input config, remove after test. |
| `fantechctl` (this repo) | Detection and device knowledge | `PYTHONPATH=src python3 -m fantech_linux ...` or `pip install -e .`. Needs Python 3.11+. |
| Python 3.11+ | Run `fantechctl` | Ubuntu 22.04 needs a newer Python or use another distribution. |
| Wireshark / `tshark` | Analyze captures | C2. |
| VOTUSTEL Linux live USB | First test environment | Cross-distribution matrix. |
| Screenshot tool / camera | Record lighting changes | Optional. |

### Before you start (checklist)

- [ ] Read the safety rules in section 1.
- [ ] Start the run with `fantechctl testrun` (or
      `PYTHONPATH=src python3 -m fantech_linux testrun`) and note the printed folder.
- [ ] Boot the primary test target, VOTUSTEL Linux v1.1.0 live ISO, before the
      physical tests. Use the VMware VM only as a separate secondary environment
      for persistence tests.
- [ ] Run A0 (MK894 identity gate) first. Do not run keyboard configuration tests
      until it passes.
- [ ] Run A1 and A2.
- [ ] Confirm the device database version (`fantechctl --version`) and Python
      version in the test header.
- [ ] Stop and record `BLOCKED` when a documented path does not exist. That is a
      useful result.

## 8. Result summary sheet

Copy this table into your run notes and fill it after each session.

| Test | Device | Result (PASS/FAIL/BLOCKED/SKIP) | Date | Notes / evidence file |
| --- | --- | --- | --- | --- |
| A0 Identity gate | MK894 |  |  |  |
| A1 Identity | UX3 V2 |  |  |  |
| A2 fantechctl detection | both |  |  |  |
| A3 evtest mouse | UX3 V2 |  |  |  |
| A4 desktop/hotplug/suspend | UX3 V2 |  |  |  |
| A5 basic keyboard | MK894 |  |  |  |
| A6 kernel log/boot | both |  |  |  |
| B1 DPI read | UX3 V2 |  |  |  |
| B2 DPI set | UX3 V2 |  |  |  |
| B3 DPI persistence | UX3 V2 |  |  |  |
| B4 Polling rate | UX3 V2 |  |  |  |
| B5 Button mapping | UX3 V2 |  |  |  |
| B6 Mouse lighting | UX3 V2 |  |  |  |
| B7 Other mouse features | UX3 V2 |  |  |  |
| B8 keyd remap | MK894 |  |  |  |
| B9 Keyboard RGB | MK894 |  |  |  |
| B10 Device key map/macros | MK894 |  |  |  |
| B11 Configuration persistence | both |  |  |  |
| B12 Suspend/hotplug after config | both |  |  |  |
| C1 Descriptor capture | both |  |  |  |
| C2 usbmon capture | both |  |  |  |
| C3 udev rule (VM) | both |  |  |  |
| C4 Firmware read | both |  |  |  |
| C5 Device profiles/macros | both |  |  |  |
| C6 Timing under load | UX3 V2 |  |  |  |
| C7 Live session | both |  |  |  |
| Compatibility matrix | both |  |  |  |

After a session, send the summary and the key evidence files to the project.
Sensitive fields must be removed first.
