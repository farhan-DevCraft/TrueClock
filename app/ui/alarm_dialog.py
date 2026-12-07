"""Create and edit a single alarm."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QTime
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from app.audio import BUILTIN_SOUNDS, CUSTOM_SOUND_ID, SYSTEM_SOUND_ID
from app.config import Settings
from app.models import WEEKDAY_LABELS, Alarm
from app.theme import ThemeManager
from app.ui.widgets import Chip


class AlarmDialog(QDialog):
    """Modal editor. ``alarm()`` returns the edited copy once accepted."""

    def __init__(
        self,
        settings: Settings,
        theme: ThemeManager,
        alarm: Alarm | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme
        self._original = alarm
        self._working = Alarm.from_dict(alarm.to_dict()) if alarm else Alarm()

        self.setWindowTitle("Edit alarm" if alarm else "New alarm")
        self.setModal(True)
        self.setMinimumWidth(420)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        title = QLabel("Edit alarm" if alarm else "New alarm")
        title.setObjectName("h2")
        root.addWidget(title)

        # --- time -------------------------------------------------------------
        time_row = QHBoxLayout()
        time_row.setSpacing(12)
        time_label = QLabel("Time")
        time_label.setObjectName("muted")
        time_row.addWidget(time_label)

        self._time_edit = QTimeEdit()
        self._time_edit.setDisplayFormat("HH:mm" if settings.use_24h else "hh:mm AP")
        self._time_edit.setTime(QTime(self._working.hour, self._working.minute))
        self._time_edit.setFixedWidth(130)
        time_row.addWidget(self._time_edit)
        time_row.addStretch(1)
        root.addLayout(time_row)

        # --- label ------------------------------------------------------------
        label_row = QHBoxLayout()
        label_row.setSpacing(12)
        label_caption = QLabel("Label")
        label_caption.setObjectName("muted")
        label_row.addWidget(label_caption)

        self._label_edit = QLineEdit(self._working.label)
        self._label_edit.setPlaceholderText("Morning run")
        self._label_edit.setMaxLength(40)
        label_row.addWidget(self._label_edit, 1)
        root.addLayout(label_row)

        # --- repeat -----------------------------------------------------------
        repeat_caption = QLabel("Repeat")
        repeat_caption.setObjectName("muted")
        root.addWidget(repeat_caption)

        days_row = QHBoxLayout()
        days_row.setSpacing(6)
        self._day_chips: list[Chip] = []
        for index, name in enumerate(WEEKDAY_LABELS):
            chip = Chip(name)
            chip.setCheckable(True)
            chip.setChecked(index in self._working.days)
            self._day_chips.append(chip)
            days_row.addWidget(chip)
        days_row.addStretch(1)
        root.addLayout(days_row)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        weekdays_button = QPushButton("Weekdays")
        weekdays_button.setObjectName("ghost")
        weekdays_button.clicked.connect(lambda: self._set_days([0, 1, 2, 3, 4]))

        weekend_button = QPushButton("Weekends")
        weekend_button.setObjectName("ghost")
        weekend_button.clicked.connect(lambda: self._set_days([5, 6]))

        every_button = QPushButton("Every day")
        every_button.setObjectName("ghost")
        every_button.clicked.connect(lambda: self._set_days(list(range(7))))

        clear_button = QPushButton("Once")
        clear_button.setObjectName("ghost")
        clear_button.clicked.connect(lambda: self._set_days([]))

        for button in (weekdays_button, weekend_button, every_button, clear_button):
            quick_row.addWidget(button)
        quick_row.addStretch(1)
        root.addLayout(quick_row)

        hint = QLabel("With no days selected the alarm rings once and then switches itself off.")
        hint.setObjectName("faint")
        hint.setWordWrap(True)
        root.addWidget(hint)

        sound_row = QHBoxLayout()
        sound_caption = QLabel("Sound")
        sound_caption.setObjectName("muted")
        sound_row.addWidget(sound_caption)

        self._sound_choice = QComboBox()
        self._refresh_sound_choices()
        self._sound_choice.currentIndexChanged.connect(self._on_sound_choice_changed)
        sound_row.addWidget(self._sound_choice, 1)

        choose_sound = QPushButton("Choose file")
        choose_sound.clicked.connect(self._choose_sound)
        sound_row.addWidget(choose_sound)

        clear_sound = QPushButton("System sound")
        clear_sound.setObjectName("ghost")
        clear_sound.clicked.connect(self._clear_sound)
        sound_row.addWidget(clear_sound)
        root.addLayout(sound_row)

        duration_row = QHBoxLayout()
        duration_caption = QLabel("Play sound for")
        duration_caption.setObjectName("muted")
        duration_row.addWidget(duration_caption)

        self._sound_duration = QSpinBox()
        self._sound_duration.setRange(1, 3_600)
        self._sound_duration.setValue(self._working.sound_duration_seconds)
        self._sound_duration.setSuffix(" seconds")
        self._sound_duration.setFixedWidth(130)
        duration_row.addWidget(self._sound_duration)
        duration_row.addStretch(1)
        root.addLayout(duration_row)

        # --- buttons ----------------------------------------------------------
        button_row = QHBoxLayout()
        button_row.addStretch(1)

        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)

        save = QPushButton("Save alarm")
        save.setObjectName("primary")
        save.setDefault(True)
        save.clicked.connect(self._on_save)

        button_row.addWidget(cancel)
        button_row.addWidget(save)
        root.addLayout(button_row)

    # ------------------------------------------------------------------ helpers
    def _set_days(self, days: list[int]) -> None:
        for index, chip in enumerate(self._day_chips):
            chip.setChecked(index in days)

    def _selected_days(self) -> list[int]:
        return [index for index, chip in enumerate(self._day_chips) if chip.isChecked()]

    def _choose_sound(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Choose alarm music",
            str(Path(self._working.sound_path).expanduser().parent)
            if self._working.sound_path
            else str(Path.home()),
            "Audio files (*.mp3 *.wav *.ogg *.flac *.m4a *.aac *.opus);;All files (*)",
        )
        if selected:
            self._working.sound_path = str(Path(selected).expanduser().resolve())
            self._working.sound_id = CUSTOM_SOUND_ID
            self._refresh_sound_choices()

    def _clear_sound(self) -> None:
        self._working.sound_path = ""
        self._working.sound_id = SYSTEM_SOUND_ID
        self._refresh_sound_choices()

    def _refresh_sound_choices(self) -> None:
        sound_id = self._working.sound_id or (
            CUSTOM_SOUND_ID if self._working.sound_path else SYSTEM_SOUND_ID
        )
        self._sound_choice.blockSignals(True)
        self._sound_choice.clear()
        self._sound_choice.addItem("System sound", SYSTEM_SOUND_ID)
        for sound in BUILTIN_SOUNDS:
            self._sound_choice.addItem(sound[0], sound[1])
        if self._working.sound_path or sound_id == CUSTOM_SOUND_ID:
            name = Path(self._working.sound_path).name or "missing file"
            self._sound_choice.addItem(f"Custom: {name}", CUSTOM_SOUND_ID)

        selected_index = self._sound_choice.findData(sound_id)
        if selected_index < 0:
            self._sound_choice.addItem(f"Unavailable sound ({sound_id})", sound_id)
            selected_index = self._sound_choice.count() - 1
        self._sound_choice.setCurrentIndex(selected_index)
        self._sound_choice.setToolTip(self._working.sound_path)
        self._sound_choice.blockSignals(False)

    def _on_sound_choice_changed(self, index: int) -> None:
        choice = self._sound_choice.itemData(index)
        if choice:
            self._working.sound_id = str(choice)

    def _on_save(self) -> None:
        time_value = self._time_edit.time()
        self._working.hour = time_value.hour()
        self._working.minute = time_value.minute()
        self._working.label = self._label_edit.text().strip() or "Alarm"
        self._working.days = self._selected_days()
        self._working.enabled = True
        self._working.sound_id = str(self._sound_choice.currentData() or SYSTEM_SOUND_ID)
        self._working.sound_duration_seconds = self._sound_duration.value()
        self.accept()

    def alarm(self) -> Alarm:
        return self._working