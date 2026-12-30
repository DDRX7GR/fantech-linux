#!/usr/bin/env bash
# collect_hardware_info.sh - read-only hardware report for a Fantech device.
#
# What it does:
#   - reads USB, HID, input and audio information from sysfs and standard tools
#   - prints it to your terminal (or a file you choose with >)
#
# What it does NOT do:
#   - it does not use sudo
#   - it does not open /dev/hidraw or /dev/bus/usb
#   - it does not send commands to any device
#   - it does not change any system file
#
# Usage:
#   ./tools/collect_hardware_info.sh > fantech-report.txt
#
# The report can be attached to a GitHub issue. Check it first: serial
# numbers and USB paths can identify your machine.

set -u

echo "== fantech-linux hardware report =="
echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "kernel: $(uname -srmo)"
if [ -r /etc/os-release ]; then
  . /etc/os-release
  echo "distro: ${PRETTY_NAME:-unknown}"
fi
echo

echo "== lsusb =="
if command -v lsusb >/dev/null 2>&1; then
  lsusb
else
  echo "lsusb not installed"
fi
echo

echo "== USB devices with idVendor / idProduct =="
for dev in /sys/bus/usb/devices/*; do
  [ -r "$dev/idVendor" ] || continue
  vid=$(cat "$dev/idVendor" 2>/dev/null)
  pid=$(cat "$dev/idProduct" 2>/dev/null)
  man=$(cat "$dev/manufacturer" 2>/dev/null)
  prod=$(cat "$dev/product" 2>/dev/null)
  echo "${dev##*/}: $vid:$pid  manufacturer='$man'  product='$prod'"
done
echo

echo "== HID devices (hidraw nodes and HID_ID) =="
for node in /sys/class/hidraw/hidraw*; do
  [ -e "$node" ] || continue
  echo "${node##*/}:"
  if [ -r "$node/device/uevent" ]; then
    grep -E '^(HID_ID|HID_NAME|HID_PHYS)=' "$node/device/uevent" 2>/dev/null | sed 's/^/  /'
  fi
  readlink -f "$node/device" 2>/dev/null | sed 's/^/  path: /'
done
echo

echo "== Input devices =="
for input in /sys/class/input/input*; do
  [ -r "$input/name" ] || continue
  v=$(cat "$input/id/vendor" 2>/dev/null || true)
  p=$(cat "$input/id/product" 2>/dev/null || true)
  echo "${input##*/}: ${v}:${p}  '$(cat "$input/name")'"
done
echo

echo "== USB audio playback devices =="
if [ -r /proc/asound/cards ]; then
  cat /proc/asound/cards
else
  echo "/proc/asound/cards not available"
fi
echo

echo "Done. No device was opened for writing."
