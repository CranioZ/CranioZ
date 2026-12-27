"""Qt Widgets presentation for composed menus."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QEvent, QPoint, Qt, Signal
from PySide6.QtGui import QAction, QEnterEvent, QMouseEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QWidget,
    QWidgetAction,
)

from cranioz.infrastructure.i18n.translation_service import TranslationService
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.menus.base.actions import (
    MenuActionProvider,
    MenuActionState,
    MenuDynamicItemProvider,
    MenuSubmenuStateProvider,
)
from cranioz.ui.menus.base.composer import MenuComposer
from cranioz.ui.menus.base.definition import MenuItemDef, MenuItemKind
from cranioz.ui.menus.base.registry import MenuRegistry
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeTokens


class _MenuRow(QWidget):
    """Three-column row used by QWidgetAction-based menu items."""

    activated = Signal()

    def __init__(
        self,
        *,
        item: MenuItemDef,
        label: str,
        theme_service: ThemeService,
        icon_provider: IconProvider,
        show_indicator: bool,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._theme_service = theme_service
        self._icon_provider = icon_provider
        self._item_kind = item.kind
        self._icon_id = item.icon_id
        self._icon_size = theme_service.tokens().dimensions.icon_size
        self._hovered = False
        self._highlighted = False
        self._submenu_open = False
        self._checked = False
        self._shortcut_text = ""
        self._default_label = label
        self._indicator: QLabel | None = None

        tokens = theme_service.tokens()
        self.setObjectName(f"menu.item.{item.id}.row")
        self.setMinimumHeight(tokens.dimensions.control_height)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._build_layout(item, label, tokens, show_indicator)
        self.setAccessibleName(label)
        self._apply_visual_state()

    def _build_layout(
        self,
        item: MenuItemDef,
        label: str,
        tokens: ThemeTokens,
        show_indicator: bool,
    ) -> None:
        vertical_inset = max(2, tokens.spacing.xs // 2)
        outer_layout = QHBoxLayout(self)
        outer_layout.setContentsMargins(
            tokens.spacing.sm,
            vertical_inset,
            tokens.spacing.sm,
            vertical_inset,
        )
        outer_layout.setSpacing(0)

        self._surface = QWidget(self)
        self._surface.setObjectName(f"menu.item.{item.id}.surface")
        self._surface.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer_layout.addWidget(self._surface)

        layout = QHBoxLayout(self._surface)
        layout.setContentsMargins(
            tokens.spacing.xs,
            vertical_inset,
            tokens.spacing.sm,
            vertical_inset,
        )
        layout.setSpacing(tokens.spacing.sm)

        if show_indicator:
            # Check/radio indicators have their own slot so they remain
            # distinguishable from functional icons.
            self._indicator = QLabel(self._surface)
            self._indicator.setObjectName(f"menu.item.{item.id}.indicator")
            self._indicator.setFixedWidth(tokens.spacing.md)
            self._indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._indicator.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            layout.addWidget(self._indicator)

        self._icon_slot = QLabel(self._surface)
        self._icon_slot.setObjectName(f"menu.item.{item.id}.icon")
        self._icon_slot.setFixedSize(self._icon_size, self._icon_size)
        self._icon_slot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_slot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._render_icon(IconState.DEFAULT)
        layout.addWidget(self._icon_slot)

        self._label = QLabel(label, self._surface)
        self._label.setObjectName(f"menu.item.{item.id}.label")
        self._label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self._label, 1)

        self._shortcut_label = QLabel("", self._surface)
        self._shortcut_label.setObjectName(f"menu.item.{item.id}.shortcut")
        self._shortcut_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self._shortcut_label.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )
        layout.addWidget(self._shortcut_label)

        if item.kind is MenuItemKind.SUBMENU:
            arrow = QLabel("\u203a", self._surface)
            arrow.setObjectName(f"menu.item.{item.id}.submenu_arrow")
            arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            layout.addWidget(arrow)

    def set_state(self, state: MenuActionState) -> None:
        self._checked = state.checked
        self._shortcut_text = state.shortcut or ""
        label = state.label or self._default_label
        self._label.setText(label)
        self.setAccessibleName(label)
        self.setEnabled(state.enabled)
        self._render_icon(IconState.DEFAULT if state.enabled else IconState.DISABLED)
        self._apply_visual_state()

    def set_highlighted(self, highlighted: bool) -> None:
        if self._item_kind is MenuItemKind.SECTION:
            highlighted = False
        if self._highlighted == highlighted:
            return
        self._highlighted = highlighted
        self._apply_visual_state()

    def set_submenu_open(self, open_: bool) -> None:
        if self._submenu_open == open_:
            return
        self._submenu_open = open_
        self._apply_visual_state()

    def enterEvent(self, event: QEnterEvent) -> None:  # noqa: N802
        if self.isEnabled() and self._item_kind is not MenuItemKind.SECTION:
            self._hovered = True
            self._apply_visual_state()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        if self._hovered:
            self._hovered = False
            self._apply_visual_state()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            self.isEnabled()
            and event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.activated.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _render_icon(self, state: IconState) -> None:
        if self._icon_id is None:
            return
        self._icon_slot.setPixmap(
            self._icon_provider.icon(
                self._icon_id,
                size=self._icon_size,
                state=state,
            ).pixmap(self._icon_size, self._icon_size)
        )

    def _apply_visual_state(self) -> None:
        tokens = self._theme_service.tokens()
        colors = tokens.colors
        shortcut = self._shortcut_text
        self._shortcut_label.setText(shortcut)

        indicator = ""
        if self._item_kind is MenuItemKind.CHECKABLE and self._checked:
            indicator = "\u2713"
        elif self._item_kind is MenuItemKind.RADIO and self._checked:
            indicator = "\u25cf"
        if self._indicator is not None:
            self._indicator.setText(indicator)

        if not self.isEnabled():
            background = "transparent"
            foreground = colors.text_disabled
        elif self._hovered or self._highlighted or self._submenu_open:
            background = colors.interactive_hover
            foreground = colors.text_inverse
        elif self._checked:
            # Persistent selection relies on the check/radio indicator only.
            background = "transparent"
            foreground = colors.text_primary
        else:
            background = "transparent"
            if self._item_kind is MenuItemKind.SECTION:
                foreground = colors.text_secondary
            else:
                foreground = colors.text_primary

        radius = tokens.borders.radius_control
        self.setStyleSheet(f"background-color: {colors.background_elevated};")
        self._surface.setStyleSheet(
            f"background-color: {background}; color: {foreground}; border-radius: {radius}px;"
        )

        description_parts = [self.accessibleName()]
        if shortcut:
            description_parts.append(shortcut)
        self.setAccessibleDescription(", ".join(part for part in description_parts if part))


@dataclass
class _ActionBinding:
    action: QWidgetAction
    row: _MenuRow
    item: MenuItemDef


class QtMenuPresenter:
    """Materializes composed menus as QMenu instances.

    Menus are presentation-only. Action state is read on construction and
    refreshed immediately before each menu is shown.
    """

    def __init__(
        self,
        *,
        registry: MenuRegistry,
        theme_service: ThemeService,
        icon_provider: IconProvider,
        action_provider: MenuActionProvider,
        translation_service: TranslationService | None = None,
    ) -> None:
        self._registry = registry
        self._composer = MenuComposer(registry)
        self._theme_service = theme_service
        self._icon_provider = icon_provider
        self._action_provider = action_provider
        self._translation_service = translation_service
        self._bindings: dict[QMenu, list[_ActionBinding]] = {}
        self._row_bindings: dict[QMenu, list[tuple[QAction, _MenuRow]]] = {}
        self._submenu_bindings: dict[QMenu, list[tuple[QWidgetAction, _MenuRow, MenuItemDef]]] = {}
        self._dynamic_bindings: dict[QMenu, list[QAction]] = {}
        self._menus: list[QMenu] = []

    def create_menu(
        self,
        menu_id: str,
        *,
        parent: QWidget | None = None,
    ) -> QMenu:
        """Create a menu from the registry and return its top-level QMenu."""
        return self._build_menu(menu_id, parent=parent, path=())

    def popup_at(self, menu_id: str, anchor: QWidget) -> QMenu:
        """Show ``menu_id`` below ``anchor`` using Qt's screen-edge handling."""
        menu = self.create_menu(menu_id, parent=anchor.window())
        self.refresh(menu)
        menu.popup(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        return menu

    def refresh(self, menu: QMenu | None = None) -> None:
        """Refresh action state for one menu or every materialized menu."""
        menus = (menu,) if menu is not None else tuple(self._bindings)
        for target_menu in menus:
            for binding in self._bindings.get(target_menu, ()):
                action_id = binding.item.action_id
                if action_id is None:
                    continue
                state = self._action_provider.state(action_id)
                binding.action.setEnabled(state.enabled)
                binding.action.setVisible(state.visible)
                binding.row.set_state(state)
            provider = self._action_provider
            if isinstance(provider, MenuSubmenuStateProvider):
                for action, row, item in self._submenu_bindings.get(target_menu, ()):
                    state = provider.submenu_state(item.id)
                    action.setEnabled(state.enabled)
                    action.setVisible(state.visible)
                    row.set_state(state)

    def _build_menu(
        self,
        menu_id: str,
        *,
        parent: QWidget | None,
        path: tuple[str, ...],
    ) -> QMenu:
        composed = self._composer.compose(menu_id)
        menu = QMenu(parent)
        menu.setObjectName(f"menu.{menu_id}")
        self._bindings[menu] = []
        self._row_bindings[menu] = []
        self._submenu_bindings[menu] = []
        self._menus.append(menu)

        menu.aboutToShow.connect(lambda target=menu: self.refresh(target))
        menu.hovered.connect(lambda action, target=menu: self._on_hovered(target, action))
        show_indicator = self._uses_indicator(composed.items)

        for item in composed.items:
            if item.kind is MenuItemKind.SEPARATOR:
                menu.addSeparator()
            elif item.kind is MenuItemKind.SECTION:
                self._add_section(menu, item, show_indicator=show_indicator)
            elif item.kind is MenuItemKind.SUBMENU:
                self._add_submenu(
                    menu,
                    item,
                    path,
                    show_indicator=show_indicator,
                )
            else:
                self._add_action(menu, item, show_indicator=show_indicator)
        return menu

    def _add_action(
        self,
        menu: QMenu,
        item: MenuItemDef,
        *,
        show_indicator: bool,
    ) -> None:
        action_id = item.action_id
        if action_id is None:
            raise ValueError(f"action item {item.id!r} has no action_id")
        state = self._action_provider.state(action_id)
        label = self._translate(item.label_key, item.label_source)
        row = self._make_row(item, label, show_indicator=show_indicator)
        action = QWidgetAction(menu)
        action.setObjectName(f"menu.item.{item.id}")
        action.setText(label)
        action.setData(action_id)
        action.setDefaultWidget(row)
        action.setEnabled(state.enabled)
        action.setVisible(state.visible)
        row.set_state(state)
        action.triggered.connect(lambda _checked=False, aid=action_id: self._invoke(aid))
        row.activated.connect(lambda target_action=action: self._activate_row(target_action, menu))
        menu.addAction(action)
        self._bindings[menu].append(_ActionBinding(action=action, row=row, item=item))
        self._row_bindings[menu].append((action, row))

    def _add_section(
        self,
        menu: QMenu,
        item: MenuItemDef,
        *,
        show_indicator: bool,
    ) -> None:
        label = self._translate(item.label_key, item.label_source)
        row = self._make_row(item, label, show_indicator=show_indicator)
        action = QWidgetAction(menu)
        action.setObjectName(f"menu.item.{item.id}")
        action.setText(label)
        action.setDefaultWidget(row)
        action.setEnabled(False)
        menu.addAction(action)
        self._row_bindings[menu].append((action, row))

    def _add_submenu(
        self,
        menu: QMenu,
        item: MenuItemDef,
        path: tuple[str, ...],
        *,
        show_indicator: bool,
    ) -> None:
        if item.target_menu_id is not None:
            child = self._build_menu(
                item.target_menu_id,
                parent=menu,
                path=path,
            )
        else:
            child = self._build_inline_menu(item, parent=menu, path=path)

        label = self._translate(item.label_key, item.label_source)
        row = self._make_row(item, label, show_indicator=show_indicator)
        action = QWidgetAction(menu)
        action.setObjectName(f"menu.item.{item.id}")
        action.setText(label)
        action.setMenu(child)
        action.setDefaultWidget(row)
        child.aboutToShow.connect(lambda source_row=row: source_row.set_submenu_open(True))
        child.aboutToHide.connect(lambda source_row=row: source_row.set_submenu_open(False))
        row.activated.connect(
            lambda source_row=row, target_menu=child: self._open_submenu(source_row, target_menu)
        )
        menu.addAction(action)
        self._row_bindings[menu].append((action, row))
        self._submenu_bindings[menu].append((action, row, item))
        provider = self._action_provider
        if isinstance(provider, MenuSubmenuStateProvider):
            state = provider.submenu_state(item.id)
            action.setEnabled(state.enabled)
            action.setVisible(state.visible)
            row.set_state(state)

    def _build_inline_menu(
        self,
        item: MenuItemDef,
        *,
        parent: QWidget,
        path: tuple[str, ...],
    ) -> QMenu:
        menu = QMenu(parent)
        menu.setObjectName(f"menu.inline.{item.id}")
        self._bindings[menu] = []
        self._row_bindings[menu] = []
        self._submenu_bindings[menu] = []
        self._dynamic_bindings[menu] = []
        self._menus.append(menu)
        menu.aboutToShow.connect(
            lambda target=menu, source=item: self._on_inline_about_to_show(target, source)
        )
        menu.hovered.connect(lambda action, target=menu: self._on_hovered(target, action))
        show_indicator = self._uses_indicator(item.children) or isinstance(
            self._action_provider,
            MenuDynamicItemProvider,
        )

        for child in item.children:
            if child.kind is MenuItemKind.SEPARATOR:
                menu.addSeparator()
            elif child.kind is MenuItemKind.SECTION:
                self._add_section(menu, child, show_indicator=show_indicator)
            elif child.kind is MenuItemKind.SUBMENU:
                self._add_submenu(
                    menu,
                    child,
                    path,
                    show_indicator=show_indicator,
                )
            else:
                self._add_action(menu, child, show_indicator=show_indicator)
        return menu

    def _on_inline_about_to_show(self, menu: QMenu, item: MenuItemDef) -> None:
        self._rebuild_dynamic_items(menu, item)
        self.refresh(menu)

    def _rebuild_dynamic_items(self, menu: QMenu, item: MenuItemDef) -> None:
        provider = self._action_provider
        if not isinstance(provider, MenuDynamicItemProvider):
            return
        self._clear_dynamic_items(menu)
        show_indicator = True
        for child in provider.dynamic_items(item.id):
            start = len(menu.actions())
            if child.kind is MenuItemKind.SEPARATOR:
                menu.addSeparator()
            elif child.kind is MenuItemKind.SECTION:
                self._add_section(menu, child, show_indicator=show_indicator)
            elif child.kind is MenuItemKind.SUBMENU:
                self._add_submenu(menu, child, (), show_indicator=show_indicator)
            else:
                self._add_action(menu, child, show_indicator=show_indicator)
            self._dynamic_bindings[menu].extend(menu.actions()[start:])

    def _clear_dynamic_items(self, menu: QMenu) -> None:
        actions = self._dynamic_bindings.pop(menu, [])
        if not actions:
            self._dynamic_bindings[menu] = []
            return
        for action in actions:
            menu.removeAction(action)
            self._bindings[menu] = [
                binding for binding in self._bindings[menu] if binding.action is not action
            ]
            self._row_bindings[menu] = [
                entry for entry in self._row_bindings[menu] if entry[0] is not action
            ]
            self._submenu_bindings[menu] = [
                entry for entry in self._submenu_bindings[menu] if entry[0] is not action
            ]
            action.setParent(None)
            action.deleteLater()
        self._dynamic_bindings[menu] = []

    def _make_row(
        self,
        item: MenuItemDef,
        label: str,
        *,
        show_indicator: bool,
    ) -> _MenuRow:
        return _MenuRow(
            item=item,
            label=label,
            theme_service=self._theme_service,
            icon_provider=self._icon_provider,
            show_indicator=show_indicator,
        )

    @staticmethod
    def _uses_indicator(items: tuple[MenuItemDef, ...]) -> bool:
        return any(item.kind in (MenuItemKind.CHECKABLE, MenuItemKind.RADIO) for item in items)

    def _invoke(self, action_id: str) -> None:
        self._action_provider.invoke(action_id)

    def _activate_row(self, action: QWidgetAction, menu: QMenu) -> None:
        if not action.isEnabled():
            return
        action.trigger()
        menu.close()

    @staticmethod
    def _open_submenu(row: _MenuRow, submenu: QMenu) -> None:
        submenu.popup(row.mapToGlobal(QPoint(row.width(), 0)))

    def _on_hovered(self, menu: QMenu, active_action: QAction) -> None:
        for action, row in self._row_bindings.get(menu, ()):
            row.set_highlighted(action is active_action)

    def _translate(self, key: str, source: str) -> str:
        if self._translation_service is None:
            return source
        return self._translation_service.tr(key, source)
