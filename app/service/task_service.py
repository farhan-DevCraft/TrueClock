"""Task application service: validation, state changes and JSON persistence."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.models import Task
from app.storage import JsonStore


class TaskService(QObject):
    """Owns task data and persists every successful mutation."""

    changed = Signal()

    def __init__(self, store: JsonStore, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._store = store
        self._tasks = self._load()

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
        """Return a copy so callers cannot mutate service-owned state."""
        return list(self._tasks)

    def add(self, title: str, category: str = "Personal", priority: str = "Medium", due_date: str = "") -> Task | None:
        title = title.strip()
        if not title:
            return None
        task = Task(title=title, category=category, priority=priority, due_date=due_date)
        self._tasks.append(task)
        self._persist()
        self.changed.emit()
        return task

    def update(self, identifier: str, title: str, category: str, priority: str, due_date: str) -> bool:
        title = title.strip()
        if not title:
            return False
        for task in self._tasks:
            if task.identifier == identifier:
                task.title = title
                task.category = category
                task.priority = priority
                task.due_date = due_date
                self._persist()
                self.changed.emit()
                return True
        return False

    def toggle(self, identifier: str, completed: bool | None = None) -> bool:
        for task in self._tasks:
            if task.identifier == identifier:
                task.completed = not task.completed if completed is None else bool(completed)
                self._persist()
                self.changed.emit()
                return True
        return False

    def remove(self, identifier: str) -> bool:
        previous_count = len(self._tasks)
        self._tasks = [task for task in self._tasks if task.identifier != identifier]
        if len(self._tasks) == previous_count:
            return False
        self._persist()
        self.changed.emit()
        return True

    def clear_completed(self) -> int:
        remaining = [task for task in self._tasks if not task.completed]
        removed = len(self._tasks) - len(remaining)
        if removed:
            self._tasks = remaining
            self._persist()
            self.changed.emit()
        return removed
