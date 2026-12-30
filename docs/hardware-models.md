# Fantech model and USB ID table, and hardware borrowing shortlist

Checked on 2026-12-30. The ID table matches the device database in
`src/fantech_linux/data/devices/`. Run `fantechctl list --markdown` to regenerate the
two tables from the data files.

Every USB ID below is in lowercase `vendor:product` hex form. "Confirmed" means the
exact ID is tied to the model in a public source with logs or a hardware database.
"Community-reported" means a community project claims the tie and it is not
independently confirmed.

## 1. Confirmed IDs

| USB ID | Model | Device type | Verification | Source |
| --- | --- | --- | --- | --- |
| `258a:0027` | Fantech Helios UX3 V2 | mouse | confirmed | [libratbag issue #1565](https://github.com/libratbag/libratbag/issues/1565) - user log shows `vendor 0x258a product 0x27`, product string "SINOWEALTH Fantech Helios UX3", firmware V131, sensor PMW3389 |
| `30fa:1201` | Fantech Kanata S VX9S | mouse | confirmed | [linux-hardware probe](https://linux-hardware.org/?id=usb:30fa-1201) - class 03-01-02 input/mouse, vendor FANTECH, name Kanata S VX9S |
| `1d6c:1278` | Fantech Luminous C30 | camera | confirmed | [linux-hardware probe](https://linux-hardware.org/?id=usb:1d6c-1278) - class 0e-01-00, vendor Fantech, name Fantech Luminous C30 |

## 2. Community-reported IDs (not independently confirmed)

| USB ID | Model | Device type | Verification | Source |
| --- | --- | --- | --- | --- |
| `258a:002a` | Fantech MaxPower MK853 | keyboard | community-reported | [tabbyyyyyyy/mk853-rgb](https://github.com/tabbyyyyyyy/mk853-rgb) - README reports the ID and lighting control |
| `25a7:fa55` | Fantech Helios XD3 (2.4 GHz wireless) | mouse | community-reported | [GitterBois/fantech-helios-xd3-linux](https://github.com/GitterBois/fantech-helios-xd3-linux) - README gives VID 0x25A7, PID 0xFA55 |
| `25a7:fa56` | Fantech Helios XD3 (wired USB) | mouse | community-reported | [GitterBois/fantech-helios-xd3-linux](https://github.com/GitterBois/fantech-helios-xd3-linux) - README gives VID 0x25A7, PID 0xFA56 |
| `30fa:1440` | Fantech THOR II X16 V2 | mouse | community-reported | [RajanDhamala/fantech-thor-ii-x16v2-linux](https://github.com/RajanDhamala/fantech-thor-ii-x16v2-linux), [pamuduchat/thorctl](https://github.com/pamuduchat/thorctl) |
| `18f8:0fc0` | Fantech THOR X9 | mouse | community-reported | [muharamdani/FantechX9ThorDriver](https://github.com/muharamdani/FantechX9ThorDriver) - README default ID; the same README shows this ID on a Maxxter mouse, so the ID is shared |
| `30fa:1040` | Fantech Kanata S VX9S (conflicting ID) | mouse | community-reported | [froyoandroid/Fantech-Kanata-S-VX9S-RE](https://github.com/froyoandroid/Fantech-Kanata-S-VX9S-RE) - conflicts with confirmed `30fa:1201`; unresolved |
| `36ae:fe9c` | Fantech MK894 Maxpower II | keyboard | community-reported | [serieh/FantasTech](https://github.com/serieh/FantasTech) - README gives VID 0x36AE, PID 0xFE9C and bootloader PID 0xFEAB. [linux-hardware](https://linux-hardware.org/?id=usb:36ae-fe9c) has this ID as "XHWMicro XHWKeyboard" (class 03-01-01), not as Fantech; the ID exists but the Fantech model tie is unconfirmed |

Warnings:

- `36ae:feab` (reported bootloader for the MK894) is **not** a normal device ID. It is
  not in the database as a model. Do not send commands to it.
- `18f8:0fc0` is shared with other brands. Detection by ID alone is weak for it.

## 3. Candidate models you asked about

| Candidate | Result |
| --- | --- |
| Helios XD3 mouse | **Tied to community-reported IDs only:** `25a7:fa55` (2.4 GHz wireless) and `25a7:fa56` (wired), from the GitterBois project README. No confirmed source was found. |
| MAXFIT Air83 keyboard | **Cannot be tied to any ID.** No public source checked (GitHub repository and issue search, linux-hardware Fantech vendor list, OpenRGB list, libratbag issues) gives a USB ID for this model. We could not open the Fantech website (HTTP 403), so even the exact model name was not re-verified there. |
| MAXFIT Air99 keyboard | **Cannot be tied to any ID.** Same checks as Air83, same result: no public USB ID found. |
| MAXPOWER II keyboard | **Tied to a community-reported ID only:** `36ae:fe9c` for the **Fantech MK894 Maxpower II**, from the FantasTech project README. The linux-hardware probe at `36ae:fe9c` names the device "XHWMicro XHWKeyboard", not Fantech, so the ID exists but the model tie is unconfirmed. A separate model, "MaxPower MK853" (`258a:002a`), is a different keyboard. |

If an ID is not in the table above, this project does not know which model it is. That
is not a statement that the product does not exist.

## 4. Hardware borrowing shortlist

Goal: one mouse and one keyboard that give the most useful Linux compatibility tests.
No keyboard has a confirmed ID yet, so a keyboard purchase always starts with an ID
confirmation step.

### Mouse picks, in order

1. **Fantech Helios UX3 V2 - `258a:0027` (confirmed).** Best first mouse.
   - Only Fantech mouse with a confirmed ID tied to a model by a public device log.
   - It is a Sinowealth `258a:0027` device, the same family that libratbag and OpenRGB
     already have code for. That code can be studied and improved, not built from zero.
   - There is a real open gap to test: libratbag buttons work only after a manual
     device entry, firmware V131 was rejected, and LED control did not work
     (issue #1565). A unit lets us test buttons, DPI, lighting and firmware handling.
   - Caution: the issue reporter used a Windows VM for LED changes. We must start with
     reads and never send unproven writes.
2. **Fantech Helios XD3 - `25a7:fa55` / `25a7:fa56` (community-reported).** Good
   second choice or a useful extra.
   - The ID tie is unconfirmed, so step one is to run `lsusb` and confirm it.
   - A community hidraw configurator exists for this model, so there is a reference
     to compare against and an ID to confirm for the database.
   - Two IDs (wireless receiver and wired) make it a useful test for transport
     detection.
3. **Fantech Kanata S VX9S - `30fa:1201` (confirmed) and `30fa:1040` (community).**
   Useful for a different reason: two public sources disagree on the ID.
   - Buying or borrowing one unit settles the conflict and corrects the database.
   - No Linux configuration protocol is documented for it yet, so the first tests are
     identification and interface inspection only.
4. **Fantech THOR II X16 V2 - `30fa:1440` (community-reported).** Third alternative.
   - Two independent community tools exist (DPI, RGB, buttons, polling rate), so it
     has rich claims to verify. The ID is unconfirmed and the work is reverse
     engineering with higher risk.

### Keyboard picks, in order

1. **Fantech MK894 Maxpower II - `36ae:fe9c` (community-reported).** Best first
   keyboard.
   - Newest public Linux work found (FantasTech, November 2026) describes a Rust
     driver with RGB control and an OpenRGB daemon. It gives concrete claims to check.
   - The same ID has a linux-hardware keyboard probe as "XHWMicro XHWKeyboard", so the
     ID is real but the Fantech model tie needs confirmation. Confirming it is a
     clear first result.
   - Caution: the source describes an IAP bootloader at `36ae:feab`. Our project must
     never send bootloader or firmware commands. Start with `lsusb`, interfaces and
     read-only reports.
2. **Fantech MaxPower MK853 - `258a:002a` (community-reported).** Good second choice.
   - A small, single-file Python lighting tool exists, so the protocol is easy to
     compare and the tests are well defined (effect, speed, brightness, persistence).
   - It is a Sinowealth `258a` board, the same vendor ID family as the UX3 V2 mouse.
     Learning one platform may help both devices.
   - The ID is unconfirmed; run `lsusb` first.
3. **MAXFIT Air83 / Air99.** Do not pick these yet for Linux work. No public source
   gives their USB IDs, so we cannot match them in `fantechctl` and have no reference
   protocol to start from. If one is chosen anyway, the first task is to capture the
   ID and HID interfaces and add a community-reported record.

### Suggested pair

- Mouse: **Fantech Helios UX3 V2 (`258a:0027`)** - confirmed ID, real open libratbag
  issue, existing Sinowealth code to reuse.
- Keyboard: **Fantech MK894 Maxpower II (`36ae:fe9c`)** - community ID that can be
  confirmed, recent community work to verify, and a clear boundary (no bootloader
  commands).

Backup pair: Helios XD3 (confirm the ID) and MaxPower MK853 (Sinowealth platform,
simple existing lighting tool).

Chosen pair (decided): Helios UX3 V2 mouse and MK894 Maxpower II keyboard. The MK894
tests start only after the identity gate (A0) passes. See [test-plan.md](test-plan.md)
for the test procedure and the `fantechctl testrun` helper.
