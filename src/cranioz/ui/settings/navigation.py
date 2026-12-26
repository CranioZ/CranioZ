"""Settings navigation: search field with collapsible groups and pages."""

from __future__ import annotations

from typing import override

from PySide6.QtCore import QEvent, QObject, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QKeyEvent
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.infrastructure.i18n import tr
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.settings.descriptors import (
    SettingsGroupDescriptor,
    SettingsPageDescriptor,
    SettingsSectionDescriptor,
    resolve_setting_text,
)
from cranioz.ui.widgets.advanced.search_field import SearchField


class _GroupHeaderButton(QToolButton):
    """Group header button with Space, Return, and Enter activation."""

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
            event.accept()
            return
        super().keyPressEvent(event)


class _SettingsGroupWidget(QWidget):
    """One collapsible navigation group with its page buttons."""

    page_clicked = Signal(str)

    def __init__(
        self,
        group: SettingsGroupDescriptor,
        icon_provider: IconProvider,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.group = group
        self._icon_provider = icon_provider
        self._expanded = True
        self._active_page_id: str | None = None
        self._matching_page_ids: set[str] | None = None

        self.setObjectName(f"cranioz.settings.nav_group.{group.group_id}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self._header = _GroupHeaderButton(self)
        self._header.setObjectName(f"cranioz.settings.nav_group.{group.group_id}.header")
        self._header.setProperty("role", "settings-group-header")
        self._header.setProperty("active", False)
        self._header.setAutoRaise(True)
        self._header.setCheckable(False)
        self._header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self._header.setIconSize(QSize(14, 14))
        self._header.setCursor(Qt.CursorShape.PointingHandCursor)
        self._header.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._header.setAccessibleName(group.title)
        self._header.clicked.connect(lambda _checked=False: self.toggle())

        self._items = QWidget(self)
        self._items.setObjectName(f"cranioz.settings.nav_group.{group.group_id}.items")
        items_layout = QVBoxLayout(self._items)
        items_layout.setContentsMargins(12, 0, 0, 0)
        items_layout.setSpacing(2)

        self._page_buttons: dict[str, QPushButton] = {}
        self._page_states: dict[str, tuple[bool, bool]] = {}
        for page in group.pages:
            button = QPushButton(resolve_setting_text(page.title_key, page.title), self._items)
            button.setObjectName(f"cranioz.settings.nav_page.{page.page_id}")
            button.setProperty("role", "settings-page-item")
            button.setProperty("has_error", False)
            button.setProperty("has_pending", False)
            button.setCheckable(True)
            button.setAutoDefault(False)
            button.setDefault(False)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setAccessibleName(resolve_setting_text(page.title_key, page.title))
            button.clicked.connect(
                lambda _checked=False, page_id=page.page_id: self.page_clicked.emit(page_id)
            )
            items_layout.addWidget(button)
            self._page_buttons[page.page_id] = button

        layout.addWidget(self._header)
        layout.addWidget(self._items)

        self._update_arrow()
        self._update_header_state()

    @property
    def expanded(self) -> bool:
        return self._expanded

    def set_expanded(self, expanded: bool) -> None:
        if self._expanded == expanded:
            return
        self._expanded = expanded
        self._update_arrow()
        self._update_header_state()
        self._update_visibility()

    def toggle(self) -> None:
        self.set_expanded(not self._expanded)

    def set_active_page(self, page_id: str | None) -> None:
        active_id = page_id if page_id in self._page_buttons else None
        self._active_page_id = active_id
        self._header.setProperty("active", active_id is not None)
        self._repolish(self._header)
        for candidate_id, button in self._page_buttons.items():
            button.setChecked(candidate_id == active_id)
        self._update_visibility()

    def apply_filter(self, matching_page_ids: set[str] | None) -> None:
        self._matching_page_ids = matching_page_ids
        matching = [
            page_id
            for page_id in self._page_buttons
            if matching_page_ids is None or page_id in matching_page_ids
        ]
        self.setVisible(bool(matching))
        self._update_visibility()

    def set_page_state(self, page_id: str, *, has_error: bool, has_pending: bool) -> None:
        button = self._page_buttons.get(page_id)
        if button is None:
            return
        self._page_states[page_id] = (bool(has_error), bool(has_pending))
        self._apply_page_state(button, bool(has_error), bool(has_pending))

    def _apply_page_state(
        self,
        button: QPushButton,
        has_error: bool,
        has_pending: bool,
    ) -> None:
        button.setProperty("has_error", has_error)
        button.setProperty("has_pending", has_pending)
        description_parts: list[str] = []
        if has_error:
            description_parts.append(
                tr("settings.navigation.page_has_error", "This page contains invalid settings.")
            )
        if has_pending:
            description_parts.append(
                tr("settings.navigation.page_has_pending", "This page contains pending changes.")
            )
        button.setAccessibleDescription(" ".join(description_parts))
        self._repolish(button)

    def _update_visibility(self) -> None:
        for page_id, button in self._page_buttons.items():
            matches = self._matching_page_ids is None or page_id in self._matching_page_ids
            visible = matches and (self._expanded or page_id == self._active_page_id)
            button.setVisible(visible)
        self._items.setVisible(self._expanded or self._active_page_id is not None)

    def retranslate_ui(self) -> None:
        title = resolve_setting_text(self.group.title_key, self.group.title)
        self._header.setText(title)
        self._header.setAccessibleName(title)
        for page in self.group.pages:
            button = self._page_buttons[page.page_id]
            text = resolve_setting_text(page.title_key, page.title)
            button.setText(text)
            button.setAccessibleName(text)
            has_error, has_pending = self._page_states.get(page.page_id, (False, False))
            self._apply_page_state(button, has_error, has_pending)
        self._update_header_state()

    def _update_arrow(self) -> None:
        icon_name = "arrow_drop_down" if self._expanded else "arrow_right"
        icon = self._icon_provider.icon(icon_name, size=14)
        if icon.isNull():
            self._header.setIcon(QIcon())
            self._header.setArrowType(
                Qt.ArrowType.DownArrow if self._expanded else Qt.ArrowType.RightArrow
            )
            return
        self._header.setArrowType(Qt.ArrowType.NoArrow)
        self._header.setIcon(icon)

    def _update_header_state(self) -> None:
        state_text = (
            tr("settings.navigation.expanded", "Expanded")
            if self._expanded
            else tr("settings.navigation.collapsed", "Collapsed")
        )
        self._header.setAccessibleDescription(state_text)

    @staticmethod
    def _repolish(widget: QWidget) -> None:
        style = widget.style()
        style.unpolish(widget)
        style.polish(widget)
        widget.update()


class SettingsNavigation(QWidget):
    """Searchable, collapsible navigation for the settings view."""

    page_selected = Signal(str)
    search_changed = Signal(str)

    def __init__(
        self,
        groups: tuple[SettingsGroupDescriptor, ...],
        *,
        icon_provider: IconProvider,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("cranioz.settings.navigation")
        self.setProperty("role", "settings-navigation")
        self.setAccessibleName(tr("settings.navigation.accessible_name", "Settings categories"))

        self._icon_provider = icon_provider
        self._groups: tuple[SettingsGroupDescriptor, ...] = ()
        self._group_widgets: dict[str, _SettingsGroupWidget] = {}
        self._page_group_ids: dict[str, str] = {}
        self._active_page_id: str | None = None
        self._pre_search_expansion: dict[str, bool] | None = None
        self._query_terms: tuple[str, ...] = ()
        self._matching_page_ids: set[str] | None = None

        self._search = SearchField(
            icon_provider,
            placeholder=tr("settings.navigation.search_placeholder", "Search settings"),
            parent=self,
            show_search_button=False,
        )
        self._search.setObjectName("cranioz.settings.search")
        self._search.text_changed.connect(self._on_search_changed)

        self._search_input = self._search.findChild(QLineEdit)
        if self._search_input is not None:
            self._search_input.installEventFilter(self)

        self._scroll = QScrollArea(self)
        self._scroll.setObjectName("cranioz.settings.nav_scroll")
        self._scroll.setProperty("role", "settings-nav-scroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget(self._scroll)
        self._container.setObjectName("cranioz.settings.nav_container")
        self._container.setProperty("role", "settings-nav-container")
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setContentsMargins(0, 0, 0, 0)
        self._container_layout.setSpacing(6)
        self._container_layout.addStretch(1)
        self._scroll.setWidget(self._container)

        self._no_matches_label = QLabel(
            tr("settings.navigation.no_matches", "No settings match your search."),
            self,
        )
        self._no_matches_label.setObjectName("cranioz.settings.no_matches")
        self._no_matches_label.setProperty("role", "settings-no-matches")
        self._no_matches_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._no_matches_label.setWordWrap(True)
        self._no_matches_label.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self._search)
        layout.addWidget(self._scroll, 1)
        layout.addWidget(self._no_matches_label)

        self.set_groups(groups)

    # ----- Public API -------------------------------------------------

    def set_groups(self, groups: tuple[SettingsGroupDescriptor, ...]) -> None:
        """Replace the navigation tree, preserving the active page if present."""
        self._validate_groups(groups)
        if self._search.text():
            self._search.clear()
        previous_active = self._active_page_id
        self._clear_groups()
        self._groups = tuple(groups)
        self._active_page_id = None
        self._pre_search_expansion = None
        self._query_terms = ()
        self._matching_page_ids = None

        for group in self._groups:
            widget = _SettingsGroupWidget(group, self._icon_provider, self._container)
            widget.page_clicked.connect(self._on_page_clicked)
            self._container_layout.insertWidget(
                self._container_layout.count() - 1,
                widget,
            )
            self._group_widgets[group.group_id] = widget
            for page in group.pages:
                self._page_group_ids[page.page_id] = group.group_id

        target = previous_active if previous_active in self._page_group_ids else None
        if target is None:
            target = next(iter(self._page_group_ids), None)
        if target is not None:
            self.select_page(target)
        else:
            self._apply_filter()

    def select_page(self, page_id: str) -> None:
        """Select a page and emit ``page_selected`` when the selection changes."""
        if page_id not in self._page_group_ids:
            raise KeyError(f"unknown settings page: {page_id!r}")
        changed = page_id != self._active_page_id
        self._active_page_id = page_id
        active_group_id = self._page_group_ids[page_id]
        for group_id, group_widget in self._group_widgets.items():
            group_widget.set_active_page(page_id if group_id == active_group_id else None)
        self._apply_filter()
        if changed:
            self.page_selected.emit(page_id)

    def current_page_id(self) -> str | None:
        return self._active_page_id

    def focus_search(self) -> None:
        self._search.focus_input()

    def set_page_state(self, page_id: str, *, has_error: bool, has_pending: bool) -> None:
        group_id = self._page_group_ids.get(page_id)
        if group_id is None:
            return
        widget = self._group_widgets.get(group_id)
        if widget is not None:
            widget.set_page_state(
                page_id,
                has_error=has_error,
                has_pending=has_pending,
            )

    def retranslate_ui(self) -> None:
        self.setAccessibleName(tr("settings.navigation.accessible_name", "Settings categories"))
        self._search.set_placeholder_text(
            tr("settings.navigation.search_placeholder", "Search settings")
        )
        for group_widget in self._group_widgets.values():
            group_widget.retranslate_ui()
        if not self._no_matches_label.isHidden():
            self._no_matches_label.setText(
                tr("settings.navigation.no_matches", "No settings match your search.")
            )

    # ----- Internals --------------------------------------------------

    @staticmethod
    def _validate_groups(groups: tuple[SettingsGroupDescriptor, ...]) -> None:
        seen_groups: set[str] = set()
        seen_pages: set[str] = set()
        for group in groups:
            if not group.group_id:
                raise ValueError("group_id must not be empty")
            if group.group_id in seen_groups:
                raise ValueError(f"duplicate settings group_id: {group.group_id!r}")
            seen_groups.add(group.group_id)
            for page in group.pages:
                if not page.page_id:
                    raise ValueError("page_id must not be empty")
                if page.page_id in seen_pages:
                    raise ValueError(f"duplicate settings page_id: {page.page_id!r}")
                seen_pages.add(page.page_id)

    def _clear_groups(self) -> None:
        for widget in self._group_widgets.values():
            self._container_layout.removeWidget(widget)
            widget.setParent(None)
            widget.deleteLater()
        self._group_widgets.clear()
        self._page_group_ids.clear()

    def _on_page_clicked(self, page_id: str) -> None:
        self.select_page(page_id)

    def _on_search_changed(self, text: str) -> None:
        terms = tuple(term for term in text.casefold().split() if term)
        has_query = bool(terms)
        if has_query and self._pre_search_expansion is None:
            self._pre_search_expansion = {
                group_id: widget.expanded for group_id, widget in self._group_widgets.items()
            }
        if not has_query and self._pre_search_expansion is not None:
            for group_id, expanded in self._pre_search_expansion.items():
                widget = self._group_widgets.get(group_id)
                if widget is not None:
                    widget.set_expanded(expanded)
            self._pre_search_expansion = None

        self._query_terms = terms
        if has_query:
            matching: set[str] = set()
            for group in self._groups:
                for page in group.pages:
                    if self._page_matches(page, terms):
                        matching.add(page.page_id)
            self._matching_page_ids = matching
            for group in self._groups:
                widget = self._group_widgets[group.group_id]
                has_group_match = any(page.page_id in matching for page in group.pages)
                if has_group_match:
                    widget.set_expanded(True)
        else:
            self._matching_page_ids = None

        self._apply_filter()
        self.search_changed.emit(text)

    def _apply_filter(self) -> None:
        has_query = bool(self._query_terms)
        any_visible = False
        for widget in self._group_widgets.values():
            widget.apply_filter(self._matching_page_ids)
            if not widget.isHidden():
                any_visible = True

        show_empty = has_query and not any_visible
        self._scroll.setVisible(not show_empty)
        self._no_matches_label.setVisible(show_empty)
        if show_empty:
            self._no_matches_label.setText(
                tr("settings.navigation.no_matches", "No settings match your search.")
            )
            self._scroll.setAccessibleDescription(self._no_matches_label.text())
        else:
            self._scroll.setAccessibleDescription("")

    @staticmethod
    def _page_matches(page: SettingsPageDescriptor, terms: tuple[str, ...]) -> bool:
        fields: list[str] = [
            resolve_setting_text(page.title_key, page.title),
            resolve_setting_text(page.description_key, page.description),
        ]
        fields.extend(SettingsNavigation._section_fields(section) for section in page.sections)
        haystack = " ".join(fields).casefold()
        return all(term in haystack for term in terms)

    @staticmethod
    def _section_fields(section: SettingsSectionDescriptor) -> str:
        parts: list[str] = [
            resolve_setting_text(section.title_key, section.title),
            resolve_setting_text(section.subtitle_key, section.subtitle),
        ]
        for item in section.items:
            parts.append(resolve_setting_text(item.title_key, item.title))
            parts.append(resolve_setting_text(item.description_key, item.description))
            parts.append(item.setting_id)
            parts.extend(item.keywords)
        return " ".join(parts)

    # ----- Events -----------------------------------------------------

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if (
            watched is self._search_input
            and event.type() == QEvent.Type.KeyPress
            and isinstance(event, QKeyEvent)
            and event.key() == Qt.Key.Key_Escape
            and self._search.text()
        ):
            self._search.clear()
            event.accept()
            return True
        return super().eventFilter(watched, event)
