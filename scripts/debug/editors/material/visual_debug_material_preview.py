"""Visual debugging script: MaterialPreviewWidget.

Launches a standalone window that exercises the material preview widget:

- Two interactive previews: one using the shared Qt menu presenter (theme and
  icon services injected) and one using the native fallback context menu.
- Controls for material presets, base color, opacity, roughness, metallic, and
  the empty placeholder state.
- A gallery rendering every PreviewShape x PreviewBackground combination.

Right-click either interactive preview to change its shape or background and
confirm that the material properties remain unchanged.

Usage:

    uv run python scripts/debug/editors/material/visual_debug_material_preview.py

This script is a visual debugging aid only. It does not replace automated
tests or clinical validation (AGENTS.md section 8).
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.configuration import ConfigurationContext, ConfigurationManager
from cranioz.domain.material.definition import VisualProperties
from cranioz.editors.builtin.material.preview import MaterialPreviewWidget
from cranioz.infrastructure.configuration import InMemoryConfigurationStoreProvider
from cranioz.infrastructure.i18n.translation_service import IdentityTranslationService
from cranioz.settings.preferences import builtin_setting_definitions
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.svg import SvgIconProvider, default_svg_icons_root
from cranioz.ui.icons.unicode import UnicodeIconProvider
from cranioz.ui.menus.preview_material.types import PreviewBackground, PreviewShape
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.widgets.sliders import ColorControl

_PRESETS: tuple[tuple[str, VisualProperties], ...] = (
    (
        "Titanium (metallic)",
        VisualProperties(
            base_color=(0.56, 0.57, 0.58),
            opacity=1.0,
            roughness=0.35,
            metallic=0.85,
        ),
    ),
    (
        "PEEK polymer (semi-transparent)",
        VisualProperties(
            base_color=(0.78, 0.69, 0.52),
            opacity=0.9,
            roughness=0.7,
            metallic=0.0,
        ),
    ),
    (
        "Ceramic (smooth)",
        VisualProperties(
            base_color=(0.93, 0.92, 0.88),
            opacity=1.0,
            roughness=0.15,
            metallic=0.0,
        ),
    ),
    (
        "Rough red",
        VisualProperties(
            base_color=(0.85, 0.15, 0.12),
            opacity=1.0,
            roughness=0.95,
            metallic=0.0,
        ),
    ),
    (
        "Transparent (opacity 0)",
        VisualProperties(
            base_color=(0.9, 0.2, 0.2),
            opacity=0.0,
            roughness=0.2,
            metallic=0.2,
        ),
    ),
)


class _NullEventPublisher:
    def publish(self, event: object) -> None:
        del event


def _build_theme_service() -> ThemeService:
    manager = ConfigurationManager(
        store_provider=InMemoryConfigurationStoreProvider(),
        event_publisher=_NullEventPublisher(),
    )
    for definition in builtin_setting_definitions():
        manager.register_definition(definition)
    return ThemeService(
        configuration_manager=manager,
        configuration_context=ConfigurationContext(application_id="cranioz"),
    )


def _build_icon_provider(theme_service: ThemeService) -> IconProvider:
    return SvgIconProvider(
        theme_service=theme_service,
        icons_root=default_svg_icons_root(),
        fallback_provider=UnicodeIconProvider(theme_service=theme_service),
    )


class _MaterialControls(QGroupBox):
    """Controls that edit the sample VisualProperties and placeholder state."""

    changed = Signal()

    def __init__(self) -> None:
        super().__init__("Material properties (presentation state is preserved)")

        grid = QGridLayout(self)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(6)

        self._preset_combo = QComboBox()
        for name, _properties in _PRESETS:
            self._preset_combo.addItem(name)
        self._preset_combo.setMinimumWidth(240)
        grid.addWidget(QLabel("Preset"), 0, 0)
        grid.addWidget(self._preset_combo, 0, 1)

        self._color_control = ColorControl(color=_PRESETS[0][1].base_color)
        self._color_control.setObjectName("debug.material_preview.base_color")
        grid.addWidget(QLabel("Base color"), 1, 0, 1, 3)
        grid.addWidget(self._color_control, 2, 0, 1, 3)

        self._opacity_slider = self._add_slider_row(
            grid, 3, "Opacity", round(_PRESETS[0][1].opacity * 100)
        )
        self._roughness_slider = self._add_slider_row(
            grid, 4, "Roughness", round(_PRESETS[0][1].roughness * 100)
        )
        self._metallic_slider = self._add_slider_row(
            grid, 5, "Metallic", round(_PRESETS[0][1].metallic * 100)
        )

        self._placeholder_checkbox = QCheckBox("No material selected (show placeholder)")
        grid.addWidget(self._placeholder_checkbox, 6, 0, 1, 5)

        self._preset_combo.currentIndexChanged.connect(self._apply_preset)
        self._color_control.color_changed.connect(self.changed.emit)
        self._placeholder_checkbox.toggled.connect(self.changed.emit)

    def _add_slider_row(self, grid: QGridLayout, row: int, label: str, value: int) -> QSlider:
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 100)
        slider.setValue(value)
        slider.setMinimumWidth(200)
        readout = QLabel(f"{value}%")
        readout.setMinimumWidth(44)
        slider.valueChanged.connect(lambda current, lbl=readout: lbl.setText(f"{current}%"))
        slider.valueChanged.connect(self.changed.emit)
        grid.addWidget(QLabel(label), row, 0)
        grid.addWidget(slider, row, 1)
        grid.addWidget(readout, row, 2)
        return slider

    def properties(self) -> VisualProperties:
        return VisualProperties(
            base_color=self._color_control.color,
            opacity=self._opacity_slider.value() / 100.0,
            roughness=self._roughness_slider.value() / 100.0,
            metallic=self._metallic_slider.value() / 100.0,
        )

    def is_placeholder(self) -> bool:
        return self._placeholder_checkbox.isChecked()

    def _apply_preset(self, index: int) -> None:
        _name, properties = _PRESETS[index]
        self._color_control.set_color(properties.base_color)
        self._opacity_slider.setValue(round(properties.opacity * 100))
        self._roughness_slider.setValue(round(properties.roughness * 100))
        self._metallic_slider.setValue(round(properties.metallic * 100))
        self.changed.emit()


class _DebugWindow(QMainWindow):
    """Main window with typed references to the previews under inspection."""

    material_previews: tuple[MaterialPreviewWidget, ...]
    gallery_previews: list[tuple[PreviewShape, PreviewBackground, MaterialPreviewWidget]]
    status_timer: QTimer


def _preview_state_text(preview: MaterialPreviewWidget) -> str:
    shape = preview.preview_shape().value
    background = preview.preview_background().value
    properties = preview.properties
    if properties is None:
        material = "placeholder (no material)"
    else:
        red, green, blue = properties.base_color
        material = (
            f"rgb=({red:.2f}, {green:.2f}, {blue:.2f}) "
            f"opacity={properties.opacity:.2f} "
            f"roughness={properties.roughness:.2f} "
            f"metallic={properties.metallic:.2f}"
        )
    return f"shape={shape} | background={background} | {material}"


def _build_interactive_group(
    themed_preview: MaterialPreviewWidget,
    fallback_preview: MaterialPreviewWidget,
    status_labels: dict[MaterialPreviewWidget, QLabel],
) -> QGroupBox:
    group = QGroupBox(
        "Interactive previews — right-click each canvas to change shape or background"
    )
    layout = QHBoxLayout(group)
    layout.setSpacing(16)

    for title, preview in (
        ("Shared Qt menu presenter (theme + icon services)", themed_preview),
        ("Native fallback menu (no theme/icon services)", fallback_preview),
    ):
        column = QVBoxLayout()
        heading = QLabel(title)
        heading.setStyleSheet("font-weight: 600;")
        hint = QLabel("Right-click the preview canvas to open its context menu.")
        hint.setWordWrap(True)
        status = status_labels[preview]
        status.setWordWrap(True)
        column.addWidget(heading)
        column.addWidget(preview)
        column.addWidget(hint)
        column.addWidget(status)
        column.addStretch(1)
        container = QWidget()
        container.setLayout(column)
        layout.addWidget(container, 1)
    return group


def _build_gallery(
    translation_service: IdentityTranslationService,
) -> tuple[QGroupBox, list[tuple[PreviewShape, PreviewBackground, MaterialPreviewWidget]]]:
    gallery: list[tuple[PreviewShape, PreviewBackground, MaterialPreviewWidget]] = []
    box = QGroupBox("Gallery — every PreviewShape x PreviewBackground combination")
    box_layout = QVBoxLayout(box)
    grid = QGridLayout()
    grid.setHorizontalSpacing(8)
    grid.setVerticalSpacing(8)

    for column_index, background in enumerate(PreviewBackground, start=1):
        header = QLabel(background.value.capitalize())
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(header, 0, column_index)

    for row_index, shape in enumerate(PreviewShape, start=1):
        row_header = QLabel(shape.value.capitalize())
        row_header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(row_header, row_index, 0)
        for column_index, background in enumerate(PreviewBackground, start=1):
            preview = MaterialPreviewWidget(translation_service=translation_service)
            preview.setObjectName(f"debug.material_preview.{shape.value}.{background.value}")
            preview.set_preview_shape(shape)
            preview.set_preview_background(background)
            preview.setFixedSize(260, 160)
            gallery.append((shape, background, preview))
            grid.addWidget(preview, row_index, column_index)

    container = QWidget()
    container.setLayout(grid)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(container)
    box_layout.addWidget(scroll)
    return box, gallery


def _build_window() -> _DebugWindow:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    del app

    translation_service = IdentityTranslationService()
    theme_service = _build_theme_service()
    icon_provider = _build_icon_provider(theme_service)

    themed_preview = MaterialPreviewWidget(
        translation_service=translation_service,
        theme_service=theme_service,
        icon_provider=icon_provider,
    )
    themed_preview.setAccessibleName("Themed preview")
    themed_preview.set_placeholder("No material selected.")

    fallback_preview = MaterialPreviewWidget(translation_service=translation_service)
    fallback_preview.setAccessibleName("Fallback preview")
    fallback_preview.set_placeholder("No material selected.")

    previews = (themed_preview, fallback_preview)
    status_labels: dict[MaterialPreviewWidget, QLabel] = {preview: QLabel() for preview in previews}

    window = _DebugWindow()
    window.setWindowTitle("CranioZ — Material Preview Debug")
    window.resize(1280, 920)

    root = QWidget(window)
    root_layout = QVBoxLayout(root)
    root_layout.setContentsMargins(12, 12, 12, 12)
    root_layout.setSpacing(10)

    controls = _MaterialControls()
    interactive = _build_interactive_group(themed_preview, fallback_preview, status_labels)
    gallery_box, gallery = _build_gallery(translation_service)

    root_layout.addWidget(controls)
    root_layout.addWidget(interactive)
    root_layout.addWidget(gallery_box, 1)
    window.setCentralWidget(root)

    def apply_properties() -> None:
        properties = controls.properties()
        placeholder = controls.is_placeholder()
        for preview in previews:
            preview.set_properties(None if placeholder else properties)
        for _shape, _background, gallery_preview in gallery:
            gallery_preview.set_properties(properties)

    def refresh_status() -> None:
        for preview in previews:
            status_labels[preview].setText(_preview_state_text(preview))

    controls.changed.connect(apply_properties)

    timer = QTimer(window)
    timer.timeout.connect(refresh_status)
    timer.start(150)

    apply_properties()
    refresh_status()

    window.material_previews = previews
    window.gallery_previews = gallery
    window.status_timer = timer
    return window


def main() -> int:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    window = _build_window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
