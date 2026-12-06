"""Qt presentation tests for the shared menu system."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QEnterEvent
from PySide6.QtWidgets import QLabel, QMenu, QWidget, QWidgetAction
from pytestqt.qtbot import QtBot

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.menus.actions import (
    MenuActionNotFoundError,
    MenuActionState,
)
from cranioz.ui.menus.definition import (
    MenuContribution,
    MenuDef,
    MenuItemDef,
    MenuItemKind,
)
from cranioz.ui.menus.presentation import QtMenuPresenter, _MenuRow
from cranioz.ui.menus.registry import MenuRegistry
from cranioz.ui.theme.service import ThemeService


class FakeActionProvider:
    def __init__(self) -> None:
        self.states: dict[str, MenuActionState] = {}
        self.invoked: list[str] = []

    def state(self, action_id: str) -> MenuActionState:
        try:
            return self.states[action_id]
        except KeyError as exc:
            raise MenuActionNotFoundError(action_id) from exc

    def invoke(self, action_id: str) -> None:
        self.invoked.append(action_id)


@pytest.fixture
def action_provider() -> FakeActionProvider:
    return FakeActionProvider()


@pytest.fixture
def presenter(
    theme_service: ThemeService,
    icon_provider: IconProvider,
    action_provider: FakeActionProvider,
) -> QtMenuPresenter:
    registry = MenuRegistry()
    registry.register_menu(
        MenuDef(
            id="menu.main",
            items=(
                MenuItemDef(
                    id="section.file",
                    kind=MenuItemKind.SECTION,
                    label_key="menu.section.file",
                    label_source="File",
                    order=0,
                ),
                MenuItemDef(
                    id="new",
                    kind=MenuItemKind.ACTION,
                    label_key="menu.new",
                    label_source="New",
                    icon_id="new",
                    action_id="action.new",
                    order=10,
                ),
                MenuItemDef(
                    id="toggle",
                    kind=MenuItemKind.CHECKABLE,
                    label_key="menu.toggle",
                    label_source="Show grid",
                    action_id="action.toggle",
                    order=20,
                ),
                MenuItemDef(
                    id="more",
                    kind=MenuItemKind.SUBMENU,
                    label_key="menu.more",
                    label_source="More",
                    target_menu_id="menu.more",
                    order=30,
                ),
            ),
        )
    )
    registry.register_menu(
        MenuDef(
            id="menu.more",
            items=(
                MenuItemDef(
                    id="hidden",
                    kind=MenuItemKind.ACTION,
                    label_key="menu.hidden",
                    label_source="Hidden",
                    action_id="action.hidden",
                ),
            ),
        )
    )
    registry.register_contribution(
        MenuContribution(
            contribution_id="contribution.main.export",
            target_menu_id="menu.main",
            items=(
                MenuItemDef(
                    id="export",
                    kind=MenuItemKind.ACTION,
                    label_key="menu.export",
                    label_source="Export",
                    action_id="action.export",
                    order=15,
                ),
            ),
        )
    )

    action_provider.states.update(
        {
            "action.new": MenuActionState(shortcut="Ctrl+N"),
            "action.toggle": MenuActionState(checked=True),
            "action.hidden": MenuActionState(visible=False),
            "action.export": MenuActionState(shortcut="Ctrl+E"),
        }
    )
    return QtMenuPresenter(
        registry=registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        action_provider=action_provider,
    )


def _action_by_name(menu: QMenu, object_name: str) -> QWidgetAction:
    for action in menu.actions():
        if action.objectName() == object_name:
            assert isinstance(action, QWidgetAction)
            return action
    raise AssertionError(f"menu action not found: {object_name}")


def _row_surface(row: _MenuRow) -> QWidget:
    object_name = row.objectName().removesuffix(".row") + ".surface"
    surface = row.findChild(QWidget, object_name)
    assert surface is not None
    return surface


def test_rows_render_icon_label_and_shortcut_columns(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
    theme_service: ThemeService,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)
    action = _action_by_name(menu, "menu.item.new")
    row = action.defaultWidget()
    assert isinstance(row, _MenuRow)

    icon_slot = row.findChild(QLabel, "menu.item.new.icon")
    indicator_slot = row.findChild(QLabel, "menu.item.new.indicator")
    label = row.findChild(QLabel, "menu.item.new.label")
    shortcut = row.findChild(QLabel, "menu.item.new.shortcut")

    assert row.testAttribute(Qt.WidgetAttribute.WA_StyledBackground)
    assert _row_surface(row).testAttribute(Qt.WidgetAttribute.WA_StyledBackground)
    assert icon_slot is not None
    assert icon_slot.width() == theme_service.tokens().dimensions.icon_size
    assert indicator_slot is not None
    assert label is not None
    assert label.text() == "New"
    assert shortcut is not None
    assert shortcut.text() == "Ctrl+N"
    assert action.shortcut().isEmpty()


def test_indicator_slot_is_omitted_when_menu_has_no_checkable_or_radio_item(
    qtbot: QtBot,
    theme_service: ThemeService,
    icon_provider: IconProvider,
    action_provider: FakeActionProvider,
) -> None:
    registry = MenuRegistry()
    registry.register_menu(
        MenuDef(
            id="menu.actions",
            items=(
                MenuItemDef(
                    id="action_only",
                    kind=MenuItemKind.ACTION,
                    label_key="menu.action_only",
                    label_source="Action only",
                    action_id="action.new",
                ),
            ),
        )
    )
    presenter = QtMenuPresenter(
        registry=registry,
        theme_service=theme_service,
        icon_provider=icon_provider,
        action_provider=action_provider,
    )
    action_provider.states["action.new"] = MenuActionState()

    menu = presenter.create_menu("menu.actions")
    qtbot.addWidget(menu)
    action = _action_by_name(menu, "menu.item.action_only")
    row = action.defaultWidget()
    assert isinstance(row, _MenuRow)

    assert row.findChild(QLabel, "menu.item.action_only.indicator") is None
    assert row.findChild(QLabel, "menu.item.action_only.icon") is not None


def test_highlight_surface_is_inset_from_all_row_edges(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)
    menu.show()
    qtbot.waitExposed(menu)

    action = _action_by_name(menu, "menu.item.new")
    row = action.defaultWidget()
    assert isinstance(row, _MenuRow)
    surface = _row_surface(row)

    assert surface.geometry().left() > 0
    assert surface.geometry().top() > 0
    assert surface.geometry().right() < row.rect().right()
    assert surface.geometry().bottom() < row.rect().bottom()


def test_action_state_controls_enabled_checked_and_visible(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
    action_provider: FakeActionProvider,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)

    toggle = _action_by_name(menu, "menu.item.toggle")
    toggle_row = toggle.defaultWidget()
    assert isinstance(toggle_row, _MenuRow)
    indicator = toggle_row.findChild(QLabel, "menu.item.toggle.indicator")
    assert indicator is not None
    assert indicator.text() == "\u2713"
    assert "background-color: transparent" in _row_surface(toggle_row).styleSheet()

    more = _action_by_name(menu, "menu.item.more")
    submenu = more.menu()
    assert submenu is not None
    qtbot.addWidget(submenu)
    hidden = _action_by_name(submenu, "menu.item.hidden")
    action_provider.states["action.hidden"] = MenuActionState(visible=True)
    presenter.refresh(submenu)
    submenu.show()
    qtbot.waitExposed(submenu)
    assert hidden.isVisible() is True

    action_provider.states["action.hidden"] = MenuActionState(visible=False)
    presenter.refresh(submenu)
    assert hidden.isVisible() is False

    action_provider.states["action.toggle"] = MenuActionState(
        enabled=False,
        checked=False,
        shortcut="Ctrl+G",
    )
    presenter.refresh(menu)

    assert toggle.isEnabled() is False
    assert indicator.text() == ""
    shortcut = toggle_row.findChild(QLabel, "menu.item.toggle.shortcut")
    assert shortcut is not None
    assert shortcut.text() == "Ctrl+G"


def test_action_state_can_replace_the_dynamic_label(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
    action_provider: FakeActionProvider,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)
    action = _action_by_name(menu, "menu.item.toggle")
    row = action.defaultWidget()
    assert isinstance(row, _MenuRow)

    action_provider.states["action.toggle"] = MenuActionState(label="Hide")
    presenter.refresh(menu)

    label = row.findChild(QLabel, "menu.item.toggle.label")
    assert label is not None
    assert label.text() == "Hide"
    assert row.accessibleName() == "Hide"

    action_provider.states["action.toggle"] = MenuActionState()
    presenter.refresh(menu)

    assert label.text() == "Show grid"
    assert row.accessibleName() == "Show grid"


def test_transient_highlight_uses_hover_color(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
    theme_service: ThemeService,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)
    toggle = _action_by_name(menu, "menu.item.toggle")
    row = toggle.defaultWidget()
    assert isinstance(row, _MenuRow)
    colors = theme_service.tokens().colors

    assert "background-color: transparent" in _row_surface(row).styleSheet()

    row.set_highlighted(True)
    assert f"background-color: {colors.interactive_hover}" in _row_surface(row).styleSheet()

    row.set_highlighted(False)
    assert "background-color: transparent" in _row_surface(row).styleSheet()

    row.enterEvent(QEnterEvent(QPointF(1, 1), QPointF(1, 1), QPointF(1, 1)))
    assert f"background-color: {colors.interactive_hover}" in _row_surface(row).styleSheet()

    row.leaveEvent(QEvent(QEvent.Type.Leave))
    assert "background-color: transparent" in _row_surface(row).styleSheet()


def test_action_activation_uses_provider_boundary(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
    action_provider: FakeActionProvider,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)
    action = _action_by_name(menu, "menu.item.new")

    action.trigger()

    assert action_provider.invoked == ["action.new"]


def test_keyboard_enter_activates_the_active_item(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
    action_provider: FakeActionProvider,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)
    action = _action_by_name(menu, "menu.item.new")
    menu.show()
    qtbot.waitExposed(menu)
    menu.setActiveAction(action)

    qtbot.keyClick(menu, Qt.Key.Key_Return)

    assert action_provider.invoked == ["action.new"]


def test_submenu_is_materialized_from_referenced_menu(
    qtbot: QtBot,
    presenter: QtMenuPresenter,
    theme_service: ThemeService,
) -> None:
    menu = presenter.create_menu("menu.main")
    qtbot.addWidget(menu)
    action = _action_by_name(menu, "menu.item.more")

    assert action.menu() is not None
    assert action.menu().objectName() == "menu.menu.more"
    assert action.defaultWidget() is not None
    assert isinstance(action.defaultWidget(), QWidget)

    child = action.menu()
    assert child is not None
    child.aboutToShow.emit()
    assert f"background-color: {theme_service.tokens().colors.interactive_hover}" in (
        _row_surface(action.defaultWidget()).styleSheet()
    )

    child.aboutToHide.emit()
    assert "background-color: transparent" in _row_surface(action.defaultWidget()).styleSheet()


def test_missing_action_state_fails_loudly(
    presenter: QtMenuPresenter,
    action_provider: FakeActionProvider,
) -> None:
    del action_provider.states["action.new"]

    with pytest.raises(MenuActionNotFoundError):
        presenter.create_menu("menu.main")
