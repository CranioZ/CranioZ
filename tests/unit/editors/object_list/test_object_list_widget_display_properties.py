"""Display properties resolution in ObjectListWidget (4B.4.1)."""

from __future__ import annotations

import pytest

from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.editors.builtin.object_list.widget import ObjectListWidget


class _StubSceneQuery:
    def __init__(self, object_ids: tuple[str, ...]) -> None:
        self._ids = object_ids

    def list_objects(self) -> tuple[str, ...]:
        return self._ids


def _make_mesh() -> Mesh:
    return object.__new__(Mesh)


@pytest.fixture
def store() -> DomainObjectStore:
    return DomainObjectStore()


def _create_widget(
    qtbot,
    store: DomainObjectStore,
    object_ids: tuple[str, ...],
) -> ObjectListWidget:
    widget = ObjectListWidget(
        scene_query=_StubSceneQuery(object_ids),  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)
    return widget


def test_canonical_display_properties_take_precedence(
    qtbot,
    store: DomainObjectStore,
) -> None:
    store.add(
        "obj-1",
        _make_mesh(),
        display_name="A",
        visible=False,
        color="#11223344",
        tags=("x",),
    )
    widget = _create_widget(qtbot, store, ("obj-1",))

    rows = widget._collect_rows()  # noqa: SLF001

    assert len(rows) == 1
    props = rows[0].properties
    assert props.visible is False
    assert props.color.upper() == "#11223344"
    assert props.tags == ("x",)


def test_legacy_record_falls_back_to_payload_introspection(
    qtbot,
    store: DomainObjectStore,
) -> None:
    store.add("obj-legacy", _make_mesh())
    widget = _create_widget(qtbot, store, ("obj-legacy",))

    rows = widget._collect_rows()  # noqa: SLF001

    assert len(rows) == 1
    assert rows[0].properties.visible is True
    assert rows[0].properties.opacity == 1.0


def test_canonical_record_without_color_gets_default_color(
    qtbot,
    store: DomainObjectStore,
) -> None:
    store.add("obj-1", _make_mesh(), display_name="A", visible=False)
    widget = _create_widget(qtbot, store, ("obj-1",))

    rows = widget._collect_rows()  # noqa: SLF001

    assert len(rows) == 1
    props = rows[0].properties
    assert props.visible is False
    assert props.color
