"""Reusable presentation components painted with QPainter.

These widgets carry no business state. They read colours from the theme and
values from whatever the parent pushes into them, which keeps the views thin and
makes the visual language consistent across pages.
"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.theme import ThemeManager


class Card(QFrame):
    """A surface panel with a rounded border and a ready-to-use body layout."""

    def __init__(self, parent: QWidget | None = None, padding: int = 20, spacing: int = 12) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self._body = QVBoxLayout(self)
        self._body.setContentsMargins(padding, padding, padding, padding)
        self._body.setSpacing(spacing)

    def body(self) -> QVBoxLayout:
        return self._body

    def add(self, widget: QWidget) -> QWidget:
        self._body.addWidget(widget)
        return widget


class SectionHeader(QWidget):
    """A title with an optional supporting line and a trailing widget slot."""

    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        text_column = QVBoxLayout()
        text_column.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("h2")
        text_column.addWidget(self.title_label)

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("muted")
        self.subtitle_label.setVisible(bool(subtitle))
        text_column.addWidget(self.subtitle_label)

        row.addLayout(text_column)
        row.addStretch(1)
        self._slot = QHBoxLayout()
        self._slot.setSpacing(8)
        row.addLayout(self._slot)

    def add_action(self, widget: QWidget) -> QWidget:
        self._slot.addWidget(widget)
        return widget

    def set_subtitle(self, text: str) -> None:
        self.subtitle_label.setText(text)
        self.subtitle_label.setVisible(bool(text))


class Chip(QPushButton):
    """A small checkable pill, used for presets and weekday pickers."""

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setObjectName("chip")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class IconButton(QPushButton):
    def __init__(self, text: str, tooltip: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setObjectName("icon")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(32, 32)
        if tooltip:
            self.setToolTip(tooltip)


class Divider(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("separator")
        self.setFixedHeight(1)


class ToggleSwitch(QAbstractButton):
    """An animated iOS-style switch."""

    def __init__(self, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(46, 26)
        self._offset = 0.0

        self._animation = QVariantAnimation(self)
        self._animation.setDuration(170)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._on_animated)

        self.toggled.connect(self._animate)
        theme.theme_changed.connect(self.update)

    def _animate(self, checked: bool) -> None:
        if not self._theme.animations_enabled:
            self._offset = 1.0 if checked else 0.0
            self.update()
            return
        self._animation.stop()
        self._animation.setStartValue(self._offset)
        self._animation.setEndValue(1.0 if checked else 0.0)
        self._animation.start()

    def _on_animated(self, value: object) -> None:
        self._offset = float(value)
        self.update()

    def set_checked_silently(self, checked: bool) -> None:
        self.blockSignals(True)
        self.setChecked(checked)
        self.blockSignals(False)
        self._offset = 1.0 if checked else 0.0
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self._theme.palette

        track = QRectF(1, 1, self.width() - 2, self.height() - 2)
        radius = track.height() / 2

        off_colour = QColor(palette.track)
        on_colour = QColor(self._theme.accent)
        colour = QColor(
            int(off_colour.red() + (on_colour.red() - off_colour.red()) * self._offset),
            int(off_colour.green() + (on_colour.green() - off_colour.green()) * self._offset),
            int(off_colour.blue() + (on_colour.blue() - off_colour.blue()) * self._offset),
        )

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawRoundedRect(track, radius, radius)

        knob_diameter = track.height() - 6
        knob_x = 3 + self._offset * (track.width() - knob_diameter - 6)
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(QRectF(knob_x, 4, knob_diameter, knob_diameter))


class RingProgress(QWidget):
    """A circular progress indicator with a centred caption."""

    def __init__(self, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme = theme
        self._value = 0.0
        self._caption = "00:00"
        self._sub_caption = ""
        self.setMinimumSize(260, 260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        theme.theme_changed.connect(self.update)

    def set_value(self, value: float, caption: str | None = None, sub_caption: str | None = None) -> None:
        self._value = min(1.0, max(0.0, float(value)))
        if caption is not None:
            self._caption = caption
        if sub_caption is not None:
            self._sub_caption = sub_caption
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(300, 300)

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self._theme.palette

        side = min(self.width(), self.height()) - 24
        rect = QRectF(
            (self.width() - side) / 2,
            (self.height() - side) / 2,
            side,
            side,
        )

        thickness = max(10.0, side * 0.045)

        # Track
        track_pen = QPen(QColor(palette.track))
        track_pen.setWidthF(thickness)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect.adjusted(thickness / 2, thickness / 2, -thickness / 2, -thickness / 2))

        # Progress arc with a soft outer glow
        if self._value > 0:
            arc_rect = rect.adjusted(thickness / 2, thickness / 2, -thickness / 2, -thickness / 2)
            span = -int(360 * 16 * self._value)

            glow = QPen(self._theme.accent_color(70))
            glow.setWidthF(thickness * 1.9)
            glow.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(glow)
            painter.drawArc(arc_rect, 90 * 16, span)

            accent_pen = QPen(QColor(self._theme.accent))
            accent_pen.setWidthF(thickness)
            accent_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(accent_pen)
            painter.drawArc(arc_rect, 90 * 16, span)

        # Caption
        painter.setPen(QColor(palette.text))
        caption_font = QFont("JetBrains Mono")
        caption_font.setPixelSize(max(22, int(side * 0.14)))
        caption_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(caption_font)
        caption_rect = QRectF(0, self.height() / 2 - side * 0.14, self.width(), side * 0.2)
        painter.drawText(caption_rect, Qt.AlignmentFlag.AlignCenter, self._caption)

        if self._sub_caption:
            painter.setPen(QColor(palette.text_muted))
            sub_font = QFont("Inter")
            sub_font.setPixelSize(max(11, int(side * 0.045)))
            painter.setFont(sub_font)
            sub_rect = QRectF(0, self.height() / 2 + side * 0.06, self.width(), side * 0.1)
            painter.drawText(sub_rect, Qt.AlignmentFlag.AlignCenter, self._sub_caption)


class EmptyState(QWidget):
    """A calm placeholder shown when a collection has no entries yet."""

    def __init__(self, title: str, hint: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)

        glyph = QLabel("+")
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        glyph.setFixedSize(44, 44)
        glyph.setStyleSheet(
            "border: 1px dashed rgba(140,160,190,0.45); border-radius: 22px; font-size: 20px;"
        )
        glyph_container = QWidget()
        glyph_row = QHBoxLayout(glyph_container)
        glyph_row.setContentsMargins(0, 0, 0, 6)
        glyph_row.addStretch(1)
        glyph_row.addWidget(glyph)
        glyph_row.addStretch(1)

        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setObjectName("h3")

        hint_label = QLabel(hint)
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint_label.setObjectName("muted")
        hint_label.setWordWrap(True)

        layout.addWidget(glyph_container)
        layout.addWidget(title_label)
        layout.addWidget(hint_label)


class StatPill(QWidget):
    """A compact ``label / value`` pair used in headers."""

    def __init__(self, label: str, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme = theme
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 7, 12, 7)
        row.setSpacing(8)

        self._dot = QLabel()
        self._dot.setFixedSize(7, 7)
        self._caption = QLabel(label)
        self._caption.setObjectName("muted")
        self._value = QLabel("--")
        self._value.setObjectName("mono")

        row.addWidget(self._dot)
        row.addWidget(self._caption)
        row.addWidget(self._value)
        self._refresh()

    def set_value(self, text: str) -> None:
        self._value.setText(text)

    def _refresh(self) -> None:
        self._dot.setStyleSheet(
            f"background: {self._theme.accent}; border-radius: 3px;"
        )