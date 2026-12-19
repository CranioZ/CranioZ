"""Unit tests for object display-property mutation commands and handlers."""

from __future__ import annotations

import pytest

from cranioz.application.scene.commands.scene_commands import (
    SetObjectColorCommand,
    SetObjectOpacityCommand,
    SetObjectTagsCommand,
)
from cranioz.application.scene.handlers.scene_handlers import (
    SetObjectColorHandler,
    SetObjectOpacityHandler,
    SetObjectTagsHandler,
)
from cranioz.domain.scene.domain_object_store import DomainObjectStore, ObjectNotFound


def _make_store_with_object() -> DomainObjectStore:
    store = DomainObjectStore()
    store.add(
        "obj-1",
        object(),
        display_name="Skull",
        opacity=0.8,
        color="#112233",
        tags=("bone", "head"),
    )
    return store


def test_set_opacity_command_validates_range() -> None:
    with pytest.raises(ValueError, match=r"between 0\.0 and 1\.0"):
        SetObjectOpacityCommand(object_id="obj-1", old_opacity=1.0, new_opacity=1.5)
    with pytest.raises(ValueError, match=r"between 0\.0 and 1\.0"):
        SetObjectOpacityCommand(object_id="obj-1", old_opacity=1.0, new_opacity=-0.1)


def test_set_opacity_handler_updates_and_compensates() -> None:
    store = _make_store_with_object()
    handler = SetObjectOpacityHandler(store=store)
    cmd = SetObjectOpacityCommand(object_id="obj-1", old_opacity=0.8, new_opacity=0.4)

    result = handler.handle(cmd)

    assert store.get_record("obj-1").opacity == 0.4
    assert isinstance(result.compensating, SetObjectOpacityCommand)
    handler.handle(result.compensating)
    assert store.get_record("obj-1").opacity == 0.8


def test_set_opacity_handler_missing_object() -> None:
    store = DomainObjectStore()
    handler = SetObjectOpacityHandler(store=store)
    cmd = SetObjectOpacityCommand(object_id="missing", old_opacity=1.0, new_opacity=0.5)

    with pytest.raises(ObjectNotFound):
        handler.handle(cmd)


def test_set_color_handler_updates_clears_and_compensates() -> None:
    store = _make_store_with_object()
    handler = SetObjectColorHandler(store=store)

    result = handler.handle(
        SetObjectColorCommand(object_id="obj-1", old_color="#112233", new_color="#ff00aa")
    )
    assert store.get_record("obj-1").color == "#ff00aa"
    assert isinstance(result.compensating, SetObjectColorCommand)

    clear_result = handler.handle(
        SetObjectColorCommand(object_id="obj-1", old_color="#ff00aa", new_color=None)
    )
    assert store.get_record("obj-1").color is None
    assert isinstance(clear_result.compensating, SetObjectColorCommand)

    handler.handle(clear_result.compensating)
    assert store.get_record("obj-1").color == "#ff00aa"
    handler.handle(result.compensating)
    assert store.get_record("obj-1").color == "#112233"


def test_set_tags_handler_updates_and_compensates() -> None:
    store = _make_store_with_object()
    handler = SetObjectTagsHandler(store=store)

    result = handler.handle(
        SetObjectTagsCommand(
            object_id="obj-1",
            old_tags=("bone", "head"),
            new_tags=("mandible", "registered"),
        )
    )
    assert store.get_record("obj-1").tags == ("mandible", "registered")
    assert isinstance(result.compensating, SetObjectTagsCommand)

    handler.handle(result.compensating)
    assert store.get_record("obj-1").tags == ("bone", "head")
