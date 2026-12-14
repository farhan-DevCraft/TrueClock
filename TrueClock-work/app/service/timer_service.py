"""Countdown timer state machine.

Duration accuracy never depends on how often the UI timer fires: the service
stores an absolute ``monotonic`` deadline while running, so the remaining time is
recomputed from the clock rather than decremented. Pausing freezes the remaining
duration and resuming installs a fresh deadline.
"""

from __future__ import annotations

import time

from PySide6.QtCore import QObject, Qt, QTimer, Signal


class TimerService(QObject):
    """A single countdown timer with start / pause / resume / reset."""

    tick = Signal(int, int)      # remaining_ms, duration_ms
    finished = Signal()
    state_changed = Signal(str)

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    FINISHED = "finished"

    MIN_DURATION_MS = 1_000
    MAX_DURATION_MS = 24 * 60 * 60 * 1_000

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._duration_ms = 5 * 60 * 1_000
        self._remaining_ms = self._duration_ms
        self._deadline = 0.0
        self._state = self.IDLE

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._on_tick)

    # ---------------------------------------------------------------- properties
    @property
    def state(self) -> str:
        return self._state

    @property
    def duration_ms(self) -> int:
        return self._duration_ms

    @property
    def remaining_ms(self) -> int:
        if self._state == self.RUNNING:
            return max(0, int((self._deadline - time.monotonic()) * 1_000))
        return self._remaining_ms

    @property
    def elapsed_ratio(self) -> float:
        if self._duration_ms <= 0:
            return 0.0
        return min(1.0, max(0.0, 1.0 - self.remaining_ms / self._duration_ms))

    @property
    def is_active(self) -> bool:
        return self._state in {self.RUNNING, self.PAUSED}

    # ------------------------------------------------------------------- control
    def set_duration(self, seconds: int) -> None:
        """Set a new duration. Ignored while the timer is running."""
        if self._state == self.RUNNING:
            return
        milliseconds = max(self.MIN_DURATION_MS, min(self.MAX_DURATION_MS, int(seconds) * 1_000))
        self._duration_ms = milliseconds
        self._remaining_ms = milliseconds
        self._set_state(self.IDLE)
        self.tick.emit(self._remaining_ms, self._duration_ms)

    def start(self) -> None:
        if self._state == self.RUNNING:
            return
        if self._remaining_ms <= 0:
            self._remaining_ms = self._duration_ms
        self._deadline = time.monotonic() + self._remaining_ms / 1_000
        self._timer.start()
        self._set_state(self.RUNNING)

    def pause(self) -> None:
        if self._state != self.RUNNING:
            return
        self._remaining_ms = max(0, int((self._deadline - time.monotonic()) * 1_000))
        self._timer.stop()
        self._set_state(self.PAUSED)
        self.tick.emit(self._remaining_ms, self._duration_ms)

    def resume(self) -> None:
        if self._state == self.PAUSED:
            self.start()

    def toggle(self) -> None:
        if self._state == self.RUNNING:
            self.pause()
        elif self._state == self.PAUSED:
            self.resume()
        else:
            self.start()

    def reset(self) -> None:
        self._timer.stop()
        self._remaining_ms = self._duration_ms
        self._set_state(self.IDLE)
        self.tick.emit(self._remaining_ms, self._duration_ms)

    def add_seconds(self, seconds: int) -> None:
        """Extend (or shorten) a running or paused countdown."""
        delta = int(seconds) * 1_000
        self._remaining_ms = max(0, self.remaining_ms + delta)
        self._duration_ms = max(self.MIN_DURATION_MS, self._duration_ms + delta)
        if self._state == self.RUNNING:
            self._deadline = time.monotonic() + self._remaining_ms / 1_000
        elif self._state == self.FINISHED:
            self._set_state(self.IDLE)
        self.tick.emit(self.remaining_ms, self._duration_ms)

    # --------------------------------------------------------------------- ticks
    def _on_tick(self) -> None:
        remaining = self.remaining_ms
        self.tick.emit(remaining, self._duration_ms)
        if remaining <= 0:
            self._timer.stop()
            self._remaining_ms = 0
            self._set_state(self.FINISHED)
            self.finished.emit()

    def _set_state(self, state: str) -> None:
        if state == self._state:
            return
        self._state = state
        self.state_changed.emit(state)