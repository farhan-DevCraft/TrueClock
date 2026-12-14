"""The alarms page: a live list of alarms with toggles and an editor dialog."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.config import Settings
from app.models import Alarm, format_long_date
from app.service.alarm_service import AlarmService
from app.theme import ThemeManager
from app.ui.alarm_dialog import AlarmDialog
from app.ui.widgets import Card, EmptyState, SectionHeader, ToggleSwitch


class AlarmRow(QFrame):
    """One alarm: time, description, next run, toggle and actions."""

    def __init__(
        self,
        alarm: Alarm,
        settings: Settings,
        theme: ThemeManager,
        on_toggle,
        on_edit,
        on_delete,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._alarm = alarm
        self._settings = settings

        self.setObjectName("cardAlt")
        row = QHBoxLayout(self)
        row.setContentsMargins(18, 14, 16, 14)
        row.setSpacing(16)

        # time
        self._time_label = QLabel(alarm.time_text(settings.use_24h))
        time_font = QFont("JetBrains Mono")
        time_font.setPixelSize(26)
        time_font.setWeight(QFont.Weight.DemiBold)
        self._time_label.setFont(time_font)
        self._time_label.setFixedWidth(110)
        row.addWidget(self._time_label)

        # description
        text_column = QVBoxLayout()
        text_column.setSpacing(2)
        self._label = QLabel(alarm.label)
        self._label.setObjectName("h3")
        self._days = QLabel(alarm.days_text())
        self._days.setObjectName("muted")
        self._next = QLabel("")
        self._next.setObjectName("faint")
        text_column.addWidget(self._label)
        text_column.addWidget(self._days)
        text_column.addWidget(self._next)
        row.addLayout(text_column, 1)

        # toggle
        self._toggle = ToggleSwitch(theme)
        self._toggle.set_checked_silently(alarm.enabled)
        self._toggle.toggled.connect(lambda checked: on_toggle(alarm.identifier, checked))
        row.addWidget(self._toggle)

        # actions
        edit_button = QPushButton("Edit")
        edit_button.setObjectName("ghost")
        edit_button.clicked.connect(lambda: on_edit(alarm))

        delete_button = QPushButton("Delete")
        delete_button.setObjectName("danger")
        delete_button.clicked.connect(lambda: on_delete(alarm))

        row.addWidget(edit_button)
        row.addWidget(delete_button)

        self.refresh(datetime.now())

    def refresh(self, now: datetime) -> None:
        self._time_label.setText(self._alarm.time_text(self._settings.use_24h))
        self._label.setText(self._alarm.label)
        self._days.setText(self._alarm.days_text())

        if not self._alarm.enabled:
            self._next.setText("Off")
            return

        moment = self._alarm.next_occurrence(now)
        if moment is None:
            self._next.setText("Off")
            return

        delta = moment - now
        total_minutes = int(delta.total_seconds() // 60)
        hours, minutes = divmod(total_minutes, 60)
        if total_minutes < 60:
            relative = f"in {max(1, total_minutes)} min"
        elif hours < 24:
            relative = f"in {hours} h {minutes} min"
        else:
            relative = f"in {hours // 24} d {hours % 24} h"
        self._next.setText(f"Next {moment.strftime('%a %H:%M')}  ·  {relative}")


class AlarmsView(QWidget):
    """Manages the collection of alarms."""

    def __init__(
        self,
        service: AlarmService,
        settings: Settings,
        theme: ThemeManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._settings = settings
        self._theme = theme
        self._rows: list[AlarmRow] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)

        header = SectionHeader("Alarms", "Repeating or one-off alarms with labels and snooze.")
        new_button = QPushButton("New alarm")
        new_button.setObjectName("primary")
        new_button.clicked.connect(self.create_alarm)
        header.add_action(new_button)
        root.addWidget(header)

        card = Card(padding=16, spacing=10)
        root.addWidget(card, 1)

        self._summary = QLabel("")
        self._summary.setObjectName("muted")
        card.body().addWidget(self._summary)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget()
        self._list_layout = QVBoxLayout(self._container)
        self._list_layout.setContentsMargins(0, 0, 6, 0)
        self._list_layout.setSpacing(10)
        self._list_layout.addStretch(1)
        self._scroll.setWidget(self._container)
        card.body().addWidget(self._scroll, 1)

        self._empty = EmptyState("No alarms yet", "Create one and it will appear here with its next run time.")
        card.body().addWidget(self._empty)

        service.changed.connect(self.rebuild)
        settings.changed.connect(lambda *_: self.rebuild())

        # Refresh the "next run" captions twice a minute without rebuilding.
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(30_000)
        self._refresh_timer.timeout.connect(self._refresh_captions)
        self._refresh_timer.start()

        self.rebuild()

    # -------------------------------------------------------------------- build
    def rebuild(self) -> None:
        while self._list_layout.count() > 1:
            item = self._list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._rows.clear()

        alarms = self._service.all()
        now = datetime.now()

        for alarm in alarms:
            row = AlarmRow(
                alarm,
                self._settings,
                self._theme,
                on_toggle=self._service.set_enabled,
                on_edit=self.edit_alarm,
                on_delete=self.delete_alarm,
            )
            self._rows.append(row)
            self._list_layout.insertWidget(self._list_layout.count() - 1, row)

        self._empty.setVisible(not alarms)
        self._scroll.setVisible(bool(alarms))

        enabled = self._service.enabled_count()
        self._summary.setText(
            f"{len(alarms)} alarm{'s' if len(alarms) != 1 else ''}   ·   {enabled} enabled"
            if alarms
            else "Nothing scheduled"
        )
        self._refresh_captions(now)

    def _refresh_captions(self, now: datetime | None = None) -> None:
        moment = now or datetime.now()
        for row in self._rows:
            row.refresh(moment)

    # ------------------------------------------------------------------ actions
    def create_alarm(self) -> None:
        dialog = AlarmDialog(self._settings, self._theme, None, self)
        if dialog.exec() == AlarmDialog.DialogCode.Accepted:
            self._service.add(dialog.alarm())

    def edit_alarm(self, alarm: Alarm) -> None:
        dialog = AlarmDialog(self._settings, self._theme, alarm, self)
        if dialog.exec() == AlarmDialog.DialogCode.Accepted:
            self._service.update(dialog.alarm())

    def delete_alarm(self, alarm: Alarm) -> None:
        confirm = QMessageBox.question(
            self,
            "Delete alarm",
            f"Delete the {alarm.time_text(self._settings.use_24h)} alarm?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self._service.remove(alarm.identifier)