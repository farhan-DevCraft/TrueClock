"""Task lifecycle, daily reset scheduling and JSON persistence."""

from __future__ import annotations

from datetime import datetime, date, time, timedelta

from PySide6.QtCore import QObject, Signal, QTimer

from app.models import Task
from app.storage import JsonStore


class TaskService(QObject):
    """Owns task data and moves items through Active, Confirmed and Daily waiting."""

    changed = Signal()

    def __init__(self, store: JsonStore, settings=None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._store = store
        self._settings = settings
        self._tasks = self._load()
        self._lifecycle_timer = QTimer(self)
        self._lifecycle_timer.setInterval(500)
        self._lifecycle_timer.timeout.connect(self.process_lifecycle)
        self._lifecycle_timer.start()
        # Reconcile persisted state immediately when the app launches.
        self.process_lifecycle()

    def _setting(self, key: str, default: int) -> int:
        try:
            value = int(self._settings.get(key, default)) if self._settings else default
            return max(1, min(86400, value))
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

    @staticmethod
    def _reset_boundary(task: Task, completed_at: datetime) -> datetime:
        """Return the first configured reset strictly after completion."""
        try:
            hour, minute = (int(part) for part in task.reset_time.split(":"))
            reset_today = datetime.combine(completed_at.date(), time(hour, minute))
        except (ValueError, TypeError):
            task.reset_time = "06:00"
            reset_today = datetime.combine(completed_at.date(), time(6, 0))
        reset_day = reset_today.date() if completed_at < reset_today else reset_today.date() + timedelta(days=1)
        return datetime.combine(reset_day, reset_today.time())

    @staticmethod
    def _parse_stamp(value: str, fallback: datetime) -> datetime:
        try:
            parsed = datetime.fromisoformat(value)
            # Stored timestamps are local, naive datetimes. Normalize legacy
            # timezone-aware values to local naive time for safe comparison.
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone().replace(tzinfo=None)
            return parsed
        except (TypeError, ValueError):
            return fallback

    def add(self, title: str, category: str = "Personal", priority: str = "Medium",
            due_date: str = "", is_daily: bool = False, reset_time: str = "06:00") -> Task | None:
        title = title.strip()
        if not title:
            return None
        task = Task(title=title, category=category, priority=priority, due_date=due_date,
                    is_daily=is_daily, reset_time=reset_time)
        self._tasks.append(task)
        self._persist()
        self.changed.emit()
        return task

    def update(self, identifier: str, title: str, category: str, priority: str,
               due_date: str, is_daily: bool = False, reset_time: str = "06:00") -> bool:
        title = title.strip()
        if not title:
            return False
        for task in self._tasks:
            if task.identifier == identifier:
                was_daily = task.is_daily
                task.title, task.category, task.priority, task.due_date = title, category, priority, due_date
                task.is_daily, task.reset_time = bool(is_daily), reset_time
                if was_daily != task.is_daily:
                    task.completed_at = ""
                    task.daily_completed_date = ""
                    task.daily_reset_date = ""
                    task.completed = False
                self._persist()
                self.changed.emit()
                return True
        return False

    def toggle(self, identifier: str, completed: bool | None = None) -> bool:
        now = datetime.now()
        for task in self._tasks:
            if task.identifier != identifier:
                continue
            new_state = not task.completed if completed is None else bool(completed)
            task.completed = new_state
            if new_state:
                task.completed_at = now.isoformat(timespec="seconds")
                if task.is_daily:
                    task.daily_completed_date = now.date().isoformat()
                    task.daily_reset_date = self._reset_boundary(task, now).date().isoformat()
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
        """Advance every task state; safe after long pauses and app restarts."""
        now = now or datetime.now()
        changed = False
        remaining: list[Task] = []

        for task in self._tasks:
            if not task.completed:
                remaining.append(task)
                continue

            # A daily task is first shown in Confirmed for its configured
            # grace period, then remains stored in Daily waiting until reset.
            if task.is_daily:
                if not task.completed_at and not task.daily_completed_date:
                    # Migrate older completed daily tasks into the lifecycle.
                    task.completed_at = now.isoformat(timespec="seconds")
                    changed = True

                if task.completed_at:
                    completed_at = self._parse_stamp(task.completed_at, now)
                    if not task.daily_completed_date:
                        task.daily_completed_date = completed_at.date().isoformat()
                        changed = True
                    if not task.daily_reset_date:
                        task.daily_reset_date = self._reset_boundary(task, completed_at).date().isoformat()
                        changed = True

                    retention = self._setting("daily_task_confirmed_seconds", 5)
                    if (now - completed_at).total_seconds() < retention:
                        remaining.append(task)
                        continue

                    # Confirmation period elapsed: remove from Confirmed, but
                    # preserve the recurring task while it waits for its reset.
                    task.completed_at = ""
                    changed = True

                try:
                    reset_date = date.fromisoformat(task.daily_reset_date)
                    hour, minute = (int(part) for part in task.reset_time.split(":"))
                    boundary = datetime.combine(reset_date, time(hour, minute))
                except (ValueError, TypeError):
                    boundary = self._reset_boundary(task, now)
                    task.daily_reset_date = boundary.date().isoformat()
                    changed = True

                if now >= boundary:
                    task.completed = False
                    task.completed_at = ""
                    task.daily_completed_date = ""
                    task.daily_reset_date = ""
                    changed = True
                remaining.append(task)
                continue

            # One-off tasks are physically removed after their confirmation
            # period. Legacy completed records get a timestamp on first pass.
            if not task.completed_at:
                task.completed_at = now.isoformat(timespec="seconds")
                changed = True
            completed_at = self._parse_stamp(task.completed_at, now)
            retention = self._setting("task_confirmed_seconds", 60)
            if (now - completed_at).total_seconds() < retention:
                remaining.append(task)
            else:
                changed = True

        if changed:
            self._tasks = remaining
            self._persist()
            self.changed.emit()

    def remove(self, identifier: str) -> bool:
        previous_count = len(self._tasks)
        self._tasks = [task for task in self._tasks if task.identifier != identifier]
        if len(self._tasks) == previous_count:
            return False
        self._persist()
        self.changed.emit()
        return True

    def clear_completed(self) -> int:
        # Clear only items currently visible in Confirmed. Daily waiting tasks
        # have no completed_at and must survive until their scheduled reset.
        remaining = [task for task in self._tasks if not (task.completed and task.completed_at)]
        removed = len(self._tasks) - len(remaining)
        if removed:
            self._tasks = remaining
            self._persist()
            self.changed.emit()
        return removed
