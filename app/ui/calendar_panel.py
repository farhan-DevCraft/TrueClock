"""A month calendar with navigation, today highlighting and date selection.

``QCalendarWidget`` is deliberately not used: it is difficult to theme and would
break the visual language of the rest of the application. This panel draws its
own 6x7 grid of light-weight cells instead.
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.config import MONTH_NAMES, WEEKDAY_SHORT, Settings
from app.theme import ThemeManager


class DayCell(QWidget):
    """One day in the grid."""

    clicked = Signal(object)

    def __init__(self, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._day: date | None = None
        self._in_month = True
        self._is_today = False
        self._is_selected = False
        self._is_weekend = False
        self.setFixedSize(34, 34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("")
        theme.theme_changed.connect(self.update)

    def configure(self, day: date, in_month: bool, is_today: bool, is_selected: bool, is_weekend: bool) -> None:
        self._day = day
        self._in_month = in_month
        self._is_today = is_today
        self._is_selected = is_selected
        self._is_weekend = is_weekend
        self.setToolTip(day.strftime("%A, %d %B %Y"))
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.MouseButton.LeftButton and self._day is not None:
            self.clicked.emit(self._day)

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt naming
        if self._day is None:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self._theme.palette

        side = min(self.width(), self.height()) - 2
        circle = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)

        if self._is_today:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self._theme.accent))
            painter.drawEllipse(circle)
        elif self._is_selected:
            pen = painter.pen()
            pen.setColor(QColor(self._theme.accent))
            pen.setWidthF(1.4)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(circle.adjusted(1, 1, -1, -1))

        if self._is_today:
            colour = QColor("#08101F")
        elif not self._in_month:
            colour = QColor(palette.text_faint)
        elif self._is_weekend:
            colour = QColor(palette.text_muted)
        else:
            colour = QColor(palette.text)

        painter.setPen(colour)
        font = QFont("Inter")
        font.setPixelSize(12)
        font.setWeight(QFont.Weight.DemiBold if (self._is_today or self._is_selected) else QFont.Weight.Normal)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, str(self._day.day))


class CalendarPanel(QWidget):
    """Month navigation plus a selectable grid."""

    date_selected = Signal(object)

    def __init__(self, settings: Settings, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme
        self._selected = date.today()
        self._cursor = self._selected.replace(day=1)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        # --- header -----------------------------------------------------------
        header = QHBoxLayout()
        header.setSpacing(6)

        self._month_label = QLabel("")
        self._month_label.setObjectName("h3")
        header.addWidget(self._month_label)
        header.addStretch(1)

        self._today_button = QPushButton("Today")
        self._today_button.setObjectName("ghost")
        self._today_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._today_button.clicked.connect(self.go_to_today)

        self._prev_button = QPushButton("\u2039")
        self._prev_button.setObjectName("icon")
        self._prev_button.setToolTip("Previous month")
        self._prev_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._prev_button.clicked.connect(lambda: self.shift_month(-1))

        self._next_button = QPushButton("\u203a")
        self._next_button.setObjectName("icon")
        self._next_button.setToolTip("Next month")
        self._next_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._next_button.clicked.connect(lambda: self.shift_month(1))

        header.addWidget(self._today_button)
        header.addWidget(self._prev_button)
        header.addWidget(self._next_button)
        root.addLayout(header)

        # --- weekday header ---------------------------------------------------
        self._weekday_row = QHBoxLayout()
        self._weekday_row.setSpacing(0)
        root.addLayout(self._weekday_row)

        # --- day grid ---------------------------------------------------------
        self._grid = QGridLayout()
        self._grid.setSpacing(2)
        self._grid.setContentsMargins(0, 0, 0, 0)
        root.addLayout(self._grid)

        self._cells: list[DayCell] = []
        for index in range(42):
            cell = DayCell(theme)
            cell.clicked.connect(self._on_cell_clicked)
            self._cells.append(cell)
            self._grid.addWidget(cell, index // 7, index % 7, Qt.AlignmentFlag.AlignCenter)

        root.addStretch(1)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)

        settings.changed.connect(self._on_setting_changed)
        self.rebuild()

    # ------------------------------------------------------------------ external
    @property
    def selected_date(self) -> date:
        return self._selected

    def set_selected(self, day: date) -> None:
        self._selected = day
        self._cursor = day.replace(day=1)
        self.rebuild()
        self.date_selected.emit(day)

    def shift_month(self, delta: int) -> None:
        month_index = self._cursor.month - 1 + delta
        year = self._cursor.year + month_index // 12
        month = month_index % 12 + 1
        self._cursor = date(year, month, 1)
        self.rebuild()

    def go_to_today(self) -> None:
        self._selected = date.today()
        self._cursor = self._selected.replace(day=1)
        self.rebuild()
        self.date_selected.emit(self._selected)

    # -------------------------------------------------------------------- events
    def _on_cell_clicked(self, day: date) -> None:
        self._selected = day
        if day.month != self._cursor.month or day.year != self._cursor.year:
            self._cursor = day.replace(day=1)
        self.rebuild()
        self.date_selected.emit(day)

    def _on_setting_changed(self, key: str, _value: object) -> None:
        if key == "first_day_of_week":
            self.rebuild()

    # --------------------------------------------------------------------- build
    def _first_weekday(self) -> int:
        return 0 if self._settings.get("first_day_of_week", "monday") == "monday" else 6

    def rebuild(self) -> None:
        # weekday header
        while self._weekday_row.count():
            item = self._weekday_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        first = self._first_weekday()
        for offset in range(7):
            label = QLabel(WEEKDAY_SHORT[(first + offset) % 7][:2])
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setObjectName("faint")
            self._weekday_row.addWidget(label, 1)

        self._month_label.setText(f"{MONTH_NAMES[self._cursor.month - 1]} {self._cursor.year}")

        weeks = calendar.Calendar(firstweekday=first).monthdatescalendar(
            self._cursor.year, self._cursor.month
        )
        flat = [day for week in weeks for day in week][:42]
        while len(flat) < 42:
            flat.append(flat[-1] + timedelta(days=1))

        today = date.today()
        for cell, day in zip(self._cells, flat):
            cell.configure(
                day=day,
                in_month=(day.month == self._cursor.month),
                is_today=(day == today),
                is_selected=(day == self._selected),
                is_weekend=day.weekday() >= 5,
            )