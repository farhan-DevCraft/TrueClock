"""Domain models and the formatting helpers shared by every layer.

The classes here are plain dataclasses: no Qt imports, no file access. That
keeps them trivially testable and lets the services and the UI agree on a single
definition of an alarm or a lap.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

WEEKDAY_LABELS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTH_LABELS = (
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


# --------------------------------------------------------------------- formatting
def format_clock(moment: datetime, use_24h: bool = True, show_seconds: bool = True) -> str:
    """Render a wall-clock time such as ``14:07`` or ``2:07:09 PM``."""
    if use_24h:
        pattern = "%H:%M:%S" if show_seconds else "%H:%M"
    else:
        pattern = "%I:%M:%S %p" if show_seconds else "%I:%M %p"
    text = moment.strftime(pattern)
    return text.lstrip("0") if not use_24h else text


def format_duration(milliseconds: int, show_centis: bool = False) -> str:
    """Render a duration as ``HH:MM:SS`` (or ``MM:SS.cc`` for the stopwatch)."""
    milliseconds = max(0, int(milliseconds))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1_000)

    if show_centis:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis // 10:02d}"
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def format_long_date(moment: datetime) -> str:
    """``Friday, 4 December 2026``"""
    return f"{moment.strftime('%A')}, {moment.day} {MONTH_LABELS[moment.month - 1]} {moment.year}"


def humanize_minutes(minutes: int) -> str:
    if minutes <= 0:
        return "off"
    if minutes == 1:
        return "1 minute"
    return f"{minutes} minutes"


# ------------------------------------------------------------------------- alarm
@dataclass
class Alarm:
    """A single alarm entry.

    ``days`` holds weekday indices where Monday is ``0``. An empty list means
    the alarm rings once, on its next occurrence, and is disabled afterwards.
    """

    hour: int = 7
    minute: int = 0
    label: str = "Alarm"
    days: list[int] = field(default_factory=list)
    enabled: bool = True
    sound: bool = True
    sound_path: str = ""
    identifier: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    last_fired: str = ""
    sound_id: str = ""
    sound_duration_seconds: int = 30

    # ------------------------------------------------------------------ display
    def time_text(self, use_24h: bool = True) -> str:
        stamp = datetime(2000, 1, 1, self.hour, self.minute)
        if use_24h:
            return stamp.strftime("%H:%M")
        return stamp.strftime("%I:%M %p").lstrip("0")

    def days_text(self) -> str:
        if not self.days:
            return "Once"
        if sorted(self.days) == [0, 1, 2, 3, 4]:
            return "Weekdays"
        if sorted(self.days) == [5, 6]:
            return "Weekends"
        if len(self.days) == 7:
            return "Every day"
        return ", ".join(WEEKDAY_LABELS[day] for day in sorted(self.days))

    # --------------------------------------------------------------- scheduling
    def matches(self, moment: datetime) -> bool:
        if not self.enabled:
            return False
        if moment.hour != self.hour or moment.minute != self.minute:
            return False
        return not self.days or moment.weekday() in self.days

    def next_occurrence(self, now: datetime) -> datetime | None:
        """The next moment this alarm will ring, or ``None`` when disabled."""
        if not self.enabled:
            return None

        today = now.replace(hour=self.hour, minute=self.minute, second=0, microsecond=0)
        if not self.days:
            return today if today > now else today + timedelta(days=1)

        for offset in range(0, 8):
            candidate = today + timedelta(days=offset)
            if candidate <= now:
                continue
            if candidate.weekday() in self.days:
                return candidate
        return None

    # ----------------------------------------------------------- serialisation
    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.identifier,
            "hour": int(self.hour),
            "minute": int(self.minute),
            "label": self.label,
            "days": sorted({int(day) for day in self.days if 0 <= int(day) <= 6}),
            "enabled": bool(self.enabled),
            "sound": bool(self.sound),
            "sound_path": self.sound_path,
            "last_fired": self.last_fired,
            "sound_id": self.sound_id,
            "sound_duration_seconds": int(self.sound_duration_seconds),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Alarm":
        days = payload.get("days") or []
        return cls(
            hour=int(payload.get("hour", 7)) % 24,
            minute=int(payload.get("minute", 0)) % 60,
            label=str(payload.get("label", "Alarm")) or "Alarm",
            days=[int(day) for day in days if isinstance(day, (int, float)) and 0 <= int(day) <= 6],
            enabled=bool(payload.get("enabled", True)),
            sound=bool(payload.get("sound", True)),
            sound_path=str(payload.get("sound_path") or ""),
            identifier=str(payload.get("id") or uuid.uuid4().hex[:12]),
            last_fired=str(payload.get("last_fired", "")),
            sound_id=str(payload.get("sound_id") or ""),
            sound_duration_seconds=max(
                1,
                min(3_600, int(payload.get("sound_duration_seconds", 30))),
            ),
        )


# -------------------------------------------------------------------------- lap
@dataclass(frozen=True)
class Lap:
    """One stopwatch split."""

    index: int
    split_ms: int
    total_ms: int

    @property
    def split_text(self) -> str:
        return format_duration(self.split_ms, show_centis=True)

    @property
    def total_text(self) -> str:
        return format_duration(self.total_ms, show_centis=True)

# -------------------------------------------------------------------------- task
@dataclass
class Task:
    """A task item with lightweight planning metadata."""

    title: str
    completed: bool = False
    category: str = "Personal"
    priority: str = "Medium"
    due_date: str = ""
    identifier: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    is_daily: bool = False
    reset_time: str = "06:00"
    completed_at: str = ""
    daily_completed_date: str = ""
    daily_reset_date: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.identifier,
            "title": self.title,
            "completed": self.completed,
            "category": self.category,
            "priority": self.priority,
            "due_date": self.due_date,
            "created_at": self.created_at,
            "is_daily": self.is_daily,
            "reset_time": self.reset_time,
            "completed_at": self.completed_at,
            "daily_completed_date": self.daily_completed_date,
            "daily_reset_date": self.daily_reset_date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Task":
        title = str(data.get("title", "")).strip()
        due_date = str(data.get("due_date", ""))
        if due_date:
            # Reject malformed dates early rather than breaking task rendering.
            date.fromisoformat(due_date)
        priority = str(data.get("priority", "Medium"))
        if priority not in {"Low", "Medium", "High"}:
            priority = "Medium"
        category = str(data.get("category", "Personal"))
        if category not in {"Personal", "Study", "Work", "Health", "Other"}:
            category = "Other"
        return cls(
            title=title,
            completed=bool(data.get("completed", False)),
            category=category,
            priority=priority,
            due_date=due_date,
            identifier=str(data.get("id") or uuid.uuid4().hex[:12]),
            created_at=str(data.get("created_at") or datetime.now().isoformat(timespec="seconds")),
            is_daily=bool(data.get("is_daily", False)),
            reset_time=str(data.get("reset_time") or "06:00"),
            completed_at=str(data.get("completed_at") or ""),
            daily_completed_date=str(data.get("daily_completed_date") or ""),
            daily_reset_date=str(data.get("daily_reset_date") or ""),
        )
