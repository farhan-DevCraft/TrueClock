"""World clock helpers built on :mod:`zoneinfo`.

All conversions are delegated to the standard library so daylight-saving rules
are always correct. Any unknown or unavailable zone degrades gracefully instead
of raising inside a paint or timer slot.
"""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

FRIENDLY_NAMES = {
    "America/New_York": "New York",
    "America/Los_Angeles": "Los Angeles",
    "America/Chicago": "Chicago",
    "America/Sao_Paulo": "Sao Paulo",
    "Europe/London": "London",
    "Europe/Paris": "Paris",
    "Europe/Berlin": "Berlin",
    "Europe/Madrid": "Madrid",
    "Europe/Moscow": "Moscow",
    "Africa/Cairo": "Cairo",
    "Africa/Lagos": "Lagos",
    "Asia/Dubai": "Dubai",
    "Asia/Karachi": "Karachi",
    "Asia/Kolkata": "Mumbai",
    "Asia/Shanghai": "Shanghai",
    "Asia/Singapore": "Singapore",
    "Asia/Tokyo": "Tokyo",
    "Asia/Seoul": "Seoul",
    "Australia/Sydney": "Sydney",
    "Pacific/Auckland": "Auckland",
    "UTC": "UTC",
}


@lru_cache(maxsize=1)
def available_zones() -> tuple[str, ...]:
    """Sorted IANA zone names, or a small curated list if the database is missing."""
    try:
        zones = sorted(available_timezones())
    except Exception:  # pragma: no cover - only when tzdata is absent
        zones = sorted(FRIENDLY_NAMES)
    # Drop the noisy legacy aliases that are not useful in a picker.
    filtered = [zone for zone in zones if zone not in {"localtime", "posixrules"}]
    return tuple(filtered or sorted(FRIENDLY_NAMES))


def zone_or_none(name: str) -> ZoneInfo | None:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        return None


def now_in(name: str, reference: datetime | None = None) -> datetime | None:
    """Current wall-clock time in ``name``, or ``None`` for an unknown zone."""
    zone = zone_or_none(name)
    if zone is None:
        return None
    return (reference or datetime.now(timezone.utc)).astimezone(zone)


def friendly_name(name: str) -> str:
    if name in FRIENDLY_NAMES:
        return FRIENDLY_NAMES[name]
    return name.split("/")[-1].replace("_", " ")


def offset_text(name: str, reference: datetime | None = None) -> str:
    """``UTC+04:00`` style offset for the zone at the given instant."""
    moment = now_in(name, reference)
    if moment is None:
        return "--"
    offset = moment.utcoffset()
    if offset is None:
        return "UTC"
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    hours, minutes = divmod(abs(total_minutes), 60)
    if minutes == 0:
        return f"UTC{sign}{hours:02d}"
    return f"UTC{sign}{hours:02d}:{minutes:02d}"


def day_relation(name: str, reference: datetime | None = None) -> str:
    """``Today`` / ``Tomorrow`` / ``Yesterday`` relative to the local date."""
    moment = now_in(name, reference)
    if moment is None:
        return ""
    local_today = (reference or datetime.now(timezone.utc)).astimezone().date()
    delta = (moment.date() - local_today).days
    if delta == 0:
        return "Today"
    if delta == 1:
        return "Tomorrow"
    if delta == -1:
        return "Yesterday"
    return f"{delta:+d} days"