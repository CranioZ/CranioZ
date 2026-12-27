"""Qt widget for the Object Properties Editor."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from cranioz.editors.builtin.object_properties.model import (
    MIXED_VALUE,
    PropertyDefinition,
    PropertyGroup,
    PropertyValue,
)
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.widgets.sections import CollapsibleSection, DragList

_SLIDER_STEPS = 100


class ObjectPropertiesWidget(QWidget):
    """Contextual property inspector widget.

    Renders resolved ``PropertyGroup`` entries using declarative
    ``PropertyDefinition`` metadata inside reorderable collapsible sections.
    Emits ``property_change_requested`` when the user commits a change.
    """

    property_change_requested = Signal(str, object)

    def __init__(
        self,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("object_properties.root")
        self._translation_service = translation_service
        self._icon_provider = icon_provider

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self._empty_label = QLabel(self._tr("empty", "No object selected."), self)
        self._empty_label.setObjectName("object_properties.empty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root_layout.addWidget(self._empty_label)

        self._scroll = QScrollArea(self)
        self._scroll.setObjectName("object_properties.scroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget(self._scroll)
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setContentsMargins(0, 2, 0, 2)
        self._container_layout.setSpacing(2)

        self._section_list = DragList(self._container)
        self._section_list.setObjectName("object_properties.sections")
        self._container_layout.addWidget(self._section_list)
        self._container_layout.addStretch(1)

        self._scroll.setWidget(self._container)
        root_layout.addWidget(self._scroll)

        self._error_label = QLabel(self)
        self._error_label.setObjectName("object_properties.error")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        root_layout.addWidget(self._error_label)

        self._updating = False
        self._object_id: str | None = None
        self._assigned_material_id: str | None = None
        self._group_sections: dict[str, tuple[PropertyGroup, CollapsibleSection]] = {}
        self.set_groups(())

    # ----- Public API -----------------------------------------------

    def set_groups(self, groups: Sequence[PropertyGroup]) -> None:
        """Render the provided property groups, or show the empty state.

        When no object is selected the content is still rendered, but the
        controls are kept inactive (disabled) so the editor is not an empty
        panel.
        """
        self.clear_error()
        self._assigned_material_id = self._resolve_assigned_material_id(groups)

        if not groups:
            self._clear_groups()
            self._scroll.hide()
            self._empty_label.show()
            self._scroll.setEnabled(False)
            return

        self._empty_label.hide()
        self._scroll.show()
        # Keep the content active even when nothing is selected, so the editor
        # is usable (sections visible and interactive) without requiring an
        # object to be selected first.
        self._scroll.setEnabled(True)
        self._container.setEnabled(True)

        self._updating = True
        try:
            self._reconcile_sections(groups)
        finally:
            self._updating = False

    def show_error(self, message: str) -> None:
        """Display a non-modal error banner at the bottom of the inspector."""
        self._error_label.setText(message)
        self._error_label.show()

    def clear_error(self) -> None:
        """Hide the error banner."""
        self._error_label.clear()
        self._error_label.hide()

    def set_object_id(self, object_id: str | None) -> None:
        """Record the selected object id used by Material Assignment actions."""
        self._object_id = object_id

    def _on_edit_material_clicked(self) -> None:
        material_id = self._assigned_material_id
        if material_id:
            self.property_change_requested.emit("edit_material", material_id)

    def _on_remove_material_clicked(self) -> None:
        if self._object_id is not None:
            self.property_change_requested.emit("remove_material", self._object_id)

    # ----- Internal rendering ---------------------------------------

    def _clear_groups(self) -> None:
        keys = list(self._section_list.keys())
        for key in keys:
            section = self._section_list.section(key)
            self._section_list.remove_section(key)
            section.deleteLater()
        self._group_sections.clear()

    @staticmethod
    def _resolve_assigned_material_id(groups: Sequence[PropertyGroup]) -> str | None:
        for group in groups:
            if group.id != "material":
                continue
            prop_value = group.value_for("change_material")
            if prop_value is not None and isinstance(prop_value.value, str):
                return prop_value.value
        return None

    def _reconcile_sections(self, groups: Sequence[PropertyGroup]) -> None:
        incoming_ids = {group.id for group in groups}
        for key in list(self._section_list.keys()):
            if key in incoming_ids:
                continue
            self._group_sections.pop(key, None)
            section = self._section_list.section(key)
            self._section_list.remove_section(key)
            section.deleteLater()

        for group in groups:
            entry = self._group_sections.get(group.id)
            if entry is None:
                section = self._build_section(group)
                self._group_sections[group.id] = (group, section)
                self._section_list.add_section(group.id, section)
                continue
            previous_group, section = entry
            if previous_group.label != group.label:
                section.set_title(group.label)
            if previous_group != group:
                old_body = section.body_widget
                section.set_body_widget(self._build_section_body(group, section))
                if old_body is not None:
                    old_body.deleteLater()
            self._group_sections[group.id] = (group, section)

    def _build_section(self, group: PropertyGroup) -> CollapsibleSection:
        section = CollapsibleSection(
            self._tr(f"group.{group.id}", group.label),
            expanded=False,
            icon_provider=self._icon_provider,
            parent=self._container,
        )
        section.setObjectName(f"object_properties.group.{group.id}")
        section.set_body_widget(self._build_section_body(group, section))
        return section

    def _build_section_body(
        self,
        group: PropertyGroup,
        section: CollapsibleSection,
    ) -> QWidget:
        body = QWidget(section)
        body.setObjectName(f"object_properties.group.{group.id}.body")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 2, 0, 2)
        body_layout.setSpacing(2)

        if not group.available:
            if group.reason == "No object selected.":
                reason_text = self._tr("reason.no_object_selected", "No object selected.")
            elif group.reason:
                reason_text = self._tr(f"reason.{group.id}", group.reason)
            else:
                reason_text = self._tr("reason.unavailable", "Unavailable in current context.")
            reason = QLabel(reason_text, body)
            reason.setObjectName(f"object_properties.group.{group.id}.reason")
            reason.setWordWrap(True)
            reason.setEnabled(False)
            body_layout.addWidget(reason)
            return body

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)

        for definition in group.definitions:
            prop_value = group.value_for(definition.id)
            control = self._build_control(definition, prop_value, body)
            label_text = f"{self._tr(f'field.{definition.id}', definition.label)}:"
            form.addRow(label_text, control)
        body_layout.addLayout(form)

        if group.id == "material":
            button_layout = QHBoxLayout()
            button_layout.setContentsMargins(0, 2, 0, 2)
            button_layout.setSpacing(2)
            has_assignment = self._assigned_material_id is not None
            edit_button = QPushButton(self._tr("material.edit", "Edit Material"), body)
            edit_button.setObjectName("object_properties.material.edit")
            edit_button.setEnabled(has_assignment)
            edit_button.clicked.connect(self._on_edit_material_clicked)
            remove_button = QPushButton(self._tr("material.remove", "Remove Assignment"), body)
            remove_button.setObjectName("object_properties.material.remove")
            remove_button.setEnabled(has_assignment and self._object_id is not None)
            remove_button.clicked.connect(self._on_remove_material_clicked)
            button_layout.addStretch(1)
            button_layout.addWidget(edit_button)
            button_layout.addWidget(remove_button)
            body_layout.addLayout(button_layout)

        return body

    def _build_control(
        self,
        definition: PropertyDefinition,
        prop_value: PropertyValue | None,
        parent: QWidget,
    ) -> QWidget:
        value = prop_value.value if prop_value is not None else definition.default
        is_mixed = value is MIXED_VALUE
        availability = prop_value.availability if prop_value is not None else "editable"
        editable = definition.editable and availability == "editable"

        control: QWidget
        if not editable:
            if value is None:
                text = self._tr("read_only", "—")
            elif is_mixed:
                text = self._tr("mixed", "Mixed")
            else:
                text = self._format_read_only(value, definition)
            control = QLabel(text, parent)
            control.setObjectName(f"object_properties.value.{definition.id}")
            control.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            if prop_value is not None and prop_value.reason:
                control.setToolTip(prop_value.reason)
        elif definition.data_type == "Boolean":
            control = self._build_bool_control(definition, value, is_mixed, parent)
        elif definition.data_type == "Float":
            control = self._build_float_control(definition, value, is_mixed, parent)
        elif definition.data_type == "Color":
            control = self._build_color_control(definition, value, is_mixed, parent)
        elif definition.data_type == "StringList":
            control = self._build_tags_control(definition, value, is_mixed, parent)
        elif definition.data_type == "Material":
            control = self._build_material_control(definition, prop_value, is_mixed, parent)
        else:
            control = self._build_string_control(definition, value, is_mixed, parent)
        return control

    def _build_bool_control(
        self,
        definition: PropertyDefinition,
        value: object,
        is_mixed: bool,
        parent: QWidget,
    ) -> QCheckBox:
        checkbox = QCheckBox(parent)
        checkbox.setObjectName(f"object_properties.field.{definition.id}")
        if is_mixed:
            checkbox.setTristate(True)
            checkbox.setCheckState(Qt.CheckState.PartiallyChecked)
        else:
            checkbox.setChecked(bool(value))

        def _on_toggled(checked: bool) -> None:
            if self._updating:
                return
            checkbox.setTristate(False)
            self.property_change_requested.emit(definition.id, checked)

        checkbox.clicked.connect(_on_toggled)
        return checkbox

    def _build_float_control(
        self,
        definition: PropertyDefinition,
        value: object,
        is_mixed: bool,
        parent: QWidget,
    ) -> QWidget:
        wrapper = QWidget(parent)
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        minimum = float(definition.minimum) if definition.minimum is not None else 0.0
        maximum = float(definition.maximum) if definition.maximum is not None else 1.0
        step = float(definition.step) if definition.step is not None else 0.01
        precision = definition.precision if definition.precision is not None else 2

        slider = QSlider(Qt.Orientation.Horizontal, wrapper)
        slider.setObjectName(f"object_properties.slider.{definition.id}")
        slider.setRange(0, _SLIDER_STEPS)

        spin = QDoubleSpinBox(wrapper)
        spin.setObjectName(f"object_properties.field.{definition.id}")
        spin.setRange(minimum, maximum)
        spin.setSingleStep(step)
        spin.setDecimals(precision)

        if is_mixed:
            spin.setSpecialValueText("Mixed")
            spin.setValue(minimum)
            slider.setValue(0)
            last_committed: float | None = None
        else:
            numeric = float(value) if isinstance(value, (int, float)) else minimum
            spin.setValue(numeric)
            slider.setValue(self._slider_position(numeric, minimum, maximum))
            last_committed = numeric

        self._wire_float_control(
            slider,
            spin,
            definition=definition,
            minimum=minimum,
            maximum=maximum,
            precision=precision,
            last_committed=last_committed,
        )
        layout.addWidget(slider, stretch=1)
        layout.addWidget(spin)
        return wrapper

    def _wire_float_control(
        self,
        slider: QSlider,
        spin: QDoubleSpinBox,
        *,
        definition: PropertyDefinition,
        minimum: float,
        maximum: float,
        precision: int,
        last_committed: float | None,
    ) -> None:
        def _commit(numeric_value: float) -> None:
            nonlocal last_committed
            if self._updating:
                return
            if (
                last_committed is not None
                and abs(last_committed - numeric_value) < 10 ** (-precision) / 2
            ):
                return
            last_committed = numeric_value
            self.property_change_requested.emit(definition.id, numeric_value)

        def _on_slider_changed(raw: int) -> None:
            if self._updating:
                return
            ratio = raw / _SLIDER_STEPS
            numeric = round(minimum + ratio * (maximum - minimum), precision)
            spin.blockSignals(True)
            spin.setSpecialValueText("")
            spin.setValue(numeric)
            spin.blockSignals(False)
            # Commit immediately for clicks on the groove, keyboard and wheel;
            # during an active drag wait for sliderReleased so the control is
            # not rebuilt while the handle is being dragged.
            if not slider.isSliderDown():
                _commit(numeric)

        def _on_slider_released() -> None:
            _commit(spin.value())

        def _on_spin_finished() -> None:
            if self._updating:
                return
            numeric = spin.value()
            slider.blockSignals(True)
            slider.setValue(self._slider_position(numeric, minimum, maximum))
            slider.blockSignals(False)
            _commit(numeric)

        slider.valueChanged.connect(_on_slider_changed)
        slider.sliderReleased.connect(_on_slider_released)
        spin.editingFinished.connect(_on_spin_finished)

    @staticmethod
    def _slider_position(numeric: float, minimum: float, maximum: float) -> int:
        ratio = (numeric - minimum) / (maximum - minimum) if maximum > minimum else 0.0
        return round(max(0.0, min(1.0, ratio)) * _SLIDER_STEPS)

    def _build_color_control(
        self,
        definition: PropertyDefinition,
        value: object,
        is_mixed: bool,
        parent: QWidget,
    ) -> QWidget:
        wrapper = QWidget(parent)
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(2)

        color_str = value if isinstance(value, str) else None
        if is_mixed:
            button_text = self._tr("mixed", "Mixed")
        elif color_str:
            button_text = color_str
        else:
            button_text = self._tr("default", "Default")

        pick_btn = QPushButton(button_text, wrapper)
        pick_btn.setObjectName(f"object_properties.field.{definition.id}")
        if color_str and not is_mixed:
            pick_btn.setStyleSheet(f"border-left: 12px solid {color_str};")

        clear_btn = QPushButton(self._tr("reset", "Reset"), wrapper)
        clear_btn.setObjectName(f"object_properties.clear.{definition.id}")
        clear_btn.setEnabled(bool(color_str) or is_mixed)

        def _on_pick() -> None:
            if self._updating:
                return
            initial = QColor(color_str) if color_str else QColor("#ffffff")
            chosen = QColorDialog.getColor(initial, self, f"Select {definition.label}")
            if chosen.isValid():
                self.property_change_requested.emit(definition.id, chosen.name())

        def _on_clear() -> None:
            if self._updating:
                return
            self.property_change_requested.emit(definition.id, None)

        pick_btn.clicked.connect(_on_pick)
        clear_btn.clicked.connect(_on_clear)

        layout.addWidget(pick_btn, stretch=1)
        layout.addWidget(clear_btn)
        return wrapper

    def _build_tags_control(
        self,
        definition: PropertyDefinition,
        value: object,
        is_mixed: bool,
        parent: QWidget,
    ) -> QLineEdit:
        line = QLineEdit(parent)
        line.setObjectName(f"object_properties.field.{definition.id}")
        if is_mixed:
            line.setPlaceholderText("Mixed")
        elif isinstance(value, (list, tuple)):
            line.setText(", ".join(str(tag) for tag in value))

        def _on_finished() -> None:
            if self._updating:
                return
            raw = line.text()
            if is_mixed and not raw.strip():
                return
            parsed = tuple(part.strip() for part in raw.split(",") if part.strip())
            self.property_change_requested.emit(definition.id, parsed)

        line.editingFinished.connect(_on_finished)
        return line

    def _build_material_control(
        self,
        definition: PropertyDefinition,
        prop_value: PropertyValue | None,
        is_mixed: bool,
        parent: QWidget,
    ) -> QWidget:
        wrapper = QWidget(parent)
        wrapper.setObjectName(f"object_properties.field.{definition.id}")
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(6)

        combo = QComboBox(wrapper)
        combo.setObjectName(f"object_properties.combo.{definition.id}")
        combo.addItem("—", None)
        options = prop_value.options if prop_value is not None else ()
        labels = (
            prop_value.option_labels
            if prop_value is not None and len(prop_value.option_labels) == len(options)
            else ()
        )
        current = prop_value.value if prop_value is not None else None
        selected_index = 0
        for offset, option in enumerate(options):
            label = labels[offset] if labels else option
            combo.addItem(label, option)
            if option == current:
                selected_index = offset + 1
        combo.setCurrentIndex(selected_index)
        combo.setEnabled(not is_mixed and bool(options))

        def _on_changed(index: int) -> None:
            if self._updating:
                return
            material_id = combo.itemData(index)
            self.property_change_requested.emit(definition.id, material_id)

        combo.currentIndexChanged.connect(_on_changed)
        layout.addWidget(combo, stretch=1)
        return wrapper

    def _build_string_control(
        self,
        definition: PropertyDefinition,
        value: object,
        is_mixed: bool,
        parent: QWidget,
    ) -> QLineEdit:
        line = QLineEdit(parent)
        line.setObjectName(f"object_properties.field.{definition.id}")
        if is_mixed:
            line.setPlaceholderText("Mixed")
        elif value is not None:
            line.setText(str(value))

        def _on_finished() -> None:
            if self._updating:
                return
            text = line.text().strip()
            if not text:
                return
            self.property_change_requested.emit(definition.id, text)

        line.editingFinished.connect(_on_finished)
        return line

    @staticmethod
    def _format_read_only(value: object, definition: PropertyDefinition) -> str:
        if value is None:
            return "—"
        if definition.unit:
            return f"{value} {definition.unit}"
        return str(value)

    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._translation_service is None:
            return source.format(**params) if params else source
        return self._translation_service.tr(
            f"object_properties.{key}",
            source,
            **params,
        )
