"""Test for object list context menu import action."""

from __future__ import annotations

import pytest
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.scene import Scene
from cranioz.editors.builtin.object_list import ObjectListWidget
from cranioz.infrastructure.scene.scene_query_adapter import SceneQueryAdapter
from cranioz.ui.theme.tokens import ThemeMode


@pytest.mark.qt
def test_import_context_action_emits_signal(qtbot) -> None:
    scene = Scene(scene_id="scene.test")
    store = DomainObjectStore()
    theme_service = make_theme_service(ThemeMode.DARK)
    widget = ObjectListWidget(
        scene_query=SceneQueryAdapter(scene),
        domain_object_store=store,
        icon_provider=make_icon_provider(theme_service),
        theme_service=theme_service,
    )
    qtbot.addWidget(widget)

    called: list[bool] = []
    widget.import_requested.connect(lambda: called.append(True))

    menu = widget.context_menu()
    assert menu is not None
    menu.aboutToShow.emit()

    from PySide6.QtWidgets import QWidgetAction
    action = menu.findChild(QWidgetAction, "menu.item.object_list.object.import")
    assert action is not None
    action.trigger()

    assert called == [True]
