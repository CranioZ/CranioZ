"""Material Definition inspector for the Material Editor."""

from __future__ import annotations

from math import isfinite
from typing import Any

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    MechanicalProperties,
    VisualProperties,
)
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.sections import CollapsibleSection
from cranioz.ui.widgets.sliders import ColorControl


class _OpacitySlider(QSlider):
    """Horizontal opacity slider with a checkerboard preview track.

    The groove background is a three-row checkerboard. A gradient of the
    material base color is layered over it from transparent at 0% (left) to
    opaque at 100% (right), so the track previews how opacity reveals the
    backdrop.
    """

    _GROOVE_HEIGHT = 18.0
    _HANDLE_DIAMETER = 16.0
    _CHECKER_ROWS = 3
    _CHECKER_LIGHT = QColor(198, 198, 198)
    _CHECKER_DARK = QColor(128, 128, 128)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        preview_color: tuple[float, float, float] = (0.8, 0.8, 0.8),
    ) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._preview_color = QColor()
        self._set_color(preview_color)
        self.setFixedHeight(28)
        self.setMinimumWidth(80)

    @property
    def preview_color(self) -> tuple[float, float, float]:
        """Return the base color used by the opacity gradient preview."""
        color = self._preview_color
        return (color.redF(), color.greenF(), color.blueF())

    def set_preview_color(self, color: tuple[float, float, float]) -> None:
        """Set the base color used by the opacity gradient preview."""
        if not self._set_color(color):
            return
        self.update()

    def _set_color(self, color: tuple[float, float, float]) -> bool:
        red, green, blue = (max(0.0, min(1.0, float(channel))) for channel in color)
        candidate = QColor.fromRgbF(red, green, blue)
        if candidate == self._preview_color:
            return False
        self._preview_color = candidate
        return True

    def _groove_rect(self) -> QRectF:
        half_handle = self._HANDLE_DIAMETER / 2.0
        left = half_handle
        right = self.width() - half_handle
        top = (self.height() - self._GROOVE_HEIGHT) / 2.0
        return QRectF(left, top, max(0.0, right - left), self._GROOVE_HEIGHT)

    def _handle_center_x(self) -> float:
        groove = self._groove_rect()
        span = self.maximum() - self.minimum()
        ratio = 0.0 if span <= 0 else (self.sliderPosition() - self.minimum()) / span
        ratio = max(0.0, min(1.0, ratio))
        return groove.left() + ratio * groove.width()

    def _value_at(self, x: float) -> int:
        groove = self._groove_rect()
        if groove.width() <= 0.0:
            return self.minimum()
        ratio = max(0.0, min(1.0, (x - groove.left()) / groove.width()))
        return round(self.minimum() + ratio * (self.maximum() - self.minimum()))

    def _paint_checkerboard(self, painter: QPainter, groove: QRectF) -> None:
        painter.fillRect(groove, self._CHECKER_LIGHT)
        cell = groove.height() / self._CHECKER_ROWS
        rows = range(self._CHECKER_ROWS)
        x = groove.left()
        column = 0
        while x < groove.right():
            width = min(cell, groove.right() - x)
            for row in rows:
                if (column + row) % 2 == 1:
                    painter.fillRect(
                        QRectF(x, groove.top() + row * cell, width, cell),
                        self._CHECKER_DARK,
                    )
            x += cell
            column += 1

    def _paint_gradient(self, painter: QPainter, groove: QRectF) -> None:
        gradient = QLinearGradient(groove.left(), 0.0, groove.right(), 0.0)
        transparent = QColor(self._preview_color)
        transparent.setAlpha(0)
        opaque = QColor(self._preview_color)
        opaque.setAlpha(255)
        gradient.setColorAt(0.0, transparent)
        gradient.setColorAt(1.0, opaque)
        painter.fillRect(groove, gradient)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            groove = self._groove_rect()
            if groove.width() <= 0.0 or groove.height() <= 0.0:
                return

            radius = groove.height() / 2.0
            path = QPainterPath()
            path.addRoundedRect(groove, radius, radius)

            painter.save()
            painter.setClipPath(path)
            if not self.isEnabled():
                painter.setOpacity(0.55)
            self._paint_checkerboard(painter, groove)
            self._paint_gradient(painter, groove)
            painter.restore()

            border = QColor(0, 0, 0, 90 if self.isEnabled() else 45)
            painter.setPen(QPen(border, 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

            half_handle = self._HANDLE_DIAMETER / 2.0
            handle = QRectF(
                self._handle_center_x() - half_handle,
                self.height() / 2.0 - half_handle,
                self._HANDLE_DIAMETER,
                self._HANDLE_DIAMETER,
            )
            if self.isEnabled():
                fill = QColor(248, 248, 248)
                outline = QColor(24, 24, 24, 210)
            else:
                fill = QColor(190, 190, 190)
                outline = QColor(110, 110, 110, 160)
            painter.setPen(QPen(outline, 1.5))
            painter.setBrush(fill)
            painter.drawEllipse(handle)
            if self.hasFocus():
                focus = QColor(self.palette().highlight().color())
                focus.setAlpha(200)
                painter.setPen(QPen(focus, 1.0))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(handle.adjusted(-2.0, -2.0, 2.0, 2.0))
        finally:
            painter.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self.setSliderDown(True)
            self.setValue(self._value_at(event.position().x()))
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.isSliderDown() and self.isEnabled():
            self.setValue(self._value_at(event.position().x()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.isSliderDown():
            self.setValue(self._value_at(event.position().x()))
            self.setSliderDown(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(180, 28)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(80, 28)


class _NormalizedValueControl(QWidget):
    """Edit a normalized unit value while presenting it on a 0-100 scale."""

    value_changed = Signal(float)

    _SLIDER_RANGE = 1000
    _PERCENT_SCALE = 100.0

    def __init__(
        self,
        *,
        object_name: str,
        accessible_name: str,
        suffix: str = "",
        slider: QSlider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(f"{object_name}.control")
        self.setAccessibleName(accessible_name)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._slider = slider if slider is not None else QSlider(
            Qt.Orientation.Horizontal,
            self,
        )
        self._slider.setParent(self)
        self._slider.setObjectName(f"{object_name}.slider")
        self._slider.setAccessibleName(accessible_name)
        self._slider.setRange(0, self._SLIDER_RANGE)
        self._slider.setSingleStep(1)
        self._slider.setPageStep(100)

        self._spin = QDoubleSpinBox(self)
        self._spin.setObjectName(object_name)
        self._spin.setAccessibleName(accessible_name)
        self._spin.setRange(0.0, self._PERCENT_SCALE)
        self._spin.setDecimals(2)
        self._spin.setSingleStep(0.1)
        self._spin.setSuffix(suffix)
        self._spin.setMinimumWidth(82)

        layout.addWidget(self._slider, 1)
        layout.addWidget(self._spin)

        self._slider.valueChanged.connect(self._on_slider_changed)
        self._spin.valueChanged.connect(self._on_spin_changed)

    def normalized_value(self) -> float:
        """Return the current UI value converted to the domain representation."""
        return self._spin.value() / self._PERCENT_SCALE

    def set_normalized_value(self, value: float) -> None:
        """Set a domain value without emitting ``value_changed``."""
        percent = max(0.0, min(self._PERCENT_SCALE, value * self._PERCENT_SCALE))
        slider_value = round(value * self._SLIDER_RANGE)
        self._slider.blockSignals(True)
        self._spin.blockSignals(True)
        try:
            self._spin.setValue(percent)
            self._slider.setValue(max(0, min(self._SLIDER_RANGE, slider_value)))
        finally:
            self._slider.blockSignals(False)
            self._spin.blockSignals(False)

    def set_preview_color(self, color: tuple[float, float, float]) -> None:
        """Update any slider-level preview color without changing the value."""
        if isinstance(self._slider, _OpacitySlider):
            self._slider.set_preview_color(color)

    def _on_slider_changed(self, value: int) -> None:
        percent = value * self._PERCENT_SCALE / self._SLIDER_RANGE
        self._spin.blockSignals(True)
        try:
            self._spin.setValue(percent)
        finally:
            self._spin.blockSignals(False)
        self.value_changed.emit(value / self._SLIDER_RANGE)

    def _on_spin_changed(self, value: float) -> None:
        slider_value = round(value * self._SLIDER_RANGE / self._PERCENT_SCALE)
        self._slider.blockSignals(True)
        try:
            self._slider.setValue(slider_value)
        finally:
            self._slider.blockSignals(False)
        self.value_changed.emit(value / self._PERCENT_SCALE)


class MaterialDefinitionInspector(QWidget):
    """Inspect and edit a selected or draft Material Definition."""

    dirty_changed = Signal(bool)
    preview_changed = Signal(object)

    def __init__(
        self,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        external_sections_host: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("material_editor.inspector")
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._external_sections_host = external_sections_host
        self._definition: MaterialDefinition | None = None
        self._is_new = False
        self._immutable = False
        self._loading = False
        self._dirty = False
        self._baseline_snapshot: tuple[object, ...] = ()
        self._base_color: tuple[float, float, float] = (0.8, 0.8, 0.8)
        self._edited_visual_fields: set[str] = set()
        self._section_entries: tuple[tuple[str, CollapsibleSection], ...] = ()
        self._build_ui()

    # ----- UI construction ------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        self._empty_label = QLabel(
            self._tr("inspector.empty", "Select or create a material."),
            self,
        )
        self._empty_label.setObjectName("material_editor.inspector.empty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setWordWrap(True)
        root.addWidget(self._empty_label, 1)

        self._editor_container = QWidget(self)
        self._editor_container.setObjectName("material_editor.inspector.content")
        editor_layout = QVBoxLayout(self._editor_container)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.setSpacing(6)
        root.addWidget(self._editor_container, 1)

        self._build_form(editor_layout)
        self._connect_field_signals()

        self._editor_container.hide()
        self._empty_label.show()

    def _build_form(self, layout: QVBoxLayout) -> None:
        form_layout = QVBoxLayout()
        form_layout.setContentsMargins(0, 0, 6, 0)
        form_layout.setSpacing(8)

        self._sections_container = QWidget(self._editor_container)
        self._sections_container.setObjectName("material_editor.inspector.sections")
        self._sections_layout = QVBoxLayout(self._sections_container)
        self._sections_layout.setContentsMargins(0, 0, 0, 0)
        self._sections_layout.setSpacing(8)

        self._build_general_section()
        self._build_visual_section()
        self._build_mechanical_section()
        self._build_metadata_section()
        # Absorb the remaining inspector height below the sections so they
        # keep their natural heights instead of stretching vertically.
        self._sections_layout.addStretch(1)
        self._section_entries = (
            ("general", self._general_section),
            ("visual", self._visual_section),
            ("mechanical", self._mechanical_section),
            ("metadata", self._metadata_section),
        )
        if self._external_sections_host:
            for _, section in self._section_entries:
                self._sections_layout.removeWidget(section)
                section.hide()
        form_layout.addWidget(self._sections_container)
        layout.addLayout(form_layout)

    def _build_general_section(self) -> None:
        self._general_section, form = self._create_section(
            "general",
            self._tr("inspector.group.general", "General"),
        )
        self._id_field = self._line_edit("material_editor.inspector.field.id")
        self._id_field.setReadOnly(True)
        self._name_field = self._line_edit("material_editor.inspector.field.name")
        self._classification_field = self._line_edit(
            "material_editor.inspector.field.classification"
        )
        self._classification_field.setPlaceholderText(
            self._tr(
                "inspector.field.classification.placeholder",
                "Metallic > Titanium > Grade 5",
            )
        )
        self._description_field = QPlainTextEdit(self._general_section)
        self._description_field.setObjectName("material_editor.inspector.field.description")
        self._description_field.setMaximumHeight(68)
        self._origin_field = self._line_edit("material_editor.inspector.field.origin")
        self._origin_field.setReadOnly(True)
        self._version_label = QLabel(self._general_section)
        self._version_label.setObjectName("material_editor.inspector.field.version")

        form.addRow(self._tr("inspector.field.id", "Identifier"), self._id_field)
        form.addRow(self._tr("inspector.field.name", "Name"), self._name_field)
        form.addRow(
            self._tr("inspector.field.classification", "Classification"),
            self._classification_field,
        )
        form.addRow(
            self._tr("inspector.field.description", "Description"),
            self._description_field,
        )
        form.addRow(self._tr("inspector.field.origin", "Origin"), self._origin_field)
        form.addRow(self._tr("inspector.field.version", "Version"), self._version_label)
        self._sections_layout.addWidget(self._general_section)

    def _build_visual_section(self) -> None:
        self._visual_section, form = self._create_section(
            "visual",
            self._tr("inspector.group.visual", "Visual properties"),
            expanded=True,
        )
        self._color_control = ColorControl(
            self._visual_section,
            color=self._base_color,
        )
        self._color_control.setObjectName("material_editor.inspector.field.base_color")
        self._color_control.setAccessibleName(self._tr("inspector.field.base_color", "Base color"))
        self._color_control.color_changed.connect(self._on_color_changed)
        self._opacity_control = self._unit_control(
            "material_editor.inspector.field.opacity",
            self._tr("inspector.field.opacity", "Opacity"),
            suffix="%",
            slider=_OpacitySlider(),
        )
        self._roughness_control = self._unit_control(
            "material_editor.inspector.field.roughness",
            self._tr("inspector.field.roughness", "Roughness"),
        )
        self._metallic_control = self._unit_control(
            "material_editor.inspector.field.metallic",
            self._tr("inspector.field.metallic", "Metallic"),
        )
        self._reflectivity_control = self._unit_control(
            "material_editor.inspector.field.reflectivity",
            self._tr("inspector.field.reflectivity", "Reflectivity"),
        )

        form.addRow(
            self._tr("inspector.field.base_color", "Base color"),
            self._color_control,
        )
        form.addRow(
            self._tr("inspector.field.opacity", "Opacity"),
            self._opacity_control,
        )
        form.addRow(
            self._tr("inspector.field.roughness", "Roughness"),
            self._roughness_control,
        )
        form.addRow(
            self._tr("inspector.field.metallic", "Metallic"),
            self._metallic_control,
        )
        form.addRow(
            self._tr("inspector.field.reflectivity", "Reflectivity"),
            self._reflectivity_control,
        )
        self._sections_layout.addWidget(self._visual_section)

    def _build_mechanical_section(self) -> None:
        self._mechanical_section, form = self._create_section(
            "mechanical",
            self._tr("inspector.group.mechanical", "Mechanical properties"),
        )
        self._mechanical_enabled = QCheckBox(
            self._tr(
                "inspector.field.mechanical_enabled",
                "Include mechanical properties",
            ),
            self._mechanical_section,
        )
        self._mechanical_enabled.setObjectName(
            "material_editor.inspector.field.mechanical_enabled"
        )
        self._young_modulus_field = self._optional_line_edit(
            "material_editor.inspector.field.young_modulus",
            self._mechanical_section,
        )
        self._poisson_ratio_field = self._optional_line_edit(
            "material_editor.inspector.field.poisson_ratio",
            self._mechanical_section,
        )
        self._density_field = self._optional_line_edit(
            "material_editor.inspector.field.density",
            self._mechanical_section,
        )
        self._constitutive_model_field = self._optional_line_edit(
            "material_editor.inspector.field.constitutive_model",
            self._mechanical_section,
        )
        self._anisotropy_field = self._optional_line_edit(
            "material_editor.inspector.field.anisotropy",
            self._mechanical_section,
        )

        form.addRow(self._mechanical_enabled)
        form.addRow(
            self._tr("inspector.field.young_modulus", "Young's modulus (Pa)"),
            self._young_modulus_field,
        )
        form.addRow(
            self._tr("inspector.field.poisson_ratio", "Poisson's ratio"),
            self._poisson_ratio_field,
        )
        form.addRow(
            self._tr("inspector.field.density", "Density (kg/m³)"),
            self._density_field,
        )
        form.addRow(
            self._tr("inspector.field.constitutive_model", "Constitutive model"),
            self._constitutive_model_field,
        )
        form.addRow(
            self._tr("inspector.field.anisotropy", "Anisotropy"),
            self._anisotropy_field,
        )
        self._mechanical_fields = (
            self._young_modulus_field,
            self._poisson_ratio_field,
            self._density_field,
            self._constitutive_model_field,
            self._anisotropy_field,
        )
        self._set_mechanical_fields_enabled(False)
        self._sections_layout.addWidget(self._mechanical_section)

    def _build_metadata_section(self) -> None:
        self._metadata_section, form = self._create_section(
            "metadata",
            self._tr("inspector.group.metadata", "Metadata and provenance"),
        )
        self._manufacturer_field = self._optional_line_edit(
            "material_editor.inspector.field.manufacturer",
            self._metadata_section,
        )
        self._supplier_field = self._optional_line_edit(
            "material_editor.inspector.field.supplier",
            self._metadata_section,
        )
        self._standard_field = self._optional_line_edit(
            "material_editor.inspector.field.standard",
            self._metadata_section,
        )
        self._commercial_designation_field = self._optional_line_edit(
            "material_editor.inspector.field.commercial_designation",
            self._metadata_section,
        )
        self._source_reference_field = self._optional_line_edit(
            "material_editor.inspector.field.source_reference",
            self._metadata_section,
        )
        self._author_field = self._optional_line_edit(
            "material_editor.inspector.field.author",
            self._metadata_section,
        )
        self._notes_field = QPlainTextEdit(self._metadata_section)
        self._notes_field.setObjectName("material_editor.inspector.field.notes")
        self._notes_field.setMaximumHeight(68)
        self._notes_field.setPlaceholderText(
            self._tr("inspector.field.optional", "Optional")
        )
        self._derived_from_field = self._line_edit(
            "material_editor.inspector.field.derived_from"
        )
        self._derived_from_field.setReadOnly(True)

        form.addRow(
            self._tr("inspector.field.manufacturer", "Manufacturer"),
            self._manufacturer_field,
        )
        form.addRow(
            self._tr("inspector.field.supplier", "Supplier"),
            self._supplier_field,
        )
        form.addRow(
            self._tr("inspector.field.standard", "Material standard"),
            self._standard_field,
        )
        form.addRow(
            self._tr("inspector.field.commercial_designation", "Commercial designation"),
            self._commercial_designation_field,
        )
        form.addRow(
            self._tr("inspector.field.source_reference", "Source reference"),
            self._source_reference_field,
        )
        form.addRow(
            self._tr("inspector.field.author", "Author"),
            self._author_field,
        )
        form.addRow(
            self._tr("inspector.field.notes", "Notes"),
            self._notes_field,
        )
        form.addRow(
            self._tr("inspector.field.derived_from", "Derived from"),
            self._derived_from_field,
        )
        self._sections_layout.addWidget(self._metadata_section)

    def _connect_field_signals(self) -> None:
        for line_edit in (
            self._name_field,
            self._classification_field,
            self._young_modulus_field,
            self._poisson_ratio_field,
            self._density_field,
            self._constitutive_model_field,
            self._anisotropy_field,
            self._manufacturer_field,
            self._supplier_field,
            self._standard_field,
            self._commercial_designation_field,
            self._source_reference_field,
            self._author_field,
        ):
            line_edit.textChanged.connect(self._on_form_changed)
        for text_edit in (self._description_field, self._notes_field):
            text_edit.textChanged.connect(self._on_form_changed)
        self._opacity_control.value_changed.connect(self._on_opacity_changed)
        self._roughness_control.value_changed.connect(self._on_roughness_changed)
        self._metallic_control.value_changed.connect(self._on_metallic_changed)
        self._reflectivity_control.value_changed.connect(self._on_reflectivity_changed)
        self._mechanical_enabled.toggled.connect(self._on_mechanical_toggled)

    def _create_section(
        self,
        group_id: str,
        title: str,
        *,
        expanded: bool = False,
    ) -> tuple[CollapsibleSection, QFormLayout]:
        section = CollapsibleSection(
            title,
            expanded=expanded,
            icon_provider=self._icon_provider,
        )
        section.setObjectName(f"material_editor.inspector.group.{group_id}")

        body = QWidget(section)
        body.setObjectName(f"material_editor.inspector.section_body.{group_id}")
        form = QFormLayout(body)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        section.set_body_widget(body)
        return section, form

    def _line_edit(self, object_name: str) -> QLineEdit:
        widget = QLineEdit(self._editor_container)
        widget.setObjectName(object_name)
        return widget

    def _optional_line_edit(self, object_name: str, parent: QWidget) -> QLineEdit:
        widget = QLineEdit(parent)
        widget.setObjectName(object_name)
        widget.setPlaceholderText(self._tr("inspector.field.optional", "Optional"))
        return widget

    def _unit_control(
        self,
        object_name: str,
        accessible_name: str,
        *,
        suffix: str = "",
        slider: QSlider | None = None,
    ) -> _NormalizedValueControl:
        return _NormalizedValueControl(
            object_name=object_name,
            accessible_name=accessible_name,
            suffix=suffix,
            slider=slider,
            parent=self._editor_container,
        )

    def _set_mechanical_fields_enabled(self, enabled: bool) -> None:
        for field in self._mechanical_fields:
            field.setEnabled(enabled)

    def _set_sections_visible(self, visible: bool) -> None:
        for _, section in self._section_entries:
            section.setVisible(visible)

    def _set_sections_editable(self, editable: bool) -> None:
        for section in (
            self._general_section,
            self._visual_section,
            self._mechanical_section,
            self._metadata_section,
        ):
            body = section.body_widget
            if body is not None:
                body.setEnabled(editable)

    # ----- Public API -----------------------------------------------

    def sections(self) -> tuple[tuple[str, CollapsibleSection], ...]:
        """Return inspector sections paired with stable keys in default order."""
        return self._section_entries

    @property
    def definition(self) -> MaterialDefinition | None:
        """Return the definition or draft currently loaded in the inspector."""
        return self._definition

    @property
    def is_new(self) -> bool:
        """Return whether the inspector represents an unsaved new material."""
        return self._is_new

    @property
    def is_editable(self) -> bool:
        """Return whether the current definition can be modified."""
        return self._definition is not None and not self._immutable

    @property
    def has_unsaved_changes(self) -> bool:
        """Return whether selecting another definition would lose edits."""
        return self._definition is not None and (self._is_new or self._dirty)

    def set_definition(
        self,
        definition: MaterialDefinition | None,
        *,
        is_new: bool = False,
        immutable: bool | None = None,
    ) -> None:
        """Load a definition or new draft into the inspector."""
        self._loading = True
        try:
            self._definition = definition
            self._is_new = definition is not None and is_new
            self._immutable = (
                definition.is_builtin
                if definition is not None and immutable is None
                else bool(immutable)
            )
            self._edited_visual_fields.clear()
            if definition is None:
                self._editor_container.hide()
                self._set_sections_visible(False)
                self._empty_label.show()
                self.preview_changed.emit(None)
                self._dirty = False
                self._baseline_snapshot = ()
                return

            self._empty_label.hide()
            if not self._external_sections_host:
                self._editor_container.show()
            self._set_sections_visible(True)
            self._populate_fields(definition)
            editable = not self._immutable
            self._set_sections_editable(editable)
            self._update_preview()
        finally:
            self._loading = False

        self._baseline_snapshot = self._form_snapshot() if definition is not None else ()
        self._set_dirty(False, emit=False)

    def build_definition(self) -> MaterialDefinition:
        """Validate the form values and return an immutable definition object."""
        base = self._definition
        if base is None:
            raise ValueError(
                self._tr("validation.no_definition", "No material is selected.")
            )

        raw_name = self._name_field.text()
        name = base.name if raw_name == base.name else raw_name.strip()
        if not name.strip():
            raise ValueError(
                self._tr("validation.name_required", "Name is required.")
            )

        classification_text = self._classification_field.text().strip()
        if not classification_text:
            raise ValueError(
                self._tr(
                    "validation.classification_required",
                    "Classification is required.",
                )
            )
        if classification_text == str(base.classification):
            classification = base.classification
        else:
            parts = tuple(
                part.strip() for part in classification_text.split(">") if part.strip()
            )
            if not parts:
                raise ValueError(
                    self._tr(
                        "validation.classification_required",
                        "Classification is required.",
                    )
                )
            classification = MaterialClassification(parts)

        mechanical = (
            self._mechanical_from_fields()
            if self._mechanical_enabled.isChecked()
            else None
        )
        raw_description = self._description_field.toPlainText()
        description = (
            base.description
            if raw_description == base.description
            else raw_description.strip()
        )
        return MaterialDefinition(
            id=base.id,
            name=name,
            description=description,
            classification=classification,
            visual_properties=self._current_visual_properties(),
            mechanical_properties=mechanical,
            provenance=self._provenance_from_fields(base.provenance),
            version=base.version,
            revision=base.revision,
        )

    # ----- Data binding ---------------------------------------------

    def _populate_fields(self, definition: MaterialDefinition) -> None:
        self._set_text(self._id_field, definition.id)
        self._set_text(self._name_field, definition.name)
        self._set_text(self._classification_field, str(definition.classification))
        self._set_plain_text(self._description_field, definition.description)
        origin = definition.provenance.origin if definition.provenance else None
        self._set_text(self._origin_field, self._origin_label(origin))
        self._version_label.setText(
            self._tr(
                "inspector.version_value",
                "Version {version} · Revision {revision}",
                version=definition.version,
                revision=definition.revision,
            )
        )

        visual = definition.visual_properties
        self._base_color = visual.base_color
        self._color_control.set_color(visual.base_color)
        self._opacity_control.set_preview_color(visual.base_color)
        self._opacity_control.set_normalized_value(visual.opacity)
        self._roughness_control.set_normalized_value(visual.roughness)
        self._metallic_control.set_normalized_value(visual.metallic)
        self._reflectivity_control.set_normalized_value(visual.reflectivity)

        mechanical = definition.mechanical_properties or MechanicalProperties()
        self._mechanical_enabled.setChecked(
            definition.mechanical_properties is not None
        )
        self._set_text(
            self._young_modulus_field,
            self._format_optional_number(mechanical.young_modulus),
        )
        self._set_text(
            self._poisson_ratio_field,
            self._format_optional_number(mechanical.poisson_ratio),
        )
        self._set_text(
            self._density_field,
            self._format_optional_number(mechanical.density),
        )
        self._set_text(
            self._constitutive_model_field,
            mechanical.constitutive_model or "",
        )
        self._set_text(
            self._anisotropy_field,
            mechanical.anisotropy or "",
        )
        self._populate_metadata(definition.provenance)

    def _populate_metadata(self, provenance: MaterialProvenance | None) -> None:
        self._set_text(
            self._manufacturer_field,
            provenance.manufacturer if provenance else "",
        )
        self._set_text(
            self._supplier_field,
            provenance.supplier if provenance else "",
        )
        self._set_text(
            self._standard_field,
            provenance.material_standard if provenance else "",
        )
        self._set_text(
            self._commercial_designation_field,
            provenance.commercial_designation if provenance else "",
        )
        self._set_text(
            self._source_reference_field,
            provenance.source_reference if provenance else "",
        )
        self._set_text(
            self._author_field,
            provenance.author if provenance else "",
        )
        self._set_plain_text(
            self._notes_field,
            provenance.notes if provenance and provenance.notes else "",
        )
        self._set_text(
            self._derived_from_field,
            provenance.derived_from if provenance and provenance.derived_from else "",
        )

    def _current_visual_properties(self) -> VisualProperties:
        base = (
            self._definition.visual_properties
            if self._definition is not None
            else VisualProperties()
        )
        return VisualProperties(
            base_color=(
                self._base_color
                if "base_color" in self._edited_visual_fields
                else base.base_color
            ),
            opacity=(
                self._opacity_control.normalized_value()
                if "opacity" in self._edited_visual_fields
                else base.opacity
            ),
            roughness=(
                self._roughness_control.normalized_value()
                if "roughness" in self._edited_visual_fields
                else base.roughness
            ),
            metallic=(
                self._metallic_control.normalized_value()
                if "metallic" in self._edited_visual_fields
                else base.metallic
            ),
            reflectivity=(
                self._reflectivity_control.normalized_value()
                if "reflectivity" in self._edited_visual_fields
                else base.reflectivity
            ),
        )

    def _mechanical_from_fields(self) -> MechanicalProperties:
        young_modulus = self._parse_optional_number(
            self._young_modulus_field,
            self._tr("inspector.field.young_modulus", "Young's modulus (Pa)"),
        )
        if young_modulus is not None and young_modulus <= 0.0:
            raise ValueError(
                self._tr(
                    "validation.young_modulus_positive",
                    "Young's modulus must be greater than zero.",
                )
            )
        poisson_ratio = self._parse_optional_number(
            self._poisson_ratio_field,
            self._tr("inspector.field.poisson_ratio", "Poisson's ratio"),
        )
        if poisson_ratio is not None and not -1.0 <= poisson_ratio <= 0.5:
            raise ValueError(
                self._tr(
                    "validation.poisson_ratio_range",
                    "Poisson's ratio must be between -1.0 and 0.5.",
                )
            )
        density = self._parse_optional_number(
            self._density_field,
            self._tr("inspector.field.density", "Density (kg/m³)"),
        )
        if density is not None and density <= 0.0:
            raise ValueError(
                self._tr(
                    "validation.density_positive",
                    "Density must be greater than zero.",
                )
            )
        return MechanicalProperties(
            young_modulus=young_modulus,
            poisson_ratio=poisson_ratio,
            density=density,
            constitutive_model=self._optional_text(self._constitutive_model_field),
            anisotropy=self._optional_text(self._anisotropy_field),
        )

    def _provenance_from_fields(
        self,
        base: MaterialProvenance | None,
    ) -> MaterialProvenance:
        return MaterialProvenance(
            origin=base.origin if base is not None else MaterialOrigin.PROJECT,
            manufacturer=self._optional_text(self._manufacturer_field),
            supplier=self._optional_text(self._supplier_field),
            material_standard=self._optional_text(self._standard_field),
            commercial_designation=self._optional_text(
                self._commercial_designation_field
            ),
            source_reference=self._optional_text(self._source_reference_field),
            author=self._optional_text(self._author_field),
            notes=self._optional_plain_text(self._notes_field),
            derived_from=base.derived_from if base is not None else None,
        )

    def _parse_optional_number(
        self,
        widget: QLineEdit,
        label: str,
    ) -> float | None:
        raw = widget.text().strip()
        if not raw:
            return None
        try:
            value = float(raw.replace(",", "."))
        except ValueError as exc:
            raise ValueError(
                self._tr(
                    "validation.invalid_number",
                    "{field} must be a valid number.",
                    field=label,
                )
            ) from exc
        if not isfinite(value):
            raise ValueError(
                self._tr(
                    "validation.invalid_number",
                    "{field} must be a valid number.",
                    field=label,
                )
            )
        return value

    # ----- Event handlers -------------------------------------------

    def _on_color_changed(self, color: object) -> None:
        if self._loading or not isinstance(color, tuple) or len(color) != 3:
            return
        red, green, blue = color
        self._base_color = (float(red), float(green), float(blue))
        self._opacity_control.set_preview_color(self._base_color)
        self._edited_visual_fields.add("base_color")
        self._on_form_changed()

    def _on_opacity_changed(self, _value: float) -> None:
        if self._loading:
            return
        self._edited_visual_fields.add("opacity")
        self._on_form_changed()

    def _on_roughness_changed(self, _value: float) -> None:
        if self._loading:
            return
        self._edited_visual_fields.add("roughness")
        self._on_form_changed()

    def _on_metallic_changed(self, _value: float) -> None:
        if self._loading:
            return
        self._edited_visual_fields.add("metallic")
        self._on_form_changed()

    def _on_reflectivity_changed(self, _value: float) -> None:
        if self._loading:
            return
        self._edited_visual_fields.add("reflectivity")
        self._on_form_changed()

    def _on_mechanical_toggled(self, checked: bool) -> None:
        self._set_mechanical_fields_enabled(checked)
        self._on_form_changed()

    def _on_form_changed(self, *_args: object) -> None:
        if self._loading or self._definition is None:
            return
        self._update_preview()
        self._set_dirty(self._form_snapshot() != self._baseline_snapshot)

    def _update_preview(self) -> None:
        self.preview_changed.emit(self._current_visual_properties())

    def _set_dirty(self, dirty: bool, *, emit: bool = True) -> None:
        if dirty == self._dirty:
            return
        self._dirty = dirty
        if emit:
            self.dirty_changed.emit(dirty)

    def _form_snapshot(self) -> tuple[object, ...]:
        return (
            self._name_field.text(),
            self._classification_field.text(),
            self._description_field.toPlainText(),
            self._base_color,
            self._opacity_control.normalized_value(),
            self._roughness_control.normalized_value(),
            self._metallic_control.normalized_value(),
            self._reflectivity_control.normalized_value(),
            self._mechanical_enabled.isChecked(),
            self._young_modulus_field.text(),
            self._poisson_ratio_field.text(),
            self._density_field.text(),
            self._constitutive_model_field.text(),
            self._anisotropy_field.text(),
            self._manufacturer_field.text(),
            self._supplier_field.text(),
            self._standard_field.text(),
            self._commercial_designation_field.text(),
            self._source_reference_field.text(),
            self._author_field.text(),
            self._notes_field.toPlainText(),
        )

    # ----- Helpers ---------------------------------------------------

    def _origin_label(self, origin: MaterialOrigin | None) -> str:
        if origin is MaterialOrigin.BUILT_IN:
            return self._tr("origin.built_in", "Built-in")
        if origin is MaterialOrigin.PROJECT:
            return self._tr("origin.project", "Project")
        if origin is MaterialOrigin.IMPORTED:
            return self._tr("origin.imported", "Imported")
        if origin is MaterialOrigin.DERIVED:
            return self._tr("origin.derived", "Derived")
        return self._tr("origin.unknown", "Unknown")

    @staticmethod
    def _format_optional_number(value: float | None) -> str:
        return "" if value is None else str(value)

    @staticmethod
    def _optional_text(widget: QLineEdit) -> str | None:
        value = widget.text().strip()
        return value or None

    @staticmethod
    def _optional_plain_text(widget: QPlainTextEdit) -> str | None:
        value = widget.toPlainText().strip()
        return value or None

    @staticmethod
    def _set_text(widget: QLineEdit, value: str | None) -> None:
        normalized = value or ""
        if widget.text() != normalized:
            widget.setText(normalized)

    @staticmethod
    def _set_plain_text(widget: QPlainTextEdit, value: str) -> None:
        if widget.toPlainText() != value:
            widget.setPlainText(value)

    def _tr(self, key: str, source: str, **params: Any) -> str:
        if self._translation_service is None:
            return source.format(**params) if params else source
        return self._translation_service.tr(f"material_editor.{key}", source, **params)
