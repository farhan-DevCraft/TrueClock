"""Theme engine: palettes, accent presets and the generated Qt stylesheet.

A single stylesheet is generated from a palette plus an accent colour and
re-applied to the whole application whenever the user changes a theme setting,
so dialogs that are already open update instantly as well.
"""

from __future__ import annotations

from dataclasses import dataclass
from string import Template

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from app.config import Settings


@dataclass(frozen=True)
class Palette:
    """A complete set of surface, border and text colours."""

    key: str
    bg: str
    surface: str
    surface_alt: str
    elevated: str
    border: str
    border_strong: str
    text: str
    text_muted: str
    text_faint: str
    track: str


DARK = Palette(
    key="dark",
    bg="#0B1120",
    surface="#111A2C",
    surface_alt="#16213A",
    elevated="#1B2842",
    border="#1F2B44",
    border_strong="#2C3B59",
    text="#EAF0FA",
    text_muted="#93A3BC",
    text_faint="#5F708C",
    track="#1A2742",
)

LIGHT = Palette(
    key="light",
    bg="#F4F6FB",
    surface="#FFFFFF",
    surface_alt="#EEF2F9",
    elevated="#FFFFFF",
    border="#DFE6F1",
    border_strong="#C7D2E3",
    text="#0E1729",
    text_muted="#5A6B85",
    text_faint="#8A99B0",
    track="#E4EAF4",
)

PALETTES: dict[str, Palette] = {"dark": DARK, "light": LIGHT}

#: Accent name -> (primary, softer tint used for hover and glow).
ACCENTS: dict[str, tuple[str, str]] = {
    "aurora": ("#5B8CFF", "#8FB2FF"),
    "mint": ("#2ED3A5", "#7BE8C8"),
    "amber": ("#F5A524", "#FFC46B"),
    "rose": ("#FF6B8B", "#FF9CB1"),
    "violet": ("#A97BFF", "#C6A8FF"),
}

ACCENT_LABELS: dict[str, str] = {
    "aurora": "Aurora",
    "mint": "Mint",
    "amber": "Amber",
    "rose": "Rose",
    "violet": "Violet",
}


_QSS = Template(
    """
/* ---------- base ---------- */
QWidget {
    color: $text;
    font-family: "Inter", "Segoe UI", "Helvetica Neue", sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog, QWidget#Root { background: $bg; }
QWidget#Sidebar { background: $surface; border-right: 1px solid $border; }
QWidget#Header { background: transparent; }

QFrame#card {
    background: $surface;
    border: 1px solid $border;
    border-radius: 16px;
}
QFrame#cardAlt {
    background: $surface_alt;
    border: 1px solid $border;
    border-radius: 14px;
}
QFrame#separator { background: $border; border: none; max-height: 1px; min-height: 1px; }

/* ---------- typography ---------- */
QLabel { background: transparent; }
QLabel#h1 { font-size: 26px; font-weight: 700; }
QLabel#h2 { font-size: 18px; font-weight: 600; }
QLabel#h3 { font-size: 15px; font-weight: 600; }
QLabel#muted { color: $text_muted; }
QLabel#faint { color: $text_faint; font-size: 11px; }
QLabel#accent { color: $accent; }
QLabel#danger { color: $danger; }
QLabel#mono { font-family: "JetBrains Mono", "Consolas", "Menlo", monospace; }
QLabel#bigTime {
    font-family: "JetBrains Mono", "Consolas", "Menlo", monospace;
    font-size: 64px;
    font-weight: 600;
    letter-spacing: 2px;
}
QLabel#timerTime {
    font-family: "JetBrains Mono", "Consolas", "Menlo", monospace;
    font-size: 48px;
    font-weight: 600;
}

/* ---------- buttons ---------- */
QPushButton {
    background: $surface_alt;
    color: $text;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 8px 16px;
    font-weight: 600;
}
QPushButton:hover { background: $elevated; border-color: $border_strong; }
QPushButton:pressed { background: $border; }
QPushButton:disabled { color: $text_faint; background: $surface_alt; border-color: $border; }

QPushButton#primary { background: $accent; color: #08101F; border: 1px solid $accent; }
QPushButton#primary:hover { background: $accent_soft; border-color: $accent_soft; }
QPushButton#primary:disabled { background: $track; color: $text_faint; border-color: $border; }

QPushButton#ghost {
    background: transparent;
    border: 1px solid transparent;
    color: $text_muted;
    font-weight: 500;
}
QPushButton#ghost:hover { background: $surface_alt; color: $text; }

QPushButton#danger {
    background: transparent;
    border: 1px solid $border;
    color: $danger;
}
QPushButton#danger:hover { background: rgba(255, 107, 129, 0.12); border-color: $danger; }

QPushButton#chip {
    background: transparent;
    border: 1px solid $border;
    border-radius: 15px;
    padding: 6px 14px;
    color: $text_muted;
    font-weight: 600;
}
QPushButton#chip:hover { border-color: $border_strong; color: $text; }
QPushButton#chip:checked {
    background: rgba($accent_rgb, 0.16);
    border-color: $accent;
    color: $accent;
}

QPushButton#nav {
    background: transparent;
    border: none;
    border-radius: 10px;
    padding: 10px 12px;
    text-align: left;
    color: $text_muted;
    font-weight: 600;
}
QPushButton#nav:hover { background: $surface_alt; color: $text; }
QPushButton#nav:checked { background: rgba($accent_rgb, 0.14); color: $accent; }

QPushButton#icon {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 4px;
    color: $text_muted;
}
QPushButton#icon:hover { background: $surface_alt; color: $text; border-color: $border; }

/* ---------- inputs ---------- */
QLineEdit, QSpinBox, QDoubleSpinBox, QTimeEdit, QComboBox {
    background: $surface_alt;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 8px 12px;
    color: $text;
    selection-background-color: $accent;
    selection-color: #08101F;
}
QLineEdit:focus, QSpinBox:focus, QTimeEdit:focus, QComboBox:focus { border-color: $accent; }
QLineEdit::placeholder { color: $text_faint; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: $surface;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 4px;
    selection-background-color: rgba($accent_rgb, 0.18);
    selection-color: $text;
    outline: none;
}
QSpinBox::up-button, QSpinBox::down-button,
QTimeEdit::up-button, QTimeEdit::down-button { width: 16px; background: transparent; border: none; }

QCheckBox { color: $text_muted; spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px;
    border-radius: 5px;
    border: 1px solid $border_strong;
    background: $surface_alt;
}
QCheckBox::indicator:checked { background: $accent; border-color: $accent; }

/* ---------- scroll areas ---------- */
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical {
    background: $border_strong;
    min-height: 30px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover { background: $text_faint; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: $border_strong; min-width: 30px; border-radius: 5px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* ---------- tables ---------- */
QTableWidget {
    background: $surface;
    alternate-background-color: $surface_alt;
    border: 1px solid $border;
    border-radius: 12px;
    gridline-color: transparent;
    selection-background-color: rgba($accent_rgb, 0.16);
    selection-color: $text;
}
QTableWidget::item { padding: 6px 8px; border: none; }
QHeaderView::section {
    background: $surface_alt;
    color: $text_muted;
    border: none;
    border-bottom: 1px solid $border;
    padding: 8px;
    font-weight: 600;
    font-size: 11px;
}
QTableCornerButton::section { background: $surface_alt; border: none; }

/* ---------- misc ---------- */
QToolTip {
    background: $elevated;
    color: $text;
    border: 1px solid $border_strong;
    border-radius: 6px;
    padding: 6px 8px;
}
QMenu {
    background: $surface;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 6px;
}
QMenu::item { padding: 7px 22px 7px 14px; border-radius: 6px; }
QMenu::item:selected { background: rgba($accent_rgb, 0.16); color: $text; }
QMessageBox { background: $surface; }
"""
)


class ThemeManager(QObject):
    """Owns the active palette and republishes the application stylesheet."""

    theme_changed = Signal()

    def __init__(self, settings: Settings, app: QApplication | None = None) -> None:
        super().__init__(app)
        self._settings = settings
        self._app = app or QApplication.instance()
        settings.changed.connect(self._on_setting_changed)

    # ---------------------------------------------------------------- properties
    @property
    def palette(self) -> Palette:
        return PALETTES.get(str(self._settings.get("theme", "dark")), DARK)

    @property
    def is_dark(self) -> bool:
        return self.palette.key == "dark"

    @property
    def accent_key(self) -> str:
        key = str(self._settings.get("accent", "aurora"))
        return key if key in ACCENTS else "aurora"

    @property
    def accent(self) -> str:
        return ACCENTS[self.accent_key][0]

    @property
    def accent_soft(self) -> str:
        return ACCENTS[self.accent_key][1]

    @property
    def animations_enabled(self) -> bool:
        return bool(self._settings.get("animations", True))

    # ------------------------------------------------------------------ helpers
    def color(self, token: str) -> QColor:
        """Return a palette colour by attribute name (``text``, ``surface`` ...)."""
        return QColor(getattr(self.palette, token, self.palette.text))

    def accent_color(self, alpha: int = 255) -> QColor:
        colour = QColor(self.accent)
        colour.setAlpha(alpha)
        return colour

    # ------------------------------------------------------------------- wiring
    def _on_setting_changed(self, key: str, _value: object) -> None:
        if key in {"theme", "accent", "animations"}:
            self.apply()

    def apply(self) -> None:
        """Regenerate and install the stylesheet, then notify the views."""
        if self._app is None:
            return
        self._app.setStyleSheet(self.stylesheet())
        self.theme_changed.emit()

    def stylesheet(self) -> str:
        palette = self.palette
        accent = QColor(self.accent)
        return _QSS.substitute(
            bg=palette.bg,
            surface=palette.surface,
            surface_alt=palette.surface_alt,
            elevated=palette.elevated,
            border=palette.border,
            border_strong=palette.border_strong,
            text=palette.text,
            text_muted=palette.text_muted,
            text_faint=palette.text_faint,
            track=palette.track,
            accent=self.accent,
            accent_soft=self.accent_soft,
            accent_rgb=f"{accent.red()}, {accent.green()}, {accent.blue()}",
            danger="#FF6B81",
        )