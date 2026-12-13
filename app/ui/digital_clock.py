"""The large digital readout shown beside the analog dial."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.config import Settings
from app.models import format_clock, format_long_date
from app.theme import ThemeManager


class DigitalClock(QWidget):
    """Time, weekday and date, re-rendered once per second by the tick engine."""

    def __init__(self, settings: Settings, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme
        self._last_text = ""
        self._date_key: tuple[int, int, int] | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._time_label = QLabel("--:--:--")
        self._time_label.setObjectName("bigTime")
        self._time_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self._weekday_label = QLabel("")
        self._weekday_label.setObjectName("accent")

        weekday_font = self._weekday_label.font()
        weekday_font.setPointSize(13)
        weekday_font.setWeight(QFont.Weight.DemiBold)
        weekday_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.4)
        self._weekday_label.setFont(weekday_font)

        self._date_label = QLabel("")
        self._date_label.setObjectName("muted")

        layout.addWidget(self._time_label)
        layout.addWidget(self._weekday_label)
        layout.addWidget(self._date_label)

        settings.changed.connect(self._on_setting_changed)

    # ------------------------------------------------------------------ external
    def set_time(self, moment: datetime) -> None:
        text = format_clock(
            moment,
            use_24h=self._settings.use_24h,
            show_seconds=bool(self._settings.get("show_seconds", True)),
        )

        if bool(self._settings.get("blink_colon", False)) and moment.second % 2 == 1:
            text = text.replace(":", " ")

        if text != self._last_text:
            self._last_text = text
            self._time_label.setText(text)

        # Weekday and date change rarely: only touch those labels when they do.
        date_key = (moment.year, moment.month, moment.day)
        if date_key != self._date_key:
            self._date_key = date_key
            self._weekday_label.setText(moment.strftime("%A").upper())
            self._date_label.setText(format_long_date(moment))

    def _on_setting_changed(self, key: str, _value: object) -> None:
        if key in {"time_format", "show_seconds", "blink_colon"}:
            self._last_text = ""