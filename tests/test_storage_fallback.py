"""Regression tests for removable/custom storage handling."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.config import Settings, default_settings
from app.storage import JsonStore


class StorageFallbackTests(unittest.TestCase):
    def test_missing_custom_folder_falls_back_without_creating_mountpoint(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            local = base / "local"
            missing_mount = base / "mount" / "TrueClock"
            local.mkdir()

            with patch("app.config.DATA_DIR", local):
                settings = Settings(
                    JsonStore(local / "settings.json", defaults=default_settings())
                )
                settings.set("storage_directory", str(missing_mount))

                self.assertEqual(settings.data_directory, local)
                self.assertFalse(missing_mount.exists())
                self.assertIn("unavailable", settings.storage_warning.lower())

    def test_external_data_is_snapshotted_locally_for_future_offline_launches(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            local = base / "local"
            external = base / "external"
            local.mkdir()
            external.mkdir()
            settings_path = local / "settings.json"
            JsonStore(external / "tasks.json").save({
                "tasks": [{"id": "remote-task", "title": "Latest task"}]
            })

            with patch("app.config.DATA_DIR", local):
                online = Settings(
                    JsonStore(settings_path, defaults=default_settings())
                )
                online.set("storage_directory", str(external))
                self.assertEqual(online.data_directory, external)

                local_snapshot = JsonStore(local / "tasks.json").load()["tasks"]
                self.assertEqual(local_snapshot[0]["title"], "Latest task")

                external.rename(base / "external-unmounted")
                offline = Settings(
                    JsonStore(settings_path, defaults=default_settings())
                )
                self.assertEqual(offline.data_directory, local)
                self.assertTrue(offline.storage_warning)
                self.assertEqual(
                    JsonStore(local / "tasks.json").load()["tasks"][0]["title"],
                    "Latest task",
                )


    def test_offline_changes_are_merged_when_external_folder_returns(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            local = base / "local"
            external = base / "external"
            local.mkdir()
            settings_path = local / "settings.json"

            with patch("app.config.DATA_DIR", local):
                first_run = Settings(
                    JsonStore(settings_path, defaults=default_settings())
                )
                first_run.set("storage_directory", str(external))
                self.assertEqual(first_run.data_directory, local)

                JsonStore(local / "tasks.json").save({
                    "tasks": [
                        {"id": "offline-new", "title": "Created offline"},
                        {"id": "shared", "title": "Edited offline"},
                    ]
                })
                external.mkdir()
                JsonStore(external / "tasks.json").save({
                    "tasks": [
                        {"id": "remote-only", "title": "Existing remotely"},
                        {"id": "shared", "title": "Older remote copy"},
                    ]
                })

                next_run = Settings(
                    JsonStore(settings_path, defaults=default_settings())
                )
                self.assertEqual(next_run.data_directory, external)
                merged = JsonStore(external / "tasks.json").load()["tasks"]
                by_id = {item["id"]: item["title"] for item in merged}
                self.assertEqual(by_id["offline-new"], "Created offline")
                self.assertEqual(by_id["remote-only"], "Existing remotely")
                self.assertEqual(by_id["shared"], "Edited offline")
                self.assertTrue((external / "tasks.json.bak").is_file())
                self.assertFalse((local / ".storage-fallback-pending").exists())


    def test_fallback_is_stable_until_restart_then_uses_remounted_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            local = base / "local"
            external = base / "external"
            local.mkdir()
            settings_path = local / "settings.json"

            with patch("app.config.DATA_DIR", local):
                first_run = Settings(
                    JsonStore(settings_path, defaults=default_settings())
                )
                first_run.set("storage_directory", str(external))
                self.assertEqual(first_run.data_directory, local)
                self.assertTrue(first_run.storage_warning)

                # The drive becomes available during this session. Keep using
                # the same directory as the already-created task/alarm services.
                external.mkdir()
                self.assertEqual(first_run.data_directory, local)

                # A fresh Settings instance represents the next application run.
                next_run = Settings(
                    JsonStore(settings_path, defaults=default_settings())
                )
                self.assertEqual(next_run.data_directory, external)
                self.assertEqual(next_run.storage_warning, "")


if __name__ == "__main__":
    unittest.main()
