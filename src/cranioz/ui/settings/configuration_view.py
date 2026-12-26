"""Shared settings view: navigation plus collapsible section cards."""

from __future__ import annotations

import copy
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import (
    ConfigurationError,
    ConfigurationValidationError,
)
from cranioz.application.configuration.manager import ConfigurationManager, PendingChange
from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDefinition,
    SettingOwnerType,
)
from cranioz.infrastructure.i18n import tr
from cranioz.modules.core.module_state import ModuleState
from cranioz.modules.core.registry.module_registry import ModuleRegistry
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.settings.catalog import build_settings_catalog, editable_scope
from cranioz.ui.settings.controls import SettingField
from cranioz.ui.settings.descriptors import (
    SettingsGroupDescriptor,
    SettingsItemDescriptor,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
    resolve_setting_text,
)
from cranioz.ui.settings.navigation import SettingsNavigation
from cranioz.ui.widgets.sections import CollapsibleSection


class ConfigurationView(QWidget):
    """Host-independent presentation of settings pages and sections.

    The view owns navigation, search, and page rendering. Values, validation,
    resolution, pending changes, and persistence stay in
    ``ConfigurationManager``; the view forwards edits and reflects the
    manager's state. It does not know whether its host is the modal
    Preferences Window or the Workspace Settings Editor.
    """

    page_changed = Signal(str)
    pending_changed = Signal(bool)
    state_changed = Signal()

    def __init__(
        self,
        *,
        icon_provider: IconProvider,
        configuration_manager: ConfigurationManager,
        configuration_context: ConfigurationContext,
        groups: tuple[SettingsGroupDescriptor, ...] | None = None,
        module_registry: ModuleRegistry | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("cranioz.settings.view")
        self.setProperty("role", "settings-view")

        self._icon_provider = icon_provider
        self._manager = configuration_manager
        self._context = configuration_context
        self._custom_groups = groups
        self._module_registry = module_registry
        self._pages: dict[str, SettingsPageDescriptor] = {}
        self._sections: dict[str, CollapsibleSection] = {}
        self._section_descriptors: dict[str, SettingsSectionDescriptor] = {}
        self._section_fields: dict[str, list[SettingField]] = {}
        self._fields: dict[str, SettingField] = {}
        self._field_definitions: dict[str, SettingDefinition] = {}
        self._field_scopes: dict[str, ConfigurationScope] = {}
        self._field_sections: dict[str, str] = {}
        self._section_expansion: dict[tuple[str, str], bool] = {}
        self._pre_search_expansion: dict[tuple[str, str], bool] | None = None
        self._search_terms: tuple[str, ...] = ()
        self._current_page_id: str | None = None

        self._splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self._splitter.setObjectName("cranioz.settings.splitter")
        self._splitter.setProperty("class", "settings-splitter")
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(4)

        self._navigation = SettingsNavigation(
            (),
            icon_provider=icon_provider,
            parent=self._splitter,
        )
        self._navigation.setMinimumWidth(180)
        self._navigation.setMaximumWidth(320)
        self._navigation.page_selected.connect(self._on_page_selected)
        self._navigation.search_changed.connect(self._on_search_changed)
        self._splitter.addWidget(self._navigation)
        self._splitter.addWidget(self._build_content_panel())
        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)
        self._splitter.setSizes([220, 680])

        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self._splitter)

        self.set_catalog(self._derive_catalog())

    def _derive_catalog(self) -> tuple[SettingsGroupDescriptor, ...]:
        if self._custom_groups is not None:
            return self._custom_groups
        definitions = list(self._manager.list_definitions())
        if self._module_registry is not None:
            filtered: list[SettingDefinition] = []
            for definition in definitions:
                if definition.owner_type is not SettingOwnerType.MODULE:
                    filtered.append(definition)
                    continue
                manifest = self._module_registry.get(definition.owner_id)
                state = self._module_registry.state(definition.owner_id)
                if manifest is not None and state in (
                    ModuleState.REGISTERED,
                    ModuleState.LOADED,
                    ModuleState.ACTIVE,
                    ModuleState.DEACTIVATED,
                ):
                    filtered.append(definition)
            definitions = filtered
        return build_settings_catalog(
            definitions,
            context=self._context,
        )

    def _build_content_panel(self) -> QFrame:
        panel = QFrame(self._splitter)
        panel.setObjectName("cranioz.settings.content_panel")
        panel.setProperty("role", "settings-content-panel")
        panel.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(12, 12, 12, 12)
        panel_layout.setSpacing(0)

        self._scroll = QScrollArea(panel)
        self._scroll.setObjectName("cranioz.settings.page_scroll")
        self._scroll.setProperty("role", "settings-page-scroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._page_container = QWidget(self._scroll)
        self._page_container.setObjectName("cranioz.settings.page_container")
        self._page_container.setProperty("role", "settings-page-container")
        page_layout = QVBoxLayout(self._page_container)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(10)

        self._page_title = QLabel(self._page_container)
        self._page_title.setObjectName("cranioz.settings.page_title")
        self._page_title.setProperty("role", "settings-page-title")
        self._page_title.setWordWrap(True)

        self._page_description = QLabel(self._page_container)
        self._page_description.setObjectName("cranioz.settings.page_description")
        self._page_description.setProperty("role", "settings-page-description")
        self._page_description.setWordWrap(True)
        self._page_description.hide()

        self._sections_host = QWidget(self._page_container)
        self._sections_host.setObjectName("cranioz.settings.sections")
        self._sections_host.setProperty("role", "settings-sections")
        self._sections_layout = QVBoxLayout(self._sections_host)
        self._sections_layout.setContentsMargins(0, 0, 0, 0)
        self._sections_layout.setSpacing(6)

        self._page_placeholder = QLabel(
            tr(
                "settings.content.page_placeholder",
                "No settings are available for this page.",
            ),
            self._page_container,
        )
        self._page_placeholder.setObjectName("cranioz.settings.page_placeholder")
        self._page_placeholder.setProperty("role", "settings-page-placeholder")
        self._page_placeholder.setWordWrap(True)
        self._page_placeholder.hide()

        page_layout.addWidget(self._page_title)
        page_layout.addWidget(self._page_description)
        page_layout.addWidget(self._sections_host)
        page_layout.addWidget(self._page_placeholder)
        page_layout.addStretch(1)

        self._scroll.setWidget(self._page_container)
        panel_layout.addWidget(self._scroll)
        return panel

    # ----- Public API -------------------------------------------------

    def set_catalog(self, groups: tuple[SettingsGroupDescriptor, ...]) -> None:
        """Replace the presentation catalog and rebuild the current page."""
        self._pages = {page.page_id: page for group in groups for page in group.pages}
        self._clear_sections()
        self._current_page_id = None
        self._navigation.set_groups(groups)
        current = self._navigation.current_page_id()
        if current is None:
            self._page_title.clear()
            self._page_description.clear()
            self._page_description.hide()
            self._sections_host.hide()
            self._page_placeholder.hide()
            self._sync_state()
        elif self._current_page_id != current:
            self._show_page(current)

    def refresh_values(self) -> None:
        """Reload resolved values and pending drafts from the manager."""
        pending_map = self._pending_map()
        for setting_id, field in self._fields.items():
            definition = self._field_definitions[setting_id]
            try:
                resolved = self._manager.resolve(setting_id, context=self._context)
            except ConfigurationError as exc:
                field.set_value(copy.deepcopy(definition.default))
                field.set_error(str(exc))
                continue
            pending = pending_map.get(setting_id)
            field.set_value(_display_value(definition, pending, resolved.value))
            field.clear_error()
        self._sync_state()

    def select_page(self, page_id: str) -> None:
        self._navigation.select_page(page_id)

    def current_page_id(self) -> str | None:
        return self._current_page_id

    def current_page_title(self) -> str:
        return self._page_title.text()

    def focus_search(self) -> None:
        self._navigation.focus_search()

    def has_errors(self) -> bool:
        return any(field.has_error() for field in self._fields.values())

    def has_pending_changes(self) -> bool:
        return bool(self._manager.pending_changes(self._context))

    def current_page_setting_ids(self) -> tuple[str, ...]:
        page = self._pages.get(self._current_page_id or "")
        if page is None:
            return ()
        setting_ids: list[str] = []
        for section in page.sections:
            for item in section.items:
                try:
                    definition = self._manager.get_definition(item.setting_id)
                except ConfigurationError:
                    continue
                if editable_scope(definition, self._context) is not None:
                    setting_ids.append(item.setting_id)
        return tuple(setting_ids)

    def retranslate_ui(self) -> None:
        self._navigation.retranslate_ui()
        self._page_placeholder.setText(
            tr(
                "settings.content.page_placeholder",
                "No settings are available for this page.",
            )
        )
        if self._current_page_id is not None:
            self._show_page(self._current_page_id)

    # ----- Internals --------------------------------------------------

    def _on_page_selected(self, page_id: str) -> None:
        self._show_page(page_id)
        self.page_changed.emit(page_id)

    def _show_page(self, page_id: str) -> None:
        page = self._pages.get(page_id)
        if page is None:
            return
        self._current_page_id = page_id
        self._page_title.setText(resolve_setting_text(page.title_key, page.title))
        description = resolve_setting_text(page.description_key, page.description)
        self._page_description.setText(description)
        self._page_description.setVisible(bool(description))
        self._clear_sections()

        if not page.sections:
            self._sections_host.hide()
            self._page_placeholder.setText(
                tr(
                    "settings.content.page_placeholder",
                    "No settings are available for this page.",
                )
            )
            self._page_placeholder.show()
            self._scroll.verticalScrollBar().setValue(0)
            self._sync_state()
            return

        self._page_placeholder.hide()
        self._sections_host.show()
        for index, section_descriptor in enumerate(page.sections):
            section = self._build_section(page_id, section_descriptor, index)
            self._sections_layout.addWidget(section)
            self._sections[section_descriptor.section_id] = section
            self._section_descriptors[section_descriptor.section_id] = section_descriptor
        self._scroll.verticalScrollBar().setValue(0)
        self._sync_state()

    def _build_section(
        self,
        page_id: str,
        descriptor: SettingsSectionDescriptor,
        index: int,
    ) -> CollapsibleSection:
        key = (page_id, descriptor.section_id)
        expanded = self._section_expansion.get(key, index == 0)
        if self._search_terms and self._section_matches(descriptor, self._search_terms):
            expanded = True
        self._section_expansion.setdefault(key, expanded)
        section = CollapsibleSection(
            resolve_setting_text(descriptor.title_key, descriptor.title),
            expanded=expanded,
            icon_provider=self._icon_provider,
            parent=self._sections_host,
            subtitle=resolve_setting_text(descriptor.subtitle_key, descriptor.subtitle),
        )
        section.setObjectName(f"cranioz.settings.section.{descriptor.section_id}")
        section.expanded_changed.connect(
            lambda expanded, section_key=key: self._set_section_expansion(section_key, expanded)
        )

        body = QWidget(section)
        body.setObjectName(f"cranioz.settings.section.{descriptor.section_id}.body")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(4, 4, 4, 4)
        body_layout.setSpacing(6)

        self._section_fields[descriptor.section_id] = []
        pending_map = self._pending_map()
        for item in descriptor.items:
            self._build_field(
                descriptor.section_id,
                item,
                body,
                body_layout,
                pending_map,
            )

        if not self._section_fields[descriptor.section_id]:
            placeholder = QLabel(
                tr(
                    "settings.content.section_empty",
                    "No editable settings are available in this section.",
                ),
                body,
            )
            placeholder.setObjectName(
                f"cranioz.settings.section.{descriptor.section_id}.placeholder"
            )
            placeholder.setProperty("role", "settings-section-placeholder")
            placeholder.setWordWrap(True)
            body_layout.addWidget(placeholder)

        section.set_body_widget(body)
        return section

    def _build_field(
        self,
        section_id: str,
        item: SettingsItemDescriptor,
        body: QWidget,
        body_layout: QVBoxLayout,
        pending_map: dict[str, PendingChange],
    ) -> None:
        try:
            definition = self._manager.get_definition(item.setting_id)
        except ConfigurationError:
            self._add_unavailable_label(section_id, item.setting_id, body, body_layout)
            return
        scope = editable_scope(definition, self._context)
        if scope is None:
            self._add_unavailable_label(section_id, item.setting_id, body, body_layout)
            return

        resolution_error: str | None = None
        try:
            resolved = self._manager.resolve(item.setting_id, context=self._context)
            resolved_value: Any = resolved.value
        except ConfigurationError as exc:
            resolution_error = str(exc)
            resolved_value = copy.deepcopy(definition.default)
        pending = pending_map.get(item.setting_id)
        value = _display_value(definition, pending, resolved_value)
        dirty = pending is not None

        field = SettingField(
            definition,
            item,
            value,
            scope=scope,
            dirty=dirty,
            parent=body,
        )
        if resolution_error is not None:
            field.set_error(resolution_error)
        field.value_changed.connect(self._on_field_value_changed)
        body_layout.addWidget(field)

        self._fields[item.setting_id] = field
        self._field_definitions[item.setting_id] = definition
        self._field_scopes[item.setting_id] = scope
        self._field_sections[item.setting_id] = section_id
        self._section_fields[section_id].append(field)

    @staticmethod
    def _add_unavailable_label(
        section_id: str,
        setting_id: str,
        body: QWidget,
        body_layout: QVBoxLayout,
    ) -> None:
        label = QLabel(
            tr(
                "settings.content.setting_unavailable",
                "This setting is not available in the current context.",
            ),
            body,
        )
        label.setObjectName(f"cranioz.settings.section.{section_id}.unavailable.{setting_id}")
        label.setProperty("role", "settings-section-placeholder")
        label.setWordWrap(True)
        body_layout.addWidget(label)

    def _on_field_value_changed(self, setting_id: str, value: object) -> None:
        field = self._fields.get(setting_id)
        if field is None:
            return
        scope = self._field_scopes[setting_id]
        try:
            self._manager.set_value(
                setting_id,
                value,
                scope=scope,
                context=self._context,
            )
        except ConfigurationValidationError as exc:
            field.set_error(exc.reason)
            self._sync_state()
            return
        except ConfigurationError as exc:
            field.set_error(str(exc))
            self._reload_field_value(setting_id, clear_error=False)
            self._sync_state()
            return
        field.clear_error()
        self._sync_state()

    def _reload_field_value(self, setting_id: str, *, clear_error: bool) -> None:
        field = self._fields.get(setting_id)
        if field is None:
            return
        definition = self._field_definitions[setting_id]
        pending = self._pending_map().get(setting_id)
        try:
            resolved = self._manager.resolve(setting_id, context=self._context)
            resolved_value: Any = resolved.value
        except ConfigurationError as exc:
            field.set_value(copy.deepcopy(definition.default))
            field.set_error(str(exc))
            return
        field.set_value(_display_value(definition, pending, resolved_value))
        if clear_error:
            field.clear_error()

    def _pending_map(self) -> dict[str, PendingChange]:
        return {
            change.setting_id: change for change in self._manager.pending_changes(self._context)
        }

    def _sync_state(self) -> None:
        pending_map = self._pending_map()
        for setting_id, field in self._fields.items():
            field.set_dirty(setting_id in pending_map or field.has_error())

        for section_id, fields in self._section_fields.items():
            section = self._sections.get(section_id)
            if section is None:
                continue
            error_count = sum(1 for field in fields if field.has_error())
            dirty_count = sum(1 for field in fields if field.is_dirty and not field.has_error())
            if error_count and dirty_count:
                text = tr(
                    "settings.content.section_error_and_pending",
                    "{invalid} invalid, {pending} modified",
                    invalid=error_count,
                    pending=dirty_count,
                )
                severity = "error"
            elif error_count:
                text = tr(
                    "settings.content.section_error",
                    "{count} invalid",
                    count=error_count,
                )
                severity = "error"
            elif dirty_count:
                text = tr(
                    "settings.content.section_pending",
                    "{count} modified",
                    count=dirty_count,
                )
                severity = "pending"
            else:
                text = ""
                severity = "neutral"
            section.set_status(text, severity)
            if error_count and not section.expanded:
                section.set_expanded(True)

        for page in self._pages.values():
            setting_ids = [item.setting_id for section in page.sections for item in section.items]
            has_pending = any(setting_id in pending_map for setting_id in setting_ids)
            has_error = any(
                self._fields[setting_id].has_error()
                for setting_id in setting_ids
                if setting_id in self._fields
            )
            self._navigation.set_page_state(
                page.page_id,
                has_error=has_error,
                has_pending=has_pending,
            )

        has_pending = bool(pending_map)
        self.pending_changed.emit(has_pending)
        self.state_changed.emit()

    def _on_search_changed(self, text: str) -> None:
        terms = tuple(term for term in text.casefold().split() if term)
        self._search_terms = terms
        if terms:
            if self._pre_search_expansion is None:
                self._pre_search_expansion = dict(self._section_expansion)
            for section_id, descriptor in self._section_descriptors.items():
                section = self._sections.get(section_id)
                if section is not None and self._section_matches(descriptor, terms):
                    section.set_expanded(True)
            return

        if self._pre_search_expansion is not None:
            restored = self._pre_search_expansion
            self._pre_search_expansion = None
            self._section_expansion.update(restored)
            for section_id, section in self._sections.items():
                section_key = (self._current_page_id or "", section_id)
                if section_key in restored:
                    section.set_expanded(restored[section_key])

    @staticmethod
    def _section_matches(
        section: SettingsSectionDescriptor,
        terms: tuple[str, ...],
    ) -> bool:
        parts: list[str] = [
            resolve_setting_text(section.title_key, section.title),
            resolve_setting_text(section.subtitle_key, section.subtitle),
        ]
        for item in section.items:
            parts.append(resolve_setting_text(item.title_key, item.title))
            parts.append(resolve_setting_text(item.description_key, item.description))
            parts.append(item.setting_id)
            parts.extend(item.keywords)
        haystack = " ".join(parts).casefold()
        return all(term in haystack for term in terms)

    def _set_section_expansion(self, section_key: tuple[str, str], expanded: bool) -> None:
        self._section_expansion[section_key] = expanded

    def _clear_sections(self) -> None:
        for section in self._sections.values():
            self._sections_layout.removeWidget(section)
            section.setParent(None)
            section.deleteLater()
        self._sections.clear()
        self._section_descriptors.clear()
        self._section_fields.clear()
        self._fields.clear()
        self._field_definitions.clear()
        self._field_scopes.clear()
        self._field_sections.clear()


def _display_value(
    definition: SettingDefinition,
    pending: PendingChange | None,
    resolved_value: Any,
) -> Any:
    if pending is None:
        return resolved_value
    if not pending.is_removal:
        return copy.deepcopy(pending.value)
    if pending.application_policy is ApplicationPolicy.PREVIEW:
        return resolved_value
    return copy.deepcopy(definition.default)
