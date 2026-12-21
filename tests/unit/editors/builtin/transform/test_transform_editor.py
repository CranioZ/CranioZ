"""Lock enforcement in TransformEditor (transform_editor.md §13)."""

from __future__ import annotations

from typing import Any

from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.transform import Transform
from cranioz.editors.builtin.transform.editor import TransformEditor


class _Selection:
    def __init__(self, object_id: str | None) -> None:
        self.selected_object_id = object_id


class _SceneQuery:
    scene_id = "scene.test"

    def get_transform(self, _object_id: str) -> Transform:
        return Transform.identity()


class _Dispatcher:
    def __init__(self) -> None:
        self.commands: list[Any] = []

    def dispatch(self, command: Any) -> None:
        self.commands.append(command)


def _make_editor(store: DomainObjectStore, dispatcher: _Dispatcher) -> TransformEditor:
    return TransformEditor(
        editor_id="editor.transform",
        command_dispatcher=dispatcher,  # type: ignore[arg-type]
        selection_service=_Selection("obj.1"),  # type: ignore[arg-type]
        scene_query=_SceneQuery(),  # type: ignore[arg-type]
        domain_object_store=store,
        translation_service=None,  # type: ignore[arg-type]
    )


def _store(*, locked: bool) -> DomainObjectStore:
    store = DomainObjectStore()
    store.add("obj.1", object(), display_name="Object 1", manipulation_locked=locked)
    return store


def test_commit_is_skipped_for_locked_object() -> None:
    dispatcher = _Dispatcher()
    editor = _make_editor(_store(locked=True), dispatcher)
    editor.refresh_from_selection()
    editor.set_translation(5.0, 0.0, 0.0)

    assert editor.commit() is False
    assert dispatcher.commands == []


def test_commit_dispatches_for_unlocked_object() -> None:
    dispatcher = _Dispatcher()
    editor = _make_editor(_store(locked=False), dispatcher)
    editor.refresh_from_selection()
    editor.set_translation(5.0, 0.0, 0.0)

    assert editor.commit() is True
    assert len(dispatcher.commands) == 1
