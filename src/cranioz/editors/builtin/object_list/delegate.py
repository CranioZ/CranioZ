"""Paint compact read-only object property values in the tree."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QWidget,
)

from cranioz.editors.builtin.object_list.model import (
    _COLOR_COLUMN,
    _COLOR_ROLE,
    _LOCK_COLUMN,
    _OPACITY_COLUMN,
    _OPACITY_ROLE,
    _TAGS_COLUMN,
    _TAGS_ROLE,
    _VISIBILITY_COLUMN,
)
from cranioz.ui.theme.service import ThemeService


class ObjectPropertyDelegate(QStyledItemDelegate):
    """Paint compact read-only object property values in the tree."""

    def __init__(
        self,
        *,
        theme_service: ThemeService | None,
        parent: QWidget,
    ) -> None:
        super().__init__(parent)
        self._theme_service = theme_service
        self._parent = parent

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        column = index.column()
        if column not in (
            _VISIBILITY_COLUMN,
            _COLOR_COLUMN,
            _LOCK_COLUMN,
            _OPACITY_COLUMN,
            _TAGS_COLUMN,
        ):
            super().paint(painter, option, index)
            return

        self._paint_cell_background(painter, option, index)
        if column in (_VISIBILITY_COLUMN, _LOCK_COLUMN):
            self._paint_icon(painter, option, index)
        elif column == _COLOR_COLUMN:
            self._paint_color(painter, option, index)
        elif column == _OPACITY_COLUMN:
            self._paint_opacity(painter, option, index)
        else:
            self._paint_tags(painter, option, index)

    def _paint_cell_background(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        cell_option = QStyleOptionViewItem(option)
        self.initStyleOption(cell_option, index)
        cell_option.text = ""
        cell_option.icon = QIcon()
        widget = cell_option.widget
        style = widget.style() if widget is not None else QApplication.style()
        style.drawControl(
            QStyle.ControlElement.CE_ItemViewItem,
            cell_option,
            painter,
            widget,
        )

    @staticmethod
    def _paint_icon(
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if not isinstance(icon, QIcon):
            return
        size = min(16, option.rect.width() - 4, option.rect.height() - 4)
        if size <= 0:
            return
        center = option.rect.center()
        target = QRectF(
            center.x() - size / 2,
            center.y() - size / 2,
            size,
            size,
        )
        icon.paint(painter, target.toRect(), Qt.AlignmentFlag.AlignCenter)

    def _paint_color(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        color = QColor(index.data(_COLOR_ROLE))
        if not color.isValid():
            return

        size = min(16, option.rect.width() - 4, option.rect.height() - 4)
        if size <= 0:
            return
        center = option.rect.center()
        swatch = QRectF(
            center.x() - size / 2,
            center.y() - size / 2,
            size,
            size,
        )
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(self._theme_color("border_default", QPalette.ColorRole.Mid))
        painter.setBrush(color)
        painter.drawRoundedRect(swatch, 2, 2)
        painter.restore()

    def _paint_opacity(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        value = index.data(_OPACITY_ROLE)
        try:
            opacity = min(1.0, max(0.0, float(value)))
        except (TypeError, ValueError):
            return

        groove = QRectF(
            option.rect.left() + 5,
            option.rect.center().y() - 1,
            max(1, option.rect.width() - 10),
            2,
        )
        active_width = groove.width() * opacity
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._theme_color("border_default", QPalette.ColorRole.Mid))
        painter.drawRoundedRect(groove, 1, 1)
        painter.setBrush(self._theme_color("interactive_default", QPalette.ColorRole.Highlight))
        painter.drawRoundedRect(
            QRectF(groove.left(), groove.top(), active_width, groove.height()),
            1,
            1,
        )
        handle_size = 8
        painter.setBrush(self._theme_color("text_primary", QPalette.ColorRole.Text))
        painter.drawEllipse(
            QRectF(
                groove.left() + active_width - handle_size / 2,
                groove.center().y() - handle_size / 2,
                handle_size,
                handle_size,
            )
        )
        painter.restore()

    def _paint_tags(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        raw_tags = index.data(_TAGS_ROLE)
        tags = tuple(raw_tags) if isinstance(raw_tags, (list, tuple)) else ()
        if not tags:
            self._paint_text(painter, option, index)
            return

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        font_metrics = QFontMetrics(option.font)
        chip_height = min(18, option.rect.height() - 6)
        x = option.rect.left() + 4
        right = option.rect.right() - 4
        for tag in tags:
            remaining = right - x
            if remaining < 16:
                break
            text = font_metrics.elidedText(str(tag), Qt.TextElideMode.ElideRight, remaining - 10)
            chip_width = min(remaining, font_metrics.horizontalAdvance(text) + 10)
            chip = QRectF(
                x,
                option.rect.center().y() - chip_height / 2,
                chip_width,
                chip_height,
            )
            painter.setPen(self._theme_color("border_default", QPalette.ColorRole.Mid))
            painter.setBrush(
                self._theme_color("background_input", QPalette.ColorRole.AlternateBase)
            )
            painter.drawRoundedRect(chip, 3, 3)
            painter.setPen(self._text_color(option))
            painter.drawText(chip, Qt.AlignmentFlag.AlignCenter, text)
            x += chip_width + 4
        painter.restore()

    def _paint_text(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: Any,
    ) -> None:
        painter.save()
        painter.setPen(self._text_color(option))
        painter.drawText(
            option.rect.adjusted(4, 0, -4, 0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            str(index.data(Qt.ItemDataRole.DisplayRole) or ""),
        )
        painter.restore()

    def _text_color(self, option: QStyleOptionViewItem) -> QColor:
        if option.state & QStyle.StateFlag.State_Selected:
            return option.palette.color(QPalette.ColorRole.HighlightedText)
        return self._theme_color("text_secondary", QPalette.ColorRole.Text)

    def _theme_color(self, token: str, fallback: QPalette.ColorRole) -> QColor:
        if self._theme_service is not None:
            return QColor(self._theme_service.color(token))
        return self._parent.palette().color(fallback)
