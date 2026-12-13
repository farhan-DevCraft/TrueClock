"""Alarm storage, scheduling and the snooze queue.

The service is the single owner of alarm state. Views ask it for data and call
its mutating methods; the clock service asks it which alarms are due. Every
mutation is persisted immediately so a crash cannot lose an alarm.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from PySide6.QtCore import QObject, Signal

from app.models import Alarm
from app.storage import JsonStore


class AlarmService(QObject):
    """CRUD plus scheduling for the user's alarms."""

    changed = Signal()

    def __init__(self, store: JsonStore, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._store = store
        self._alarms: list[Alarm] = self._load()
        self._snoozes: list[tuple[datetime, Alarm]] = []

    # ------------------------------------------------------------------ loading
    def _load(self) -> list[Alarm]:
        payload: dict[str, Any] = self._store.load()
        raw = payload.get("alarms", [])
        alarms: list[Alarm] = []
        if isinstance(raw, list):
            for entry in raw:
                if not isinstance(entry, dict):
                    continue
                try:
                    alarms.append(Alarm.from_dict(entry))
                except (TypeError, ValueError):
                    continue
        alarms.sort(key=lambda alarm: (alarm.hour, alarm.minute))
        return alarms

    def _persist(self) -> None:
        self._store.save({"alarms": [alarm.to_dict() for alarm in self._alarms]})

    # ------------------------------------------------------------------ queries
    def all(self) -> list[Alarm]:
        return list(self._alarms)

    def get(self, identifier: str) -> Alarm | None:
        return next((alarm for alarm in self._alarms if alarm.identifier == identifier), None)

    def enabled_count(self) -> int:
        return sum(1 for alarm in self._alarms if alarm.enabled)

    def next_alarm(self, now: datetime) -> tuple[Alarm, datetime] | None:
        """Earliest upcoming alarm, snoozes included."""
        best: tuple[Alarm, datetime] | None = None
        for alarm in self._alarms:
            moment = alarm.next_occurrence(now)
            if moment and (best is None or moment < best[1]):
                best = (alarm, moment)
        for when, alarm in self._snoozes:
            if when > now and (best is None or when < best[1]):
                best = (alarm, when)
        return best

    # ---------------------------------------------------------------- mutations
    def add(self, alarm: Alarm) -> Alarm:
        self._alarms.append(alarm)
        self._alarms.sort(key=lambda item: (item.hour, item.minute))
        self._persist()
        self.changed.emit()
        return alarm

    def update(self, alarm: Alarm) -> None:
        for index, existing in enumerate(self._alarms):
            if existing.identifier == alarm.identifier:
                self._alarms[index] = alarm
                break
        else:
            self._alarms.append(alarm)
        self._alarms.sort(key=lambda item: (item.hour, item.minute))
        self._persist()
        self.changed.emit()

    def remove(self, identifier: str) -> None:
        self._alarms = [alarm for alarm in self._alarms if alarm.identifier != identifier]
        self._snoozes = [item for item in self._snoozes if item[1].identifier != identifier]
        self._persist()
        self.changed.emit()

    def set_enabled(self, identifier: str, enabled: bool) -> None:
        alarm = self.get(identifier)
        if alarm is None or alarm.enabled == enabled:
            return
        alarm.enabled = enabled
        self._persist()
        self.changed.emit()

    def snooze(self, alarm: Alarm, minutes: int) -> None:
        when = datetime.now() + timedelta(minutes=max(1, int(minutes)))
        self._snoozes.append((when, alarm))
        self.changed.emit()

    def cancel_snoozes(self) -> None:
        if self._snoozes:
            self._snoozes.clear()
            self.changed.emit()

    # ------------------------------------------------------------------ dispatch
    def due(self, now: datetime) -> list[Alarm]:
        """Return the alarms that should ring at ``now`` (each at most once a minute)."""
        ringing: list[Alarm] = []

        for alarm in self._alarms:
            if not alarm.matches(now):
                continue
            stamp = now.strftime("%Y-%m-%d %H:%M")
            if alarm.last_fired == stamp:
                continue
            alarm.last_fired = stamp
            ringing.append(alarm)
            if not alarm.days:
                alarm.enabled = False  # one-shot alarms disable themselves

        for when, alarm in list(self._snoozes):
            if now >= when:
                self._snoozes.remove((when, alarm))
                ringing.append(alarm)

        if ringing:
            self._persist()
            self.changed.emit()
        return ringing