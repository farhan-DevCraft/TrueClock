"""The analog clock face, painted from scratch with QPainter.

Everything is drawn at the widget's current size, so the dial stays sharp on any
display and at any scale factor. The second hand can sweep continuously
(60 distinct positions per second) or tick once per second, and it carries a
soft accent glow that ties the face to the active theme.
"""

from __future__ import annotations

import math
from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QSizePolicy, QWidget

from app.config import Settings
from app.theme import ThemeManager


class AnalogClock(QWidget):
    """A themed, smoothly animated analog clock."""

    def __init__(self, settings: Settings, theme: ThemeManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._theme = theme
        self._now = datetime.now()

        self.setMinimumSize(240, 240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        theme.theme_changed.connect(self.update)
        settings.changed.connect(self._on_setting_changed)

    # ------------------------------------------------------------------ external
    def set_time(self, moment: datetime) -> None:
        # With a ticking hand there is nothing to redraw between whole seconds,
        # so skip the repaint entirely and keep idle CPU use near zero.
        smooth = bool(self._settings.get("smooth_second_hand", True))
        unchanged = not smooth and self._now.second == moment.second
        self._now = moment
        if not unchanged:
            self.update()

    def _on_setting_changed(self, key: str, _value: object) -> None:
        if key in {"smooth_second_hand", "time_format"}:
            self.update()

    # -------------------------------------------------------------------- paint
    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        palette = self._theme.palette
        side = min(self.width(), self.height()) - 12
        if side <= 40:
            return

        painter.translate(self.width() / 2, self.height() / 2)
        radius = side / 2
        dial_rect = QRectF(-radius, -radius, side, side)

        # --- dial background -------------------------------------------------
        gradient = QRadialGradient(QPointF(0, -radius * 0.35), radius * 1.55)
        gradient.setColorAt(0.0, QColor(palette.surface_alt))
        gradient.setColorAt(1.0, QColor(palette.surface))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(dial_rect)

        # Outer bezel
        bezel = QPen(QColor(palette.border_strong))
        bezel.setWidthF(max(1.0, side * 0.004))
        painter.setPen(bezel)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(dial_rect.adjusted(0.5, 0.5, -0.5, -0.5))

        # Inner hairline for depth
        painter.setPen(QPen(QColor(palette.border), max(1.0, side * 0.0015)))
        painter.drawEllipse(dial_rect.adjusted(side * 0.045, side * 0.045, -side * 0.045, -side * 0.045))

        # --- ticks ------------------------------------------------------------
        for tick in range(60):
            angle = math.radians(tick * 6 - 90)
            is_hour = tick % 5 == 0
            outer = radius * 0.905
            inner = radius * (0.845 if is_hour else 0.868)

            pen = QPen(QColor(palette.text if is_hour else palette.text_faint))
            pen.setWidthF(max(1.4, side * (0.007 if is_hour else 0.003)))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(
                QPointF(math.cos(angle) * inner, math.sin(angle) * inner),
                QPointF(math.cos(angle) * outer, math.sin(angle) * outer),
            )

        # --- numerals ---------------------------------------------------------
        numeral_font = QFont("Inter")
        numeral_font.setPixelSize(max(10, int(side * 0.062)))
        numeral_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(numeral_font)
        painter.setPen(QColor(palette.text_muted))

        numeral_radius = radius * 0.735
        for hour in range(1, 13):
            angle = math.radians(hour * 30 - 90)
            centre = QPointF(math.cos(angle) * numeral_radius, math.sin(angle) * numeral_radius)
            box = QRectF(centre.x() - side * 0.06, centre.y() - side * 0.045, side * 0.12, side * 0.09)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, str(hour))

        # --- hands ------------------------------------------------------------
        seconds = self._now.second + (self._now.microsecond / 1_000_000)
        if not bool(self._settings.get("smooth_second_hand", True)):
            seconds = float(self._now.second)
        minutes = self._now.minute + seconds / 60
        hours = (self._now.hour % 12) + minutes / 60

        self._draw_hand(painter, hours * 30, radius * 0.50, side * 0.020, palette.text)
        self._draw_hand(painter, minutes * 6, radius * 0.72, side * 0.014, palette.text)

        # Second hand with glow
        second_angle = seconds * 6
        glow_pen = QPen(self._theme.accent_color(60))
        glow_pen.setWidthF(max(4.0, side * 0.014))
        glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(glow_pen)
        painter.drawLine(self._point(second_angle, -radius * 0.14), self._point(second_angle, radius * 0.80))

        second_pen = QPen(QColor(self._theme.accent))
        second_pen.setWidthF(max(1.6, side * 0.006))
        second_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(second_pen)
        painter.drawLine(self._point(second_angle, -radius * 0.14), self._point(second_angle, radius * 0.80))

        # --- centre cap -------------------------------------------------------
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self._theme.accent))
        painter.drawEllipse(QPointF(0, 0), side * 0.021, side * 0.021)
        painter.setBrush(QColor(palette.surface))
        painter.drawEllipse(QPointF(0, 0), side * 0.009, side * 0.009)

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _point(angle_degrees: float, distance: float) -> QPointF:
        angle = math.radians(angle_degrees - 90)
        return QPointF(math.cos(angle) * distance, math.sin(angle) * distance)

    def _draw_hand(
        self,
        painter: QPainter,
        angle_degrees: float,
        length: float,
        width: float,
        colour: str,
    ) -> None:
        pen = QPen(QColor(colour))
        pen.setWidthF(max(2.0, width))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(self._point(angle_degrees, -length * 0.12), self._point(angle_degrees, length))