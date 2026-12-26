"""Unit tests for the Material Editor UI (Slice 4B.4.9-B1)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QToolButton,
    QTreeWidget,
    QWidget,
)
from tests.conftest import make_icon_provider

from cranioz.application.material.contracts import MaterialApplicationService
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    VisualProperties,
)
from cranioz.domain.material.errors import (
    MaterialDefinitionAlreadyExists,
    MaterialDefinitionInUse,
    MaterialRevisionConflict,
)
from cranioz.editors.builtin.material import (
    MaterialEditor,
    MaterialEditorWidget,
)
from cranioz.editors.builtin.material.browser import MaterialLibraryBrowser
from cranioz.editors.builtin.material.inspector import (
    MaterialDefinitionInspector,
    _OpacitySlider,
)
from cranioz.editors.builtin.material.manager_dialog import MaterialLibraryManager
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import (
    EDITOR_CATEGORIES,
    EDITOR_COMPATIBILITY,
    EDITOR_TITLES,
    MATERIAL_EDITOR_ID,
)
from cranioz.infrastructure.i18n.catalog_loader import CatalogLoader
from cranioz.infrastructure.i18n.catalog_registry import TranslationCatalogRegistry
from cranioz.infrastructure.i18n.translation_service import (
    CatalogTranslationService,
    IdentityTranslationService,
)
from cranioz.ui.dialogs.modules.material_library_dialog import (
    MaterialLibraryDialog,
)
from cranioz.ui.widgets.lists.drag_handle import DragHandle
from cranioz.ui.widgets.sections import CollapsibleSection, DragList
from cranioz.ui.widgets.sliders import ColorControl, LabeledSlider
from cranioz.ui.workspace.areas.placement import Placement


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    assert isinstance(app, QApplication)
    return app


class _FakeMaterialService:
    def __init__(
        self,
        *,
        built_in: tuple[MaterialDefinition, ...] = (),
        project: tuple[MaterialDefinition, ...] = (),
        usage: dict[str, tuple[str, ...]] | None = None,
        conflict_on_update: bool = False,
    ) -> None:
        self.built_in = list(built_in)
        self.project = list(project)
        self.usage = dict(usage or {})
        self.conflict_on_update = conflict_on_update
        self.created: list[MaterialDefinition] = []
        self.updated: list[tuple[MaterialDefinition, int]] = []
        self.deleted: list[str] = []
        self.assignments: dict[str, MaterialAssignment] = {}

    def get_definition(
        self,
        material_id: str,
        version: int | None = None,
    ) -> MaterialDefinition | None:
        for definition in (*self.built_in, *self.project):
            if definition.id != material_id:
                continue
            if version is None or definition.version == version:
                return definition
        return None

    def list_definitions(self) -> tuple[MaterialDefinition, ...]:
        return tuple(self.project)

    def list_built_in_definitions(self) -> tuple[MaterialDefinition, ...]:
        return tuple(self.built_in)

    def create_definition(self, definition: MaterialDefinition) -> MaterialDefinition:
        if self.get_definition(definition.id) is not None:
            raise MaterialDefinitionAlreadyExists(definition.id)
        self.project.append(definition)
        self.created.append(definition)
        return definition

    def update_definition(
        self,
        definition: MaterialDefinition,
        expected_revision: int,
    ) -> MaterialDefinition:
        if self.conflict_on_update:
            raise MaterialRevisionConflict("stale revision")
        for index, current in enumerate(self.project):
            if current.id != definition.id:
                continue
            if current.revision != expected_revision:
                raise MaterialRevisionConflict("stale revision")
            replacement = replace(
                definition,
                version=current.version,
                revision=current.revision + 1,
            )
            self.project[index] = replacement
            self.updated.append((definition, expected_revision))
            return replacement
        raise AssertionError("project material not found")

    def duplicate_definition(
        self,
        source_id: str,
        new_id: str,
        new_name: str,
    ) -> MaterialDefinition:
        source = self.get_definition(source_id)
        assert source is not None
        provenance = MaterialProvenance(
            origin=MaterialOrigin.PROJECT,
            derived_from=f"{source.id}@{source.version}",
        )
        duplicate = replace(
            source,
            id=new_id,
            name=new_name,
            provenance=provenance,
            version=1,
            revision=0,
        )
        self.project.append(duplicate)
        return duplicate

    def delete_definition(self, material_id: str) -> None:
        used_by = self.usage.get(material_id, ())
        if used_by:
            raise MaterialDefinitionInUse(material_id, tuple(used_by))
        self.project = [
            definition for definition in self.project if definition.id != material_id
        ]
        self.deleted.append(material_id)

    def list_referencing_object_ids(self, material_id: str) -> tuple[str, ...]:
        return tuple(self.usage.get(material_id, ()))

    def get_assignment(self, object_id: str) -> MaterialAssignment | None:
        return self.assignments.get(object_id)

    def assign_material(self, object_id: str, material_id: str) -> None:
        definition = self.get_definition(material_id)
        assert definition is not None
        self.assignments[object_id] = MaterialAssignment(
            object_id,
            material_id,
            definition.version,
        )

    def remove_assignment(self, object_id: str) -> None:
        self.assignments.pop(object_id, None)


def _definition(
    material_id: str,
    name: str,
    *,
    origin: MaterialOrigin = MaterialOrigin.PROJECT,
    classification: tuple[str, ...] = ("Polymer", "Custom"),
    visual: VisualProperties | None = None,
) -> MaterialDefinition:
    return MaterialDefinition(
        id=material_id,
        name=name,
        description=f"{name} description",
        classification=MaterialClassification(classification),
        visual_properties=visual or VisualProperties(),
        provenance=MaterialProvenance(origin=origin),
    )


def _initialize_editor(
    service: _FakeMaterialService,
) -> tuple[MaterialEditor, MaterialEditorWidget]:
    editor = MaterialEditor()
    editor.initialize(
        EditorContext(
            editor_id=MATERIAL_EDITOR_ID,
            material_service=service,
            translation_service=IdentityTranslationService(),
            icon_provider=make_icon_provider(),
        )
    )
    widget = editor.content_widget()
    assert isinstance(widget, MaterialEditorWidget)
    return editor, widget


def _active_inspector(editor: MaterialEditor) -> MaterialDefinitionInspector:
    inspector = editor.inspector
    assert inspector is not None
    return inspector


def _active_browser(editor: MaterialEditor) -> MaterialLibraryBrowser:
    widget = editor.content_widget()
    assert isinstance(widget, MaterialEditorWidget)
    return widget.browser


def test_material_editor_implements_editor_contract_and_lists_library(
    qapp: QApplication,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
    )
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(
        built_in=(bone,),
        project=(custom,),
        usage={custom.id: ("object.mandible",)},
    )
    assert isinstance(service, MaterialApplicationService)

    editor, widget = _initialize_editor(service)

    assert isinstance(editor, Editor)
    assert editor.editor_id == MATERIAL_EDITOR_ID
    assert editor.current_definition == custom
    assert _active_browser(editor).visible_material_ids() == (bone.id, custom.id)

    tree = widget.findChild(QTreeWidget, "material_editor.browser.tree")
    assert tree is not None
    assert tree.topLevelItemCount() == 2
    assert tree.topLevelItem(0).text(0) == "Built-in (1)"
    assert tree.topLevelItem(1).text(0) == "Project (1)"
    assert tree.topLevelItem(1).child(0).text(2) == "In use (1)"
    editor.dispose()


def test_material_editor_places_preview_above_library_and_property_sections(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    sections = widget.findChildren(CollapsibleSection)
    assert [section.objectName() for section in sections] == [
        "material_editor.inspector.group.library",
        "material_editor.inspector.group.general",
        "material_editor.inspector.group.visual",
        "material_editor.inspector.group.mechanical",
        "material_editor.inspector.group.metadata",
    ]
    library = sections[0]
    assert library.title == "Library"
    assert [section.expanded for section in sections] == [
        False,
        False,
        False,
        False,
        False,
    ]
    assert library.body_widget is not None
    assert library.body_widget.isAncestorOf(widget.browser) is True
    assert library.body_widget.isAncestorOf(widget.preview) is False
    scroll = widget.findChild(QScrollArea, "material_editor.scroll")
    root_layout = widget.layout()
    assert scroll is not None
    assert root_layout is not None
    assert scroll.isAncestorOf(widget.preview) is False
    assert root_layout.indexOf(widget.preview) < root_layout.indexOf(scroll)
    assert (
        widget.findChild(
            QPushButton,
            "material_editor.inspector.action.presets",
        )
        is None
    )
    editor.dispose()


def test_embedded_library_selection_updates_inspector(
    qapp: QApplication,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
    )
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(built_in=(bone,), project=(custom,))
    editor, widget = _initialize_editor(service)

    tree = widget.findChild(QTreeWidget, "material_editor.browser.tree")
    assert tree is not None
    built_in_item = tree.topLevelItem(0).child(0)
    tree.setCurrentItem(built_in_item)

    assert editor.current_definition == bone
    assert widget.browser.selected_material_id() == bone.id
    assert widget.preview.properties == bone.visual_properties
    editor.dispose()


def test_embedded_library_create_action_creates_draft(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)
    new_button = widget.findChild(QPushButton, "material_editor.browser.new")
    assert new_button is not None

    QTest.mouseClick(new_button, Qt.MouseButton.LeftButton)

    assert _active_inspector(editor).is_new is True
    assert widget.browser.selected_material_id() is None
    editor.dispose()


def test_double_click_on_material_editor_empty_area_requests_expansion(
    qapp: QApplication,
) -> None:
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)
    widget.resize(800, 800)
    widget.show()
    qapp.processEvents()
    content = widget.findChild(QWidget, "material_editor.content")
    assert content is not None
    blank_position = content.rect().bottomRight() - QPoint(12, 12)
    assert content.childAt(blank_position) is None
    expansions: list[str] = []
    editor.toggle_expansion_requested.connect(expansions.append)

    QTest.mouseDClick(
        content,
        Qt.MouseButton.LeftButton,
        pos=blank_position,
    )

    assert expansions == [editor.editor_id]

    QTest.mouseDClick(
        content,
        Qt.MouseButton.LeftButton,
        pos=blank_position,
    )

    assert expansions == [editor.editor_id, editor.editor_id]
    editor.dispose()


def test_double_click_on_material_preview_does_not_request_expansion(
    qapp: QApplication,
) -> None:
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)
    widget.show()
    qapp.processEvents()
    expansions: list[str] = []
    editor.toggle_expansion_requested.connect(expansions.append)

    QTest.mouseDClick(widget.preview, Qt.MouseButton.LeftButton)

    assert expansions == []
    editor.dispose()


def test_embedded_library_selection_preserves_cancelled_edits(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
    )
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(built_in=(bone,), project=(custom,))
    editor, widget = _initialize_editor(service)
    tree = widget.findChild(QTreeWidget, "material_editor.browser.tree")
    name = widget.findChild(QLineEdit, "material_editor.inspector.field.name")
    assert tree is not None
    assert name is not None
    name.setText("Changed")
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *_args, **_kwargs: QMessageBox.StandardButton.No,
    )

    tree.setCurrentItem(tree.topLevelItem(0).child(0))

    assert editor.current_definition == custom
    assert widget.browser.selected_material_id() == custom.id
    assert _active_inspector(editor).has_unsaved_changes is True
    editor.dispose()


def test_material_editor_has_user_facing_metadata() -> None:
    assert EDITOR_TITLES[MATERIAL_EDITOR_ID] == "Materials"
    assert EDITOR_CATEGORIES[MATERIAL_EDITOR_ID] == "Materials"
    assert EDITOR_COMPATIBILITY[MATERIAL_EDITOR_ID] == frozenset(Placement)


def test_material_editor_handles_missing_material_service(
    qapp: QApplication,
) -> None:
    del qapp
    editor = MaterialEditor()
    editor.initialize(EditorContext(editor_id=MATERIAL_EDITOR_ID))

    widget = editor.content_widget()

    assert isinstance(widget, MaterialEditorWidget)
    assert widget.browser.selected_material_id() is None
    status = widget.findChild(QLabel, "material_editor.status")
    assert status is not None
    assert "not available" in status.text()
    new_button = widget.findChild(QPushButton, "material_editor.browser.new")
    assert new_button is not None
    assert new_button.isEnabled() is False
    editor.dispose()


def test_material_editor_translations_resolve_nested_keys() -> None:
    root = Path(__file__).resolve().parents[4]
    loader = CatalogLoader(root / "src" / "cranioz" / "translations")
    service = CatalogTranslationService(
        TranslationCatalogRegistry(loader),
        language="pt-BR",
    )

    assert (
        service.tr(
            "material_editor.inspector.field.classification.placeholder",
            "Metallic > Titanium > Grade 5",
        )
        == "Metálico > Titânio > Grau 5"
    )
    assert (
        service.tr(
            "workspace.add_editor.editor.material",
            "Materials",
        )
        == "Materiais"
    )
    assert (
        service.tr(
            "material_editor.inspector.group.library",
            "Library",
        )
        == "Biblioteca"
    )


def test_browser_filters_by_search_and_classification(
    qapp: QApplication,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
    )
    peek = _definition(
        "material.peek",
        "PEEK",
        classification=("Polymer", "PEEK"),
    )
    titanium = _definition(
        "material.titanium",
        "Titanium",
        classification=("Metallic", "Titanium"),
    )
    service = _FakeMaterialService(
        built_in=(bone,),
        project=(peek, titanium),
    )
    editor, _widget = _initialize_editor(service)

    browser = _active_browser(editor)
    browser.set_search_text("titan")
    assert browser.visible_material_ids() == (titanium.id,)

    browser.set_search_text("")
    browser.set_classification_filter("Polymer > PEEK")
    assert browser.visible_material_ids() == (peek.id,)
    editor.dispose()


def test_browser_search_starts_as_icon_and_toggles(
    qapp: QApplication,
) -> None:
    del qapp
    bone = _definition("builtin.material.bone", "Bone")
    service = _FakeMaterialService(built_in=(bone,))
    editor, widget = _initialize_editor(service)

    search_button = widget.findChild(
        QPushButton,
        "material_editor.browser.search_button",
    )
    search_edit = widget.findChild(
        QLineEdit,
        "material_editor.browser.search",
    )
    classification_filter = widget.findChild(
        QComboBox,
        "material_editor.browser.classification_filter",
    )
    assert search_button is not None
    assert search_edit is not None
    assert classification_filter is not None
    assert search_button.icon().isNull() is False
    assert search_edit.isHidden() is True
    assert classification_filter.isHidden() is False

    search_button.click()

    assert search_edit.isHidden() is False
    assert classification_filter.isHidden() is False
    assert search_button.toolTip() == "Hide material search"

    search_edit.setText("bone")
    assert _active_browser(editor).visible_material_ids() == (bone.id,)

    QTest.keyClick(search_edit, Qt.Key.Key_Escape)

    assert search_edit.isHidden() is True
    assert search_edit.text() == ""
    assert classification_filter.isHidden() is False
    assert search_button.toolTip() == "Show material search"
    assert _active_browser(editor).visible_material_ids() == (bone.id,)
    editor.dispose()


def test_create_draft_commits_validated_definition(qapp: QApplication) -> None:
    del qapp
    service = _FakeMaterialService()
    editor, widget = _initialize_editor(service)
    changed: list[bool] = []
    editor.materials_changed.connect(lambda: changed.append(True))

    draft = editor.create_draft(confirm=False)

    assert draft is not None
    assert draft.id.startswith("material.")
    assert _active_inspector(editor).is_new is True
    assert _active_inspector(editor).has_unsaved_changes is True

    name = widget.findChild(QLineEdit, "material_editor.inspector.field.name")
    classification = widget.findChild(
        QLineEdit,
        "material_editor.inspector.field.classification",
    )
    mechanical = widget.findChild(
        QCheckBox,
        "material_editor.inspector.field.mechanical_enabled",
    )
    young_modulus = widget.findChild(
        QLineEdit,
        "material_editor.inspector.field.young_modulus",
    )
    poisson_ratio = widget.findChild(
        QLineEdit,
        "material_editor.inspector.field.poisson_ratio",
    )
    density = widget.findChild(
        QLineEdit,
        "material_editor.inspector.field.density",
    )
    assert name is not None
    assert classification is not None
    assert mechanical is not None
    assert young_modulus is not None
    assert poisson_ratio is not None
    assert density is not None
    assert young_modulus.isEnabled() is False

    name.setText("Custom Implant")
    classification.setText("Metallic > Titanium > Grade 5")
    mechanical.setChecked(True)
    assert young_modulus.isEnabled() is True
    young_modulus.setText("110000000000")
    poisson_ratio.setText("0.34")
    density.setText("4430")

    assert editor.apply_current() is True
    assert len(service.created) == 1
    created = service.created[0]
    assert created.name == "Custom Implant"
    assert created.classification == MaterialClassification(
        ("Metallic", "Titanium", "Grade 5")
    )
    assert created.mechanical_properties is not None
    assert created.mechanical_properties.young_modulus == pytest.approx(110e9)
    assert created.mechanical_properties.poisson_ratio == pytest.approx(0.34)
    assert created.mechanical_properties.density == pytest.approx(4430.0)
    assert editor.current_definition == created
    assert _active_inspector(editor).has_unsaved_changes is False
    assert changed == [True]

    status = widget.findChild(QLabel, "material_editor.status")
    assert status is not None
    assert status.text() == "Material created."
    editor.dispose()


def test_existing_material_update_uses_expected_revision(
    qapp: QApplication,
) -> None:
    del qapp
    original = _definition("material.custom", "Original")
    service = _FakeMaterialService(project=(original,))
    editor, widget = _initialize_editor(service)
    name = widget.findChild(QLineEdit, "material_editor.inspector.field.name")
    assert name is not None
    name.setText("Updated")

    assert editor.apply_current() is True

    assert len(service.updated) == 1
    assert service.updated[0][1] == 0
    updated = service.project[0]
    assert updated.name == "Updated"
    assert updated.revision == 1
    assert editor.current_definition == updated
    status = widget.findChild(QLabel, "material_editor.status")
    assert status is not None
    assert status.text() == "Material updated."
    editor.dispose()


def test_builtin_material_is_read_only_and_can_be_duplicated(
    qapp: QApplication,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
        visual=VisualProperties(base_color=(0.9, 0.8, 0.7), opacity=0.8),
    )
    service = _FakeMaterialService(built_in=(bone,))
    editor, widget = _initialize_editor(service)

    assert _active_inspector(editor).is_editable is False
    notice = widget.findChild(QLabel, "material_editor.inspector.immutable_notice")
    assert notice is not None
    assert notice.isHidden() is False
    assert notice.text() == "Read-only"
    assert notice.toolTip() == (
        "Built-in materials are read-only. Duplicate this material to customize it."
    )

    apply_button = widget.findChild(
        QPushButton,
        "material_editor.inspector.action.apply",
    )
    delete_button = widget.findChild(QPushButton, "material_editor.browser.delete")
    duplicate_button = widget.findChild(
        QPushButton,
        "material_editor.browser.duplicate",
    )
    assert apply_button is not None
    assert delete_button is not None
    assert duplicate_button is not None
    assert apply_button.isEnabled() is False
    assert delete_button.isEnabled() is False
    assert duplicate_button.isEnabled() is True

    changed: list[bool] = []
    editor.materials_changed.connect(lambda: changed.append(True))
    duplicate = editor.duplicate_material(bone.id, "Project Bone")

    assert duplicate is not None
    assert duplicate.id.startswith("material.")
    assert duplicate.provenance is not None
    assert duplicate.provenance.origin is MaterialOrigin.PROJECT
    assert duplicate.provenance.derived_from == "builtin.material.bone@1"
    assert editor.current_definition == duplicate
    assert changed == [True]
    editor.dispose()


def test_stale_update_reloads_current_definition(qapp: QApplication) -> None:
    del qapp
    original = _definition("material.custom", "Original")
    service = _FakeMaterialService(
        project=(original,),
        conflict_on_update=True,
    )
    editor, widget = _initialize_editor(service)
    name = widget.findChild(QLineEdit, "material_editor.inspector.field.name")
    assert name is not None
    name.setText("Stale edit")
    assert _active_inspector(editor).has_unsaved_changes is True

    assert editor.apply_current() is False

    assert editor.current_definition == original
    assert _active_inspector(editor).has_unsaved_changes is False
    status = widget.findChild(QLabel, "material_editor.status")
    assert status is not None
    assert "changed elsewhere" in status.text()
    editor.dispose()


def test_delete_is_blocked_while_material_is_in_use(qapp: QApplication) -> None:
    del qapp
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(
        project=(custom,),
        usage={custom.id: ("object.mandible",)},
    )
    editor, widget = _initialize_editor(service)
    delete_button = widget.findChild(QPushButton, "material_editor.browser.delete")
    assert delete_button is not None
    assert delete_button.isEnabled() is False

    assert editor.delete_material(custom.id) is False
    status = widget.findChild(QLabel, "material_editor.status")
    assert status is not None
    assert "object.mandible" in status.text()
    assert service.project == [custom]

    service.usage.pop(custom.id)
    editor.refresh_materials()
    assert delete_button.isEnabled() is True
    assert editor.delete_material(custom.id) is True
    assert service.project == []
    editor.dispose()


def test_preview_tracks_visual_property_edits(qapp: QApplication) -> None:
    del qapp
    custom = _definition(
        "material.custom",
        "Custom",
        visual=VisualProperties(
            base_color=(0.2, 0.4, 0.6),
            opacity=0.9,
            roughness=0.3,
            metallic=0.7,
        ),
    )
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    assert widget.preview.properties == custom.visual_properties
    assert widget.preview.minimumHeight() == 160
    assert widget.preview.sizeHint().height() == 168
    opacity_spin = widget.findChild(
        QDoubleSpinBox,
        "material_editor.inspector.field.opacity",
    )
    opacity_slider = widget.findChild(
        QSlider,
        "material_editor.inspector.field.opacity.slider",
    )
    assert opacity_spin is not None
    assert opacity_slider is not None
    assert opacity_spin.value() == pytest.approx(90.0)
    assert opacity_spin.suffix() == "%"
    assert opacity_slider.value() == 900

    opacity_slider.setValue(420)

    preview_properties = widget.preview.properties
    assert preview_properties is not None
    assert preview_properties.opacity == pytest.approx(0.42)
    assert opacity_spin.value() == pytest.approx(42.0)
    assert _active_inspector(editor).has_unsaved_changes is True
    editor.dispose()


def test_opacity_slider_previews_base_color_over_checkerboard(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition(
        "material.custom",
        "Custom",
        visual=VisualProperties(
            base_color=(0.2, 0.4, 0.6),
            opacity=0.9,
        ),
    )
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    opacity_slider = widget.findChild(
        _OpacitySlider,
        "material_editor.inspector.field.opacity.slider",
    )
    assert opacity_slider is not None
    assert opacity_slider.preview_color == pytest.approx((0.2, 0.4, 0.6))

    opacity_slider.resize(200, 28)
    QTest.mouseClick(
        opacity_slider,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(100, 14),
    )

    preview = widget.preview.properties
    assert preview is not None
    assert preview.opacity == pytest.approx(0.5, abs=0.01)

    color_control = widget.findChild(
        ColorControl,
        "material_editor.inspector.field.base_color",
    )
    assert color_control is not None
    red_slider = color_control.findChild(LabeledSlider, "CraniozColorControlChannel0")
    assert red_slider is not None
    red_slider.slider.setValue(255)
    assert opacity_slider.preview_color == pytest.approx((1.0, 0.4, 0.6))
    editor.dispose()


def test_base_color_sliders_track_preview_and_persist(qapp: QApplication) -> None:
    del qapp
    custom = _definition(
        "material.custom",
        "Custom",
        visual=VisualProperties(base_color=(0.2, 0.4, 0.6)),
    )
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    color_control = widget.findChild(
        ColorControl,
        "material_editor.inspector.field.base_color",
    )
    assert color_control is not None
    assert color_control.color == pytest.approx((0.2, 0.4, 0.6))
    red_slider = color_control.findChild(LabeledSlider, "CraniozColorControlChannel0")
    assert red_slider is not None
    assert red_slider.value == 51

    red_slider.slider.setValue(255)

    preview = widget.preview.properties
    assert preview is not None
    assert preview.base_color == pytest.approx((1.0, 0.4, 0.6))
    assert _active_inspector(editor).has_unsaved_changes is True
    assert editor.apply_current() is True
    assert service.project[0].visual_properties.base_color == pytest.approx((1.0, 0.4, 0.6))
    editor.dispose()


def test_visual_properties_convert_between_percent_ui_and_domain(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition(
        "material.custom",
        "Custom",
        visual=VisualProperties(
            opacity=0.25,
            roughness=0.5,
            metallic=0.75,
        ),
    )
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    opacity_spin = widget.findChild(
        QDoubleSpinBox,
        "material_editor.inspector.field.opacity",
    )
    roughness_spin = widget.findChild(
        QDoubleSpinBox,
        "material_editor.inspector.field.roughness",
    )
    metallic_spin = widget.findChild(
        QDoubleSpinBox,
        "material_editor.inspector.field.metallic",
    )
    roughness_slider = widget.findChild(
        QSlider,
        "material_editor.inspector.field.roughness.slider",
    )
    assert opacity_spin is not None
    assert roughness_spin is not None
    assert metallic_spin is not None
    assert roughness_slider is not None

    assert opacity_spin.value() == pytest.approx(25.0)
    assert opacity_spin.suffix() == "%"
    assert roughness_spin.value() == pytest.approx(50.0)
    assert roughness_spin.suffix() == ""
    assert metallic_spin.value() == pytest.approx(75.0)

    opacity_spin.setValue(42.5)
    roughness_slider.setValue(333)
    metallic_spin.setValue(64.25)

    preview = widget.preview.properties
    assert preview is not None
    assert preview.opacity == pytest.approx(0.425)
    assert preview.roughness == pytest.approx(0.333)
    assert preview.metallic == pytest.approx(0.6425)
    assert roughness_spin.value() == pytest.approx(33.3)

    assert editor.apply_current() is True
    saved = service.project[0].visual_properties
    assert saved.opacity == pytest.approx(0.425)
    assert saved.roughness == pytest.approx(0.333)
    assert saved.metallic == pytest.approx(0.6425)
    editor.dispose()


def test_reflectivity_converts_between_percent_ui_and_domain(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition(
        "material.custom",
        "Custom",
        visual=VisualProperties(reflectivity=0.42),
    )
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    reflectivity_spin = widget.findChild(
        QDoubleSpinBox,
        "material_editor.inspector.field.reflectivity",
    )
    reflectivity_slider = widget.findChild(
        QSlider,
        "material_editor.inspector.field.reflectivity.slider",
    )
    assert reflectivity_spin is not None
    assert reflectivity_slider is not None
    assert reflectivity_spin.value() == pytest.approx(42.0)
    assert reflectivity_spin.suffix() == ""

    reflectivity_spin.setValue(77.75)
    reflectivity_slider.setValue(123)

    preview = widget.preview.properties
    assert preview is not None
    assert preview.reflectivity == pytest.approx(0.123)
    assert reflectivity_spin.value() == pytest.approx(12.3)

    assert editor.apply_current() is True
    saved = service.project[0].visual_properties
    assert saved.reflectivity == pytest.approx(0.123)
    editor.dispose()


def test_unedited_visual_values_preserve_domain_precision(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition(
        "material.custom",
        "Custom",
        visual=VisualProperties(
            opacity=0.123456,
            roughness=0.876543,
            metallic=0.333333,
        ),
    )
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    opacity_spin = widget.findChild(
        QDoubleSpinBox,
        "material_editor.inspector.field.opacity",
    )
    name = widget.findChild(
        QLineEdit,
        "material_editor.inspector.field.name",
    )
    assert opacity_spin is not None
    assert name is not None
    assert opacity_spin.value() == pytest.approx(12.35)

    name.setText("Renamed")
    assert editor.apply_current() is True

    saved = service.project[0].visual_properties
    assert saved.opacity == pytest.approx(0.123456)
    assert saved.roughness == pytest.approx(0.876543)
    assert saved.metallic == pytest.approx(0.333333)
    editor.dispose()


def test_all_sections_start_collapsed_and_preserve_state(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition("material.custom", "Custom")
    other = _definition("material.other", "Other")
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    sections = {
        section.objectName(): section
        for section in widget.findChildren(CollapsibleSection)
    }
    assert set(sections) == {
        "material_editor.inspector.group.library",
        "material_editor.inspector.group.general",
        "material_editor.inspector.group.visual",
        "material_editor.inspector.group.mechanical",
        "material_editor.inspector.group.metadata",
    }
    assert all(section.expanded is False for section in sections.values())
    assert all(section.draggable is True for section in sections.values())

    general = sections["material_editor.inspector.group.general"]
    general.set_expanded(True)
    _active_inspector(editor).set_definition(other)

    assert general.expanded is True
    assert _active_inspector(editor).has_unsaved_changes is False
    editor.dispose()


def test_material_editor_sections_are_reorderable_in_drag_list(
    qapp: QApplication,
) -> None:
    del qapp
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    section_list = widget.findChild(DragList, "material_editor.inspector.sections")
    assert section_list is not None
    assert section_list is widget.section_list
    expected_keys = [
        "library",
        "general",
        "visual",
        "mechanical",
        "metadata",
    ]
    assert section_list.keys() == expected_keys
    assert all(
        section_list.section(key).draggable is True for key in expected_keys
    )

    section_list.move_section("library", 2)
    assert section_list.keys() == [
        "general",
        "visual",
        "library",
        "mechanical",
        "metadata",
    ]
    assert section_list.section("visual").expanded is False
    assert section_list.section("library").expanded is False
    editor.dispose()


def test_library_open_in_window_button_sits_before_drag_handle(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del qapp
    monkeypatch.setattr(
        MaterialLibraryDialog,
        "exec",
        lambda self: int(self.DialogCode.Rejected),
    )
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
    )
    service = _FakeMaterialService(built_in=(bone,))
    editor, widget = _initialize_editor(service)

    library = widget.section_list.section("library")
    button = library.findChild(
        QToolButton,
        "material_editor.inspector.library.open_in_window",
    )
    handle = library.findChild(DragHandle)
    header_layout = library.header_widget.layout()

    assert button is not None
    assert handle is not None
    assert isinstance(header_layout, QHBoxLayout)
    assert header_layout.indexOf(button) == header_layout.indexOf(handle) - 1
    assert button.icon().isNull() is False

    emitted: list[bool] = []
    widget.open_library_dialog_requested.connect(lambda: emitted.append(True))
    initial_expanded = library.expanded
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)

    assert emitted == [True]
    assert library.expanded is initial_expanded
    editor.dispose()


def test_open_library_dialog_hosts_full_manager_and_selects_material(
    qapp: QApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
    )
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(built_in=(bone,), project=(custom,))
    editor, widget = _initialize_editor(service)

    captured_sizes: list[tuple[int, int]] = []
    captured_mins: list[tuple[int, int]] = []

    def _fake_exec(dialog: MaterialLibraryDialog) -> int:
        captured_sizes.append((dialog.width(), dialog.height()))
        captured_mins.append((dialog.minimumWidth(), dialog.minimumHeight()))
        assert dialog.findChild(QPushButton, "material_editor.browser.new") is not None
        assert dialog.findChild(QPushButton, "material_editor.browser.duplicate") is not None
        assert dialog.findChild(QPushButton, "material_editor.browser.delete") is not None
        assert dialog.findChild(QPushButton, "material_editor.dialog.import") is not None
        assert dialog.findChild(QPushButton, "material_editor.dialog.export") is not None
        assert dialog.findChild(QPushButton, "material_editor.dialog.apply") is not None
        assert dialog.findChild(QPushButton, "material_editor.dialog.revert") is not None
        dialog.set_selected_material_id("builtin.material.bone")
        dialog._on_primary_clicked()
        return int(dialog.DialogCode.Accepted)

    monkeypatch.setattr(MaterialLibraryDialog, "exec", _fake_exec)

    selected = editor.open_library_dialog()

    assert captured_sizes == [(900, 560)]
    assert captured_mins == [(600, 400)]
    assert selected == "builtin.material.bone"
    assert _active_inspector(editor).definition is not None
    assert _active_inspector(editor).definition.id == "builtin.material.bone"
    assert widget.browser.selected_material_id() == "builtin.material.bone"
    editor.dispose()


def test_material_library_manager_export_and_import_preserves_data(
    qapp: QApplication,
    tmp_path: Path,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
        classification=("Biological", "Bone"),
    )
    service = _FakeMaterialService(built_in=(bone,))
    manager = MaterialLibraryManager(
        service,
        translation_service=IdentityTranslationService(),
        icon_provider=make_icon_provider(),
        initial_selected_id="builtin.material.bone",
    )

    export_path = tmp_path / "bone.json"
    assert manager.export_material("builtin.material.bone", export_path) is True
    assert export_path.is_file()

    imported = manager.import_materials(export_path)
    assert len(imported) == 1
    assert imported[0].id != "builtin.material.bone"
    assert imported[0].name == "Bone"
    assert imported[0].provenance is not None
    assert imported[0].provenance.origin is MaterialOrigin.IMPORTED
    assert imported[0].version == 1
    assert imported[0].revision == 0
    assert manager.has_mutations is True
    manager.dialog.close()


def test_inspector_sections_use_svg_icons(qapp: QApplication) -> None:
    del qapp
    custom = _definition("material.custom", "Custom")
    service = _FakeMaterialService(project=(custom,))
    editor, widget = _initialize_editor(service)

    arrows = widget.findChildren(
        QLabel,
        "CraniozCollapsibleSectionArrow",
    )

    assert len(arrows) == 5
    assert all(arrow.text() == "" for arrow in arrows)
    assert all(arrow.pixmap().isNull() is False for arrow in arrows)
    editor.dispose()


def test_builtin_sections_remain_interactive_while_controls_are_read_only(
    qapp: QApplication,
) -> None:
    del qapp
    bone = _definition(
        "builtin.material.bone",
        "Bone",
        origin=MaterialOrigin.BUILT_IN,
    )
    service = _FakeMaterialService(built_in=(bone,))
    editor, widget = _initialize_editor(service)

    visual_section = widget.findChild(
        CollapsibleSection,
        "material_editor.inspector.group.visual",
    )
    opacity_slider = widget.findChild(
        QSlider,
        "material_editor.inspector.field.opacity.slider",
    )
    assert visual_section is not None
    assert opacity_slider is not None

    assert visual_section.isEnabled() is True
    assert visual_section.expanded is False
    assert opacity_slider.isEnabled() is False

    visual_section.toggle()

    assert visual_section.expanded is True
    assert _active_inspector(editor).has_unsaved_changes is False
    editor.dispose()
