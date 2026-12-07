"""Unified Import Window dialog.

Collects the user's import intent and produces an immutable ``ImportRequest``
on acceptance. It performs no category-specific processing, never reads
files, and never dispatches the import. Execution belongs to the Import
Application Service (Slice 4B.3.3).
"""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from cranioz.application.importing.contracts import (
    CategoryId,
    ImportContext,
    ImportOptions,
    ImportRequest,
    ImportSource,
    ProjectId,
    SubcategoryId,
)
from cranioz.application.importing.registry import ImportRegistry
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.dialogs.system.import_category_tree import ImportCategoryTree
from cranioz.ui.dialogs.system.import_source_panel import ImportSourcePanel


class ImportObjectsDialog(BaseDialog[ImportRequest]):
    """Unified Import Window.

    Presents the import categories/subcategories (left, hierarchical) and the
    source selection panel (right). The dialog returns an ``ImportRequest``
    on acceptance, or ``None`` when rejected.
    """

    def __init__(
        self,
        project_id: ProjectId,
        registry: ImportRegistry,
        *,
        translation_service: TranslationService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        self._project_id = project_id
        self._registry = registry
        self._tr_service = translation_service

        super().__init__(
            self._tr("import_dialog.title", "Import"),
            parent=parent,
        )

        self._category_id: CategoryId | None = None
        self._subcategory_id: SubcategoryId | None = None
        self._source: ImportSource | None = None

        self._tree = ImportCategoryTree(
            registry,
            translation_service=translation_service,
        )
        self._source_panel = ImportSourcePanel(
            translation_service=translation_service,
        )

        self.set_content(self._build_content())
        self.add_cancel_action()
        self.set_primary_action(
            self._tr("import_dialog.actions.import", "Import"),
            enabled=False,
        )

        self._tree.selection_changed.connect(self._on_selection_changed)
        self._source_panel.source_changed.connect(self._on_source_changed)

    # ----- Layout ---------------------------------------------------

    def _build_content(self) -> QWidget:
        content = QWidget(self)
        layout = QHBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        left = QWidget(content)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        left_layout.addWidget(self._tree, 1)
        layout.addWidget(left, 1)

        right = QWidget(content)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)
        right_layout.addWidget(self._source_panel, 1)
        layout.addWidget(right, 2)

        return content

    # ----- Events ---------------------------------------------------

    def _on_selection_changed(
        self,
        category_id: CategoryId | None,
        subcategory_id: SubcategoryId | None,
    ) -> None:
        self._category_id = category_id
        self._subcategory_id = subcategory_id
        if category_id is None or subcategory_id is None:
            self._source_panel.set_definition(None)
        else:
            definition = self._registry.definition(category_id, subcategory_id)
            self._source_panel.set_definition(definition)
        self._refresh_primary_action()

    def _on_source_changed(self, source: ImportSource | None) -> None:
        self._source = source
        self._refresh_primary_action()

    def _refresh_primary_action(self) -> None:
        reason = self._validation_reason()
        self.set_primary_action_enabled(reason is None, reason or "")

    def _validation_reason(self) -> str | None:
        if self._category_id is None or self._subcategory_id is None:
            return self._tr(
                "import_dialog.validation.no_category",
                "Select a category and a subcategory.",
            )
        if self._source is None:
            return self._tr(
                "import_dialog.validation.no_source",
                "Select the source of the data.",
            )
        return None

    # ----- Request --------------------------------------------------

    def _build_request(self) -> ImportRequest | None:
        if self._category_id is None or self._subcategory_id is None or self._source is None:
            return None
        return ImportRequest(
            context=ImportContext(
                project_id=self._project_id,
                category=self._category_id,
                subcategory=self._subcategory_id,
            ),
            source=self._source,
            options=ImportOptions(),
        )

    # ----- Translation ---------------------------------------------
    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._tr_service is None:
            try:
                return source.format(**params) if params else source
            except (KeyError, IndexError, ValueError):
                return source
        return self._tr_service.tr(key, source, **params)

    def retranslate_ui(self) -> None:
        previous_source = self._source
        super().retranslate_ui()
        self.setWindowTitle(self._tr("import_dialog.title", "Import"))
        if self._tree is not None:
            self._tree.retranslate_ui()
        if self._source_panel is not None:
            self._source_panel.retranslate_ui()
        if previous_source is not None and self._source is None:
            self._source = previous_source
        if self._primary_button is not None:
            self.set_primary_action(
                self._tr("import_dialog.actions.import", "Import"),
                enabled=self._primary_button.isEnabled(),
            )
        self._refresh_primary_action()
