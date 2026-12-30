"""fantech-linux: read-only detection and research toolkit for Fantech peripherals on Linux.

This first pass never opens /dev/hidraw, never sends USB or HID commands, and
never writes to system configuration. It only reads sysfs and a local,
source-cited device database.
"""

__version__ = "0.1.0"
