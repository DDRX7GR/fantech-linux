"""Tests for the read-only detection prototype.

All tests use a synthetic sysfs tree in a temporary directory. No real USB or
HID device is touched.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fantech_linux.database import DataError, all_records, load_database
from fantech_linux.detection import match_devices
from fantech_linux.sysfs import scan_sysfs

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"


def make_fixture(root: Path, devices: list[dict]) -> Path:
    """Build a small fake /sys tree.

    Each device dict: {"sysname", "vid", "pid", "product", "manufacturer",
    "iface_class", "hidraw": bool, "input": bool, "driver": "usbhid" (optional),
    "caps": bool (default True when input is True)}.
    """

    usb_root = root / "bus" / "usb" / "devices"
    usb_root.mkdir(parents=True, exist_ok=True)
    for index, dev in enumerate(devices):
        entry = usb_root / dev["sysname"]
        entry.mkdir(parents=True, exist_ok=True)
        (entry / "idVendor").write_text(dev["vid"] + "\n")
        (entry / "idProduct").write_text(dev["pid"] + "\n")
        (entry / "manufacturer").write_text(dev.get("manufacturer", "") + "\n")
        (entry / "product").write_text(dev.get("product", "") + "\n")
        (entry / "bcdDevice").write_text("0100\n")

        iface = usb_root / f"{dev['sysname']}:1.0"
        iface.mkdir(parents=True, exist_ok=True)
        (iface / "bInterfaceClass").write_text(dev.get("iface_class", "03") + "\n")

        driver = dev.get("driver")
        if driver:
            driver_target = root / "bus" / "usb" / "drivers" / driver
            driver_target.mkdir(parents=True, exist_ok=True)
            (iface / "driver").symlink_to(driver_target)

        hid_dir = iface / f"0003:{dev['vid'].upper()}:{dev['pid'].upper()}.{index:04d}"
        (hid_dir / "hidraw").mkdir(parents=True, exist_ok=True)

        if dev.get("hidraw", True):
            node = hid_dir / "hidraw" / f"hidraw{index}"
            node.mkdir(parents=True, exist_ok=True)
            class_link = root / "class" / "hidraw" / f"hidraw{index}"
            class_link.parent.mkdir(parents=True, exist_ok=True)
            class_link.symlink_to(node)

        if dev.get("input", False):
            input_node = root / "class" / "input" / f"input{index}"
            (input_node / "id").mkdir(parents=True, exist_ok=True)
            (input_node / "id" / "vendor").write_text(dev["vid"].upper() + "\n")
            (input_node / "id" / "product").write_text(dev["pid"].upper() + "\n")
            (input_node / "name").write_text(dev.get("product", "device") + "\n")
            if dev.get("caps", True):
                caps = input_node / "capabilities"
                caps.mkdir(parents=True, exist_ok=True)
                # EV_KEY (1) + EV_REL (2)
                (caps / "ev").write_text("6\n")
                # left, right, middle buttons
                button_bits = (1 << 0x110) | (1 << 0x111) | (1 << 0x112)
                (caps / "key").write_text(f"{button_bits:x}\n")
                # REL_X, REL_Y, REL_WHEEL
                rel_bits = (1 << 0) | (1 << 1) | (1 << 7)
                (caps / "rel").write_text(f"{rel_bits:x}\n")

    return root


class DatabaseTests(unittest.TestCase):
    def test_database_loads_and_validates(self) -> None:
        db = load_database()
        records = all_records(db)
        self.assertGreaterEqual(len(records), 10)
        ids = {r.id for r in records}
        self.assertIn("258a:0027", ids)
        self.assertIn("30fa:1201", ids)
        self.assertIn("36ae:fe9c", ids)
        for record in records:
            self.assertTrue(record.sources, f"{record.id} has no sources")
            self.assertRegex(record.id, r"^[0-9a-f]{4}:[0-9a-f]{4}$")

    def test_both_verification_levels_exist(self) -> None:
        records = all_records(load_database())
        confirmed = [r for r in records if r.verification == "confirmed"]
        community = [r for r in records if r.verification == "community-reported"]
        self.assertEqual(len(confirmed), 3)
        self.assertGreaterEqual(len(community), 7)

    def test_bad_database_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            (data_dir / "1234-5678.toml").write_text(
                'schema = 1\n[[devices]]\nid = "1234:5678"\nname = "X"\n'
                'vendor = "X"\nclass = "mouse"\ntransport = "usb"\n'
                'verification = "confirmed"\n'
            )
            with self.assertRaises(DataError):
                load_database(data_dir)

    def test_filename_must_match_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            (data_dir / "wrong-name.toml").write_text(
                'schema = 1\n[[devices]]\nid = "1234:5678"\nname = "X"\n'
                'vendor = "X"\nclass = "mouse"\ntransport = "usb"\n'
                'verification = "confirmed"\n'
                'sources = [{ url = "https://example.org/x" }]\n'
            )
            with self.assertRaises(DataError):
                load_database(data_dir)


class DetectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = load_database()

    def test_exact_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(
                Path(tmp),
                [
                    {
                        "sysname": "1-2",
                        "vid": "258a",
                        "pid": "0027",
                        "manufacturer": "SINOWEALTH",
                        "product": "Fantech Helios UX3",
                        "hidraw": True,
                        "input": True,
                        "driver": "usbhid",
                    }
                ],
            )
            devices = scan_sysfs(root)
            self.assertEqual(len(devices), 1)
            self.assertEqual(devices[0].hidraw, ("hidraw0",))
            self.assertEqual(
                devices[0].interfaces, ("1.0: 03 (HID) [driver: usbhid]",)
            )
            self.assertEqual(len(devices[0].input_caps), 1)
            self.assertIn("mouse buttons: left,right,middle", devices[0].input_caps[0])
            self.assertIn("relative: x,y,wheel", devices[0].input_caps[0])

            result = match_devices(devices, self.db)
            self.assertEqual(len(result.matched), 1)
            names = [r.name for r in result.matched[0].records]
            self.assertIn("Fantech Helios UX3 V2", names)
            self.assertEqual(result.candidates, [])

    def test_shared_vendor_is_only_a_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(
                Path(tmp),
                [{"sysname": "1-3", "vid": "258a", "pid": "9999", "product": "Some mouse"}],
            )
            result = match_devices(scan_sysfs(root), self.db)
            self.assertEqual(result.matched, [])
            self.assertEqual(len(result.candidates), 1)
            self.assertEqual(result.candidates[0].device.id, "258a:9999")
            candidate_names = {r.name for r in result.candidates[0].records}
            self.assertIn("Fantech Helios UX3 V2", candidate_names)

    def test_unrelated_device_goes_to_others(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(
                Path(tmp),
                [{"sysname": "1-4", "vid": "046d", "pid": "c52b", "product": "Receiver"}],
            )
            result = match_devices(scan_sysfs(root), self.db)
            self.assertEqual(result.matched, [])
            self.assertEqual(result.candidates, [])
            self.assertEqual([d.id for d in result.others], ["046d:c52b"])

    def test_missing_sysfs_returns_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(scan_sysfs(Path(tmp)), [])


class CliTests(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess:
        env = {"PYTHONPATH": str(SRC), "PATH": "/usr/bin:/bin"}
        return subprocess.run(
            [sys.executable, "-m", "fantech_linux", *args],
            capture_output=True,
            text=True,
            env=env,
            cwd=REPO_ROOT,
        )

    def test_list_groups_confirmed_and_community(self) -> None:
        result = self._run("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = result.stdout
        self.assertIn("Confirmed IDs", text)
        self.assertIn("Community-reported IDs", text)
        confirmed_part, community_part = text.split("Community-reported IDs", 1)
        self.assertIn("258a:0027", confirmed_part)
        self.assertNotIn("36ae:fe9c", confirmed_part)
        self.assertIn("36ae:fe9c", community_part)
        self.assertNotIn("258a:0027", community_part)

    def test_list_markdown_has_two_tables(self) -> None:
        result = self._run("list", "--markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = result.stdout
        self.assertIn("### Confirmed IDs", text)
        self.assertIn("### Community-reported IDs", text)
        confirmed_part, community_part = text.split("### Community-reported IDs", 1)
        self.assertIn("`258a:0027`", confirmed_part)
        self.assertNotIn("`36ae:fe9c`", confirmed_part)
        self.assertIn("`36ae:fe9c`", community_part)

    def test_info_known_and_unknown(self) -> None:
        info = self._run("info", "258a:0027", "--json")
        self.assertEqual(info.returncode, 0, info.stderr)
        data = json.loads(info.stdout)
        self.assertEqual(data[0]["name"], "Fantech Helios UX3 V2")
        self.assertTrue(data[0]["sources"][0]["url"].startswith("https://"))

        unknown = self._run("info", "1234:5678")
        self.assertEqual(unknown.returncode, 1)
        self.assertIn("not tied to a Fantech model", unknown.stderr)

    def test_scan_with_fixture_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(
                Path(tmp),
                [{"sysname": "1-2", "vid": "1d6c", "pid": "1278", "product": "Fantech Luminous C30"}],
            )
            result = self._run("scan", "--sysfs", str(root), "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["matched"][0]["id"], "1d6c:1278")
            self.assertEqual(data["matched"][0]["records"][0]["class"], "camera")

    def test_scan_text_shows_groups_and_caps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(
                Path(tmp),
                [
                    {
                        "sysname": "1-2",
                        "vid": "36ae",
                        "pid": "fe9c",
                        "product": "MK894 Keyboard",
                        "input": True,
                    },
                    {
                        "sysname": "1-3",
                        "vid": "1d6c",
                        "pid": "1278",
                        "product": "Fantech Luminous C30",
                        "iface_class": "0e",
                        "hidraw": False,
                        "input": False,
                    },
                ],
            )
            result = self._run("scan", "--sysfs", str(root))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Confirmed IDs: 1", result.stdout)
            self.assertIn("Community-reported IDs (not independently confirmed): 1", result.stdout)
            self.assertIn("Input capabilities from sysfs (not a test result)", result.stdout)

    def test_scan_strict_without_match_exits_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_fixture(Path(tmp), [])
            result = self._run("scan", "--sysfs", str(root), "--strict")
            self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
