"""Atomic JSON persistence with automatic backup recovery.

The store is intentionally tiny and dependency free. Writes go to a temporary
file in the same directory and are then moved into place with ``os.replace``,
which is atomic on every supported platform. A ``.bak`` copy of the previous
document is kept so a truncated or hand-edited file can always be recovered.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger("trueclock.storage")


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Merge ``override`` into ``base`` without losing nested defaults."""
    result = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class JsonStore:
    """A single JSON document on disk."""

    def __init__(self, path: Path | str, defaults: dict[str, Any] | None = None) -> None:
        self._path = Path(path)
        self._defaults = defaults or {}
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:  # pragma: no cover - unusual filesystem state
            LOGGER.error("Could not create %s: %s", self._path.parent, error)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def backup_path(self) -> Path:
        return self._path.with_suffix(self._path.suffix + ".bak")

    # ------------------------------------------------------------------ loading
    def load(self) -> dict[str, Any]:
        if not self._path.exists():
            return json.loads(json.dumps(self._defaults))

        try:
            with self._path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
            if not isinstance(data, dict):
                raise ValueError("document root is not an object")
            return deep_merge(self._defaults, data)
        except (json.JSONDecodeError, OSError, ValueError) as error:
            LOGGER.warning("Could not read %s (%s) - attempting recovery", self._path, error)
            return self._recover()

    def _recover(self) -> dict[str, Any]:
        if self.backup_path.exists():
            try:
                with self.backup_path.open("r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, dict):
                    LOGGER.info("Recovered %s from backup", self._path.name)
                    return deep_merge(self._defaults, data)
            except (json.JSONDecodeError, OSError) as error:
                LOGGER.error("Backup %s is unreadable: %s", self.backup_path, error)
        return json.loads(json.dumps(self._defaults))

    # ------------------------------------------------------------------ writing
    def save(self, data: dict[str, Any]) -> bool:
        """Persist ``data`` atomically. Returns ``True`` when the write succeeded."""
        try:
            if self._path.exists():
                try:
                    shutil.copy2(self._path, self.backup_path)
                except OSError:
                    pass  # a missing backup must never block a save

            payload = json.dumps(data, indent=2, ensure_ascii=False)
            handle_fd, temp_path = tempfile.mkstemp(
                dir=str(self._path.parent), prefix=self._path.name, suffix=".tmp"
            )
            try:
                with os.fdopen(handle_fd, "w", encoding="utf-8") as handle:
                    handle.write(payload)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temp_path, self._path)
            except OSError:
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                raise
            return True
        except OSError as error:
            LOGGER.error("Could not write %s: %s", self._path, error)
            return False