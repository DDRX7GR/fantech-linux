"""Tests for the test-run folder helper.

All tests use a temporary folder and a synthetic sysfs tree. No real hardware
is touched. Privacy tests check that known secrets are not written to the run.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from fantech_linux.database import load_database
from fantech_linux.testrun import create_test_run

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
sys.path.insert(0, str(REPO_ROOT / "tests"))

from test_detection import make_fixture  # noqa: E402

FIXED_NOW = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)
FAKE_KERNEL = {
    "sysname": "Linux",
    "release": "6.8.0-test",
    "version": "#1 SMP PREEMPT_DYNAMIC",
    "machine": "x86_64",
}


def make_os_release(path: Path) -> Path:
    path.write_text(
        'NAME="Test Linux"\n'
        'VERSION="1.1.0"\n'
        'VERSION_ID="1.1.0"\n'
        'VERSION_CODENAME=tester\n'
        'ID=testlinux\n'
        'ID_LIKE=ubuntu debian\n'
        'PRETTY_NAME="Test Linux 1.1.0"\n'
        'HOME_URL="https://example.invalid/"\n'
        'BUG_REPORT_URL="https://example.invalid/bugs"\n'
        'PRIVACY_POLICY_URL="https://example.invalid/privacy"\n'
    )
    return path


class TestRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = load_database()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.sysroot = make_fixture(
            self.tmp / "sys",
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
        self.os_release = make_os_release(self.tmp / "os-release")
        self.base = self.tmp / "runs"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _create(self, **kwargs):
        params = dict(
            label="mouse",
            environment="physical",
            sysfs_root=self.sysroot,
            os_release_path=self.os_release,
            now=FIXED_NOW,
            kernel=FAKE_KERNEL,
            db=self.db,
        )
        params.update(kwargs)
        return create_test_run(self.base, **params)

    def test_creates_timestamped_folder_with_expected_files(self) -> None:
        run = self._create()
        self.assertEqual(run.path.name, "20261230T120000Z-physical-mouse")
        self.assertTrue(run.path.is_dir())
        for name in (
            "run-info.json",
            "system-info.txt",
            "usb-devices.tsv",
            "detection.json",
            "RESULTS.md",
        ):
            self.assertTrue((run.path / name).is_file(), name)
        self.assertTrue((run.path / "logs").is_dir())
        self.assertTrue((run.path / "logs" / "README.txt").is_file())

    def test_records_os_kernel_and_environment(self) -> None:
        run = self._create()
        system = (run.path / "system-info.txt").read_text()
        self.assertIn("OS_PRETTY_NAME=Test Linux 1.1.0", system)
        self.assertIn("OS_VERSION_ID=1.1.0", system)
        self.assertIn("KERNEL_RELEASE=6.8.0-test", system)
        self.assertIn("ARCHITECTURE=x86_64", system)
        self.assertIn("TEST_ENVIRONMENT=physical", system)
        # Only the selected os-release keys are recorded.
        self.assertNotIn("HOME_URL", system)
        self.assertNotIn("BUG_REPORT_URL", system)
        self.assertNotIn("PRIVACY_POLICY_URL", system)

    def test_records_usb_devices_and_detection(self) -> None:
        run = self._create()
        table = (run.path / "usb-devices.tsv").read_text()
        self.assertIn("sysname\tvid\tpid\t", table)
        self.assertIn("1-2\t258a\t0027\tSINOWEALTH\tFantech Helios UX3", table)
        self.assertNotIn("serial", table.lower())

        detection = json.loads((run.path / "detection.json").read_text())
        self.assertEqual(len(detection["matched"]), 1)
        self.assertEqual(detection["matched"][0]["id"], "258a:0027")
        self.assertEqual(detection["matched"][0]["hidraw"], ["hidraw0"])

    def test_never_overwrites_and_creates_unique_folders(self) -> None:
        first = self._create()
        marker = first.path / "logs" / "old-evidence.txt"
        marker.write_text("keep me\n")
        second = self._create()
        third = self._create()

        self.assertNotEqual(first.path, second.path)
        self.assertEqual(second.path.name, "20261230T120000Z-physical-mouse-2")
        self.assertEqual(third.path.name, "20261230T120000Z-physical-mouse-3")
        self.assertEqual(marker.read_text(), "keep me\n")

    def test_preexisting_folder_is_untouched(self) -> None:
        self.base.mkdir(parents=True)
        existing = self.base / "20261230T120000Z-physical-mouse"
        existing.mkdir()
        (existing / "keep.txt").write_text("old run\n")

        run = self._create()
        self.assertEqual(run.path.name, "20261230T120000Z-physical-mouse-2")
        self.assertEqual((existing / "keep.txt").read_text(), "old run\n")

    def test_vm_run_records_vmware_and_warns_on_physical_mismatch(self) -> None:
        dmi = self.sysroot / "class" / "dmi" / "id"
        dmi.mkdir(parents=True)
        (dmi / "sys_vendor").write_text("VMware, Inc.\n")
        (dmi / "product_name").write_text("VMware Virtual Platform\n")

        vm_run = self._create(environment="vm", label="persistence")
        info = json.loads((vm_run.path / "run-info.json").read_text())
        self.assertEqual(info["environment"], "vm")
        self.assertEqual(info["virtualization_detected"], "vmware")
        self.assertNotIn("environment_warning", info)
        result_text = (vm_run.path / "RESULTS.md").read_text()
        self.assertIn("VM results are separate from physical hardware results", result_text)

        physical_run = self._create(environment="physical")
        info = json.loads((physical_run.path / "run-info.json").read_text())
        self.assertIn("environment_warning", info)
        self.assertIn("VM results are separate", info["environment_warning"])

    def test_does_not_collect_private_data(self) -> None:
        secret_serial = "SERIAL-ABC-987654"
        device = {
            "sysname": "1-2",
            "vid": "258a",
            "pid": "0027",
            "manufacturer": "SINOWEALTH",
            "product": "Fantech Helios UX3",
            "hidraw": True,
            "input": True,
        }
        sysroot = make_fixture(self.tmp / "sys-private", [device])
        (sysroot / "bus" / "usb" / "devices" / "1-2" / "serial").write_text(secret_serial + "\n")

        run = self._create(sysfs_root=sysroot, label="private-check")
        collected = "\n".join(
            p.read_text(errors="replace") for p in run.path.rglob("*") if p.is_file()
        )

        hostname = socket.gethostname()
        username = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
        home = str(Path.home())
        self.assertNotIn(secret_serial, collected)
        if len(hostname) >= 4:
            self.assertNotIn(hostname, collected)
        if len(username) >= 3:
            self.assertNotIn(username, collected)
        self.assertNotIn(home, collected)
        # No common private data collection APIs are used in the helper source.
        source = (SRC / "fantech_linux" / "testrun.py").read_text()
        for forbidden in ("getpass", "gethostname", "expanduser", "subprocess", "socket"):
            self.assertNotIn(forbidden, source)

    def test_rejects_unknown_environment(self) -> None:
        with self.assertRaises(ValueError):
            self._create(environment="cloud")

    def test_cli_testrun_creates_new_folder_each_time(self) -> None:
        env = {"PYTHONPATH": str(SRC), "PATH": "/usr/bin:/bin"}
        base = self.tmp / "cli-runs"
        first = subprocess.run(
            [
                sys.executable,
                "-m",
                "fantech_linux",
                "testrun",
                "--base-dir",
                str(base),
                "--environment",
                "vm",
                "--label",
                "mouse test!",
                "--sysfs",
                str(self.sysroot),
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=REPO_ROOT,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        second = subprocess.run(
            [
                sys.executable,
                "-m",
                "fantech_linux",
                "testrun",
                "--base-dir",
                str(base),
                "--sysfs",
                str(self.sysroot),
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=REPO_ROOT,
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        folders = sorted(p.name for p in base.iterdir() if p.is_dir())
        self.assertEqual(len(folders), 2)
        self.assertEqual(len(set(folders)), 2)
        self.assertTrue(any(name.endswith("-vm-mouse-test") for name in folders))
        self.assertIn("Created test run folder:", first.stdout)
        run_info = next((base / name / "run-info.json" for name in folders if name.endswith("-vm-mouse-test")))
        self.assertEqual(json.loads(run_info.read_text())["environment"], "vm")


if __name__ == "__main__":
    unittest.main()
