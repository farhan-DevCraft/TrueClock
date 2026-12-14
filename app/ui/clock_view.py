"""The clock page: analog dial, digital readout and month calendar."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.config import Settings
from app.models import format_long_date
from app.theme import ThemeManager
from app.ui.analog_clock import AnalogClock
from app.ui.calendar_panel import CalendarPanel
from app.ui.digital_clock import DigitalClock
from app.ui.widgets import Card, SectionHeader


class ClockView(QWidget):
    """Composes the three time surfaces of the home page."""

    def __init__(self, settings: Settings, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)

        self._header = SectionHeader("Clock", format_long_date(datetime.now()))
        root.addWidget(self._header)

        columns = QHBoxLayout()
        columns.setSpacing(16)

        # --- analog -----------------------------------------------------------
        analog_card = Card(padding=18, spacing=8)
        self._analog = AnalogClock(settings, theme)
        analog_card.body().addWidget(self._analog, 1)

        self._local_note = QLabel("Local time")
        self._local_note.setObjectName("faint")
        self._local_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        analog_card.body().addWidget(self._local_note)

        columns.addWidget(analog_card, 5)

        # --- right column -----------------------------------------------------
        right = QVBoxLayout()
        right.setSpacing(16)

        digital_card = Card(padding=24, spacing=8)
        self._digital = DigitalClock(settings, theme)
        digital_card.body().addWidget(self._digital)
        digital_card.body().addStretch(1)
        right.addWidget(digital_card, 0)

        calendar_card = Card(padding=18, spacing=8)
        self._calendar = CalendarPanel(settings, theme)
        calendar_card.body().addWidget(self._calendar)

        self._selection_label = QLabel("Today is selected")
        self._selection_label.setObjectName("faint")
        calendar_card.body().addWidget(self._selection_label)

        right.addWidget(calendar_card, 1)
        columns.addLayout(right, 4)

        root.addLayout(columns, 1)

        self._calendar.date_selected.connect(self._on_date_selected)
        self._last_date = datetime.now().date()

    # ------------------------------------------------------------------ external
    def set_time(self, moment: datetime) -> None:
        self._analog.set_time(moment)
        self._digital.set_time(moment)

        # Compare the actual date, not a particular second. This also catches
        # midnight after a delayed UI tick or a long-running/suspended session.
        if moment.date() != self._last_date:
            self._last_date = moment.date()
            self._header.set_subtitle(format_long_date(moment))
            self._calendar.go_to_today()

    # ------------------------------------------------------------------- signals
    def _on_date_selected(self, day) -> None:
        self._selection_label.setText(f"Selected {day.strftime('%A, %d %B %Y')}")