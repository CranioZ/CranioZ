import pytest
from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtWidgets import QLabel, QPushButton, QSizePolicy, QTabWidget, QToolButton
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.editors.core.editor.base_editor import Editor
from cranioz.ui.menus.base.actions import MenuActionState
from cranioz.ui.menus.base.definition import MenuDef, MenuItemDef, MenuItemKind
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.workspace.areas.editor_stack import (
    EditorHeader,
    EditorHeaderControls,
    EditorStack,
    EditorStackOrientation,
    EditorStackSwitcher,
)


class FakeEditor(Editor):
    def __init__(self, editor_id: str) -> None:
        super().__init__(editor_id, editor_id)
        self.content_calls = 0
        self.activate_calls = 0
        self.deactivate_calls = 0
        self.dispose_calls = 0

    def content_widget(self):
        self.content_calls += 1
        return QLabel(self.title)

    def activate(self):
        self.activate_calls += 1

    def deactivate(self):
        self.deactivate_calls += 1

    def dispose(self):
        self.dispose_calls += 1


class _HeaderMenuActionProvider:
    def __init__(self) -> None:
        self.invoked: list[str] = []

    def state(self, action_id: str) -> MenuActionState:
        assert action_id == "editor.a.configure"
        return MenuActionState()

    def invoke(self, action_id: str) -> None:
        self.invoked.append(action_id)


class _EditorWithHeaderMenu(FakeEditor):
    def __init__(
        self,
        editor_id: str,
        action_provider: _HeaderMenuActionProvider,
    ) -> None:
        super().__init__(editor_id)
        self.action_provider = action_provider

    def header_menu(self):
        return (
            MenuDef(
                id=f"{self.editor_id}.header",
                items=(
                    MenuItemDef(
                        id="configure",
                        kind=MenuItemKind.ACTION,
                        label_key="workspace.editor_header.options",
                        label_source="Configure editor",
                        action_id="editor.a.configure",
                    ),
                ),
            ),
            self.action_provider,
        )


@pytest.fixture
def editors():
    return (FakeEditor("editor.a"), FakeEditor("editor.b"), FakeEditor("editor.c"))


def test_editor_stack_is_not_a_qtabwidget(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    assert stack.findChildren(QTabWidget) == []


def test_header_controls_toggle_expand_and_collapse_icon(qtbot):
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)
    controls = EditorHeaderControls(
        icon_provider,
        object_name_prefix="test.header",
    )
    qtbot.addWidget(controls)

    button = controls.findChild(QPushButton, "test.header.toggle_sections")
    assert button is not None
    assert button.toolTip() == "Expand all editor sections"
    assert not button.icon().isNull()
    expand_icon_key = button.icon().cacheKey()

    controls.set_sections_expanded(True)
    assert button.toolTip() == "Collapse all editor sections"
    assert button.icon().cacheKey() != expand_icon_key

    controls.set_sections_expanded(False)
    assert button.toolTip() == "Expand all editor sections"
    assert button.icon().cacheKey() == expand_icon_key


def test_single_editor_stack_renders_one_materialized_editor(qtbot):
    editor = FakeEditor("editor.a")
    stack = EditorStack((editor,), EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)

    assert tuple(stack._switcher._buttons) == ("editor.a",)
    assert stack._stack.count() == 1
    assert editor.content_calls == 1
    assert editor.activate_calls == 1


def test_editor_tab_uses_localized_catalog_title(qtbot, monkeypatch):
    editor = FakeEditor("editor.tomography")
    editor.title = "Tomography"

    def translate(key: str, source_text: str, **params: object) -> str:
        del params
        if key == "workspace.editor_tab.editor.tomography":
            return "Tomografia"
        return source_text

    monkeypatch.setattr("cranioz.ui.workspace.areas.editor_stack.tr", translate)
    stack = EditorStack((editor,), EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)

    button = stack.findChild(QPushButton, "editor_stack.tab.editor.tomography.select")
    assert button is not None
    assert button.text() == "Tomografia"
    assert button.toolTip() == "Tomografia"
    assert button.accessibleName() == "Tomografia"


def test_right_editor_header_shows_small_title_and_declared_menu(qtbot):
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)
    action_provider = _HeaderMenuActionProvider()
    editor = _EditorWithHeaderMenu("editor.a", action_provider)
    stack = EditorStack(
        (editor,),
        EditorStackOrientation.RIGHT,
        show_editor_header=True,
        docked_switcher=True,
        icon_provider=icon_provider,
        theme_service=theme_service,
    )
    qtbot.addWidget(stack)

    header = stack.findChild(EditorHeader, "editor_stack.header.editor.a")
    assert header is not None
    title = stack.findChild(QLabel, "editor_stack.header.editor.a.title")
    assert title is not None
    assert title.text() == "editor.a"
    assert title.alignment() & Qt.AlignmentFlag.AlignCenter
    header_layout = header.layout()
    assert header_layout is not None
    assert header_layout.contentsMargins().left() == 2

    menu_button = stack.findChild(QToolButton, "editor_stack.header.editor.a.more")
    assert menu_button is not None
    assert not menu_button.isHidden()
    assert menu_button.autoRaise()
    assert header._menu is not None
    stack.resize(400, 200)
    stack.show()
    with qtbot.waitSignal(header._menu.aboutToShow, timeout=1000):
        menu_button.click()
    assert header._menu.isVisible()
    header._menu.actions()[0].trigger()
    assert action_provider.invoked == ["editor.a.configure"]


def test_right_editor_header_shows_menu_affordance_without_menu(qtbot):
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)
    editor = FakeEditor("editor.a")
    stack = EditorStack(
        (editor,),
        EditorStackOrientation.RIGHT,
        show_editor_header=True,
        docked_switcher=True,
        icon_provider=icon_provider,
        theme_service=theme_service,
    )
    qtbot.addWidget(stack)

    menu_button = stack.findChild(QToolButton, "editor_stack.header.editor.a.more")
    assert menu_button is not None
    assert not menu_button.isHidden()
    assert not menu_button.icon().isNull()
    header = stack.findChild(EditorHeader, "editor_stack.header.editor.a")
    assert header is not None
    assert header._menu is None


def test_right_editor_header_tracks_active_editor_menu(qtbot):
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider = make_icon_provider(theme_service)
    action_provider = _HeaderMenuActionProvider()
    editors = (
        FakeEditor("editor.a"),
        _EditorWithHeaderMenu("editor.b", action_provider),
    )
    stack = EditorStack(
        editors,
        EditorStackOrientation.RIGHT,
        show_editor_header=True,
        docked_switcher=True,
        icon_provider=icon_provider,
        theme_service=theme_service,
    )
    qtbot.addWidget(stack)

    title = stack.findChild(QLabel, "editor_stack.header.editor.a.title")
    menu_button = stack.findChild(QToolButton, "editor_stack.header.editor.a.more")
    header = stack.findChild(EditorHeader, "editor_stack.header.editor.a")
    assert title is not None
    assert menu_button is not None
    assert header is not None
    assert title.text() == "editor.a"
    assert not menu_button.isHidden()
    assert header._menu is None

    stack._set_active("editor.b")

    assert title.text() == "editor.b"
    assert not menu_button.isHidden()
    assert header._menu is not None

    stack._set_active("editor.a")
    assert title.text() == "editor.a"
    assert not menu_button.isHidden()
    assert header._menu is None


def test_switcher_uses_reusable_floating_glass_surface(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    switcher = stack.findChild(EditorStackSwitcher)

    assert switcher is not None
    assert switcher.property("surface") == "floating_glass"
    # Explicit translucency disables the QSS surface and prevents proper
    # composition over QVTK's QOpenGLWidget. The theme's rgba colors own
    # the glass effect instead.
    assert not switcher.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    assert switcher.styleSheet() == ""


def test_empty_editor_stack_keeps_tab_bar_controls(qtbot):
    stack = EditorStack(
        (),
        EditorStackOrientation.BOTTOM,
        area_id="area.central",
        empty_text="Central (empty)",
    )
    qtbot.addWidget(stack)

    assert stack._switcher._buttons == {}
    assert stack.findChild(QLabel, "area_widget.area.central.placeholder") is not None
    assert stack.findChild(QPushButton, "editor_stack.add") is not None
    assert stack.findChild(QPushButton, "editor_stack.split.horizontal") is not None
    assert stack.findChild(QPushButton, "editor_stack.split.vertical") is not None


def test_lazy_materialization(qtbot, editors):
    a, b, c = editors
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM, active_editor_id="editor.a")
    qtbot.addWidget(stack)

    # Only the active editor (a) was materialized.
    assert a.content_calls == 1
    assert b.content_calls == 0
    assert c.content_calls == 0

    # Switch to b -> materializes b.
    stack._set_active("editor.b")
    assert b.content_calls == 1
    assert a.content_calls == 1  # Does not re-materialize a.


def test_lifecycle(qtbot, editors):
    a, b, _ = editors
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM, active_editor_id="editor.a")
    qtbot.addWidget(stack)

    # The active editor (a) should have been activated exactly once.
    assert a.activate_calls == 1
    assert b.activate_calls == 0
    # FIX: 'a' was the initial active editor, so it must NOT have been
    # deactivated during construction.
    assert a.deactivate_calls == 0

    stack._set_active("editor.b")

    # The previously active editor (a) should have been deactivated once.
    assert a.deactivate_calls == 1
    # The newly active editor (b) should have been activated once.
    assert b.activate_calls == 1


def test_active_editor_changed_signal(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)

    received = []
    stack.active_editor_changed.connect(received.append)
    stack._set_active("editor.b")
    assert received == ["editor.b"]


def test_active_tab_exposes_expand_and_close_actions(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)

    active_expand = stack.findChild(QPushButton, "editor_stack.tab.editor.a.expand")
    active_close = stack.findChild(QPushButton, "editor_stack.tab.editor.a.close")
    inactive_expand = stack.findChild(QPushButton, "editor_stack.tab.editor.b.expand")
    inactive_close = stack.findChild(QPushButton, "editor_stack.tab.editor.b.close")

    assert active_expand is not None
    assert active_close is not None
    assert inactive_expand is not None
    assert inactive_close is not None
    assert not active_expand.isHidden()
    assert not active_close.isHidden()
    assert inactive_expand.isHidden()
    assert inactive_close.isHidden()


def test_tab_bar_emits_add_expand_and_close_signals(qtbot, editors):
    stack = EditorStack(
        editors,
        EditorStackOrientation.BOTTOM,
        area_id="area.central",
    )
    qtbot.addWidget(stack)

    add_button = stack.findChild(QPushButton, "editor_stack.add")
    expand_button = stack.findChild(QPushButton, "editor_stack.tab.editor.a.expand")
    close_button = stack.findChild(QPushButton, "editor_stack.tab.editor.a.close")
    assert add_button is not None
    assert expand_button is not None
    assert close_button is not None

    with qtbot.waitSignal(stack.add_requested, timeout=500) as add_signal:
        add_button.click()
    assert add_signal.args == ["area.central"]

    with qtbot.waitSignal(stack.expand_toggled, timeout=500) as expand_signal:
        expand_button.click()
    assert expand_signal.args == ["editor.a"]
    assert expand_button.toolTip() == "Restore editor"

    with qtbot.waitSignal(stack.close_requested, timeout=500) as close_signal:
        close_button.click()
    assert close_signal.args == ["editor.a"]


def test_editor_expansion_request_toggles_stack(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    stack_expansions = []
    stack.expand_toggled.connect(stack_expansions.append)

    with qtbot.waitSignal(stack.expand_toggled, timeout=500):
        editors[0].toggle_expansion_requested.emit(editors[0].editor_id)

    assert stack_expansions == ["editor.a"]
    assert stack._switcher.is_expanded("editor.a")

    with qtbot.waitSignal(stack.expand_toggled, timeout=500):
        editors[0].toggle_expansion_requested.emit(editors[0].editor_id)

    assert stack_expansions == ["editor.a", "editor.a"]
    assert not stack._switcher.is_expanded("editor.a")


def test_tab_bar_exposes_only_add_and_split_actions(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)

    assert stack.findChild(QPushButton, "editor_stack.add") is not None
    assert stack.findChild(QPushButton, "editor_stack.split.horizontal") is not None
    assert stack.findChild(QPushButton, "editor_stack.split.vertical") is not None
    assert stack.findChild(QPushButton, "editor_stack.layout.grid") is None


@pytest.mark.parametrize(
    ("button_name", "direction"),
    [
        ("editor_stack.split.horizontal", "horizontal"),
        ("editor_stack.split.vertical", "vertical"),
    ],
)
def test_split_buttons_emit_active_editor_and_direction(
    qtbot,
    editors,
    button_name,
    direction,
):
    stack = EditorStack(
        editors,
        EditorStackOrientation.BOTTOM,
        area_id="area.central",
    )
    qtbot.addWidget(stack)
    split_button = stack.findChild(QPushButton, button_name)
    assert split_button is not None

    with qtbot.waitSignal(stack.split_requested, timeout=500) as signal:
        split_button.click()

    assert signal.args == ["area.central", "editor.a", direction]


def test_tab_bar_floats_inside_the_editor_stack(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    stack.resize(640, 420)
    stack.show()
    qtbot.wait(0)

    switcher = stack.findChild(EditorStackSwitcher)
    assert switcher is not None
    assert switcher.parentWidget() is stack
    assert switcher.x() > 0
    assert switcher.y() > 0
    assert switcher.geometry().right() < stack.width()
    assert switcher.geometry().bottom() < stack.height()
    assert switcher.y() < stack._stack.geometry().bottom()


def test_docked_top_switcher_reserves_a_full_width_bar(qtbot, editors):
    stack = EditorStack(
        editors,
        EditorStackOrientation.TOP,
        docked_switcher=True,
    )
    qtbot.addWidget(stack)
    stack.resize(640, 420)
    stack.show()
    qtbot.wait(0)

    switcher = stack.findChild(EditorStackSwitcher)
    assert switcher is not None
    assert switcher.property("docked") is True
    assert switcher.property("surface") is None
    assert switcher.geometry().top() == 0
    assert switcher.width() == stack.width()
    assert switcher.geometry().bottom() < stack._stack.geometry().top()


def test_docked_right_switcher_reserves_a_vertical_column(qtbot, editors):
    stack = EditorStack(
        editors,
        EditorStackOrientation.RIGHT,
        docked_switcher=True,
    )
    qtbot.addWidget(stack)
    stack.resize(640, 420)
    stack.show()
    qtbot.wait(10)

    switcher = stack.findChild(EditorStackSwitcher)
    assert switcher is not None
    assert switcher.property("docked") is True
    assert switcher.property("orientation") == "right"
    assert switcher.property("surface") is None
    assert switcher.geometry().left() > stack._stack.geometry().right()
    assert switcher.geometry().top() == 0
    assert switcher.geometry().bottom() == stack.height() - 1

    tab_a = switcher._tabs["editor.a"]
    tab_b = switcher._tabs["editor.b"]
    tab_c = switcher._tabs["editor.c"]
    select_a = switcher._buttons["editor.a"]
    expand_a = switcher._expand_buttons["editor.a"]
    add_button = switcher._add_button
    assert tab_a.geometry().left() == tab_b.geometry().left()
    assert tab_a.geometry().top() < tab_b.geometry().top() < tab_c.geometry().top()
    assert select_a.property("tab_position") == "east"
    assert select_a.width() == 24
    # The tab text is rotated 90 degrees (east), so the rendered button
    # height must accommodate the horizontal advance of the text.
    assert select_a.height() >= select_a.fontMetrics().horizontalAdvance(select_a.text())
    assert expand_a.geometry().top() > select_a.geometry().bottom()

    last_tab_bottom = tab_c.mapTo(
        switcher,
        QPoint(0, tab_c.height() - 1),
    ).y()
    controls_top = switcher._controls_widget.geometry().top()
    add_button_top = add_button.mapTo(switcher, QPoint(0, 0)).y()
    split_horizontal = switcher._split_buttons["split_horizontal"]
    split_vertical = switcher._split_buttons["split_vertical"]
    assert last_tab_bottom < controls_top <= last_tab_bottom + 4
    assert (
        split_horizontal.geometry().top()
        < split_vertical.geometry().top()
        < add_button.geometry().top()
    )
    assert add_button_top < switcher.height()


def test_switcher_can_be_hidden_without_hiding_editor_content(qtbot, editors):
    stack = EditorStack(
        editors,
        EditorStackOrientation.BOTTOM,
        show_switcher=False,
    )
    qtbot.addWidget(stack)
    stack.resize(640, 420)
    stack.show()
    qtbot.wait(0)

    switcher = stack.findChild(EditorStackSwitcher)
    assert switcher is not None
    assert switcher.isHidden()
    assert stack._stack.geometry() == stack.rect()


def test_stack_widget_has_expanding_size_policy(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    policy = stack._stack.sizePolicy()
    assert policy.horizontalPolicy() == QSizePolicy.Policy.Expanding
    assert policy.verticalPolicy() == QSizePolicy.Policy.Expanding
    assert stack._stack.minimumSize() == QSize(0, 0)


def test_stack_widget_is_added_with_stretch(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    layout = stack.layout()
    assert layout is not None
    assert layout.stretch(0) == 1


def test_active_content_has_expanding_size_policy(qtbot, editors):
    stack = EditorStack(editors, EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    content = stack._stack.currentWidget()
    assert content is not None
    policy = content.sizePolicy()
    assert policy.horizontalPolicy() == QSizePolicy.Policy.Expanding
    assert policy.verticalPolicy() == QSizePolicy.Policy.Expanding
    assert content.minimumSize() == QSize(0, 0)


def test_single_editor_stack_stretches_content_to_full_height(qtbot):
    editor = FakeEditor("editor.a")
    stack = EditorStack((editor,), EditorStackOrientation.BOTTOM)
    qtbot.addWidget(stack)
    stack.resize(800, 600)
    stack.show()
    qtbot.wait(0)
    assert stack._stack.geometry().height() == stack.height()
    content = stack._stack.currentWidget()
    assert content is not None
    assert content.height() >= stack.height() - stack._switcher.height()
