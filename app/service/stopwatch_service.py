"""Monotonic stopwatch with lap recording and statistics."""

from __future__ import annotations

import time

from PySide6.QtCore import QObject, Qt, QTimer, Signal

from app.models import Lap


class StopwatchService(QObject):
    """Elapsed time that is immune to system clock adjustments."""

    tick = Signal(int)            # elapsed_ms
    state_changed = Signal(str)
    lap_added = Signal(object)    # Lap
    cleared = Signal()

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._accumulated = 0.0     # seconds, monotonic
        self._started_at: float | None = None
        self._state = self.IDLE
        self._laps: list[Lap] = []

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(31)  # slightly faster than 30 fps for a smooth readout
        self._timer.timeout.connect(self._on_tick)

    # ---------------------------------------------------------------- properties
    @property
    def state(self) -> str:
        return self._state

    @property
    def is_running(self) -> bool:
        return self._state == self.RUNNING

    @property
    def elapsed_ms(self) -> int:
        if self._state == self.RUNNING and self._started_at is not None:
            return int((self._accumulated + (time.monotonic() - self._started_at)) * 1_000)
        return int(self._accumulated * 1_000)

    @property
    def laps(self) -> list[Lap]:
        return list(self._laps)

    # ------------------------------------------------------------------- control
    def start(self) -> None:
        if self._state == self.RUNNING:
            return
        self._started_at = time.monotonic()
        self._timer.start()
        self._set_state(self.RUNNING)

    def pause(self) -> None:
        if self._state != self.RUNNING or self._started_at is None:
            return
        self._accumulated += time.monotonic() - self._started_at
        self._started_at = None
        self._timer.stop()
        self._set_state(self.PAUSED)
        self.tick.emit(self.elapsed_ms)

    def toggle(self) -> None:
        if self._state == self.RUNNING:
            self.pause()
        else:
            self.start()

    def reset(self) -> None:
        self._timer.stop()
        self._accumulated = 0.0
        self._started_at = None
        self._laps.clear()
        self._set_state(self.IDLE)
        self.tick.emit(0)
        self.cleared.emit()

    def add_lap(self) -> Lap | None:
        if self._state == self.IDLE:
            return None
        total = self.elapsed_ms
        previous = self._laps[-1].total_ms if self._laps else 0
        lap = Lap(index=len(self._laps) + 1, split_ms=max(0, total - previous), total_ms=total)
        self._laps.append(lap)
        self.lap_added.emit(lap)
        return lap

    # ---------------------------------------------------------------- statistics
    def fastest_lap_index(self) -> int | None:
        if len(self._laps) < 2:
            return None
        return min(self._laps, key=lambda lap: lap.split_ms).index

    def slowest_lap_index(self) -> int | None:
        if len(self._laps) < 2:
            return None
        return max(self._laps, key=lambda lap: lap.split_ms).index

    def average_split_ms(self) -> int:
        if not self._laps:
            return 0
        return sum(lap.split_ms for lap in self._laps) // len(self._laps)

    # --------------------------------------------------------------------- ticks
    def _on_tick(self) -> None:
        self.tick.emit(self.elapsed_ms)

    def _set_state(self, state: str) -> None:
        if state == self._state:
            return
        self._state = state
        self.state_changed.emit(state)