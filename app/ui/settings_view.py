"""Preferences page. Every control writes straight into :class:`Settings`."""

from __future__ import annotations
from app.service.autostart_service import AutostartService
from PySide6.QtCore import QUrl, QTime, Qt
from PySide6.QtGui import QDesktopServices
import shutil
from pathlib import Path
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from app.config import Settings
from app.theme import ACCENTS, ACCENT_LABELS, ThemeManager
from app.ui.widgets import Card, Chip, SectionHeader, ToggleSwitch


class AccentSwatch(QPushButton):
    """A round colour swatch that shows a ring when selected."""

    def __init__(self, key: str, colour: str, on_pick) -> None:
        super().__init__()
        self._key = key
        self._colour = colour
        self.setFixedSize(32, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(ACCENT_LABELS.get(key, key.title()))
        self.clicked.connect(lambda: on_pick(key))
        self.set_active(False)

    def set_active(self, active: bool) -> None:
        ring = "rgba(255,255,255,0.9)" if active else "transparent"
        self.setStyleSheet(
            f"QPushButton {{ background: {self._colour}; border: 3px solid {ring}; border-radius: 16px; }}"
            f"QPushButton:hover {{ border: 3px solid rgba(255,255,255,0.45); }}"
        )


class SettingsView(QWidget):
    """Theme, clock display, alerts, calendar and data management."""

    def __init__(self, settings: Settings, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme
        self._loading = False
        self._switches: dict[str, ToggleSwitch] = {}
        self._swatches: dict[str, AccentSwatch] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        root.addWidget(SectionHeader("Settings", "Everything is saved the moment you change it."))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        container = QWidget()
        column = QVBoxLayout(container)
        column.setContentsMargins(0, 0, 8, 0)
        column.setSpacing(16)
        scroll.setWidget(container)
        root.addWidget(scroll, 1)

        column.addWidget(self._build_appearance())
        column.addWidget(self._build_clock())
        column.addWidget(self._build_alerts())
        column.addWidget(self._build_calendar())
        column.addWidget(self._build_task_settings())
        column.addWidget(self._build_startup())
        column.addWidget(self._build_data())

        settings.changed.connect(self._on_setting_changed)
        self.refresh()

    # ------------------------------------------------------------------ sections
    def _section(self, title: str, subtitle: str) -> Card:
        card = Card(padding=18, spacing=12)
        heading = QLabel(title)
        heading.setObjectName("h3")
        card.body().addWidget(heading)
        if subtitle:
            hint = QLabel(subtitle)
            hint.setObjectName("faint")
            hint.setWordWrap(True)
            card.body().addWidget(hint)
        return card

    def _build_appearance(self) -> Card:
        card = self._section("Appearance", "Choose a palette and an accent colour.")

        theme_row = QHBoxLayout()
        theme_row.setSpacing(8)
        theme_row.addWidget(self._muted("Theme"))
        self._dark_chip = Chip("Dark")
        self._dark_chip.clicked.connect(lambda: self._set("theme", "dark"))
        self._light_chip = Chip("Light")
        self._light_chip.clicked.connect(lambda: self._set("theme", "light"))
        theme_row.addWidget(self._dark_chip)
        theme_row.addWidget(self._light_chip)
        theme_row.addStretch(1)
        card.body().addLayout(theme_row)

        accent_row = QHBoxLayout()
        accent_row.setSpacing(10)
        accent_row.addWidget(self._muted("Accent"))
        for key, (colour, _soft) in ACCENTS.items():
            swatch = AccentSwatch(key, colour, lambda value: self._set("accent", value))
            self._swatches[key] = swatch
            accent_row.addWidget(swatch)
        accent_row.addStretch(1)
        card.body().addLayout(accent_row)

        return card

    def _build_clock(self) -> Card:
        card = self._section("Clock display", "Control how time is written and how the second hand moves.")

        format_row = QHBoxLayout()
        format_row.setSpacing(8)
        format_row.addWidget(self._muted("Time format"))
        self._chip_24 = Chip("24 hour")
        self._chip_24.clicked.connect(lambda: self._set("time_format", "24h"))
        self._chip_12 = Chip("12 hour")
        self._chip_12.clicked.connect(lambda: self._set("time_format", "12h"))
        format_row.addWidget(self._chip_24)
        format_row.addWidget(self._chip_12)
        format_row.addStretch(1)
        card.body().addLayout(format_row)

        card.body().addWidget(
            self._toggle_row("Show seconds", "Include the seconds field in every digital readout.", "show_seconds")
        )
        card.body().addWidget(
            self._toggle_row("Smooth second hand", "Sweep continuously instead of ticking once a second.", "smooth_second_hand")
        )
        card.body().addWidget(
            self._toggle_row("Blinking colon", "Pulse the separators in the digital clock.", "blink_colon")
        )
        card.body().addWidget(
            self._toggle_row("Animations", "Animate switches and transitions across the interface.", "animations")
        )
        return card

    def _build_alerts(self) -> Card:
        card = self._section("Alerts", "How alarms and the timer announce themselves.")

        card.body().addWidget(
            self._toggle_row(
                "Alarm and timer sound",
                "Allow selected music or the system sound when an alarm or timer fires.",
                "alarm_sound",
            )
        )

        snooze_row = QHBoxLayout()
        snooze_row.setSpacing(10)
        snooze_row.addWidget(self._muted("Snooze length"))
        self._snooze_spin = QSpinBox()
        self._snooze_spin.setRange(1, 60)
        self._snooze_spin.setSuffix(" min")
        self._snooze_spin.setFixedWidth(96)
        self._snooze_spin.valueChanged.connect(self._on_snooze_changed)
        snooze_row.addWidget(self._snooze_spin)
        snooze_row.addStretch(1)
        card.body().addLayout(snooze_row)
        return card

    def _build_calendar(self) -> Card:
        card = self._section("Calendar", "Choose which weekday starts the month grid.")

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(self._muted("Week starts on"))
        self._week_combo = QComboBox()
        self._week_combo.addItem("Monday", "monday")
        self._week_combo.addItem("Sunday", "sunday")
        self._week_combo.setFixedWidth(150)
        self._week_combo.currentIndexChanged.connect(self._on_week_changed)
        row.addWidget(self._week_combo)
        row.addStretch(1)
        card.body().addLayout(row)
        return card

        

    def _build_task_settings(self) -> Card:
        card = self._section("Task behavior", "Choose how long completed tasks stay in the confirmed list and when daily tasks reset.")
        self._task_retention_spin = QSpinBox()
        self._task_retention_spin.setRange(1, 86400)
        self._task_retention_spin.setSuffix(" seconds")
        self._task_retention_spin.setFixedWidth(130)
        self._task_retention_spin.valueChanged.connect(lambda value: self._set("task_confirmed_seconds", int(value)))
        row = QHBoxLayout(); row.addWidget(self._muted("Regular tasks")); row.addWidget(self._task_retention_spin); row.addStretch(1)
        card.body().addLayout(row)

        self._daily_retention_spin = QSpinBox()
        self._daily_retention_spin.setRange(1, 86400)
        self._daily_retention_spin.setSuffix(" seconds")
        self._daily_retention_spin.setFixedWidth(130)
        self._daily_retention_spin.valueChanged.connect(lambda value: self._set("daily_task_confirmed_seconds", int(value)))
        row = QHBoxLayout(); row.addWidget(self._muted("Daily tasks")); row.addWidget(self._daily_retention_spin); row.addStretch(1)
        card.body().addLayout(row)

        self._daily_reset_edit = QTimeEdit()
        self._daily_reset_edit.setDisplayFormat("HH:mm")
        self._daily_reset_edit.setFixedWidth(100)
        self._daily_reset_edit.timeChanged.connect(lambda value: self._set("daily_task_reset_time", value.toString("HH:mm")))
        row = QHBoxLayout(); row.addWidget(self._muted("Default daily reset")); row.addWidget(self._daily_reset_edit); row.addStretch(1)
        card.body().addLayout(row)
        return card

    def _build_startup(self) -> Card:
        card = self._section(
            "Startup",
            "Automatically launch TrueClock when you sign in."
        )

        row = QHBoxLayout()
        row.setSpacing(12)

        row.addWidget(
            self._muted("Launch at startup")
        )

        row.addStretch(1)

        self._autostart_switch = ToggleSwitch(self._theme)

        self._autostart_switch.set_checked_silently(
            AutostartService.is_enabled()
        )

        self._autostart_switch.toggled.connect(
            self._on_autostart_toggled
        )

        row.addWidget(self._autostart_switch)
        card.body().addLayout(row)

        return card


    def _build_data(self) -> Card:
        card = self._section("Data", "Choose where task and alarm files are stored. Preferences and diagnostic logs remain in your user configuration folder.")

        self._data_path_label = QLabel(str(self._settings.data_directory))
        path_label = self._data_path_label
        path_label.setObjectName("mono")
        path_label.setWordWrap(True)
        card.body().addWidget(path_label)
        self._storage_status_label = QLabel()
        self._storage_status_label.setObjectName("faint")
        self._storage_status_label.setWordWrap(True)
        card.body().addWidget(self._storage_status_label)

        row = QHBoxLayout()
        row.setSpacing(10)

        open_button = QPushButton("Open data folder")
        open_button.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._settings.data_directory)))
        )

        change_button = QPushButton("Change storage location")
        change_button.clicked.connect(self._change_storage_location)

        reset_button = QPushButton("Reset all settings")
        reset_button.setObjectName("danger")
        reset_button.clicked.connect(self._confirm_reset)

        row.addWidget(open_button)
        row.addWidget(change_button)
        row.addWidget(reset_button)
        row.addStretch(1)
        card.body().addLayout(row)
        return card

    # ------------------------------------------------------------------- helpers
    def _muted(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("muted")
        label.setMinimumWidth(110)
        return label

    def _toggle_row(self, title: str, subtitle: str, key: str) -> QFrame:
        row = QFrame()
        row.setObjectName("cardAlt")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(14, 10, 12, 10)
        layout.setSpacing(12)

        text_column = QVBoxLayout()
        text_column.setSpacing(1)
        title_label = QLabel(title)
        title_label.setObjectName("h3")
        hint = QLabel(subtitle)
        hint.setObjectName("faint")
        hint.setWordWrap(True)
        text_column.addWidget(title_label)
        text_column.addWidget(hint)
        layout.addLayout(text_column, 1)

        switch = ToggleSwitch(self._theme)
        switch.toggled.connect(lambda checked, name=key: self._set(name, checked))
        self._switches[key] = switch
        layout.addWidget(switch)
        return row

    def _set(self, key: str, value) -> None:
        if self._loading:
            return
        self._settings.set(key, value)

    # ------------------------------------------------------------------ handlers
    def _on_snooze_changed(self, value: int) -> None:
        if not self._loading:
            self._settings.set("snooze_minutes", int(value))

    def _on_week_changed(self, _index: int) -> None:
        if not self._loading:
            self._settings.set("first_day_of_week", self._week_combo.currentData())
    
    def _on_autostart_toggled(self, enabled: bool) -> None:
        try:
            AutostartService.set_enabled(enabled)

        except Exception as error:
            QMessageBox.warning(
                self,
                "Startup Error",
                f"Could not update startup settings:\n{error}"
            )

            self._autostart_switch.set_checked_silently(
                AutostartService.is_enabled()
            )


    def _on_setting_changed(self, _key: str, _value: object) -> None:
        self.refresh()

    def _change_storage_location(self) -> None:
        current = self._settings.data_directory
        selected = QFileDialog.getExistingDirectory(self, "Choose TrueClock data folder", str(current))
        if not selected:
            return
        target = Path(selected).expanduser()
        try:
            target.mkdir(parents=True, exist_ok=True)
            probe = target / ".trueclock-write-test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            for filename in ("tasks.json", "tasks.json.bak", "alarms.json", "alarms.json.bak"):
                source = current / filename
                destination = target / filename
                if source.exists() and source.resolve() != destination.resolve():
                    if destination.exists():
                        raise FileExistsError(f"The destination already contains {filename}. Choose an empty folder.")
                    shutil.copy2(source, destination)
            self._settings.set("storage_directory", str(target))
            self._data_path_label.setText(str(target))
            self._storage_status_label.setText("Storage folder is available. Restart TrueClock to use it.")
            QMessageBox.information(self, "Storage location changed", "Your data has been copied. Restart TrueClock to use the new location.")
        except OSError as error:
            QMessageBox.warning(self, "Storage location error", f"Could not use this folder:\n{error}")

    def _confirm_reset(self) -> None:
        confirm = QMessageBox.question(
            self,
            "Reset settings",
            "Restore every preference to its default value? Alarms and cities are kept.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self._settings.reset()

    # -------------------------------------------------------------------- refresh
    def refresh(self) -> None:
        self._loading = True
        try:
            self._data_path_label.setText(str(self._settings.data_directory))
            warning = self._settings.storage_warning
            self._storage_status_label.setText(
                warning or "Data is being saved to this folder."
            )
            dark = self._settings.get("theme", "dark") == "dark"
            self._dark_chip.setChecked(dark)
            self._light_chip.setChecked(not dark)

            accent = self._settings.get("accent", "aurora")
            for key, swatch in self._swatches.items():
                swatch.set_active(key == accent)

            use_24h = self._settings.get("time_format", "24h") == "24h"
            self._chip_24.setChecked(use_24h)
            self._chip_12.setChecked(not use_24h)

            for key, switch in self._switches.items():
                switch.set_checked_silently(bool(self._settings.get(key, True)))

            self._snooze_spin.setValue(int(self._settings.get("snooze_minutes", 5)))
            self._task_retention_spin.setValue(int(self._settings.get("task_confirmed_seconds", 60)))
            self._daily_retention_spin.setValue(int(self._settings.get("daily_task_confirmed_seconds", 5)))
            reset_value = str(self._settings.get("daily_task_reset_time", "06:00"))
            try:
                hour, minute = (int(part) for part in reset_value.split(":"))
                self._daily_reset_edit.setTime(QTime(hour, minute))
            except (ValueError, TypeError):
                self._daily_reset_edit.setTime(QTime(6, 0))

            week = self._settings.get("first_day_of_week", "monday")
            self._week_combo.setCurrentIndex(max(0, self._week_combo.findData(week)))
        finally:
            self._loading = False