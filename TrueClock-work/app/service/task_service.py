"""Task lifecycle, daily reset scheduling and JSON persistence."""

from __future__ import annotations

from datetime import datetime, date, time, timedelta

from PySide6.QtCore import QObject, Signal, QTimer

from app.models import Task
from app.storage import JsonStore


class TaskService(QObject):
    """Owns tasks and applies configurable confirmation/recurrence policies."""

    changed = Signal()

    def __init__(self, store: JsonStore, settings=None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._store = store
        self._settings = settings
        self._tasks = self._load()
        self._lifecycle_timer = QTimer(self)
        self._lifecycle_timer.setInterval(1000)
        self._lifecycle_timer.timeout.connect(self.process_lifecycle)
        self._lifecycle_timer.start()
        self.process_lifecycle()

    def _setting(self, key: str, default: int) -> int:
        try:
            return max(1, min(86400, int(self._settings.get(key, default)))) if self._settings else default
        except (TypeError, ValueError):
            return default

    def _load(self) -> list[Task]:
        data = self._store.load()
        tasks: list[Task] = []
        for item in data.get("tasks", []):
            if not isinstance(item, dict):
                continue
            try:
                task = Task.from_dict(item)
            except (TypeError, ValueError):
                continue
            if task.title:
                tasks.append(task)
        return tasks

    def _persist(self) -> None:
        self._store.save({"tasks": [task.to_dict() for task in self._tasks]})

    def all(self) -> list[Task]:
        return list(self._tasks)

    def add(self, title: str, category: str = "Personal", priority: str = "Medium", due_date: str = "", is_daily: bool = False, reset_time: str = "06:00") -> Task | None:
        title = title.strip()
        if not title:
            return None
        task = Task(title=title, category=category, priority=priority, due_date=due_date, is_daily=is_daily, reset_time=reset_time)
        self._tasks.append(task)
        self._persist(); self.changed.emit()
        return task

    def update(self, identifier: str, title: str, category: str, priority: str, due_date: str, is_daily: bool = False, reset_time: str = "06:00") -> bool:
        title = title.strip()
        if not title:
            return False
        for task in self._tasks:
            if task.identifier == identifier:
                task.title, task.category, task.priority, task.due_date = title, category, priority, due_date
                task.is_daily, task.reset_time = bool(is_daily), reset_time
                self._persist(); self.changed.emit()
                return True
        return False

    @staticmethod
    def _parse_reset_time(value: str) -> time:
        try:
            hour, minute = (int(part) for part in value.split(":"))
            return time(hour, minute)
        except (TypeError, ValueError):
            return time(6, 0)

    @classmethod
    def _next_reset_date(cls, completed_at: datetime, reset_text: str) -> date:
        """Return the first reset date strictly after completion."""
        reset_clock = cls._parse_reset_time(reset_text)
        boundary = datetime.combine(completed_at.date(), reset_clock)
        return boundary.date() if completed_at < boundary else boundary.date() + timedelta(days=1)

    def toggle(self, identifier: str, completed: bool | None = None) -> bool:
        now = datetime.now()
        for task in self._tasks:
            if task.identifier != identifier:
                continue
            new_state = not task.completed if completed is None else bool(completed)
            task.completed = new_state
            if new_state:
                task.completed_at = now.isoformat(timespec="microseconds")
                if task.is_daily:
                    task.daily_completed_date = now.date().isoformat()
                    task.daily_reset_date = self._next_reset_date(now, task.reset_time).isoformat()
                else:
                    task.daily_completed_date = ""
                    task.daily_reset_date = ""
            else:
                task.completed_at = ""
                task.daily_completed_date = ""
                task.daily_reset_date = ""
            self._persist()
            self.changed.emit()
            return True
        return False

    def process_lifecycle(self, now: datetime | None = None) -> None:
        """Advance task states using wall-clock deadlines, including missed ticks.

        Regular tasks are deleted after their confirmation grace period. Daily
        tasks leave Confirmed after their grace period but remain completed and
        dormant until their next reset boundary. Checking absolute timestamps
        makes this robust when the app sleeps, is suspended, or crosses reset
        time between timer ticks.
        """
        now = now or datetime.now()
        changed = False
        remaining: list[Task] = []

        for task in self._tasks:
            if not task.completed:
                remaining.append(task)
                continue

            # A legacy completed task may not have a timestamp. Start its grace
            # period now rather than deleting it immediately.
            if not task.completed_at:
                if task.is_daily and task.daily_completed_date:
                    # It has already left Confirmed; only its reset is pending.
                    reset_date_text = task.daily_reset_date
                    try:
                        reset_date = date.fromisoformat(reset_date_text)
                        boundary = datetime.combine(reset_date, self._parse_reset_time(task.reset_time))
                    except (TypeError, ValueError):
                        # Recover malformed/old records with a future boundary.
                        reset_date = now.date() + timedelta(days=1)
                        boundary = datetime.combine(reset_date, self._parse_reset_time(task.reset_time))
                        task.daily_reset_date = reset_date.isoformat()
                        changed = True
                    if now >= boundary:
                        task.completed = False
                        task.daily_completed_date = ""
                        task.daily_reset_date = ""
                    remaining.append(task)
                    continue
                task.completed_at = now.isoformat(timespec="microseconds")
                changed = True

            try:
                completed_at = datetime.fromisoformat(task.completed_at)
                # Be tolerant of timestamps written by older builds or external
                # editors that include a timezone offset.
                comparison_now = now
                if completed_at.tzinfo is not None and now.tzinfo is None:
                    completed_at = completed_at.replace(tzinfo=None)
                elif completed_at.tzinfo is None and now.tzinfo is not None:
                    comparison_now = now.replace(tzinfo=None)
            except (TypeError, ValueError):
                completed_at = now
                comparison_now = now
                task.completed_at = now.isoformat(timespec="microseconds")
                changed = True

            retention = self._setting(
                "daily_task_confirmed_seconds" if task.is_daily else "task_confirmed_seconds",
                5 if task.is_daily else 60,
            )
            if (comparison_now - completed_at).total_seconds() < retention:
                remaining.append(task)
                continue

            if not task.is_daily:
                # A regular task is permanently removed after confirmation.
                changed = True
                continue

            # Daily tasks are retained, but disappear from Confirmed while
            # waiting for the next configured reset boundary.
            task.completed_at = ""
            if not task.daily_completed_date:
                task.daily_completed_date = completed_at.date().isoformat()
            if not task.daily_reset_date:
                task.daily_reset_date = self._next_reset_date(completed_at, task.reset_time).isoformat()
            reset_date = date.fromisoformat(task.daily_reset_date)
            boundary = datetime.combine(reset_date, self._parse_reset_time(task.reset_time))
            if comparison_now >= boundary:
                task.completed = False
                task.daily_completed_date = ""
                task.daily_reset_date = ""
            changed = True
            remaining.append(task)

        if changed:
            self._tasks = remaining
            self._persist()
            self.changed.emit()

    def remove(self, identifier: str) -> bool:
        previous_count = len(self._tasks)
        self._tasks = [task for task in self._tasks if task.identifier != identifier]
        if len(self._tasks) == previous_count:
            return False
        self._persist(); self.changed.emit()
        return True

    def clear_completed(self) -> int:
        remaining = [task for task in self._tasks if not (task.completed and task.completed_at)]
        removed = len(self._tasks) - len(remaining)
        if removed:
            self._tasks = remaining
            self._persist(); self.changed.emit()
        return removed
