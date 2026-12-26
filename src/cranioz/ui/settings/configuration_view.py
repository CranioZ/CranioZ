"""Shared settings view: navigation plus collapsible section cards."""

from __future__ import annotations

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

from cranioz.infrastructure.i18n import tr
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.settings.catalog import default_settings_catalog
from cranioz.ui.settings.descriptors import (
    SettingsGroupDescriptor,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
    resolve_setting_text,
)
from cranioz.ui.settings.navigation import SettingsNavigation
from cranioz.ui.widgets.sections import CollapsibleSection


class ConfigurationView(QWidget):
    """Host-independent presentation of settings pages and sections.

    The view owns navigation, search, and page rendering only. It does not
    know whether its host is the modal Preferences Window or the Workspace
    Settings Editor.
    """

    page_changed = Signal(str)

    def __init__(
        self,
        *,
        icon_provider: IconProvider,
        groups: tuple[SettingsGroupDescriptor, ...] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("cranioz.settings.view")
        self.setProperty("role", "settings-view")

        catalog = tuple(groups) if groups is not None else default_settings_catalog()
        self._icon_provider = icon_provider
        self._pages: dict[str, SettingsPageDescriptor] = {}
        self._sections: dict[str, CollapsibleSection] = {}
        self._section_expansion: dict[str, bool] = {}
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
        self._splitter.addWidget(self._navigation)
        self._splitter.addWidget(self._build_content_panel())
        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)
        self._splitter.setSizes([220, 680])

        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self._splitter)

        self.set_catalog(catalog)

    def _build_content_panel(self) -> QFrame:
        panel = QFrame(self._splitter)
        panel.setObjectName("cranioz.settings.content_panel")
        panel.setProperty("role", "settings-content-panel")
        panel.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(16, 16, 16, 16)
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
        page_layout.setSpacing(12)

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
        self._sections_layout.setSpacing(8)

        self._page_placeholder = QLabel(
            tr(
                "settings.content.page_placeholder",
                "Settings for this page will appear in a later part.",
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
        self._navigation.set_groups(groups)
        current = self._navigation.current_page_id()
        if current is None:
            self._clear_sections()
            self._current_page_id = None
            self._page_title.clear()
            self._page_description.clear()
            self._page_description.hide()
            self._sections_host.hide()
            self._page_placeholder.hide()
        elif self._current_page_id != current:
            self._show_page(current)

    def select_page(self, page_id: str) -> None:
        self._navigation.select_page(page_id)

    def current_page_id(self) -> str | None:
        return self._current_page_id

    def focus_search(self) -> None:
        self._navigation.focus_search()

    def retranslate_ui(self) -> None:
        self._navigation.retranslate_ui()
        self._page_placeholder.setText(
            tr(
                "settings.content.page_placeholder",
                "Settings for this page will appear in a later part.",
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
                    "Settings for this page will appear in a later part.",
                )
            )
            self._page_placeholder.show()
            self._scroll.verticalScrollBar().setValue(0)
            return

        self._page_placeholder.hide()
        self._sections_host.show()
        for index, section_descriptor in enumerate(page.sections):
            section = self._build_section(section_descriptor, index)
            self._sections_layout.addWidget(section)
            self._sections[section_descriptor.section_id] = section
        self._scroll.verticalScrollBar().setValue(0)

    def _build_section(
        self,
        descriptor: SettingsSectionDescriptor,
        index: int,
    ) -> CollapsibleSection:
        expanded = self._section_expansion.get(descriptor.section_id, index == 0)
        section = CollapsibleSection(
            resolve_setting_text(descriptor.title_key, descriptor.title),
            expanded=expanded,
            icon_provider=self._icon_provider,
            parent=self._sections_host,
            subtitle=resolve_setting_text(descriptor.subtitle_key, descriptor.subtitle),
        )
        section.setObjectName(f"cranioz.settings.section.{descriptor.section_id}")
        section.expanded_changed.connect(
            lambda expanded, section_id=descriptor.section_id: self._set_section_expansion(
                section_id, expanded
            )
        )

        body = QWidget(section)
        body.setObjectName(f"cranioz.settings.section.{descriptor.section_id}.body")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(4, 4, 4, 4)
        body_layout.setSpacing(0)
        placeholder = QLabel(
            tr(
                "settings.content.section_placeholder",
                "Settings controls will appear here.",
            ),
            body,
        )
        placeholder.setObjectName(f"cranioz.settings.section.{descriptor.section_id}.placeholder")
        placeholder.setProperty("role", "settings-section-placeholder")
        placeholder.setWordWrap(True)
        body_layout.addWidget(placeholder)
        section.set_body_widget(body)
        return section

    def _set_section_expansion(self, section_id: str, expanded: bool) -> None:
        self._section_expansion[section_id] = expanded

    def _clear_sections(self) -> None:
        for section in self._sections.values():
            self._sections_layout.removeWidget(section)
            section.setParent(None)
            section.deleteLater()
        self._sections.clear()
