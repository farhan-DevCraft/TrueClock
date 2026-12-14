"""The dialog shown when an alarm rings."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.audio import AudioPlayer
from app.config import Settings
from app.models import Alarm
from app.theme import ThemeManager


class AlarmPopup(QDialog):
    """Stays on top until the user snoozes or dismisses it."""

    snoozed = Signal(object, int)
    dismissed = Signal(object)

    def __init__(
        self,
        alarm: Alarm,
        settings: Settings,
        theme: ThemeManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._alarm = alarm
        self._settings = settings
        self._theme = theme

        self.setWindowTitle("Alarm")
        self.setModal(False)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setMinimumWidth(340)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(10)

        badge = QLabel("ALARM")
        badge.setObjectName("accent")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(badge)

        time_label = QLabel(alarm.time_text(settings.use_24h))
        time_font = QFont("JetBrains Mono")
        time_font.setPixelSize(44)
        time_font.setWeight(QFont.Weight.DemiBold)
        time_label.setFont(time_font)
        time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(time_label)

        label = QLabel(alarm.label)
        label.setObjectName("muted")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(True)
        root.addWidget(label)

        self._sound_status = QLabel("")
        self._sound_status.setObjectName("faint")
        self._sound_status.setWordWrap(True)
        self._sound_status.hide()
        root.addWidget(self._sound_status)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)

        snooze_button = QPushButton(f"Snooze {int(settings.get('snooze_minutes', 5))} min")
        snooze_button.clicked.connect(self._on_snooze)

        dismiss_button = QPushButton("Dismiss")
        dismiss_button.setObjectName("primary")
        dismiss_button.clicked.connect(self._on_dismiss)

        buttons.addWidget(snooze_button)
        buttons.addWidget(dismiss_button)
        root.addLayout(buttons)

        # Repeating beep while the dialog is open.
        self._beep_timer = QTimer(self)
        self._beep_timer.setInterval(2_500)
        self._beep_timer.timeout.connect(self._beep)
        self._sound_duration_timer = QTimer(self)
        self._sound_duration_timer.setSingleShot(True)
        self._sound_duration_timer.timeout.connect(self._stop_sound)
        self._audio_player = AudioPlayer(self)
        self._audio_player.playback_error.connect(self._on_audio_error)
        settings.changed.connect(self._on_setting_changed)
        self._start_sound()

    # ------------------------------------------------------------------ handlers
    def _start_beeps(self) -> None:
        if not self._beep_timer.isActive():
            self._beep()
            self._beep_timer.start()

    def _start_sound(self) -> None:
        if not self._alarm.sound or not bool(self._settings.get("alarm_sound", True)):
            return
        duration = max(1, min(3_600, int(self._alarm.sound_duration_seconds)))
        self._sound_duration_timer.start(duration * 1_000)
        if not self._audio_player.play_choice(self._alarm.sound_id, self._alarm.sound_path):
            self._start_beeps()

    def _beep(self) -> None:
        if self._alarm.sound and bool(self._settings.get("alarm_sound", True)):
            QApplication.beep()

    def _on_audio_error(self, message: str) -> None:
        fallback = (
            "\nUsing system sound."
            if self._alarm.sound and bool(self._settings.get("alarm_sound", True))
            else ""
        )
        self._sound_status.setText(f"Could not play selected music: {message}{fallback}")
        self._sound_status.show()
        if self._alarm.sound and bool(self._settings.get("alarm_sound", True)):
            self._start_beeps()

    def _on_setting_changed(self, key: str, value: object) -> None:
        if key == "alarm_sound":
            if bool(value):
                self._start_sound()
            else:
                self._stop_sound()

    def _stop_sound(self) -> None:
        self._sound_duration_timer.stop()
        self._beep_timer.stop()
        self._audio_player.stop()

    def _on_snooze(self) -> None:
        self._stop_sound()
        self.snoozed.emit(self._alarm, int(self._settings.get("snooze_minutes", 5)))
        self.accept()

    def _on_dismiss(self) -> None:
        self._stop_sound()
        self.dismissed.emit(self._alarm)
        self.accept()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self._stop_sound()
        super().closeEvent(event)