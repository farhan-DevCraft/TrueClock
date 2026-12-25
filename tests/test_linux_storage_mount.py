"""Tests for the Linux-only desktop mount request."""

from __future__ import annotations

import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.linux_integration import mount_configured_linux_storage


class LinuxStorageMountTests(unittest.TestCase):
    def test_requests_udisks_mount_for_matching_ntfs_volume(self) -> None:
        lsblk_output = json.dumps({
            "blockdevices": [{
                "path": "/dev/sdb1",
                "fstype": "ntfs",
                "label": "farhan",
                "uuid": "A8FC55B0FC557A10",
                "mountpoints": [None],
            }]
        })
        completed = [
            SimpleNamespace(stdout=lsblk_output, stderr="", returncode=0),
            SimpleNamespace(stdout="Mounted", stderr="", returncode=0),
        ]
        with (
            patch("app.linux_integration.sys.platform", "linux"),
            patch("app.linux_integration.getpass.getuser", return_value="testuser"),
            patch("app.linux_integration.os.path.ismount", side_effect=[False, True]),
            patch("app.linux_integration.shutil.which", side_effect=["/usr/bin/lsblk", "/usr/bin/udisksctl"]),
            patch("app.linux_integration.subprocess.run", side_effect=completed) as run,
        ):
            mounted = mount_configured_linux_storage(
                "/run/media/testuser/farhan/data TrueClock"
            )

        self.assertTrue(mounted)
        self.assertEqual(
            run.call_args_list[1].args[0],
            ["/usr/bin/udisksctl", "mount", "--block-device", "/dev/disk/by-uuid/A8FC55B0FC557A10"],
        )

    def test_does_nothing_outside_linux(self) -> None:
        with (
            patch("app.linux_integration.sys.platform", "win32"),
            patch("app.linux_integration.subprocess.run") as run,
        ):
            self.assertFalse(
                mount_configured_linux_storage(
                    "/run/media/testuser/farhan/data TrueClock"
                )
            )
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
