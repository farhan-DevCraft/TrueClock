from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from app.linux_integration import resource_path

LOGGER = logging.getLogger("trueclock.audio")

SYSTEM_SOUND_ID = "system"
CUSTOM_SOUND_ID = "custom"
BUILTIN_SOUNDS = (
    ("Alarm 1", "alarm_1", "Alarm_1.mp3"),
    ("Alarm 2", "alarm_2", "Alarm_2.mp3"),
    ("Alarm 3", "alarm_3", "Alarm_3.mp3"),
    ("Alarm 4", "alarm_4", "Alarm_4.mp3"),
    ("Alarm 5", "alarm_5", "Alarm_5.mp3"),
    ("Alarm 6", "alarm_6", "Alarm_6.mp3"),
)


class AudioPlayer(QObject):
    playback_error = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._output = QAudioOutput(self)
        self._output.setVolume(1.0)
        self._player = QMediaPlayer(self)
        self._player.setAudioOutput(self._output)
        self._player.errorOccurred.connect(self._on_error)

    def play_choice(self, sound_id: str, custom_path: str = "") -> bool:
        if sound_id == SYSTEM_SOUND_ID or (not sound_id and not custom_path):
            return False

        if sound_id == CUSTOM_SOUND_ID or (not sound_id and custom_path):
            file_path = custom_path
        else:
            filename = next(
                (sound[2] for sound in BUILTIN_SOUNDS if sound[1] == sound_id),
                None,
            )
            if filename is None:
                message = f"Unknown audio choice: {sound_id}"
                LOGGER.error(message)
                self.playback_error.emit(message)
                return False
            file_path = str(resource_path(f"audio/{filename}"))

        return self.play(file_path)

    def play(self, file_path: str, *, loop: bool = True) -> bool:
        path = Path(file_path).expanduser()
        if not path.is_file():
            message = f"Audio file is unavailable: {path}"
            LOGGER.warning(message)
            self.playback_error.emit(message)
            return False

        self._player.stop()
        self._player.setLoops(
            QMediaPlayer.Loops.Infinite if loop else QMediaPlayer.Loops.Once
        )
        self._player.setSource(QUrl.fromLocalFile(str(path.resolve())))
        self._player.play()
        return True

    def stop(self) -> None:
        self._player.stop()

    def _on_error(self, error: QMediaPlayer.Error, error_string: str) -> None:
        message = error_string or "The audio file could not be played."
        self._player.stop()
        LOGGER.error("Audio playback failed (error %s): %s", error, message)
        self.playback_error.emit(message)
