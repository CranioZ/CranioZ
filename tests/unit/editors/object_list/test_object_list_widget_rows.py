"""Unit tests for ObjectListWidget._collect_rows and canonical display."""

from __future__ import annotations

from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.editors.builtin.object_list.widget import ObjectListWidget


class _StubSceneQuery:
    def __init__(self, object_ids: tuple[str, ...]) -> None:
        self._ids = object_ids

    def list_objects(self) -> tuple[str, ...]:
        return self._ids


def _make_mesh() -> Mesh:
    # Minimal Mesh placeholder; the widget only inspects type and attributes.
    return object.__new__(Mesh)  # type: ignore[return-value]


def test_collect_rows_uses_stored_object_display_name(qtbot):
    store = DomainObjectStore()
    store.add(
        "obj-1",
        _make_mesh(),
        display_name="arch.stl",
        classification=ObjectClassification(category="scans", subcategory="arches"),
    )
    scene = _StubSceneQuery(("obj-1",))

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001
    assert len(rows) == 1
    assert rows[0].display_name == "arch.stl"
    assert rows[0].kind_key == "arches"
    assert "Arches" in rows[0].kind_label or rows[0].kind_label == "scans.arches"


def test_collect_rows_falls_back_when_display_name_equals_object_id(qtbot):
    store = DomainObjectStore()
    store.add("obj-legacy", _make_mesh())  # no display_name; defaults to object_id
    scene = _StubSceneQuery(("obj-legacy",))

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001
    assert len(rows) == 1
    # The fallback _display_name inspects the payload; for a mesh with no
    # metadata, it returns the object_id. The point is that no exception is
    # raised and the row is still built.
    assert rows[0].display_name == "obj-legacy"
    assert rows[0].kind_key == "mesh"


def test_collect_rows_returns_empty_without_store(qtbot):
    widget = ObjectListWidget(scene_query=None, domain_object_store=None)
    qtbot.addWidget(widget)
    assert widget._collect_rows() == []  # noqa: SLF001
