"""Renderer-independent visual preview for the Material Editor."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPalette, QRadialGradient
from PySide6.QtWidgets import QSizePolicy, QWidget

from cranioz.domain.material.definition import VisualProperties


class MaterialPreviewWidget(QWidget):
    """Paint a standardized material sample from renderer-independent values."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("material_editor.preview.canvas")
        self.setMinimumHeight(124)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._properties: VisualProperties | None = None
        self._placeholder = ""

    @property
    def properties(self) -> VisualProperties | None:
        """Return the visual properties currently represented by the preview."""
        return self._properties

    def set_properties(self, properties: VisualProperties | None) -> None:
        """Set the visual properties to preview."""
        if properties == self._properties:
            return
        self._properties = properties
        self.update()

    def set_placeholder(self, text: str) -> None:
        """Set the message shown when no material is selected."""
        if text == self._placeholder:
            return
        self._placeholder = text
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(240, 132)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        palette = self.palette()
        frame = self.rect().adjusted(1, 1, -1, -1)
        painter.fillRect(frame, palette.color(QPalette.ColorRole.Base))
        painter.setPen(palette.color(QPalette.ColorRole.Mid))
        painter.drawRoundedRect(frame, 6, 6)

        properties = self._properties
        if properties is None:
            painter.setPen(palette.color(QPalette.ColorRole.Text))
            painter.drawText(
                frame.adjusted(8, 8, -8, -8),
                int(Qt.AlignmentFlag.AlignCenter) | int(Qt.TextFlag.TextWordWrap),
                self._placeholder,
            )
            painter.end()
            return

        side = max(0.0, min(frame.width(), frame.height()) - 24.0)
        if side > 0.0:
            center = QPointF(frame.center())
            sphere = QRectF(
                center.x() - side / 2.0,
                center.y() - side / 2.0,
                side,
                side,
            )

            painter.setPen(Qt.PenStyle.NoPen)
            shadow = QColor(palette.color(QPalette.ColorRole.Shadow))
            shadow.setAlpha(70)
            painter.setBrush(shadow)
            painter.drawEllipse(sphere.translated(0.0, 5.0))

            base = QColor.fromRgbF(*properties.base_color)
            highlight_strength = 150 + int((1.0 - properties.roughness) * 70)
            highlight_strength += int(properties.metallic * 20)
            highlight = base.lighter(min(255, highlight_strength))
            shadow_color = base.darker(170 + int(properties.roughness * 40))

            focal = QPointF(
                sphere.left() + sphere.width() * 0.32,
                sphere.top() + sphere.height() * 0.26,
            )
            gradient = QRadialGradient(center, side * 0.58, focal)
            gradient.setColorAt(0.0, highlight)
            gradient.setColorAt(0.32 + properties.roughness * 0.18, base)
            gradient.setColorAt(1.0, shadow_color)

            painter.setOpacity(max(0.0, min(1.0, properties.opacity)))
            painter.setBrush(gradient)
            painter.drawEllipse(sphere)

            painter.setOpacity(1.0)
            outline = palette.color(QPalette.ColorRole.Mid)
            outline.setAlpha(150)
            painter.setPen(outline)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(sphere)

        painter.end()
