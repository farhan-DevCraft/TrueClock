"""The application's single clock tick engine.

One ``QTimer`` drives every live surface: the analog hands, the digital readout,
the world clocks and the alarm dispatcher. Running a single 50 ms timer keeps
CPU use flat regardless of how many widgets are visible, and because every
widget re-reads ``datetime.now()`` on each tick there is no drift to accumulate.
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QObject, Qt, QTimer, Signal

from app.service.alarm_service import AlarmService


class ClockService(QObject):
    """Emits a high frequency ``tick`` plus an exact once-per-second signal."""

    tick = Signal(object)           # datetime, ~20 times per second
    second_changed = Signal(object)  # datetime, once per second
    alarm_due = Signal(object)      # Alarm

    def __init__(self, alarms: AlarmService, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._alarms = alarms
        self._last_second = -1
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._on_tick)

    # ------------------------------------------------------------------ control
    def start(self) -> None:
        if not self._timer.isActive():
            self._last_second = -1
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    @property
    def is_running(self) -> bool:
        return self._timer.isActive()

    # --------------------------------------------------------------------- tick
    def _on_tick(self) -> None:
        now = datetime.now()
        self.tick.emit(now)

        if now.second == self._last_second:
            return

        self._last_second = now.second
        self.second_changed.emit(now)

        for alarm in self._alarms.due(now):
            self.alarm_due.emit(alarm)