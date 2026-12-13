"""World clock page: live times for any number of IANA time zones."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.config import Settings
from app.models import format_clock
from app.service import world_clock
from app.theme import ThemeManager
from app.ui.widgets import Card, EmptyState, SectionHeader


class ZoneCard(QFrame):
    """A single city: name, live time, offset and day relation."""

    def __init__(
        self,
        zone_name: str,
        settings: Settings,
        theme: ThemeManager,
        on_remove,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._zone = zone_name
        self._settings = settings

        self.setObjectName("cardAlt")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 16, 14)
        layout.setSpacing(4)

        header = QHBoxLayout()
        header.setSpacing(8)

        name_label = QLabel(world_clock.friendly_name(zone_name))
        name_label.setObjectName("h3")
        header.addWidget(name_label)
        header.addStretch(1)

        remove = QPushButton("\u00d7")
        remove.setObjectName("icon")
        remove.setToolTip("Remove this city")
        remove.setCursor(Qt.CursorShape.PointingHandCursor)
        remove.clicked.connect(lambda: on_remove(zone_name))
        header.addWidget(remove)
        layout.addLayout(header)

        zone_label = QLabel(zone_name)
        zone_label.setObjectName("faint")
        layout.addWidget(zone_label)

        self._time_label = QLabel("--:--")
        time_font = QFont("JetBrains Mono")
        time_font.setPixelSize(26)
        time_font.setWeight(QFont.Weight.DemiBold)
        self._time_label.setFont(time_font)
        layout.addWidget(self._time_label)

        self._meta_label = QLabel("")
        self._meta_label.setObjectName("muted")
        layout.addWidget(self._meta_label)

        self.update_time(datetime.now())

    def update_time(self, now: datetime) -> None:
        moment = world_clock.now_in(self._zone, now)
        if moment is None:
            self._time_label.setText("--:--")
            self._meta_label.setText("Time zone unavailable")
            return

        self._time_label.setText(
            format_clock(
                moment,
                use_24h=self._settings.use_24h,
                show_seconds=bool(self._settings.get("show_seconds", True)),
            )
        )
        offset = world_clock.offset_text(self._zone, now)
        relation = world_clock.day_relation(self._zone, now)
        self._meta_label.setText(f"{offset}   ·   {relation}")


class WorldClockView(QWidget):
    """Add and remove cities; every card follows the shared tick."""

    def __init__(self, settings: Settings, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme
        self._cards: list[ZoneCard] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        root.addWidget(SectionHeader("World clock", "Any IANA time zone, always up to date."))

        # --- add row ----------------------------------------------------------
        add_card = Card(padding=14, spacing=10)
        add_row = QHBoxLayout()
        add_row.setSpacing(10)

        self._zone_picker = QComboBox()
        self._zone_picker.setEditable(True)
        self._zone_picker.addItems(world_clock.available_zones())
        self._zone_picker.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        completer = QCompleter(world_clock.available_zones(), self)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        # QCompleter creates a separate popup view; name it explicitly so the
        # application-wide QAbstractItemView rules style it consistently.
        completer.popup().setObjectName("zoneCompleterPopup")
        completer.popup().setAlternatingRowColors(False)
        self._zone_picker.setCompleter(completer)
        self._zone_picker.setCurrentText("Europe/Paris")
        add_row.addWidget(self._zone_picker, 1)

        add_button = QPushButton("Add city")
        add_button.setObjectName("primary")
        add_button.clicked.connect(self._add_selected_zone)
        add_row.addWidget(add_button)

        add_card.body().addLayout(add_row)
        root.addWidget(add_card)

        # --- grid -------------------------------------------------------------
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget()
        self._grid = QGridLayout(self._container)
        self._grid.setContentsMargins(0, 0, 6, 0)
        self._grid.setSpacing(12)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._scroll.setWidget(self._container)
        root.addWidget(self._scroll, 1)

        self._empty = EmptyState("No cities yet", "Pick a time zone above and press Add city.")
        root.addWidget(self._empty, 1)

        settings.changed.connect(self._on_setting_changed)
        self.rebuild()

    # -------------------------------------------------------------------- build
    def rebuild(self) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._cards.clear()

        zones = [zone for zone in self._settings.get("world_clocks", []) if isinstance(zone, str)]
        now = datetime.now()

        for index, zone in enumerate(zones):
            card = ZoneCard(zone, self._settings, self._theme, self._remove_zone)
            card.update_time(now)
            self._cards.append(card)
            self._grid.addWidget(card, index // 2, index % 2)

        self._empty.setVisible(not zones)
        self._scroll.setVisible(bool(zones))

    # ------------------------------------------------------------------ actions
    def _add_selected_zone(self) -> None:
        zone = self._zone_picker.currentText().strip()
        if not zone or world_clock.zone_or_none(zone) is None:
            self._empty.setVisible(not self._settings.get("world_clocks", []))
            return

        zones = list(self._settings.get("world_clocks", []))
        if zone in zones:
            return
        zones.append(zone)
        self._settings.set("world_clocks", zones)
        self.rebuild()

    def _remove_zone(self, zone: str) -> None:
        zones = [item for item in self._settings.get("world_clocks", []) if item != zone]
        self._settings.set("world_clocks", zones)
        self.rebuild()

    # ------------------------------------------------------------------- signals
    def set_time(self, now: datetime) -> None:
        for card in self._cards:
            card.update_time(now)

    def _on_setting_changed(self, key: str, _value: object) -> None:
        if key in {"world_clocks", "time_format", "show_seconds"}:
            self.rebuild()