"""Material Editor.

Manages Material Definitions through the Material System. The Material
Editor defines and organizes reusable materials; object assignment remains
the responsibility of the Object Properties Editor.
"""

from __future__ import annotations

import logging
from typing import Any

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QInputDialog, QMessageBox, QWidget

from cranioz.application.commands.base import CommandDispatchError
from cranioz.application.material.contracts import MaterialApplicationService
from cranioz.application.material.identity import new_project_material_id
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    VisualProperties,
)
from cranioz.domain.material.errors import (
    BuiltInMaterialImmutable,
    MaterialDefinitionAlreadyExists,
    MaterialDefinitionInUse,
    MaterialDefinitionNotFound,
    MaterialDomainError,
    MaterialRevisionConflict,
)
from cranioz.editors.builtin.material.browser import MaterialBrowserEntry
from cranioz.editors.builtin.material.inspector import MaterialDefinitionInspector
from cranioz.editors.builtin.material.presets_dialog import MaterialPresetsDialog
from cranioz.editors.builtin.material.widget import MaterialEditorWidget
from cranioz.editors.core.editor.base_editor import Editor
from cranioz.editors.core.editor.editor_context import EditorContext
from cranioz.editors.core.editor.editor_metadata import MATERIAL_EDITOR_ID

_logger = logging.getLogger(__name__)


class _MaterialEditorSignals(QObject):
    """Qt signal carrier for MaterialEditor."""

    materials_changed = Signal()


class MaterialEditor(Editor):
    """Independent Editor for creating and managing Material Definitions."""

    def __init__(
        self,
        editor_id: str = MATERIAL_EDITOR_ID,
        title: str = "Materials",
    ) -> None:
        super().__init__(editor_id=editor_id, title=title)
        self._material_signals = _MaterialEditorSignals()
        self.materials_changed = self._material_signals.materials_changed
        self._context: EditorContext | None = None
        self._service: MaterialApplicationService | None = None
        self._content: MaterialEditorWidget | None = None
        self._presets_dialog: MaterialPresetsDialog | None = None
        self._entries: tuple[MaterialBrowserEntry, ...] = ()
        self._built_in_definitions: dict[str, MaterialDefinition] = {}
        self._project_definitions: dict[str, MaterialDefinition] = {}
        self._selected_id: str | None = None
        self._new_draft: MaterialDefinition | None = None

    # ----- Editor lifecycle -----------------------------------------

    def initialize(self, context: EditorContext) -> None:
        self._context = context
        self._service = context.material_service
        _logger.info("Material Editor initialized: editor_id=%s", self.editor_id)

    def content_widget(self) -> QWidget:
        if self._content is None:
            context = self._context
            if context is None:
                raise RuntimeError(
                    "MaterialEditor.initialize() must be called before content_widget()"
                )
            self._content = MaterialEditorWidget(
                translation_service=context.translation_service,
                icon_provider=context.icon_provider,
            )
            self._content.apply_requested.connect(self.apply_current)
            self._content.revert_requested.connect(self.revert_current)
            self._content.open_presets_requested.connect(
                self._on_open_presets_requested
            )
            self.refresh_materials()
        return self._content

    def activate(self) -> None:
        _logger.info("Material Editor activated: editor_id=%s", self.editor_id)
        self.refresh_materials()

    def refresh_scene(self) -> None:
        """Refresh material lists and usage counts after Scene changes."""
        self.refresh_materials()

    def dispose(self) -> None:
        _logger.info("Material Editor disposed: editor_id=%s", self.editor_id)
        if self._presets_dialog is not None:
            self._presets_dialog.deleteLater()
            self._presets_dialog = None
        if self._content is not None:
            self._content.setParent(None)
            self._content.deleteLater()
            self._content = None
        self._context = None
        self._service = None
        self._built_in_definitions.clear()
        self._project_definitions.clear()
        self._entries = ()
        self._selected_id = None
        self._new_draft = None

    # ----- Public operations ----------------------------------------

    @property
    def current_definition(self) -> MaterialDefinition | None:
        """Return the definition or draft currently shown in the inspector."""
        return self._content.current_definition if self._content is not None else None

    @property
    def inspector(self) -> MaterialDefinitionInspector | None:
        """Return the embedded inspector."""
        return self._content.inspector if self._content is not None else None

    @property
    def presets_dialog(self) -> MaterialPresetsDialog | None:
        """Return the active floating presets window, if open."""
        return self._presets_dialog

    def refresh_materials(self, *, force_inspector_refresh: bool = False) -> None:
        """Reload the catalog, Project library, and object usage information."""
        content = self._content
        if content is None:
            return
        service = self._service
        if service is None:
            content.show_status(
                self._tr(
                    "status.unavailable",
                    "The Project Material Library is not available.",
                ),
                error=True,
            )
            return

        try:
            built_in = service.list_built_in_definitions()
            project = service.list_definitions()
            definitions = (*built_in, *project)
            usage = {
                definition.id: service.list_referencing_object_ids(definition.id)
                for definition in definitions
            }
        except Exception as exc:
            _logger.exception("Cannot load material library")
            content.show_status(
                self._tr(
                    "status.load_failed",
                    "The material library could not be loaded: {detail}",
                    detail=str(exc),
                ),
                error=True,
            )
            return

        self._built_in_definitions = {
            definition.id: definition for definition in built_in
        }
        self._project_definitions = {
            definition.id: definition for definition in project
        }
        entries = tuple(
            MaterialBrowserEntry(
                definition=definition,
                used_by=usage.get(definition.id, ()),
            )
            for definition in definitions
        )
        self._entries = entries
        content.clear_status()
        preserve_inspector = (
            not force_inspector_refresh and content.has_unsaved_changes
        )
        if preserve_inspector:
            self._sync_presets_browser()
            return

        if self._new_draft is None:
            known_ids = {definition.id for definition in definitions}
            if self._selected_id not in known_ids:
                self._selected_id = (
                    project[0].id
                    if project
                    else (built_in[0].id if built_in else None)
                )
        else:
            self._selected_id = None

        self._sync_presets_browser()
        selected = self._definition_for(self._selected_id)
        content.show_definition(selected)

    def create_draft(self, *, confirm: bool = True) -> MaterialDefinition | None:
        """Start a new Project-owned definition draft in the inspector."""
        content = self._content
        service = self._service
        if content is None or service is None:
            return None
        if confirm and content.has_unsaved_changes and not self._confirm_discard():
            return None

        definition = MaterialDefinition(
            id=new_project_material_id(self._all_definition_ids()),
            name=self._tr("defaults.new_material_name", "New material"),
            description="",
            classification=MaterialClassification(("Uncategorized",)),
            visual_properties=VisualProperties(),
            provenance=MaterialProvenance(origin=MaterialOrigin.PROJECT),
        )
        self._new_draft = definition
        self._selected_id = None
        dialog = self._presets_dialog
        if dialog is not None:
            dialog.browser.select_material(None)
        content.show_definition(
            definition,
            is_new=True,
            immutable=False,
        )
        content.clear_status()
        return definition

    def duplicate_material(
        self,
        source_id: str,
        new_name: str,
    ) -> MaterialDefinition | None:
        """Duplicate an existing definition into the Project library."""
        content = self._content
        service = self._service
        if content is None or service is None:
            return None
        normalized_name = new_name.strip()
        if not normalized_name:
            self._show_presets_status(
                self._tr("validation.name_required", "Name is required."),
                error=True,
            )
            return None
        if self._definition_for(source_id) is None:
            self._show_presets_status(
                self._tr("status.material_not_found", "The material was not found."),
                error=True,
            )
            return None

        try:
            duplicate = service.duplicate_definition(
                source_id,
                new_project_material_id(self._all_definition_ids()),
                normalized_name,
            )
        except Exception as exc:
            self._report_operation_error("Duplicate material", exc, source_id)
            return None

        self._new_draft = None
        self._selected_id = duplicate.id
        self.refresh_materials(force_inspector_refresh=True)
        self._show_presets_status(
            self._tr("status.duplicated", "Material duplicated."),
        )
        self.materials_changed.emit()
        return duplicate

    def delete_material(self, material_id: str) -> bool:
        """Delete an unused Project-owned material definition."""
        content = self._content
        service = self._service
        if content is None or service is None:
            return False
        definition = self._definition_for(material_id)
        if definition is None:
            self._show_presets_status(
                self._tr("status.material_not_found", "The material was not found."),
                error=True,
            )
            return False
        if definition.is_builtin:
            self._show_presets_status(
                self._tr(
                    "status.built_in_immutable",
                    "Built-in materials are immutable and cannot be deleted.",
                ),
                error=True,
            )
            return False

        try:
            service.delete_definition(material_id)
        except Exception as exc:
            self._report_operation_error("Delete material", exc, material_id)
            return False

        self._new_draft = None
        self._selected_id = None
        self.refresh_materials(force_inspector_refresh=True)
        self._show_presets_status(self._tr("status.deleted", "Material deleted."))
        self.materials_changed.emit()
        return True

    def apply_current(self) -> bool:
        """Validate and commit the current inspector draft or edit."""
        content = self._content
        service = self._service
        inspector = self.inspector
        if content is None or service is None or inspector is None:
            return False
        base = inspector.definition
        if base is None:
            return False
        try:
            definition = inspector.build_definition()
        except ValueError as exc:
            self._show_inspector_status(str(exc), error=True)
            return False

        try:
            if inspector.is_new:
                saved = service.create_definition(definition)
                status = self._tr("status.created", "Material created.")
            else:
                saved = service.update_definition(
                    definition,
                    expected_revision=base.revision,
                )
                status = self._tr("status.updated", "Material updated.")
        except Exception as exc:
            self._handle_apply_error(exc, base.id)
            return False

        self._new_draft = None
        self._selected_id = saved.id
        self.refresh_materials(force_inspector_refresh=True)
        self._show_inspector_status(status)
        self.materials_changed.emit()
        return True

    def revert_current(self) -> None:
        """Discard temporary edits and restore the last accepted state."""
        content = self._content
        if content is None:
            return
        inspector = self.inspector
        if inspector is None:
            return
        base = inspector.definition
        if base is None:
            return
        if inspector.is_new:
            self._new_draft = None
            self._selected_id = None
            self.refresh_materials(force_inspector_refresh=True)
            self._show_inspector_status(
                self._tr("status.discarded", "Draft discarded."),
            )
            return

        definition = self._definition_for(base.id)
        if self._service is not None:
            definition = self._service.get_definition(base.id)
        if definition is None:
            self.refresh_materials(force_inspector_refresh=True)
            return
        self._selected_id = definition.id
        self._sync_presets_browser()
        content.show_definition(definition)
        content.clear_status()

    # ----- Browser signal handlers ----------------------------------

    def _on_create_requested(self) -> None:
        self.create_draft()

    def _on_open_presets_requested(self) -> None:
        self.open_presets()

    def open_presets(self) -> bool:
        """Open or raise the floating Material presets window."""
        content = self._content
        if content is None:
            return False
        dialog = self._ensure_presets_dialog()
        self._sync_presets_browser()
        dialog.show_beside(content)
        return True

    def _ensure_presets_dialog(self) -> MaterialPresetsDialog:
        dialog = self._presets_dialog
        if dialog is not None:
            return dialog
        content = self._content
        context = self._context
        if content is None or context is None:
            raise RuntimeError(
                "MaterialEditor must be initialized before opening presets"
            )
        dialog = MaterialPresetsDialog(
            translation_service=context.translation_service,
            icon_provider=context.icon_provider,
            parent=content,
        )
        dialog.selection_changed.connect(self._on_selection_changed)
        dialog.create_requested.connect(self._on_create_requested)
        dialog.duplicate_requested.connect(self._on_duplicate_requested)
        dialog.delete_requested.connect(self._on_delete_requested)
        dialog.finished.connect(self._on_presets_dialog_finished)
        self._presets_dialog = dialog
        self._sync_presets_browser()
        return dialog

    def _sync_presets_browser(self) -> None:
        dialog = self._presets_dialog
        if dialog is None:
            return
        dialog.browser.set_available(self._service is not None)
        dialog.browser.set_entries(
            self._entries,
            selected_id=self._selected_id,
        )
        if self._new_draft is not None:
            dialog.browser.select_material(None)

    def _on_selection_changed(self, material_id: object) -> None:
        if material_id is None:
            target: str | None = None
        elif isinstance(material_id, str):
            target = material_id
        else:
            return
        content = self._content
        if content is None:
            return
        if self._new_draft is None and target == self._selected_id:
            return
        if content.has_unsaved_changes and not self._confirm_discard():
            restore_id = self._selected_id if self._new_draft is None else None
            dialog = self._presets_dialog
            if dialog is not None:
                dialog.browser.select_material(restore_id)
            return

        self._new_draft = None
        self._selected_id = target
        if target is None:
            content.show_definition(None)
            return
        self._show_definition_for_id(target)

    def _show_definition_for_id(self, material_id: str) -> bool:
        definition = self._definition_for(material_id)
        if definition is None and self._service is not None:
            definition = self._service.get_definition(material_id)
        if definition is None:
            self._show_presets_status(
                self._tr(
                    "status.material_not_found",
                    "The material was not found.",
                ),
                error=True,
            )
            return False
        content = self._content
        if content is not None:
            content.show_definition(definition)
            content.clear_status()
        return True

    def _on_presets_dialog_finished(self, _result: int = 0) -> None:
        dialog = self._presets_dialog
        if dialog is None:
            return
        self._presets_dialog = None
        dialog.deleteLater()

    def _on_duplicate_requested(self, material_id: str) -> None:
        content = self._content
        source = self._definition_for(material_id)
        if content is None or source is None:
            return
        parent: QWidget = (
            self._presets_dialog
            if self._presets_dialog is not None
            else content
        )
        default_name = self._tr(
            "dialog.duplicate.default_name",
            "{name} Copy",
            name=source.name,
        )
        new_name, accepted = QInputDialog.getText(
            parent,
            self._tr("dialog.duplicate.title", "Duplicate material"),
            self._tr("dialog.duplicate.prompt", "Name for the duplicated material:"),
            text=default_name,
        )
        if not accepted:
            return
        self.duplicate_material(material_id, new_name)

    def _on_delete_requested(self, material_id: str) -> None:
        content = self._content
        definition = self._definition_for(material_id)
        if content is None or definition is None:
            return
        parent: QWidget = (
            self._presets_dialog
            if self._presets_dialog is not None
            else content
        )
        answer = QMessageBox.question(
            parent,
            self._tr("dialog.delete.title", "Delete material"),
            self._tr(
                "dialog.delete.message",
                "Delete material “{name}” from the Project library?",
                name=definition.name,
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.delete_material(material_id)

    # ----- Error handling -------------------------------------------

    def _handle_apply_error(self, exc: Exception, material_id: str) -> None:
        root = self._root_cause(exc)
        if isinstance(root, MaterialRevisionConflict):
            self.refresh_materials(force_inspector_refresh=True)
            self._show_inspector_status(
                self._tr(
                    "status.conflict",
                    "The material was changed elsewhere. "
                    "The current definition has been reloaded.",
                ),
                error=True,
            )
            return
        if isinstance(exc, MaterialDomainError):
            self._report_operation_error(
                "Update material",
                exc,
                material_id,
                show_in_presets=False,
            )
            return
        if isinstance(exc, CommandDispatchError):
            _logger.exception(
                "Material update rejected: material_id=%s",
                material_id,
            )
            self._report_operation_error(
                "Update material",
                root,
                material_id,
                show_in_presets=False,
            )
            return
        _logger.exception(
            "Unexpected Material update failure: material_id=%s",
            material_id,
        )
        self._show_inspector_status(
            self._tr(
                "status.unexpected_error",
                "The material operation failed: {detail}",
                detail=str(exc),
            ),
            error=True,
        )

    def _report_operation_error(
        self,
        operation: str,
        exc: BaseException,
        material_id: str | None = None,
        *,
        show_in_presets: bool = True,
    ) -> None:
        root = self._root_cause(exc)
        _logger.error(
            "%s failed: material_id=%s error=%s",
            operation,
            material_id,
            root,
        )
        if self._content is None:
            return
        show_status = (
            self._show_presets_status
            if show_in_presets
            else self._show_inspector_status
        )
        if isinstance(root, MaterialDefinitionInUse):
            definition = self._definition_for(root.material_id)
            display_name = definition.name if definition is not None else root.material_id
            show_status(
                self._tr(
                    "dialog.material_in_use.message",
                    "Material “{name}” is assigned to: {objects}",
                    name=display_name,
                    objects=", ".join(root.object_ids),
                ),
                error=True,
            )
            return
        if isinstance(root, BuiltInMaterialImmutable):
            show_status(
                self._tr(
                    "status.built_in_immutable",
                    "Built-in materials are immutable and cannot be deleted.",
                ),
                error=True,
            )
            return
        if isinstance(root, MaterialDefinitionNotFound):
            show_status(
                self._tr("status.material_not_found", "The material was not found."),
                error=True,
            )
            return
        if isinstance(root, MaterialDefinitionAlreadyExists):
            show_status(
                self._tr(
                    "status.material_already_exists",
                    "A material with this identifier already exists.",
                ),
                error=True,
            )
            return
        if isinstance(root, MaterialRevisionConflict):
            show_status(
                self._tr(
                    "status.conflict",
                    "The material was changed elsewhere. The current definition has been reloaded.",
                ),
                error=True,
            )
            return
        show_status(
            self._tr(
                "status.operation_failed",
                "Operation failed: {detail}",
                detail=str(root),
            ),
            error=True,
        )

    def _show_inspector_status(self, message: str, *, error: bool = False) -> None:
        content = self._content
        if content is not None:
            content.show_status(message, error=error)

    def _show_presets_status(self, message: str, *, error: bool = False) -> None:
        dialog = self._presets_dialog
        if dialog is not None:
            dialog.show_status(message, error=error)
            return
        self._show_inspector_status(message, error=error)

    def _confirm_discard(self) -> bool:
        content = self._content
        if content is None:
            return False
        parent: QWidget = (
            self._presets_dialog
            if self._presets_dialog is not None
            else content
        )
        answer = QMessageBox.question(
            parent,
            self._tr("dialog.unsaved.title", "Unsaved changes"),
            self._tr(
                "dialog.unsaved.message",
                "Discard unsaved changes to the current material?",
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    # ----- Helpers ---------------------------------------------------

    def _definition_for(self, material_id: str | None) -> MaterialDefinition | None:
        if material_id is None:
            return None
        definition = self._project_definitions.get(material_id)
        if definition is not None:
            return definition
        return self._built_in_definitions.get(material_id)

    def _all_definition_ids(self) -> set[str]:
        return set(self._built_in_definitions) | set(self._project_definitions)

    @staticmethod
    def _root_cause(exc: BaseException) -> BaseException:
        current = exc
        while current.__cause__ is not None:
            current = current.__cause__
        return current

    def _tr(self, key: str, source: str, **params: Any) -> str:
        context = self._context
        if context is None or context.translation_service is None:
            return source.format(**params) if params else source
        return context.translation_service.tr(
            f"material_editor.{key}",
            source,
            **params,
        )
