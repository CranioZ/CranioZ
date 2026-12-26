"""Full material preset manager hosted inside MaterialLibraryDialog."""

from __future__ import annotations

import json
import logging
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.material.contracts import MaterialApplicationService
from cranioz.application.material.identity import new_project_material_id
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    VisualProperties,
)
from cranioz.editors.builtin.material.browser import (
    MaterialBrowserEntry,
    MaterialLibraryBrowser,
)
from cranioz.editors.builtin.material.inspector import MaterialDefinitionInspector
from cranioz.editors.builtin.material.preview import MaterialPreviewWidget
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.infrastructure.material.serialization import (
    MaterialSerializationError,
    material_library_from_dict,
    material_library_to_dict,
)
from cranioz.ui.dialogs.modules.material_library_dialog import MaterialLibraryDialog
from cranioz.ui.icons.catalog import svg_icon_path
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.icons.svg import default_svg_icons_root
from cranioz.ui.theme.service import ThemeService

_logger = logging.getLogger(__name__)
_ACTION_ICON_SIZE = QSize(16, 16)


class MaterialLibraryManager:
    """Compose the full material preset manager dialog."""

    def __init__(
        self,
        service: MaterialApplicationService,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        theme_service: ThemeService | None = None,
        initial_selected_id: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        self._service = service
        self._translation_service = translation_service
        self._icon_provider = icon_provider
        self._theme_service = theme_service
        self._entries: tuple[MaterialBrowserEntry, ...] = ()
        self._definitions_by_id: dict[str, MaterialDefinition] = {}
        self._selected_id: str | None = initial_selected_id
        self._new_draft: MaterialDefinition | None = None
        self._has_mutations = False

        browser_panel = self._build_browser_panel()
        detail_panel = self._build_detail_panel()
        self._dialog = MaterialLibraryDialog(
            self._tr("dialog.library.title", "Material preset manager"),
            browser_panel=browser_panel,
            detail_panel=detail_panel,
            primary_action=self._tr("dialog.library.select", "Select"),
            cancel_action=self._tr("dialog.library.close", "Close"),
            parent=parent,
            icon_provider=self._icon_provider,
        )
        self.refresh(selected_id=initial_selected_id)

    @property
    def dialog(self) -> MaterialLibraryDialog:
        return self._dialog

    @property
    def browser(self) -> MaterialLibraryBrowser:
        return self._browser

    @property
    def preview(self) -> MaterialPreviewWidget:
        return self._preview

    @property
    def inspector(self) -> MaterialDefinitionInspector:
        return self._inspector

    @property
    def has_mutations(self) -> bool:
        return self._has_mutations

    def _build_browser_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("material_editor.dialog.browser_panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 6, 0)
        layout.setSpacing(6)

        self._browser = MaterialLibraryBrowser(
            translation_service=self._translation_service,
            icon_provider=self._icon_provider,
            parent=panel,
        )
        self._browser.selection_changed.connect(self._on_selection_changed)
        self._browser.create_requested.connect(self._on_create_requested)
        self._browser.duplicate_requested.connect(self._on_duplicate_requested)
        self._browser.delete_requested.connect(self._on_delete_requested)
        layout.addWidget(self._browser, 1)

        transfer = QHBoxLayout()
        transfer.setContentsMargins(0, 0, 0, 0)
        transfer.setSpacing(6)

        self._import_button = QPushButton(
            self._tr("dialog.action.import", "Import..."),
            panel,
        )
        self._import_button.setObjectName("material_editor.dialog.import")
        self._import_button.setProperty("class", "secondary")
        self._import_button.setIcon(self._icon("material.import"))
        self._import_button.setIconSize(_ACTION_ICON_SIZE)
        self._import_button.clicked.connect(self._on_import_clicked)
        transfer.addWidget(self._import_button)

        self._export_button = QPushButton(
            self._tr("dialog.action.export", "Export..."),
            panel,
        )
        self._export_button.setObjectName("material_editor.dialog.export")
        self._export_button.setProperty("class", "secondary")
        self._export_button.setIcon(self._icon("material.export"))
        self._export_button.setIconSize(_ACTION_ICON_SIZE)
        self._export_button.clicked.connect(self._on_export_clicked)
        transfer.addWidget(self._export_button)
        transfer.addStretch(1)
        layout.addLayout(transfer)
        return panel

    def _build_detail_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("material_editor.dialog.detail_panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(6, 0, 0, 0)
        layout.setSpacing(6)

        self._preview = MaterialPreviewWidget(
            panel,
            translation_service=self._translation_service,
            icon_provider=self._icon_provider,
            theme_service=self._theme_service,
        )
        self._preview.setObjectName("material_editor.dialog.preview")
        self._preview.setAccessibleName(
            self._tr("preview.accessible_name", "Material preview")
        )
        self._preview.set_placeholder(
            self._tr("preview.empty", "No material selected.")
        )
        layout.addWidget(self._preview)

        scroll = QScrollArea(panel)
        scroll.setObjectName("material_editor.dialog.inspector_scroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._inspector = MaterialDefinitionInspector(
            translation_service=self._translation_service,
            icon_provider=self._icon_provider,
            parent=scroll,
        )
        self._inspector.preview_changed.connect(self._on_preview_changed)
        self._inspector.dirty_changed.connect(self._update_actions)
        scroll.setWidget(self._inspector)
        layout.addWidget(scroll, 1)

        self._status_label = QLabel(panel)
        self._status_label.setObjectName("material_editor.dialog.status")
        self._status_label.setWordWrap(True)
        self._status_label.hide()
        layout.addWidget(self._status_label)

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(6)
        actions.addStretch(1)

        self._revert_button = QPushButton(
            self._tr("action.revert", "Revert"),
            panel,
        )
        self._revert_button.setObjectName("material_editor.dialog.revert")
        self._revert_button.setProperty("class", "secondary")
        self._revert_button.setIcon(self._icon("material.revert"))
        self._revert_button.setIconSize(_ACTION_ICON_SIZE)
        self._revert_button.clicked.connect(self.revert_current)
        actions.addWidget(self._revert_button)

        self._apply_button = QPushButton(
            self._tr("action.apply", "Apply"),
            panel,
        )
        self._apply_button.setObjectName("material_editor.dialog.apply")
        self._apply_button.clicked.connect(self.apply_current)
        actions.addWidget(self._apply_button)
        layout.addLayout(actions)
        return panel

    # ----- Data operations ------------------------------------------

    def refresh(self, *, selected_id: str | None = None) -> None:
        built_in = self._service.list_built_in_definitions()
        project = self._service.list_definitions()
        definitions = (*built_in, *project)
        self._definitions_by_id = {d.id: d for d in definitions}
        self._entries = tuple(
            MaterialBrowserEntry(
                definition=definition,
                used_by=self._service.list_referencing_object_ids(definition.id),
            )
            for definition in definitions
        )
        target_id = selected_id if selected_id is not None else self._selected_id
        if target_id not in self._definitions_by_id:
            target_id = definitions[0].id if definitions else None
        self._selected_id = target_id
        self._new_draft = None
        self._browser.set_entries(self._entries, selected_id=target_id)
        self._show_definition(self._definitions_by_id.get(target_id) if target_id else None)
        self._dialog.set_selected_material_id(target_id)
        self._update_actions()

    def create_draft(self) -> MaterialDefinition:
        draft = MaterialDefinition(
            id=new_project_material_id(set(self._definitions_by_id)),
            name=self._tr("defaults.new_material_name", "New material"),
            description="",
            classification=MaterialClassification(("Uncategorized",)),
            visual_properties=VisualProperties(),
            provenance=MaterialProvenance(origin=MaterialOrigin.PROJECT),
        )
        self._new_draft = draft
        self._selected_id = None
        self._browser.select_material(None)
        self._show_definition(draft, is_new=True, immutable=False)
        self._dialog.set_selected_material_id(None)
        self._clear_status()
        self._update_actions()
        return draft

    def duplicate_material(self, source_id: str, new_name: str) -> MaterialDefinition | None:
        normalized = new_name.strip()
        if not normalized or source_id not in self._definitions_by_id:
            return None
        try:
            duplicate = self._service.duplicate_definition(
                source_id,
                new_project_material_id(set(self._definitions_by_id)),
                normalized,
            )
        except Exception as exc:
            self._show_status(str(exc), error=True)
            return None
        self._has_mutations = True
        self.refresh(selected_id=duplicate.id)
        self._show_status(self._tr("status.duplicated", "Material duplicated."))
        return duplicate

    def delete_material(self, material_id: str) -> bool:
        definition = self._definitions_by_id.get(material_id)
        if definition is None or definition.is_builtin:
            return False
        try:
            self._service.delete_definition(material_id)
        except Exception as exc:
            self._show_status(str(exc), error=True)
            return False
        self._has_mutations = True
        self.refresh(selected_id=None)
        self._show_status(self._tr("status.deleted", "Material deleted."))
        return True

    def apply_current(self) -> bool:
        base = self._inspector.definition
        if base is None:
            return False
        try:
            definition = self._inspector.build_definition()
        except ValueError as exc:
            self._show_status(str(exc), error=True)
            return False

        try:
            if self._inspector.is_new:
                saved = self._service.create_definition(definition)
                message = self._tr("status.created", "Material created.")
            else:
                saved = self._service.update_definition(definition, base.revision)
                message = self._tr("status.saved", "Material saved.")
        except Exception as exc:
            self._show_status(str(exc), error=True)
            return False

        self._has_mutations = True
        self.refresh(selected_id=saved.id)
        self._show_status(message)
        return True

    def revert_current(self) -> None:
        if self._new_draft is not None:
            self._new_draft = None
            target = next(iter(self._definitions_by_id), None)
            self.refresh(selected_id=target)
            return
        if self._selected_id is not None:
            self._show_definition(self._definitions_by_id.get(self._selected_id))
            self._clear_status()
            self._update_actions()

    def export_material(self, material_id: str, path: Path) -> bool:
        definition = self._definitions_by_id.get(material_id)
        if definition is None:
            return False
        payload = material_library_to_dict((definition,))
        try:
            path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as exc:
            self._show_status(str(exc), error=True)
            return False
        self._show_status(
            self._tr("dialog.status.exported", "Material exported.")
        )
        return True

    def import_materials(self, path: Path) -> tuple[MaterialDefinition, ...]:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            definitions = material_library_from_dict(raw)
        except (OSError, json.JSONDecodeError, MaterialSerializationError) as exc:
            self._show_status(str(exc), error=True)
            return ()

        known_ids = set(self._definitions_by_id)
        imported: list[MaterialDefinition] = []
        for definition in definitions:
            target_id = (
                new_project_material_id(known_ids)
                if definition.id in known_ids
                else definition.id
            )
            provenance = (
                replace(definition.provenance, origin=MaterialOrigin.IMPORTED)
                if definition.provenance is not None
                else MaterialProvenance(origin=MaterialOrigin.IMPORTED)
            )
            candidate = replace(
                definition,
                id=target_id,
                provenance=provenance,
                version=1,
                revision=0,
            )
            try:
                saved = self._service.create_definition(candidate)
            except Exception as exc:
                _logger.exception("Failed to import material: id=%s", target_id)
                self._show_status(str(exc), error=True)
                continue
            known_ids.add(saved.id)
            imported.append(saved)

        if imported:
            self._has_mutations = True
            self.refresh(selected_id=imported[-1].id)
            self._show_status(
                self._tr(
                    "dialog.status.imported",
                    "Imported {count} material(s).",
                    count=len(imported),
                )
            )
        return tuple(imported)

    # ----- Event handlers -------------------------------------------

    def _on_selection_changed(self, material_id: object) -> None:
        selected = material_id if isinstance(material_id, str) and material_id else None
        if selected == self._selected_id and self._new_draft is None:
            return
        if self._inspector.has_unsaved_changes and not self._confirm_discard():
            self._browser.select_material(self._selected_id)
            return
        self._new_draft = None
        self._selected_id = selected
        self._show_definition(self._definitions_by_id.get(selected) if selected else None)
        self._dialog.set_selected_material_id(selected)
        self._clear_status()
        self._update_actions()

    def _on_create_requested(self) -> None:
        if self._inspector.has_unsaved_changes and not self._confirm_discard():
            return
        self.create_draft()

    def _on_duplicate_requested(self, material_id: str) -> None:
        source = self._definitions_by_id.get(material_id)
        if source is None:
            return
        default_name = self._tr(
            "dialog.duplicate.default_name",
            "{name} Copy",
            name=source.name,
        )
        new_name, accepted = QInputDialog.getText(
            self._dialog,
            self._tr("dialog.duplicate.title", "Duplicate material"),
            self._tr("dialog.duplicate.prompt", "Name for the duplicated material:"),
            text=default_name,
        )
        if accepted:
            self.duplicate_material(material_id, new_name)

    def _on_delete_requested(self, material_id: str) -> None:
        definition = self._definitions_by_id.get(material_id)
        if definition is None:
            return
        answer = QMessageBox.question(
            self._dialog,
            self._tr("dialog.delete.title", "Delete material"),
            self._tr(
                "dialog.delete.message",
                'Delete material "{name}" from the Project library?',
                name=definition.name,
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.delete_material(material_id)

    def _on_import_clicked(self, _checked: bool = False) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self._dialog,
            self._tr("dialog.import.title", "Import materials"),
            "",
            self._tr("dialog.file_filter", "JSON files (*.json)"),
        )
        if file_path:
            self.import_materials(Path(file_path))

    def _on_export_clicked(self, _checked: bool = False) -> None:
        if self._selected_id is None:
            return
        definition = self._definitions_by_id.get(self._selected_id)
        if definition is None:
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self._dialog,
            self._tr("dialog.export.title", "Export material"),
            f"{definition.id}.json",
            self._tr("dialog.file_filter", "JSON files (*.json)"),
        )
        if file_path:
            self.export_material(self._selected_id, Path(file_path))

    def _on_preview_changed(self, properties: object) -> None:
        if properties is None or isinstance(properties, VisualProperties):
            self._preview.set_properties(properties)

    # ----- Helpers --------------------------------------------------

    def _show_definition(
        self,
        definition: MaterialDefinition | None,
        *,
        is_new: bool = False,
        immutable: bool | None = None,
    ) -> None:
        self._inspector.set_definition(
            definition,
            is_new=is_new,
            immutable=immutable,
        )
        if definition is not None and is_new:
            self._apply_button.setText(self._tr("action.create", "Create"))
            self._revert_button.setText(self._tr("action.discard", "Discard"))
        else:
            self._apply_button.setText(self._tr("action.apply", "Apply"))
            self._revert_button.setText(self._tr("action.revert", "Revert"))

    def _update_actions(self, *_args: object) -> None:
        editable = self._inspector.is_editable
        changed = self._inspector.has_unsaved_changes
        self._apply_button.setEnabled(editable and changed)
        self._revert_button.setEnabled(editable and changed)
        self._export_button.setEnabled(self._selected_id is not None)

    def _confirm_discard(self) -> bool:
        answer = QMessageBox.question(
            self._dialog,
            self._tr("dialog.discard.title", "Unsaved changes"),
            self._tr(
                "dialog.discard.message",
                "Discard unsaved changes to the current material?",
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _show_status(self, message: str, *, error: bool = False) -> None:
        self._status_label.setText(message)
        self._status_label.setVisible(bool(message))
        self._status_label.setProperty(
            "class",
            "feedback_error" if error else "feedback_success",
        )
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    def _clear_status(self) -> None:
        self._status_label.clear()
        self._status_label.hide()

    def _icon(self, name: str) -> QIcon:
        if self._icon_provider is not None:
            icon = self._icon_provider.icon(
                name,
                size=_ACTION_ICON_SIZE.width(),
                state=IconState.DEFAULT,
            )
            if not icon.isNull():
                return icon
        return QIcon(str(svg_icon_path(name, default_svg_icons_root())))

    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._translation_service is None:
            return source.format(**params) if params else source
        return self._translation_service.tr(
            f"material_editor.{key}",
            source,
            **params,
        )
