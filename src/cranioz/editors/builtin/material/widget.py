"""Composite widget for the Material Editor."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QToolButton,
    QTreeWidget,
    QVBoxLayout,
    QWidget,
)

from cranioz.domain.material.definition import (
    MaterialDefinition,
    VisualProperties,
)
from cranioz.editors.builtin.material.browser import (
    MaterialBrowserEntry,
    MaterialLibraryBrowser,
)
from cranioz.editors.builtin.material.inspector import MaterialDefinitionInspector
from cranioz.editors.builtin.material.preview import MaterialPreviewWidget
from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.widgets.advanced.empty_area_double_click_filter import (
    EmptyAreaDoubleClickFilter,
)
from cranioz.ui.widgets.sections import CollapsibleSection, DragList


class MaterialEditorWidget(QWidget):
    """Compose the Material Library and Definition Inspector."""

    selection_changed = Signal(object)
    create_requested = Signal()
    duplicate_requested = Signal(str)
    delete_requested = Signal(str)
    apply_requested = Signal()
    revert_requested = Signal()
    expansion_requested = Signal()
    open_library_dialog_requested = Signal()

    def __init__(
        self,
        *,
        translation_service: TranslationService | None = None,
        icon_provider: IconProvider | None = None,
        theme_service: ThemeService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("material_editor.root")
        self._translation_service = translation_service

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        self._preview = MaterialPreviewWidget(
            self,
            translation_service=translation_service,
            icon_provider=icon_provider,
            theme_service=theme_service,
        )
        self._preview.setAccessibleName(self._tr("preview.accessible_name", "Material preview"))
        self._preview.set_placeholder(self._tr("preview.empty", "No material selected."))
        root.addWidget(self._preview)

        self._scroll = QScrollArea(self)
        self._scroll.setObjectName("material_editor.scroll")
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget(self._scroll)
        content.setObjectName("material_editor.content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 6, 0)
        content_layout.setSpacing(8)

        self._section_list = DragList(content)
        self._section_list.setObjectName("material_editor.inspector.sections")

        self._library_section = self._build_library_section(
            self._section_list,
            translation_service=translation_service,
            icon_provider=icon_provider,
        )
        self._section_list.add_section("library", self._library_section)

        self._inspector = MaterialDefinitionInspector(
            translation_service=translation_service,
            icon_provider=icon_provider,
            external_sections_host=True,
            parent=content,
        )
        self._inspector.preview_changed.connect(self._on_preview_changed)
        self._inspector.dirty_changed.connect(self._update_actions)
        for key, section in self._inspector.sections():
            self._section_list.add_section(key, section)
        for section in self._section_list.sections().values():
            section.set_expanded(False)

        content_layout.addWidget(self._section_list)
        content_layout.addWidget(self._inspector)
        content_layout.addStretch(1)

        self._scroll.setWidget(content)
        root.addWidget(self._scroll, 1)

        self._status_label = QLabel(self)
        self._status_label.setObjectName("material_editor.status")
        self._status_label.setWordWrap(True)
        self._status_label.hide()
        root.addWidget(self._status_label)

        self._build_footer(root)
        self._update_actions()
        self._install_expansion_double_click_filter()

    def _build_library_section(
        self,
        parent: QWidget,
        *,
        translation_service: TranslationService | None,
        icon_provider: IconProvider | None,
    ) -> CollapsibleSection:
        section = CollapsibleSection(
            self._tr("inspector.group.library", "Library"),
            expanded=False,
            icon_provider=icon_provider,
            parent=parent,
        )
        section.setObjectName("material_editor.inspector.group.library")
        self._open_library_button = self._build_open_library_button(
            section,
            icon_provider=icon_provider,
        )
        section.add_header_widget(self._open_library_button)

        body = QWidget(section)
        body.setObjectName("material_editor.inspector.section_body.library")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._selection_header = QWidget(body)
        self._selection_header.setObjectName("material_editor.inspector.selection_header")
        header_layout = QHBoxLayout(self._selection_header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(8)

        self._header_label = QLabel(self._selection_header)
        self._header_label.setObjectName("material_editor.inspector.header")
        self._header_label.setProperty("role", "title")
        header_layout.addWidget(self._header_label)

        immutable_description = self._tr(
            "inspector.immutable_notice",
            "Built-in materials are read-only. Duplicate this material to customize it.",
        )
        self._immutable_notice = QLabel(
            self._tr("inspector.read_only_badge", "Read-only"),
            self._selection_header,
        )
        self._immutable_notice.setObjectName("material_editor.inspector.immutable_notice")
        self._immutable_notice.setProperty("role", "caption")
        self._immutable_notice.setToolTip(immutable_description)
        self._immutable_notice.setAccessibleDescription(immutable_description)
        header_layout.addWidget(self._immutable_notice)
        header_layout.addStretch(1)
        self._selection_header.hide()
        layout.addWidget(self._selection_header)

        self._browser = MaterialLibraryBrowser(
            translation_service=translation_service,
            icon_provider=icon_provider,
            parent=body,
        )
        self._browser.setMinimumHeight(240)
        self._browser.selection_changed.connect(self.selection_changed.emit)
        self._browser.create_requested.connect(self.create_requested.emit)
        self._browser.duplicate_requested.connect(self.duplicate_requested.emit)
        self._browser.delete_requested.connect(self.delete_requested.emit)
        layout.addWidget(self._browser, 1)

        section.set_body_widget(body)
        return section

    def _build_open_library_button(
        self,
        parent: QWidget,
        *,
        icon_provider: IconProvider | None,
    ) -> QToolButton:
        button = QToolButton(parent)
        button.setObjectName("material_editor.inspector.library.open_in_window")
        button.setProperty("class", "compact-icon")
        button.setAutoRaise(True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setIconSize(QSize(16, 16))
        label = self._tr(
            "library.open_in_window",
            "Open material library in a separate window",
        )
        button.setToolTip(label)
        button.setAccessibleName(label)
        if icon_provider is not None:
            icon = icon_provider.icon(
                "material.open_in_window",
                size=16,
                state=IconState.DEFAULT,
            )
            if not icon.isNull():
                button.setIcon(icon)
            else:
                button.setText(
                    icon_provider.text_glyph("material.open_in_window") or "↗"
                )
        else:
            button.setText("↗")
        button.clicked.connect(self.open_library_dialog_requested.emit)
        return button

    def _build_footer(self, layout: QVBoxLayout) -> None:
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(6)
        footer.addStretch(1)

        self._revert_button = QPushButton(
            self._tr("action.revert", "Revert"),
            self,
        )
        self._revert_button.setObjectName("material_editor.inspector.action.revert")
        self._revert_button.setProperty("class", "secondary")
        self._revert_button.clicked.connect(self._emit_revert)
        footer.addWidget(self._revert_button)

        self._apply_button = QPushButton(
            self._tr("action.apply", "Apply"),
            self,
        )
        self._apply_button.setObjectName("material_editor.inspector.action.apply")
        self._apply_button.clicked.connect(self._emit_apply)
        footer.addWidget(self._apply_button)
        layout.addLayout(footer)

    def _install_expansion_double_click_filter(self) -> None:
        event_filter = EmptyAreaDoubleClickFilter(
            callback=self.expansion_requested.emit,
            parent=self,
        )
        event_filter.watch(
            self,
            is_empty=lambda widget, position: widget.childAt(position) is None,
        )
        scroll_content = self._scroll.widget()
        if scroll_content is not None:
            event_filter.watch(
                scroll_content,
                is_empty=lambda widget, position: widget.childAt(position) is None,
            )
        browser_tree = self._browser.findChild(
            QTreeWidget,
            "material_editor.browser.tree",
        )
        if browser_tree is not None:
            event_filter.watch(
                browser_tree.viewport(),
                is_empty=lambda _widget, position: browser_tree.itemAt(position) is None,
            )
        empty_state = self._inspector.findChild(
            QLabel,
            "material_editor.inspector.empty",
        )
        if empty_state is not None:
            event_filter.watch(empty_state)
        self._expansion_double_click_filter = event_filter

    # ----- Accessors ------------------------------------------------

    @property
    def browser(self) -> MaterialLibraryBrowser:
        """Return the embedded Material Library Browser."""
        return self._browser

    @property
    def inspector(self) -> MaterialDefinitionInspector:
        """Return the Material Definition Inspector."""
        return self._inspector

    @property
    def preview(self) -> MaterialPreviewWidget:
        """Return the material preview hosted by the Library section."""
        return self._preview

    @property
    def section_list(self) -> DragList:
        """Return the reorderable section list containing all editor sections."""
        return self._section_list

    @property
    def has_unsaved_changes(self) -> bool:
        """Return whether the inspector contains pending edits."""
        return self._inspector.has_unsaved_changes

    @property
    def current_definition(self) -> MaterialDefinition | None:
        """Return the definition or draft loaded in the inspector."""
        return self._inspector.definition

    # ----- State updates --------------------------------------------

    def set_library_available(self, available: bool) -> None:
        """Enable or disable the embedded library according to service availability."""
        self._browser.set_available(available)
        if not available:
            self._browser.set_entries((), selected_id=None)

    def set_entries(
        self,
        entries: Sequence[MaterialBrowserEntry],
        *,
        selected_id: str | None = None,
    ) -> None:
        """Replace the entries displayed by the embedded library."""
        self._browser.set_entries(entries, selected_id=selected_id)

    def select_material(self, material_id: str | None) -> None:
        """Select a library material without emitting a selection signal."""
        self._browser.select_material(material_id)

    def show_definition(
        self,
        definition: MaterialDefinition | None,
        *,
        is_new: bool = False,
        immutable: bool | None = None,
    ) -> None:
        """Display a definition or draft and update editor-level presentation."""
        self._inspector.set_definition(
            definition,
            is_new=is_new,
            immutable=immutable,
        )
        self._update_selection_header(definition, is_new=is_new, immutable=immutable)
        self._update_action_labels(definition, is_new=is_new)
        self._update_actions()

    def show_status(self, message: str, *, error: bool = False) -> None:
        """Show a status or error message."""
        self._status_label.setText(message)
        self._status_label.setVisible(bool(message))
        self._status_label.setProperty(
            "class",
            "feedback_error" if error else "feedback_success",
        )
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    def clear_status(self) -> None:
        """Clear the status message."""
        self._status_label.clear()
        self._status_label.hide()

    def _update_selection_header(
        self,
        definition: MaterialDefinition | None,
        *,
        is_new: bool,
        immutable: bool | None,
    ) -> None:
        if definition is None:
            self._selection_header.hide()
            return

        is_immutable = definition.is_builtin if immutable is None else immutable
        if is_new:
            title_key, fallback = "inspector.header.new", "New material"
        elif is_immutable:
            title_key, fallback = "inspector.header.built_in", "Built-in material"
        else:
            title_key, fallback = "inspector.header.edit", "Edit material"
        self._header_label.setText(self._tr(title_key, fallback))
        self._immutable_notice.setVisible(is_immutable)
        self._selection_header.show()

    def _update_action_labels(
        self,
        definition: MaterialDefinition | None,
        *,
        is_new: bool,
    ) -> None:
        if definition is not None and is_new:
            self._apply_button.setText(self._tr("action.create", "Create"))
            self._revert_button.setText(self._tr("action.discard", "Discard"))
            return
        self._apply_button.setText(self._tr("action.apply", "Apply"))
        self._revert_button.setText(self._tr("action.revert", "Revert"))

    def _update_actions(self, *_args: object) -> None:
        editable = self._inspector.is_editable
        changed = self._inspector.has_unsaved_changes
        self._apply_button.setEnabled(editable and changed)
        self._revert_button.setEnabled(editable and changed)

    def _on_preview_changed(self, properties: object) -> None:
        if properties is None or isinstance(properties, VisualProperties):
            self._preview.set_properties(properties)

    def _emit_apply(self, _checked: bool = False) -> None:
        self.apply_requested.emit()

    def _emit_revert(self, _checked: bool = False) -> None:
        self.revert_requested.emit()

    def _tr(self, key: str, source: str, **params: object) -> str:
        if self._translation_service is None:
            return source.format(**params) if params else source
        return self._translation_service.tr(
            f"material_editor.{key}",
            source,
            **params,
        )
