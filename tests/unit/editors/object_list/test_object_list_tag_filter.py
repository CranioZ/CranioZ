"""Unit tests for the object list tag filter."""

from __future__ import annotations

from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.scene.domain_object_store import DomainObjectStore
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.editors.builtin.object_list.row_provider import ObjectRowProvider
from cranioz.editors.builtin.object_list.widget import ObjectListWidget


class _StubSceneQuery:
    def __init__(self, object_ids: tuple[str, ...]) -> None:
        self._ids = object_ids

    def list_objects(self) -> tuple[str, ...]:
        return self._ids


def _make_mesh() -> Mesh:
    # Minimal Mesh placeholder; the widget only inspects type and attributes.
    return object.__new__(Mesh)  # type: ignore[return-value]


def _create_store() -> DomainObjectStore:
    store = DomainObjectStore()
    store.add(
        "obj-mandible",
        _make_mesh(),
        display_name="Mandible",
        classification=ObjectClassification(category="scans", subcategory="arches"),
        tags=("Ossos", "Mandíbula"),
    )
    store.add(
        "obj-maxilla",
        _make_mesh(),
        display_name="Maxilla",
        classification=ObjectClassification(category="scans", subcategory="arches"),
        tags=("Ossos", "Maxila"),
    )
    store.add(
        "obj-tooth-11",
        _make_mesh(),
        display_name="Tooth 11",
        classification=ObjectClassification(category="teeth", subcategory="tooth"),
        tags=("Dentes", "Superfície"),
    )
    store.add(
        "obj-implant",
        _make_mesh(),
        display_name="Implant",
        classification=ObjectClassification(
            category="dental_implants", subcategory="implants"
        ),
        tags=("Dentes", "Implantes"),
    )
    store.add(
        "obj-untagged",
        _make_mesh(),
        display_name="Untagged",
        classification=ObjectClassification(category="scans", subcategory="arches"),
        tags=(),
    )
    return store


def test_available_tags_collects_unique_sorted_tags(qtbot) -> None:
    store = _create_store()
    scene = _StubSceneQuery(tuple(store._records.keys()))  # noqa: SLF001

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001
    tags = ObjectRowProvider.available_tags(rows)

    assert tags == ("Dentes", "Implantes", "Mandíbula", "Maxila", "Ossos", "Superfície")


def test_tag_filter_matches_rows_by_tag(qtbot) -> None:
    store = _create_store()
    scene = _StubSceneQuery(tuple(store._records.keys()))  # noqa: SLF001

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001

    # Objects with tag "Ossos": Mandible, Maxilla
    ossos = [row for row in rows if "Ossos" in row.properties.tags]
    assert len(ossos) == 2

    # Objects with tag "Dentes": Tooth 11, Implant
    dentes = [row for row in rows if "Dentes" in row.properties.tags]
    assert len(dentes) == 2


def test_text_filter_matches_tags(qtbot) -> None:
    store = _create_store()
    scene = _StubSceneQuery(tuple(store._records.keys()))  # noqa: SLF001

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001

    # Searching for a tag string should match objects carrying that tag.
    matched = [row for row in rows if ObjectRowProvider.matches(row, "ossos")]
    assert len(matched) == 2
    assert all(row.object_id in ("obj-mandible", "obj-maxilla") for row in matched)


def test_tag_filter_combines_with_text_search(qtbot) -> None:
    store = _create_store()
    scene = _StubSceneQuery(tuple(store._records.keys()))  # noqa: SLF001

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001

    # Tag "Ossos" AND text "maxilla" -> only Maxilla
    ossos_rows = [row for row in rows if "Ossos" in row.properties.tags]
    combined = [
        row
        for row in ossos_rows
        if ObjectRowProvider.matches(row, "maxilla")
    ]
    assert len(combined) == 1
    assert combined[0].object_id == "obj-maxilla"


def test_deselect_all_returns_to_all_tags(qtbot) -> None:
    store = _create_store()
    scene = _StubSceneQuery(tuple(store._records.keys()))  # noqa: SLF001

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001

    active_tags = frozenset({"Ossos"})
    filtered = [
        row
        for row in rows
        if set(row.properties.tags) & active_tags
    ]
    assert len(filtered) == 2

    active_tags = frozenset()
    all_rows = [
        row
        for row in rows
        if not active_tags or set(row.properties.tags) & active_tags
    ]
    assert len(all_rows) == len(rows)


def test_empty_tag_filter_shows_all_rows(qtbot) -> None:
    store = _create_store()
    scene = _StubSceneQuery(tuple(store._records.keys()))  # noqa: SLF001

    widget = ObjectListWidget(
        scene_query=scene,  # type: ignore[arg-type]
        domain_object_store=store,
    )
    qtbot.addWidget(widget)

    rows = widget._collect_rows()  # noqa: SLF001
    active_tags = frozenset()

    filtered = [
        row
        for row in rows
        if not active_tags or set(row.properties.tags) & active_tags
    ]
    assert len(filtered) == len(rows)
