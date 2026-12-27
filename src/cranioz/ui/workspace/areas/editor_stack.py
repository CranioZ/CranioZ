"""EditorStack — a compact switcher for multiple Editors in one Area Leaf.

Per ADR-0013 §2.5, the EditorStack is NOT a QTabWidget. It is a
QStackedWidget with a dedicated EditorStackSwitcher widget (a row or
column of buttons) and the Editor's content placed into the stacked
page.

Lazy materialization: only the active Editor's content_widget() is
materialized eagerly. When an Editor becomes active for the first time,
its content_widget() replaces the placeholder page.

Lifecycle: activate()/deactivate() fire on tab switch;
dispose() fires once per Editor when the stack is disposed.
"""

from __future__ import annotations

import contextlib
import logging
import re

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QPaintEvent, QResizeEvent, QShowEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyleOptionButton,
    QStylePainter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.editors.core.editor.base_editor import Editor
from cranioz.infrastructure.i18n import tr
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.menus.base.presentation import QtMenuPresenter
from cranioz.ui.menus.base.registry import MenuRegistry
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.widgets.sections import CollapsibleSection
from cranioz.ui.workspace.areas.editor_layout_spec import EditorStackOrientation

_logger = logging.getLogger(__name__)


def _editor_tab_title(editor: Editor) -> str:
    """Return the localized display title for an Editor tab."""
    identifier = editor.editor_id.removeprefix("editor.")
    slug = "_".join(part for part in re.split(r"[^a-z0-9]+", identifier.casefold()) if part)
    return tr(f"workspace.editor_tab.editor.{slug}", editor.title)


class EditorHeaderControls(QWidget):
    """Toggle all CollapsibleSection content in an Area."""

    toggle_requested = Signal()

    def __init__(
        self,
        icon_provider: IconProvider | None,
        *,
        object_name_prefix: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setProperty("class", "editor-header-controls")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self._icon_provider = icon_provider
        self._toggle_button = self._make_button(
            icon_provider,
            "editor_header_expand_all",
            f"{object_name_prefix}.toggle_sections",
            tr("workspace.editor_header.expand_all", "Expand all editor sections"),
        )
        self._toggle_button.clicked.connect(self.toggle_requested)
        layout.addWidget(self._toggle_button)

    def set_sections_expanded(self, expanded: bool) -> None:
        if expanded:
            icon_name = "editor_header_collapse_all"
            tooltip = tr(
                "workspace.editor_header.collapse_all",
                "Collapse all editor sections",
            )
        else:
            icon_name = "editor_header_expand_all"
            tooltip = tr(
                "workspace.editor_header.expand_all",
                "Expand all editor sections",
            )
        self._toggle_button.setToolTip(tooltip)
        self._toggle_button.setAccessibleName(tooltip)
        if self._icon_provider is not None:
            self._toggle_button.setIcon(self._icon_provider.icon(icon_name, size=16))

    @staticmethod
    def _make_button(
        icon_provider: IconProvider | None,
        icon_name: str,
        object_name: str,
        tooltip: str,
    ) -> QPushButton:
        button = QPushButton()
        button.setObjectName(object_name)
        button.setProperty("role", "editor-header-action")
        button.setFlat(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFixedSize(20, 20)
        button.setIconSize(QSize(14, 14))
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        if icon_provider is not None:
            button.setIcon(icon_provider.icon(icon_name, size=16))
        return button


class EditorHeader(QWidget):
    """Compact, theme-styled header for an Editor in the Right Area."""

    sections_toggle_requested = Signal()

    def __init__(
        self,
        editor: Editor,
        icon_provider: IconProvider | None,
        *,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(f"editor_stack.header.{editor.editor_id}")
        self.setProperty("class", "editor-header")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(4)

        self.controls = EditorHeaderControls(
            icon_provider,
            object_name_prefix=f"editor_stack.header.{editor.editor_id}",
            parent=self,
        )
        self.controls.toggle_requested.connect(self.sections_toggle_requested)
        self.controls.setFixedWidth(42)
        layout.addWidget(self.controls)

        self._title = QLabel(_editor_tab_title(editor), self)
        self._title.setObjectName(f"editor_stack.header.{editor.editor_id}.title")
        self._title.setProperty("role", "editor-header-title")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title.setToolTip(_editor_tab_title(editor))
        self._title.setAccessibleName(_editor_tab_title(editor))
        self._title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        layout.addWidget(self._title, 1)

        self._menu_button = QToolButton(self)
        self._menu_button.setObjectName(f"editor_stack.header.{editor.editor_id}.more")
        self._menu_button.setProperty("role", "editor-header-action")
        self._menu_button.setAutoRaise(True)
        self._menu_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._menu_button.setFixedSize(20, 20)
        self._menu_button.setIconSize(QSize(16, 16))
        self._menu_button.setToolTip(tr("workspace.editor_header.options", "Editor options"))
        self._menu_button.setAccessibleName(self._menu_button.toolTip())
        if icon_provider is not None:
            self._menu_button.setIcon(icon_provider.icon("editor_header_more", size=16))
        self._menu: QMenu | None = None
        self._menu_button.clicked.connect(self._show_menu)
        self._menu_section = QWidget(self)
        self._menu_section.setFixedWidth(42)
        menu_layout = QHBoxLayout(self._menu_section)
        menu_layout.setContentsMargins(0, 0, 4, 0)
        menu_layout.addStretch(1)
        menu_layout.addWidget(self._menu_button)
        layout.addWidget(self._menu_section)
        self.set_menu(None)

    def set_title(self, title: str) -> None:
        self._title.setText(title)
        self._title.setToolTip(title)
        self._title.setAccessibleName(title)

    def set_menu(self, menu: QMenu | None) -> None:
        self._menu = menu if menu is not None and menu.actions() else None
        self._menu_button.setVisible(True)

    def _show_menu(self) -> None:
        if self._menu is not None:
            self._menu.popup(self._menu_button.mapToGlobal(self._menu_button.rect().bottomLeft()))


class _EastTabButton(QPushButton):
    """Push button whose contents are painted as an east-facing tab."""

    def sizeHint(self) -> QSize:  # noqa: N802
        hint = super().sizeHint()
        return QSize(max(24, hint.height()), hint.width())

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QStylePainter(self)
        painter.translate(self.width(), 0)
        painter.rotate(90)

        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.rect = QRect(0, 0, self.height(), self.width())
        painter.drawControl(QStyle.ControlElement.CE_PushButton, option)


class EditorStackSwitcher(QWidget):
    """Compact switcher for the EditorStack.

    One QPushButton per Editor, laid out in a single row (BOTTOM/TOP)
    or column (LEFT/RIGHT). No QTabBar, no QTabWidget.
    """

    editor_selected = Signal(str)
    add_requested = Signal()
    expand_toggled = Signal(str)
    close_requested = Signal(str)
    split_requested = Signal(str)

    def __init__(
        self,
        orientation: EditorStackOrientation,
        icon_provider: IconProvider | None,
        *,
        docked: bool = False,
        show_split_controls: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._orientation = orientation
        self._icon_provider = icon_provider
        self.setProperty("class", "editor-stack-switcher")
        self.setProperty("docked", docked)
        self.setProperty("orientation", orientation.value)
        if not docked:
            self.setProperty("surface", "floating_glass")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._buttons: dict[str, QPushButton] = {}
        self._tabs: dict[str, QWidget] = {}
        self._expand_buttons: dict[str, QPushButton] = {}
        self._close_buttons: dict[str, QPushButton] = {}
        self._split_buttons: dict[str, QPushButton] = {}
        self._expanded_ids: set[str] = set()

        self._layout: QHBoxLayout | QVBoxLayout
        if orientation in (EditorStackOrientation.TOP, EditorStackOrientation.BOTTOM):
            self._layout = QHBoxLayout(self)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        else:
            self._layout = QVBoxLayout(self)
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

        self._layout.setContentsMargins(1, 1, 1, 1)
        self._layout.setSpacing(1)

        self._tabs_widget = QWidget(self)
        self._tabs_widget.setProperty("class", "editor-stack-switcher-section")
        if orientation in (EditorStackOrientation.TOP, EditorStackOrientation.BOTTOM):
            self._tabs_layout: QHBoxLayout | QVBoxLayout = QHBoxLayout(self._tabs_widget)
        else:
            self._tabs_layout = QVBoxLayout(self._tabs_widget)
        self._tabs_layout.setContentsMargins(0, 0, 0, 0)
        self._tabs_layout.setSpacing(1)
        self._tabs_layout.addStretch(1)

        self._controls_widget = QWidget(self)
        self._controls_widget.setProperty("class", "editor-stack-switcher-section")
        if orientation in (EditorStackOrientation.TOP, EditorStackOrientation.BOTTOM):
            controls_layout: QHBoxLayout | QVBoxLayout = QHBoxLayout(self._controls_widget)
        else:
            controls_layout = QVBoxLayout(self._controls_widget)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(1)

        self._build_controls(
            controls_layout,
            orientation,
            show_split_controls=show_split_controls,
        )

        if orientation in (EditorStackOrientation.TOP, EditorStackOrientation.BOTTOM):
            self._layout.addWidget(self._tabs_widget, 1)
            self._layout.addWidget(self._controls_widget)
        else:
            self._layout.addWidget(self._tabs_widget)
            self._layout.addWidget(self._controls_widget)
            self._layout.addStretch(1)

    def _build_controls(
        self,
        controls_layout: QHBoxLayout | QVBoxLayout,
        orientation: EditorStackOrientation,
        *,
        show_split_controls: bool,
    ) -> None:
        """Build the switcher split controls and add-editor button."""
        if show_split_controls:
            self._build_split_controls(controls_layout)

        self._add_button = self._make_action_button(
            icon_name="plus",
            object_name="editor_stack.add",
            tooltip=tr("workspace.editor_tab.add", "Add editor"),
            parent=self._controls_widget,
        )
        self._add_button.clicked.connect(self.add_requested)
        if orientation is EditorStackOrientation.RIGHT:
            controls_layout.addWidget(
                self._add_button,
                alignment=Qt.AlignmentFlag.AlignHCenter,
            )
        else:
            controls_layout.addWidget(self._add_button)

    def _build_split_controls(
        self,
        controls_layout: QHBoxLayout | QVBoxLayout,
    ) -> None:
        """Build the horizontal and vertical split actions."""
        for icon_name, object_name, tooltip in (
            (
                "split_horizontal",
                "editor_stack.split.horizontal",
                tr("workspace.editor_tab.split.horizontal", "Split horizontal"),
            ),
            (
                "split_vertical",
                "editor_stack.split.vertical",
                tr("workspace.editor_tab.split.vertical", "Split vertical"),
            ),
        ):
            button = self._make_action_button(
                icon_name=icon_name,
                object_name=object_name,
                tooltip=tooltip,
                parent=self._controls_widget,
            )
            direction = icon_name.removeprefix("split_")
            button.clicked.connect(
                lambda _checked=False, value=direction: self.split_requested.emit(value)
            )
            self._split_buttons[icon_name] = button
            controls_layout.addWidget(button)

    def add_editor(self, editor: Editor) -> None:
        tab = QWidget(self)
        tab.setObjectName(f"editor_stack.tab.{editor.editor_id}")
        tab.setProperty("class", "editor-stack-tab")
        is_east = self._orientation is EditorStackOrientation.RIGHT
        tab_layout: QHBoxLayout | QVBoxLayout
        if is_east:
            tab_layout = QVBoxLayout(tab)
        else:
            tab_layout = QHBoxLayout(tab)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.setSpacing(0)

        btn: QPushButton
        if is_east:
            btn = _EastTabButton(tab)
            btn.setProperty("tab_position", "east")
            btn.setFixedWidth(24)
        else:
            btn = QPushButton(tab)
            btn.setFixedHeight(24)
        btn.setObjectName(f"editor_stack.tab.{editor.editor_id}.select")
        btn.setProperty("role", "editor-tab")
        btn.setCheckable(True)
        title = _editor_tab_title(editor)
        btn.setText(title)
        btn.setToolTip(title)
        btn.setAccessibleName(title)

        self._configure_tab_icon(btn, editor)

        btn.clicked.connect(
            lambda _checked=False, eid=editor.editor_id: self.editor_selected.emit(eid)
        )
        tab_layout.addWidget(btn, 1)

        expand_button = self._make_action_button(
            icon_name="expand_content",
            object_name=f"editor_stack.tab.{editor.editor_id}.expand",
            tooltip=tr("workspace.editor_tab.expand", "Expand editor"),
            parent=tab,
        )
        expand_button.clicked.connect(
            lambda _checked=False, eid=editor.editor_id: self.expand_toggled.emit(eid)
        )
        if is_east:
            tab_layout.addWidget(expand_button, alignment=Qt.AlignmentFlag.AlignHCenter)
        else:
            tab_layout.addWidget(expand_button)

        close_button = self._make_action_button(
            icon_name="close",
            object_name=f"editor_stack.tab.{editor.editor_id}.close",
            tooltip=tr("workspace.editor_tab.close", "Close editor"),
            parent=tab,
        )
        close_button.clicked.connect(
            lambda _checked=False, eid=editor.editor_id: self.close_requested.emit(eid)
        )
        if is_east:
            tab_layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignHCenter)
        else:
            tab_layout.addWidget(close_button)

        expand_button.hide()
        close_button.hide()

        self._buttons[editor.editor_id] = btn
        self._tabs[editor.editor_id] = tab
        self._expand_buttons[editor.editor_id] = expand_button
        self._close_buttons[editor.editor_id] = close_button
        self._tabs_layout.insertWidget(self._tabs_layout.count() - 1, tab)

    def _configure_tab_icon(self, btn: QPushButton, editor: Editor) -> None:
        if self._icon_provider is None:
            return
        icon_name = getattr(editor, "icon_name", None)
        if callable(icon_name):
            btn.setIcon(self._icon_provider.icon(icon_name()))

    def set_active(self, editor_id: str) -> None:
        if editor_id not in self._buttons:
            return
        for button_id, button in self._buttons.items():
            button.setChecked(button_id == editor_id)
            self._expand_buttons[button_id].setVisible(button_id == editor_id)
            self._close_buttons[button_id].setVisible(button_id == editor_id)
        self._update_expand_button(editor_id)

    def set_add_enabled(self, enabled: bool) -> None:
        self._add_button.setEnabled(enabled)

    def set_split_enabled(self, enabled: bool) -> None:
        for button in self._split_buttons.values():
            button.setEnabled(enabled)

    def set_expanded(self, editor_id: str, expanded: bool) -> None:
        if expanded:
            self._expanded_ids.add(editor_id)
        else:
            self._expanded_ids.discard(editor_id)
        self._update_expand_button(editor_id)

    def is_expanded(self, editor_id: str) -> bool:
        return editor_id in self._expanded_ids

    def _update_expand_button(self, editor_id: str) -> None:
        button = self._expand_buttons.get(editor_id)
        if button is None:
            return
        expanded = editor_id in self._expanded_ids
        icon_name = "minimize" if expanded else "expand_content"
        tooltip = (
            tr("workspace.editor_tab.minimize", "Restore editor")
            if expanded
            else tr("workspace.editor_tab.expand", "Expand editor")
        )
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        if self._icon_provider is not None:
            button.setIcon(self._icon_provider.icon(icon_name, size=16))
        else:
            button.setText("-" if expanded else "+")

    def _make_action_button(
        self,
        *,
        icon_name: str,
        object_name: str,
        tooltip: str,
        parent: QWidget,
    ) -> QPushButton:
        button = QPushButton(parent)
        button.setObjectName(object_name)
        button.setProperty("role", "editor-action")
        button.setFlat(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFixedSize(20, 20)
        button.setIconSize(QSize(14, 14))
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        if self._icon_provider is not None:
            button.setIcon(self._icon_provider.icon(icon_name, size=16))
        return button


class EditorStack(QWidget):
    """A QStackedWidget with a compact switcher. Not a QTabWidget."""

    active_editor_changed = Signal(str)
    add_requested = Signal(str)
    expand_toggled = Signal(str)
    close_requested = Signal(str)
    split_requested = Signal(str, str, str)
    editor_sections_toggle_requested = Signal()

    def __init__(
        self,
        editors: tuple[Editor, ...],
        orientation: EditorStackOrientation = EditorStackOrientation.BOTTOM,
        active_editor_id: str | None = None,
        *,
        area_id: str = "",
        add_enabled: bool = True,
        show_switcher: bool = True,
        docked_switcher: bool = False,
        show_split_controls: bool = True,
        show_editor_header: bool = False,
        icon_provider: IconProvider | None = None,
        theme_service: ThemeService | None = None,
        empty_text: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self._editors: dict[str, Editor] = {e.editor_id: e for e in editors}
        self._orientation = orientation
        self._area_id = area_id
        self._empty_text = empty_text
        self._overlay_margin = 8
        self._show_switcher = show_switcher
        self._docked_switcher = docked_switcher
        self._show_editor_header = show_editor_header
        self._theme_service = theme_service
        self._icon_provider = icon_provider
        self._header: EditorHeader | None = None
        self._header_menu_presenters: dict[str, QtMenuPresenter] = {}
        self._header_menus: dict[str, QMenu | None] = {}
        self._sections_expanded: bool | None = None
        # CORREÇÃO: Inicializa como None para que _set_active não pule a
        # primeira ativação devido à verificação de "já é o ativo".
        self._active_editor_id: str | None = None
        self._materialized: set[str] = set()
        self._disposed: set[str] = set()

        self._stack = QStackedWidget(self)
        self._switcher = EditorStackSwitcher(
            orientation,
            icon_provider,
            docked=self._docked_switcher,
            show_split_controls=show_split_controls,
            parent=self,
        )
        self._switcher.setVisible(show_switcher)
        self._switcher.add_requested.connect(lambda: self.add_requested.emit(self._area_id))
        self._switcher.expand_toggled.connect(self._toggle_expanded)
        self._switcher.close_requested.connect(self.close_requested)
        self._switcher.split_requested.connect(self._on_split_requested)
        self._switcher.set_add_enabled(add_enabled)
        self._switcher.set_split_enabled(bool(editors))

        self._build(editors)
        if editors:
            target_id = active_editor_id or editors[0].editor_id
            self._set_active(target_id, emit_signal=False)
        self._position_switcher()

    def _build(self, editors: tuple[Editor, ...]) -> None:
        if editors:
            for editor in editors:
                editor.toggle_expansion_requested.connect(self._toggle_expanded)
                self._switcher.add_editor(editor)
                placeholder = QWidget(self)
                placeholder.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                self._stack.addWidget(placeholder)
        else:
            empty_label = QLabel(self._empty_text, self._stack)
            empty_label.setObjectName(f"area_widget.{self._area_id}.placeholder")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self._stack.addWidget(empty_label)

        self._switcher.editor_selected.connect(self._set_active)

        content_pane: QWidget = self._stack
        if self._show_editor_header and editors:
            self._header = EditorHeader(editors[0], self._icon_provider, parent=self)
            self._header.sections_toggle_requested.connect(self.editor_sections_toggle_requested)
            content_pane = QWidget(self)
            content_layout = QVBoxLayout(content_pane)
            content_layout.setContentsMargins(0, 0, 0, 0)
            content_layout.setSpacing(0)
            content_layout.addWidget(self._header)
            content_layout.addWidget(self._stack, 1)

        outer: QHBoxLayout | QVBoxLayout
        vertical_switcher = self._orientation in (
            EditorStackOrientation.LEFT,
            EditorStackOrientation.RIGHT,
        )
        if self._docked_switcher and self._show_switcher and vertical_switcher:
            outer = QHBoxLayout(self)
        else:
            outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        if self._docked_switcher and self._show_switcher:
            if self._orientation in (
                EditorStackOrientation.TOP,
                EditorStackOrientation.LEFT,
            ):
                outer.addWidget(self._switcher)
                outer.addWidget(content_pane, 1)
            else:
                outer.addWidget(content_pane, 1)
                outer.addWidget(self._switcher)
        else:
            outer.addWidget(content_pane, 1)
        self._stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._stack.setMinimumSize(0, 0)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._position_switcher()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        self._position_switcher()

    def _position_switcher(self) -> None:
        if not self._show_switcher or self._docked_switcher:
            return
        self._switcher.ensurePolished()
        hint = self._switcher.sizeHint()
        minimum_hint = self._switcher.minimumSizeHint()
        available_width = max(1, self.width() - 2 * self._overlay_margin)
        available_height = max(1, self.height() - 2 * self._overlay_margin)

        if self._orientation in (EditorStackOrientation.TOP, EditorStackOrientation.BOTTOM):
            bar_width = min(
                available_width,
                max(hint.width(), minimum_hint.width()),
            )
            bar_height = min(
                available_height,
                max(hint.height(), minimum_hint.height()),
            )
            x = max(0, (self.width() - bar_width) // 2)
            y = (
                self._overlay_margin
                if self._orientation is EditorStackOrientation.TOP
                else max(0, self.height() - bar_height - self._overlay_margin)
            )
        else:
            bar_width = min(
                available_width,
                max(hint.width(), minimum_hint.width()),
            )
            bar_height = min(
                available_height,
                max(hint.height(), minimum_hint.height()),
            )
            x = (
                self._overlay_margin
                if self._orientation is EditorStackOrientation.LEFT
                else max(0, self.width() - bar_width - self._overlay_margin)
            )
            y = max(0, (self.height() - bar_height) // 2)

        self._switcher.setGeometry(x, y, bar_width, bar_height)
        self._switcher.raise_()

    def _set_active(self, editor_id: str, emit_signal: bool = True) -> None:
        if editor_id not in self._editors:
            _logger.warning(
                "EditorStack: ignoring unknown editor_id %r (known: %r)",
                editor_id,
                sorted(self._editors),
            )
            return

        # If the requested editor is already the active one, do nothing.
        if self._active_editor_id == editor_id:
            return

        # Deactivate the previous editor (if any).
        if self._active_editor_id is not None and self._active_editor_id in self._editors:
            self._editors[self._active_editor_id].deactivate()

        self._active_editor_id = editor_id
        active_editor = self._editors[editor_id]

        index = list(self._editors).index(editor_id)
        page = self._stack.widget(index)

        if editor_id not in self._materialized:
            content = active_editor.content_widget()
            if page is not None:
                self._stack.removeWidget(page)
                page.deleteLater()
            content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            content.setMinimumSize(0, 0)
            self._stack.insertWidget(index, content)
            self._materialized.add(editor_id)

        self._stack.setCurrentIndex(index)
        self._switcher.set_active(editor_id)
        if self._header is not None:
            self._header.set_title(_editor_tab_title(active_editor))
            self._header.set_menu(self._header_menu(active_editor))
        active_editor.activate()
        self._apply_section_expansion()

        if emit_signal:
            self.active_editor_changed.emit(editor_id)

    def set_add_enabled(self, enabled: bool) -> None:
        self._switcher.set_add_enabled(enabled)

    def set_sections_expanded(self, expanded: bool) -> None:
        """Expand or collapse the active Editor's CollapsibleSection widgets."""
        self._sections_expanded = expanded
        if self._header is not None:
            self._header.controls.set_sections_expanded(expanded)
        self._apply_section_expansion()

    def _apply_section_expansion(self) -> None:
        if self._sections_expanded is None:
            return
        content = self._stack.currentWidget()
        if content is None:
            return
        sections = list(content.findChildren(CollapsibleSection))
        if isinstance(content, CollapsibleSection):
            sections.insert(0, content)
        for section in sections:
            section.set_expanded(self._sections_expanded)

    def _header_menu(self, editor: Editor) -> QMenu | None:
        if editor.editor_id in self._header_menus:
            return self._header_menus[editor.editor_id]

        menu_spec = editor.header_menu()
        if menu_spec is None:
            self._header_menus[editor.editor_id] = None
            return None

        definition, action_provider = menu_spec
        if not definition.items:
            self._header_menus[editor.editor_id] = None
            return None
        if self._theme_service is None or self._icon_provider is None:
            raise RuntimeError("Editor header menus require ThemeService and IconProvider.")

        registry = MenuRegistry()
        registry.register_menu(definition)
        presenter = QtMenuPresenter(
            registry=registry,
            theme_service=self._theme_service,
            icon_provider=self._icon_provider,
            action_provider=action_provider,
        )
        self._header_menu_presenters[editor.editor_id] = presenter
        menu = presenter.create_menu(definition.id, parent=self._header)
        self._header_menus[editor.editor_id] = menu
        return menu

    def set_expanded(self, editor_id: str, expanded: bool) -> None:
        if editor_id not in self._editors:
            return
        self._switcher.set_expanded(editor_id, expanded)

    def _toggle_expanded(self, editor_id: str) -> None:
        expanded = not self._switcher.is_expanded(editor_id)
        self._switcher.set_expanded(editor_id, expanded)
        self.expand_toggled.emit(editor_id)

    def _on_split_requested(self, direction: str) -> None:
        if self._active_editor_id is None:
            return
        self.split_requested.emit(self._area_id, self._active_editor_id, direction)

    def _disconnect_editor_signals(self) -> None:
        """Stop listening to Editor signals once this stack is replaced.

        Editors outlive their EditorStack across Area refreshes. A stale
        stack that stays connected would emit ``expand_toggled`` a second
        time and undo the toggle.
        """
        for editor in self._editors.values():
            with contextlib.suppress(RuntimeError, TypeError):
                editor.toggle_expansion_requested.disconnect(self._toggle_expanded)

    def detach_contents(self) -> None:
        """Release materialized content before rebuilding the stack.

        This is used for Area refreshes. It keeps Editor instances alive;
        disposal remains the Workspace's responsibility.
        """
        self._disconnect_editor_signals()
        if self._active_editor_id is not None:
            active = self._editors.get(self._active_editor_id)
            if active is not None:
                active.deactivate()

        for editor_id in tuple(self._materialized):
            editor = self._editors.get(editor_id)
            if editor is None:
                continue
            content = editor.content_widget()
            self._stack.removeWidget(content)
            content.setParent(None)

        self._materialized.clear()
        self._active_editor_id = None

    def dispose(self) -> None:
        """Dispose every Editor exactly once, in insertion order."""
        for editor_id, editor in self._editors.items():
            if editor_id in self._disposed:
                continue
            try:
                editor.deactivate()
                editor.dispose()
            except Exception:
                _logger.exception("EditorStack: dispose() failed for %r", editor_id)
            finally:
                self._disposed.add(editor_id)

        # CORREÇÃO: mypy acusa que 'page' pode ser None.
        # Verificamos explicitamente antes de chamar removeWidget.
        while self._stack.count():
            page = self._stack.widget(0)
            if page is not None:
                self._stack.removeWidget(page)
                page.deleteLater()

        self._editors.clear()
