"""Unit tests for the Material Editor UI (Slice 4B.4.9-B1)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QTreeWidget,
)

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
from cranioz.editors.builtin.material import MaterialEditor, MaterialEditorWidget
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
        )
    )
    widget = editor.content_widget()
    assert isinstance(widget, MaterialEditorWidget)
    return editor, widget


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
    assert widget.browser.visible_material_ids() == (bone.id, custom.id)

    tree = widget.findChild(QTreeWidget, "material_editor.browser.tree")
    assert tree is not None
    assert tree.topLevelItemCount() == 2
    assert tree.topLevelItem(0).text(0) == "Built-in (1)"
    assert tree.topLevelItem(1).text(0) == "Project (1)"
    assert tree.topLevelItem(1).child(0).text(2) == "In use (1)"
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
    editor, widget = _initialize_editor(service)

    widget.browser.set_search_text("titan")
    assert widget.browser.visible_material_ids() == (titanium.id,)

    widget.browser.set_search_text("")
    widget.browser.set_classification_filter("Polymer > PEEK")
    assert widget.browser.visible_material_ids() == (peek.id,)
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
    assert widget.inspector.is_new is True
    assert widget.inspector.has_unsaved_changes is True

    name = widget.findChild(QLineEdit, "material_editor.inspector.field.name")
    classification = widget.findChild(
        QLineEdit,
        "material_editor.inspector.field.classification",
    )
    mechanical = widget.findChild(
        QGroupBox,
        "material_editor.inspector.group.mechanical",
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

    name.setText("Custom Implant")
    classification.setText("Metallic > Titanium > Grade 5")
    mechanical.setChecked(True)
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
    assert widget.inspector.has_unsaved_changes is False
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

    assert widget.inspector.is_editable is False
    notice = widget.findChild(QLabel, "material_editor.inspector.immutable_notice")
    assert notice is not None
    assert notice.isHidden() is False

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
    assert widget.inspector.has_unsaved_changes is True

    assert editor.apply_current() is False

    assert editor.current_definition == original
    assert widget.inspector.has_unsaved_changes is False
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

    assert widget.inspector.preview.properties == custom.visual_properties
    opacity_spin = widget.findChild(
        QDoubleSpinBox,
        "material_editor.inspector.field.opacity",
    )
    assert opacity_spin is not None
    opacity_spin.setValue(0.42)

    preview_properties = widget.inspector.preview.properties
    assert preview_properties is not None
    assert preview_properties.opacity == pytest.approx(0.42)
    assert widget.inspector.has_unsaved_changes is True
    editor.dispose()
