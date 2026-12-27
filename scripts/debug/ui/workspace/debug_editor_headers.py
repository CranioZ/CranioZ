"""Visual inspection window for Right Area Editor section controls.

Run from the repository root with ``uv run python
scripts/debug/ui/workspace/debug_editor_headers.py``. The window shows
expand/collapse behavior and More icons with and without a menu.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[4]
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget  # noqa: E402

from cranioz.application.configuration import (  # noqa: E402
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus  # noqa: E402
from cranioz.editors.core.editor.base_editor import Editor  # noqa: E402
from cranioz.infrastructure.configuration import (  # noqa: E402
    InMemoryConfigurationStoreProvider,
)
from cranioz.settings.preferences import builtin_setting_definitions  # noqa: E402
from cranioz.ui.icons.svg import SvgIconProvider, default_svg_icons_root  # noqa: E402
from cranioz.ui.icons.unicode import UnicodeIconProvider  # noqa: E402
from cranioz.ui.menus.base.actions import MenuActionState  # noqa: E402
from cranioz.ui.menus.base.definition import (  # noqa: E402
    MenuDef,
    MenuItemDef,
    MenuItemKind,
)
from cranioz.ui.theme.service import ThemeService  # noqa: E402
from cranioz.ui.tools.registry.tool_registry import ToolRegistry  # noqa: E402
from cranioz.ui.widgets.sections import CollapsibleSection  # noqa: E402
from cranioz.ui.workspace.areas.area import Area  # noqa: E402
from cranioz.ui.workspace.areas.area_widget import AreaWidget  # noqa: E402
from cranioz.ui.workspace.areas.placement import Placement  # noqa: E402


class _DebugMenuActionProvider:
    def state(self, action_id: str) -> MenuActionState:
        del action_id
        return MenuActionState()

    def invoke(self, action_id: str) -> None:
        print(f"Invoked debug menu action: {action_id}")


class _DebugEditor(Editor):
    def __init__(self, editor_id: str, title: str, *, with_menu: bool) -> None:
        super().__init__(editor_id, title)
        self._content: QWidget | None = None
        self._with_menu = with_menu
        self._menu_actions = _DebugMenuActionProvider()

    def content_widget(self) -> QWidget:
        if self._content is None:
            self._content = QWidget()
            layout = QVBoxLayout(self._content)
            for title in ("Library", "General", "Visual properties"):
                section = CollapsibleSection(title, expanded=False, parent=self._content)
                body = QLabel(f"{title} section content", section)
                body.setAlignment(Qt.AlignmentFlag.AlignCenter)
                section.set_body_widget(body)
                layout.addWidget(section)
        return self._content

    def header_menu(self) -> tuple[MenuDef, _DebugMenuActionProvider] | None:
        if not self._with_menu:
            return None
        return (
            MenuDef(
                id=f"{self.editor_id}.header",
                items=(
                    MenuItemDef(
                        id="configure",
                        kind=MenuItemKind.ACTION,
                        label_key="debug.editor.configure",
                        label_source="Editor configuration",
                        action_id=f"{self.editor_id}.configure",
                    ),
                ),
            ),
            self._menu_actions,
        )

    def dispose(self) -> None:
        if self._content is not None:
            self._content.setParent(None)
            self._content.deleteLater()
            self._content = None
        super().dispose()


def main() -> int:
    app = QApplication.instance() or QApplication([])
    manager = ConfigurationManager(
        store_provider=InMemoryConfigurationStoreProvider(),
        event_publisher=EventBus(),
    )
    for definition in builtin_setting_definitions():
        manager.register_definition(definition)
    theme_service = ThemeService(
        configuration_manager=manager,
        configuration_context=ConfigurationContext(application_id="cranioz"),
    )
    theme_service.compiler().apply(theme_service.compiled())
    icon_provider = SvgIconProvider(
        theme_service=theme_service,
        icons_root=default_svg_icons_root(),
        fallback_provider=UnicodeIconProvider(theme_service),
    )

    area = Area("area.right", "Right", Placement.RIGHT)
    area.add_editor(_DebugEditor("editor.debug.options", "Editor with options", with_menu=True))
    area.add_editor(_DebugEditor("editor.debug.plain", "Editor without options", with_menu=False))
    area_widget = AreaWidget(
        area,
        ToolRegistry(),
        theme_service,
        icon_provider=icon_provider,
    )

    window = QMainWindow()
    window.setWindowTitle("CranioZ — Editor header debug")
    window.setCentralWidget(area_widget)
    window.resize(440, 720)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
