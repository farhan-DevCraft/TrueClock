"""The stopwatch page with lap recording and split statistics."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.config import Settings
from app.models import Lap, format_duration
from app.service.stopwatch_service import StopwatchService
from app.theme import ThemeManager
from app.ui.widgets import Card, SectionHeader


class StopwatchView(QWidget):
    """Centisecond stopwatch with unlimited laps."""

    def __init__(
        self,
        service: StopwatchService,
        settings: Settings,
        theme: ThemeManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._settings = settings
        self._theme = theme

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        root.addWidget(SectionHeader("Stopwatch", "Record laps, compare splits, reset when you are done."))

        # --- readout ----------------------------------------------------------
        readout = Card(padding=24, spacing=16)
        root.addWidget(readout)

        self._time_label = QLabel("00:00:00.00")
        self._time_label.setObjectName("timerTime")
        self._time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        time_font = QFont("JetBrains Mono")
        time_font.setPixelSize(52)
        time_font.setWeight(QFont.Weight.DemiBold)
        self._time_label.setFont(time_font)

        readout.body().addWidget(self._time_label)

        self._stats_label = QLabel("No laps recorded")
        self._stats_label.setObjectName("muted")
        self._stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        readout.body().addWidget(self._stats_label)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        controls.addStretch(1)

        self._reset_button = QPushButton("Reset")
        self._reset_button.clicked.connect(self._service.reset)

        self._lap_button = QPushButton("Lap")
        self._lap_button.clicked.connect(self._service.add_lap)
        self._lap_button.setEnabled(False)

        self._primary_button = QPushButton("Start")
        self._primary_button.setObjectName("primary")
        self._primary_button.setMinimumWidth(120)
        self._primary_button.clicked.connect(self._service.toggle)

        controls.addWidget(self._reset_button)
        controls.addWidget(self._lap_button)
        controls.addWidget(self._primary_button)
        controls.addStretch(1)
        readout.body().addLayout(controls)

        # --- laps -------------------------------------------------------------
        laps_card = Card(padding=18, spacing=10)
        root.addWidget(laps_card, 1)

        laps_header = QLabel("Laps")
        laps_header.setObjectName("h3")
        laps_card.body().addWidget(laps_header)

        self._table = QTableWidget(0, 3)
        self._table.setHorizontalHeaderLabels(["#", "Lap", "Total"])
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.setShowGrid(False)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(0, 60)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        laps_card.body().addWidget(self._table, 1)

        self._empty_hint = QLabel("Press Start, then Lap to capture splits.")
        self._empty_hint.setObjectName("faint")
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        laps_card.body().addWidget(self._empty_hint)

        # --- wiring -----------------------------------------------------------
        service.tick.connect(self._on_tick)
        service.state_changed.connect(self._on_state_changed)
        service.lap_added.connect(lambda _lap: self._rebuild_table())
        service.cleared.connect(self._rebuild_table)

        self._on_state_changed(service.state)

    # ------------------------------------------------------------------- signals
    def _on_tick(self, elapsed_ms: int) -> None:
        self._time_label.setText(format_duration(elapsed_ms, show_centis=True))

    def _on_state_changed(self, state: str) -> None:
        running = state == StopwatchService.RUNNING
        self._primary_button.setText("Pause" if running else ("Resume" if state == StopwatchService.PAUSED else "Start"))
        self._lap_button.setEnabled(state != StopwatchService.IDLE)
        self._reset_button.setEnabled(state != StopwatchService.IDLE or bool(self._service.laps))

    def _rebuild_table(self) -> None:
        laps: list[Lap] = self._service.laps
        self._table.setRowCount(len(laps))
        fastest = self._service.fastest_lap_index()
        slowest = self._service.slowest_lap_index()

        for row, lap in enumerate(laps):
            index_item = QTableWidgetItem(str(lap.index))
            split_item = QTableWidgetItem(lap.split_text)
            total_item = QTableWidgetItem(lap.total_text)

            for item in (index_item, split_item, total_item):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setFont(QFont("JetBrains Mono", 10))

            if lap.index == fastest:
                colour = QColor(self._theme.accent)
                split_item.setForeground(colour)
                total_item.setForeground(colour)
            elif lap.index == slowest:
                colour = QColor("#FF6B81")
                split_item.setForeground(colour)
                total_item.setForeground(colour)

            self._table.setItem(row, 0, index_item)
            self._table.setItem(row, 1, split_item)
            self._table.setItem(row, 2, total_item)

        self._table.setVisible(bool(laps))
        self._empty_hint.setVisible(not laps)

        if laps:
            average = format_duration(self._service.average_split_ms(), show_centis=True)
            self._stats_label.setText(f"{len(laps)} laps   ·   average {average}")
        else:
            self._stats_label.setText("No laps recorded")

        if laps:
            self._table.scrollToBottom()