"""Application constants, default settings and the :class:`Settings` service.

Everything that a user can change at runtime lives in a single JSON document.
The ``Settings`` object wraps that document and emits ``changed(key, value)``
so the theme engine and the views can react without polling.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal

from app.storage import JsonStore

APP_NAME = "TrueClock"
APP_VERSION = "1.0.0"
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
        self._data = default_settings()
        self._store.save(self._data)
        for key, value in self._data.items():
            self.changed.emit(key, value)

    # ------------------------------------------------------------- conveniences
    @property
    def use_24h(self) -> bool:
        return self.get("time_format", "24h") == "24h"

    @property
    def data_directory(self) -> Path:
        return DATA_DIR

    def store_for_alarms(self) -> JsonStore:
        return JsonStore(ALARMS_FILE, defaults={"alarms": []})