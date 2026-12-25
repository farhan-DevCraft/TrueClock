"""Application constants, default settings and the :class:`Settings` service.

Everything that a user can change at runtime lives in a single JSON document.
The ``Settings`` object wraps that document and emits ``changed(key, value)``
so the theme engine and the views can react without polling.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal

from app.storage import JsonStore

APP_NAME = "TrueClock"
APP_VERSION = "1.2.4"
ORGANIZATION = "FarhanDevCraft"
APP_TAGLINE = "Precision time, beautifully organised."

WEEKDAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
WEEKDAY_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTH_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def _platform_config_root() -> Path:
    """Return the conventional per-user configuration directory."""
    if sys.platform.startswith("win"):
        appdata = os.environ.get("APPDATA")
        return Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return Path(xdg) if xdg else Path.home() / ".config"


_CONFIG_ROOT = _platform_config_root()
DATA_DIR = _CONFIG_ROOT / "TrueClock"
_LEGACY_DATA_DIRS = (_CONFIG_ROOT / "DevClock", _CONFIG_ROOT / "ChronosStudio")
if not DATA_DIR.exists():
    for legacy_data_dir in _LEGACY_DATA_DIRS:
        if legacy_data_dir.is_dir():
            legacy_data_dir.rename(DATA_DIR)
            break
DATA_DIR.mkdir(parents=True, exist_ok=True)

SETTINGS_FILE = DATA_DIR / "settings.json"
ALARMS_FILE = DATA_DIR / "alarms.json"
TASKS_FILE = DATA_DIR / "tasks.json"
LOG_FILE = DATA_DIR / "trueclock.log"
for legacy_log_file in (DATA_DIR / "devclock.log", DATA_DIR / "chronos.log"):
    if legacy_log_file.is_file() and not LOG_FILE.exists():
        legacy_log_file.rename(LOG_FILE)

#: Every preference the interface understands, with its factory default.
DEFAULT_SETTINGS: dict[str, Any] = {
    "theme": "dark",               # "dark" | "light"
    "accent": "aurora",            # key of theme.ACCENTS
    "time_format": "24h",          # "24h" | "12h"
    "show_seconds": True,
    "smooth_second_hand": True,
    "blink_colon": False,
    "animations": True,
    "snooze_minutes": 5,
    "task_confirmed_seconds": 60,
    "daily_task_confirmed_seconds": 5,
    "daily_task_reset_time": "06:00",
    "alarm_sound": True,
    "timer_sound_id": "",
    "timer_sound_path": "",
    "timer_sound_duration_seconds": 30,
    "first_day_of_week": "monday", # "monday" | "sunday"
    "world_clocks": ["Europe/London", "America/New_York", "Asia/Tokyo"],
    "window": {"width": 1200, "height": 780},
}


def default_settings() -> dict[str, Any]:
    """Deep copy of the factory defaults (never hand out the module constant)."""
    return json.loads(json.dumps(DEFAULT_SETTINGS))


class Settings(QObject):
    """Read/write access to the persisted preference document."""

    changed = Signal(str, object)

    def __init__(self, store: JsonStore, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._store = store
        self._data: dict[str, Any] = store.load()
        self._storage_warning = ""
        self._active_data_directory: Path | None = None

    # ------------------------------------------------------------------ reads
    def get(self, key: str, default: Any = None) -> Any:
        if key in self._data:
            return self._data[key]
        return DEFAULT_SETTINGS.get(key, default)

    def data(self) -> dict[str, Any]:
        return json.loads(json.dumps(self._data))

    # ----------------------------------------------------------------- writes
    def set(self, key: str, value: Any, persist: bool = True) -> None:
        if self._data.get(key) == value:
            return
        self._data[key] = value
        if persist:
            self._store.save(self._data)
        self.changed.emit(key, value)

    def update(self, values: dict[str, Any], persist: bool = True) -> None:
        touched = {key: value for key, value in values.items() if self._data.get(key) != value}
        if not touched:
            return
        self._data.update(touched)
        if persist:
            self._store.save(self._data)
        for key, value in touched.items():
            self.changed.emit(key, value)

    def reset(self) -> None:
        # The selected data location is deliberately preserved: resetting visual
        # preferences must never make the user's external task/alarm files vanish.
        storage_directory = self._data.get("storage_directory", "")
        self._data = default_settings()
        if storage_directory:
            self._data["storage_directory"] = storage_directory
        self._store.save(self._data)
        for key, value in self._data.items():
            self.changed.emit(key, value)

    # ------------------------------------------------------------- conveniences
    @property
    def use_24h(self) -> bool:
        return self.get("time_format", "24h") == "24h"

    @property
    def storage_warning(self) -> str:
        """Explain when the selected external folder is temporarily unavailable."""
        return self._storage_warning

    def _merge_pending_fallback_data(self, destination: Path) -> None:
        """Merge offline changes, then refresh local fallback snapshots."""
        marker = DATA_DIR / ".storage-fallback-pending"
        pending = marker.is_file()

        for filename, collection in (("tasks.json", "tasks"), ("alarms.json", "alarms")):
            local_path = DATA_DIR / filename
            remote_path = destination / filename
            if local_path.resolve() == remote_path.resolve():
                continue

            local_has_data = local_path.is_file() or local_path.with_suffix(
                local_path.suffix + ".bak"
            ).is_file()
            remote_has_data = remote_path.is_file() or remote_path.with_suffix(
                remote_path.suffix + ".bak"
            ).is_file()

            if not pending:
                # Keep a current local snapshot so a later launch without the
                # external drive still starts with the latest known records.
                if remote_has_data:
                    remote_store = JsonStore(remote_path, defaults={collection: []})
                    local_store = JsonStore(local_path, defaults={collection: []})
                    if not local_store.save(remote_store.load()):
                        raise OSError(f"Could not refresh local {collection} fallback snapshot")
                continue

            if not local_has_data and not remote_has_data:
                continue

            local_store = JsonStore(local_path, defaults={collection: []})
            remote_store = JsonStore(remote_path, defaults={collection: []})
            local_items = local_store.load().get(collection, [])
            remote_items = remote_store.load().get(collection, [])

            merged: list[dict[str, Any]] = []
            positions: dict[str, int] = {}
            for item in remote_items:
                if not isinstance(item, dict):
                    continue
                identifier = str(item.get("id") or "")
                if identifier and identifier in positions:
                    merged[positions[identifier]] = item
                else:
                    if identifier:
                        positions[identifier] = len(merged)
                    merged.append(item)

            # Offline changes take precedence for matching IDs; new records are
            # appended. The remote save keeps a backup of the remounted file.
            for item in local_items:
                if not isinstance(item, dict):
                    continue
                identifier = str(item.get("id") or "")
                if identifier and identifier in positions:
                    merged[positions[identifier]] = item
                else:
                    if identifier:
                        positions[identifier] = len(merged)
                    merged.append(item)

            merged_document = {collection: merged}
            if not remote_store.save(merged_document):
                raise OSError(f"Could not merge offline {collection} into {destination}")
            if not local_store.save(merged_document):
                raise OSError(f"Could not refresh local {collection} fallback snapshot")

        if pending:
            marker.unlink(missing_ok=True)

    def _mark_fallback_data_pending(self) -> None:
        """Record that task/alarm writes made during fallback need syncing."""
        marker = DATA_DIR / ".storage-fallback-pending"
        try:
            marker.touch(exist_ok=True)
        except OSError as error:
            self._storage_warning += (
                f" Automatic data-merge tracking could not be saved ({error}); "
                "copy tasks.json and alarms.json manually before switching storage."
            )

    @property
    def data_directory(self) -> Path:
        """Return a writable data folder, falling back safely if removable storage is offline.

        Never create a missing mount-point directory: doing so can silently place
        user data on the root filesystem instead of the intended mounted drive.
        The configured path is retained, so it is used again automatically on
        the next application launch after the drive is mounted and writable.
        """
        if self._active_data_directory is not None:
            return self._active_data_directory

        configured = str(self.get("storage_directory", "") or "").strip()
        if configured:
            selected = Path(configured).expanduser()
            try:
                if not selected.is_dir():
                    raise FileNotFoundError(f"Configured storage folder is not mounted: {selected}")
                with tempfile.NamedTemporaryFile(prefix=".trueclock-check-", dir=selected):
                    pass
                self._merge_pending_fallback_data(selected)
                self._storage_warning = ""
                self._active_data_directory = selected
                return selected
            except OSError as error:
                logging.getLogger("trueclock").warning(
                    "Configured storage is unavailable; using local data folder %s: %s",
                    DATA_DIR, error,
                )
                self._storage_warning = (
                    f"Your selected storage folder is currently unavailable: {selected}. "
                    f"TrueClock is using its local data folder for this session: {DATA_DIR}. "
                    "Your selected location has been kept and will be used again when it is available."
                )

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.NamedTemporaryFile(prefix=".trueclock-check-", dir=DATA_DIR):
                pass
        except OSError as error:
            raise OSError(f"TrueClock's local data folder is not writable: {DATA_DIR}: {error}") from error
        if configured:
            self._mark_fallback_data_pending()
        self._active_data_directory = DATA_DIR
        return self._active_data_directory

    def store_for_alarms(self) -> JsonStore:
        return JsonStore(self.data_directory / "alarms.json", defaults={"alarms": []})
