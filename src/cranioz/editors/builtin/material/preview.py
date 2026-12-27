"""Visual preview for renderer-independent material values."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QMenu, QSizePolicy, QWidget

from cranioz.domain.material.definition import VisualProperties
from cranioz.ui.menus.base.definition import MenuItemDef, MenuItemKind
from cranioz.ui.menus.base.presentation import QtMenuPresenter
from cranioz.ui.menus.base.registry import MenuRegistry
from cranioz.ui.menus.preview_material.actions import (
    PreviewMaterialMenuActionProvider,
)
from cranioz.ui.menus.preview_material.definition import (
    PREVIEW_MATERIAL_MENU,
    PREVIEW_MATERIAL_MENU_ID,
)
from cranioz.ui.menus.preview_material.types import (
    PreviewBackground,
    PreviewShape,
)

if TYPE_CHECKING:
    from cranioz.infrastructure.i18n.translation_service import TranslationService
    from cranioz.ui.icons.provider import IconProvider
    from cranioz.ui.theme.service import ThemeService

_FRAME_RADIUS = 6.0
_SHAPE_MARGIN = 24.0
_CHECKER_SIZE = 12
_SHADOW_ALPHA = 70
_BACKGROUND_COLORS: dict[PreviewBackground, tuple[str, str | None]] = {
    PreviewBackground.WHITE: ("#FFFFFF", None),
    PreviewBackground.BLACK: ("#000000", None),
    PreviewBackground.GRAY: ("#808080", None),
    PreviewBackground.CHECKERBOARD: ("#E6E6E6", "#BFBFBF"),
    PreviewBackground.CHECKERBOARD_BLACK: ("#FFFFFF", "#333333"),
}


@dataclass(frozen=True)
class _BackgroundPalette:
    primary: QColor
    alternate: QColor | None
    foreground: QColor
    outline: QColor
    shadow: QColor


@dataclass(frozen=True)
class _MaterialPalette:
    highlight: QColor
    base: QColor
    shadow: QColor
    roughness: float
    reflectivity: float


def _clamp_unit(value: float) -> float:
    return max(0.0, min(1.0, value))


def _reflectivity_amount(reflectivity: float) -> float:
    """Convert normalized reflectivity to a [-1, 1] presentation offset.

    Values below 0.5 reduce the specular highlight, values above 0.5 increase
    it. Zero is neutral: 0.5 leaves the existing highlight calculation untouched.
    """
    return (reflectivity - 0.5) * 2.0


def _relative_luminance(color: QColor) -> float:
    def linearize(channel: float) -> float:
        if channel <= 0.04045:
            return channel / 12.92
        return math.pow((channel + 0.055) / 1.055, 2.4)

    return (
        0.2126 * linearize(color.redF())
        + 0.7152 * linearize(color.greenF())
        + 0.0722 * linearize(color.blueF())
    )


def _contrast_ratio(first: QColor, second: QColor) -> float:
    first_luminance = _relative_luminance(first)
    second_luminance = _relative_luminance(second)
    lighter = max(first_luminance, second_luminance)
    darker = min(first_luminance, second_luminance)
    return (lighter + 0.05) / (darker + 0.05)


def _mix_colors(first: QColor, second: QColor, amount: float) -> QColor:
    amount = _clamp_unit(amount)
    return QColor.fromRgbF(
        first.redF() + (second.redF() - first.redF()) * amount,
        first.greenF() + (second.greenF() - first.greenF()) * amount,
        first.blueF() + (second.blueF() - first.blueF()) * amount,
    )


def _background_palette(background: PreviewBackground) -> _BackgroundPalette:
    primary_hex, alternate_hex = _BACKGROUND_COLORS[background]
    primary = QColor(primary_hex)
    alternate = QColor(alternate_hex) if alternate_hex is not None else None
    dark = QColor("#111111")
    light = QColor("#F5F5F5")
    foreground = (
        dark if _contrast_ratio(primary, dark) >= _contrast_ratio(primary, light) else light
    )
    outline = QColor(foreground)
    outline.setAlpha(175)
    shadow = QColor(0, 0, 0, _SHADOW_ALPHA)
    return _BackgroundPalette(
        primary=primary,
        alternate=alternate,
        foreground=foreground,
        outline=outline,
        shadow=shadow,
    )


def _material_palette(properties: VisualProperties) -> _MaterialPalette:
    roughness = _clamp_unit(properties.roughness)
    metallic = _clamp_unit(properties.metallic)
    reflectivity = _clamp_unit(properties.reflectivity)
    base = QColor.fromRgbF(*properties.base_color)
    highlight_amount = _clamp_unit(
        0.18 + (1.0 - roughness) * 0.52 + metallic * 0.12 + _reflectivity_amount(reflectivity)
    )
    shadow_amount = _clamp_unit(0.30 + roughness * 0.25 + metallic * 0.10)
    return _MaterialPalette(
        highlight=_mix_colors(base, QColor(255, 255, 255), highlight_amount),
        base=base,
        shadow=_mix_colors(base, QColor(0, 0, 0), shadow_amount),
        roughness=roughness,
        reflectivity=reflectivity,
    )


class MaterialPreviewWidget(QWidget):
    """Paint a standardized material sample from renderer-independent values."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        theme_service: ThemeService | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("material_editor.preview.canvas")
        self.setMinimumHeight(160)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._theme_service = theme_service
        self._properties: VisualProperties | None = None
        self._placeholder = ""
        self._shape = PreviewShape.SPHERE
        self._background = PreviewBackground.GRAY
        self._menu_presenter: QtMenuPresenter | None = None

        hint = self._tr(
            "preview.context_menu_hint",
            "Right-click to change the preview shape or background.",
        )
        self.setToolTip(hint)
        self.setAccessibleDescription(hint)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu_requested)
        self._context_menu = self._create_context_menu()

    @property
    def properties(self) -> VisualProperties | None:
        """Return the visual properties currently represented by the preview."""
        return self._properties

    @property
    def context_menu(self) -> QMenu:
        """Return the presentation menu opened by right-clicking the preview."""
        return self._context_menu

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

    def preview_shape(self) -> PreviewShape:
        """Return the geometry used to present the material sample."""
        return self._shape

    def set_preview_shape(self, shape: PreviewShape) -> None:
        """Change preview geometry without affecting material properties."""
        if shape is self._shape:
            return
        self._shape = shape
        self.update()

    def preview_background(self) -> PreviewBackground:
        """Return the backdrop used behind the material sample."""
        return self._background

    def set_preview_background(self, background: PreviewBackground) -> None:
        """Change the preview backdrop without affecting material properties."""
        if background is self._background:
            return
        self._background = background
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(320, 168)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            frame = QRectF(self.rect().adjusted(1, 1, -1, -1))
            if frame.width() <= 0.0 or frame.height() <= 0.0:
                return

            background = _background_palette(self._background)
            self._paint_background(painter, frame, background)

            properties = self._properties
            if properties is None:
                self._paint_placeholder(painter, frame, background)
            else:
                opacity = _clamp_unit(properties.opacity)
                side = max(
                    0.0,
                    min(frame.width(), frame.height()) - _SHAPE_MARGIN,
                )
                if opacity > 0.0 and side > 0.0:
                    center = frame.center()
                    shape_rect = QRectF(
                        center.x() - side / 2.0,
                        center.y() - side / 2.0,
                        side,
                        side,
                    )
                    painter.save()
                    try:
                        painter.setOpacity(opacity)
                        self._draw_shape(
                            painter,
                            shape_rect,
                            _material_palette(properties),
                            background,
                        )
                    finally:
                        painter.restore()

            self._paint_frame(painter, frame, background)
        finally:
            painter.end()

    def _paint_background(
        self,
        painter: QPainter,
        frame: QRectF,
        background: _BackgroundPalette,
    ) -> None:
        clip = QPainterPath()
        clip.addRoundedRect(frame, _FRAME_RADIUS, _FRAME_RADIUS)
        painter.save()
        try:
            painter.setClipPath(clip)
            painter.fillRect(frame, background.primary)
            alternate = background.alternate
            if alternate is not None:
                painter.setPen(Qt.PenStyle.NoPen)
                left = int(frame.left())
                top = int(frame.top())
                right = int(frame.right()) + 1
                bottom = int(frame.bottom()) + 1
                row = 0
                y = top
                while y < bottom:
                    x = left + (_CHECKER_SIZE if row % 2 else 0)
                    while x < right:
                        painter.fillRect(
                            QRectF(x, y, _CHECKER_SIZE, _CHECKER_SIZE),
                            alternate,
                        )
                        x += _CHECKER_SIZE * 2
                    y += _CHECKER_SIZE
                    row += 1
        finally:
            painter.restore()

    def _paint_placeholder(
        self,
        painter: QPainter,
        frame: QRectF,
        background: _BackgroundPalette,
    ) -> None:
        if not self._placeholder:
            return
        painter.save()
        try:
            painter.setPen(background.foreground)
            painter.drawText(
                frame.toRect().adjusted(8, 8, -8, -8),
                int(Qt.AlignmentFlag.AlignCenter) | int(Qt.TextFlag.TextWordWrap),
                self._placeholder,
            )
        finally:
            painter.restore()

    @staticmethod
    def _paint_frame(
        painter: QPainter,
        frame: QRectF,
        background: _BackgroundPalette,
    ) -> None:
        painter.save()
        try:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(background.outline, 1.0))
            painter.drawRoundedRect(frame, _FRAME_RADIUS, _FRAME_RADIUS)
        finally:
            painter.restore()

    def _draw_shape(
        self,
        painter: QPainter,
        rect: QRectF,
        material: _MaterialPalette,
        background: _BackgroundPalette,
    ) -> None:
        if self._shape is PreviewShape.CUBE:
            self._draw_cube(painter, rect, material, background)
        elif self._shape is PreviewShape.CYLINDER:
            self._draw_cylinder(painter, rect, material, background)
        else:
            self._draw_sphere(painter, rect, material, background)

    @staticmethod
    def _draw_ground_shadow(
        painter: QPainter,
        rect: QRectF,
        background: _BackgroundPalette,
    ) -> None:
        painter.save()
        try:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(background.shadow)
            painter.drawEllipse(rect)
        finally:
            painter.restore()

    def _draw_sphere(
        self,
        painter: QPainter,
        rect: QRectF,
        material: _MaterialPalette,
        background: _BackgroundPalette,
    ) -> None:
        width = rect.width()
        height = rect.height()
        shadow_rect = QRectF(
            rect.left() + width * 0.16,
            rect.top() + height * 0.86,
            width * 0.68,
            height * 0.12,
        )
        self._draw_ground_shadow(painter, shadow_rect, background)

        center = rect.center()
        focal = QPointF(
            rect.left() + width * 0.32,
            rect.top() + height * 0.26,
        )
        focal_distance = math.hypot(
            focal.x() - center.x(),
            focal.y() - center.y(),
        )
        radius = max(1.0, width / 2.0 + focal_distance)
        gradient = QRadialGradient(center, radius, focal)
        gradient.setColorAt(0.0, material.highlight)
        gradient.setColorAt(
            min(0.9, 0.28 + material.roughness * 0.24),
            material.base,
        )
        gradient.setColorAt(1.0, material.shadow)

        painter.save()
        try:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(gradient)
            painter.drawEllipse(rect)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(background.outline, 1.0))
            painter.drawEllipse(rect)
        finally:
            painter.restore()

    def _draw_cube(
        self,
        painter: QPainter,
        rect: QRectF,
        material: _MaterialPalette,
        background: _BackgroundPalette,
    ) -> None:
        width = rect.width()
        height = rect.height()
        left = rect.left()
        top = rect.top()
        shadow_rect = QRectF(
            left + width * 0.10,
            top + height * 0.82,
            width * 0.80,
            height * 0.14,
        )
        self._draw_ground_shadow(painter, shadow_rect, background)

        top_back = QPointF(left + width * 0.50, top + height * 0.05)
        right_top = QPointF(left + width * 0.93, top + height * 0.25)
        front_top = QPointF(left + width * 0.50, top + height * 0.45)
        left_top = QPointF(left + width * 0.07, top + height * 0.25)
        left_bottom = QPointF(left + width * 0.07, top + height * 0.74)
        front_bottom = QPointF(left + width * 0.50, top + height * 0.95)
        right_bottom = QPointF(left + width * 0.93, top + height * 0.74)

        top_gradient = QLinearGradient(top_back, front_top)
        top_gradient.setColorAt(0.0, material.highlight)
        top_gradient.setColorAt(1.0, material.base)

        left_gradient = QLinearGradient(left_top, left_bottom)
        left_gradient.setColorAt(0.0, material.base)
        left_gradient.setColorAt(
            1.0,
            _mix_colors(material.base, material.shadow, 0.45),
        )

        right_gradient = QLinearGradient(front_top, right_bottom)
        right_gradient.setColorAt(
            0.0,
            _mix_colors(material.base, material.shadow, 0.65),
        )
        right_gradient.setColorAt(1.0, material.shadow)

        pen = QPen(background.outline, 1.0)
        painter.save()
        try:
            painter.setPen(pen)
            painter.setBrush(top_gradient)
            painter.drawPolygon(QPolygonF([left_top, top_back, right_top, front_top]))
            painter.setBrush(left_gradient)
            painter.drawPolygon(QPolygonF([left_top, front_top, front_bottom, left_bottom]))
            painter.setBrush(right_gradient)
            painter.drawPolygon(QPolygonF([front_top, right_top, right_bottom, front_bottom]))
        finally:
            painter.restore()

    def _draw_cylinder(
        self,
        painter: QPainter,
        rect: QRectF,
        material: _MaterialPalette,
        background: _BackgroundPalette,
    ) -> None:
        width = rect.width()
        height = rect.height()
        left = rect.left()
        top = rect.top()
        shadow_rect = QRectF(
            left + width * 0.12,
            top + height * 0.82,
            width * 0.76,
            height * 0.14,
        )
        self._draw_ground_shadow(painter, shadow_rect, background)

        ellipse_width = width * 0.78
        ellipse_height = height * 0.22
        ellipse_left = left + (width - ellipse_width) / 2.0
        top_ellipse = QRectF(
            ellipse_left,
            top + height * 0.06,
            ellipse_width,
            ellipse_height,
        )
        bottom_ellipse = QRectF(
            ellipse_left,
            top + height * 0.70,
            ellipse_width,
            ellipse_height,
        )
        body_rect = QRectF(
            ellipse_left,
            top_ellipse.center().y(),
            ellipse_width,
            bottom_ellipse.center().y() - top_ellipse.center().y(),
        )

        body_gradient = QLinearGradient(body_rect.topLeft(), body_rect.topRight())
        peak = 0.24 + material.roughness * 0.10
        body_gradient.setColorAt(0.0, material.shadow)
        body_gradient.setColorAt(peak, material.highlight)
        body_gradient.setColorAt(min(0.9, peak + 0.26), material.base)
        body_gradient.setColorAt(1.0, material.shadow)

        top_gradient = QLinearGradient(
            top_ellipse.topLeft(),
            top_ellipse.bottomLeft(),
        )
        top_gradient.setColorAt(0.0, material.highlight)
        top_gradient.setColorAt(1.0, material.base)

        outline_pen = QPen(background.outline, 1.0)
        painter.save()
        try:
            # The lower half of the bottom ellipse remains visible below the body.
            painter.setPen(outline_pen)
            painter.setBrush(material.shadow)
            painter.drawEllipse(bottom_ellipse)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(body_gradient)
            painter.drawRect(body_rect)

            painter.setPen(outline_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawLine(body_rect.topLeft(), body_rect.bottomLeft())
            painter.drawLine(body_rect.topRight(), body_rect.bottomRight())

            painter.setBrush(top_gradient)
            painter.drawEllipse(top_ellipse)
        finally:
            painter.restore()

    def _create_context_menu(self) -> QMenu:
        provider = PreviewMaterialMenuActionProvider(self)
        if self._theme_service is not None and self._icon_provider is not None:
            registry = MenuRegistry()
            registry.register_menu(PREVIEW_MATERIAL_MENU)
            presenter = QtMenuPresenter(
                registry=registry,
                theme_service=self._theme_service,
                icon_provider=self._icon_provider,
                action_provider=provider,
                translation_service=self._translation_service,
            )
            self._menu_presenter = presenter
            return presenter.create_menu(PREVIEW_MATERIAL_MENU_ID, parent=self)
        return self._create_native_context_menu(provider)

    def _create_native_context_menu(
        self,
        provider: PreviewMaterialMenuActionProvider,
    ) -> QMenu:
        menu = QMenu(self)
        menu.setObjectName(f"menu.{PREVIEW_MATERIAL_MENU_ID}")
        self._populate_native_menu(menu, PREVIEW_MATERIAL_MENU.items, provider)
        return menu

    def _populate_native_menu(
        self,
        menu: QMenu,
        items: tuple[MenuItemDef, ...],
        provider: PreviewMaterialMenuActionProvider,
    ) -> None:
        bindings: list[tuple[QAction, str]] = []
        groups: dict[str, QActionGroup] = {}
        for item in sorted(items, key=lambda entry: entry.order):
            if item.kind is MenuItemKind.SUBMENU:
                submenu = QMenu(menu)
                submenu.setObjectName(f"menu.inline.{item.id}")
                submenu.setTitle(self._menu_label(item))
                menu.addMenu(submenu)
                submenu.menuAction().setObjectName(f"menu.item.{item.id}")
                self._populate_native_menu(submenu, item.children, provider)
                continue
            if item.kind is MenuItemKind.SEPARATOR:
                menu.addSeparator()
                continue
            action_id = item.action_id
            if action_id is None:
                continue
            action = QAction(self._menu_label(item), menu)
            action.setObjectName(f"menu.item.{item.id}")
            action.setData(action_id)
            if item.kind in (MenuItemKind.RADIO, MenuItemKind.CHECKABLE):
                action.setCheckable(True)
            if item.kind is MenuItemKind.RADIO and item.radio_group is not None:
                group = groups.get(item.radio_group)
                if group is None:
                    group = QActionGroup(menu)
                    group.setExclusive(True)
                    groups[item.radio_group] = group
                group.addAction(action)
            action.triggered.connect(
                lambda _checked=False, selected=action_id: provider.invoke(selected)
            )
            menu.addAction(action)
            bindings.append((action, action_id))

        self._refresh_native_menu(bindings, provider)
        if bindings:
            menu.aboutToShow.connect(
                lambda refs=bindings: self._refresh_native_menu(refs, provider)
            )

    @staticmethod
    def _refresh_native_menu(
        bindings: list[tuple[QAction, str]],
        provider: PreviewMaterialMenuActionProvider,
    ) -> None:
        for action, action_id in bindings:
            state = provider.state(action_id)
            action.setChecked(state.checked)
            action.setEnabled(state.enabled)
            action.setVisible(state.visible)

    def _menu_label(self, item: MenuItemDef) -> str:
        if self._translation_service is None:
            return item.label_source
        return self._translation_service.tr(item.label_key, item.label_source)

    def _on_context_menu_requested(self, position: QPoint) -> None:
        menu = self._context_menu
        if self._menu_presenter is not None:
            self._menu_presenter.refresh(menu)
        local_position = position
        if local_position.x() < 0 or local_position.y() < 0:
            local_position = self.rect().center()
        menu.popup(self.mapToGlobal(local_position))

    def _tr(self, key: str, source: str) -> str:
        if self._translation_service is None:
            return source
        return self._translation_service.tr(f"material_editor.{key}", source)
