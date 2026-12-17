"""Tests for EditorCatalog and default Editor metadata."""

from __future__ import annotations

import pytest
from pytestqt.qtbot import QtBot
from tests.fixtures.editors.test_editor import DummyEditor

from cranioz.editors.core.editor.editor_catalog import (
    DEFAULT_EDITOR_CATEGORY,
    EditorCatalog,
    EditorDescriptor,
)
from cranioz.editors.core.editor.editor_metadata import (
    EDITOR_CATEGORIES,
    EDITOR_COMPATIBILITY,
    EDITOR_DESCRIPTIONS,
    EDITOR_TAGS,
    EDITOR_TITLES,
    OBJECT_LIST_EDITOR_ID,
    PLACEHOLDER_EDITOR_ID,
    PROFESSIONAL_EDITOR_ID,
    TOMOGRAPHY_EDITOR_ID,
    VIEWPORT_3D_EDITOR_ID,
)
from cranioz.editors.core.editor.editor_registry import EditorRegistry
from cranioz.ui.workspace.areas.area import Area
from cranioz.ui.workspace.areas.placement import Placement


class OtherEditor(DummyEditor):
    """A distinct Editor type for registry-order tests."""


def _area(
    area_id: str = "area.central",
    placement: Placement = Placement.CENTRAL,
) -> Area:
    return Area(area_id=area_id, title=area_id, placement=placement)


def _registry(*editor_ids: str) -> EditorRegistry:
    registry = EditorRegistry()
    for index, editor_id in enumerate(editor_ids):
        editor_type = DummyEditor if index % 2 == 0 else OtherEditor
        registry.register(editor_id, editor_type)
    return registry


def test_descriptors_follow_registry_registration_order() -> None:
    registry = _registry("editor.b", "editor.a", "editor.c")
    catalog = EditorCatalog(
        registry,
        categories={"editor.a": "Information"},
        titles={"editor.a": "Alpha"},
    )

    assert tuple(descriptor.editor_id for descriptor in catalog.descriptors()) == (
        "editor.b",
        "editor.a",
        "editor.c",
    )
    assert catalog.descriptors()[1] == EditorDescriptor(
        editor_id="editor.a",
        title="Alpha",
        category="Information",
    )


def test_descriptor_uses_defaults_for_missing_metadata() -> None:
    catalog = EditorCatalog(_registry("editor.a"))

    descriptor = catalog.descriptor("editor.a")

    assert descriptor == EditorDescriptor(
        editor_id="editor.a",
        title="editor.a",
        category=DEFAULT_EDITOR_CATEGORY,
        description="",
        tags=(),
        enabled=True,
        reason="",
    )


def test_descriptor_applies_all_supplied_metadata() -> None:
    catalog = EditorCatalog(
        _registry("editor.a"),
        categories={"editor.a": "Planning"},
        titles={"editor.a": "Planner"},
        descriptions={"editor.a": "Planning tools_properties."},
        tags={"editor.a": ("surgery", "planning")},
    )

    assert catalog.descriptor("editor.a") == EditorDescriptor(
        editor_id="editor.a",
        title="Planner",
        category="Planning",
        description="Planning tools_properties.",
        tags=("surgery", "planning"),
    )


def test_missing_compatibility_metadata_allows_every_placement() -> None:
    catalog = EditorCatalog(_registry("editor.a"))

    for placement in Placement:
        assert catalog.is_compatible("editor.a", _area(placement=placement))


def test_compatibility_metadata_filters_by_area_placement() -> None:
    catalog = EditorCatalog(
        _registry("editor.a", "editor.b"),
        compatibility={"editor.a": frozenset({Placement.CENTRAL})},
    )

    assert catalog.is_compatible("editor.a", _area(placement=Placement.CENTRAL))
    assert not catalog.is_compatible("editor.a", _area(placement=Placement.LEFT))
    assert catalog.is_compatible("editor.b", _area("area.left", Placement.LEFT))


def test_empty_compatibility_excludes_editor_from_every_area() -> None:
    catalog = EditorCatalog(
        _registry("editor.internal"),
        compatibility={"editor.internal": frozenset()},
    )

    for placement in Placement:
        area = _area(area_id=f"area.{placement.value}", placement=placement)
        assert not catalog.is_compatible("editor.internal", area)
        assert catalog.editors_for_area(area) == ()


def test_editors_for_area_excludes_editors_already_hosted(qtbot: QtBot) -> None:
    del qtbot  # Ensure a QApplication exists before constructing Editors.
    registry = _registry("editor.a", "editor.b")
    catalog = EditorCatalog(registry)
    area = _area()
    area.add_editor(DummyEditor(editor_id="editor.a"))

    assert tuple(descriptor.editor_id for descriptor in catalog.editors_for_area(area)) == (
        "editor.b",
    )


def test_editor_hosted_in_another_area_remains_a_candidate(qtbot: QtBot) -> None:
    del qtbot  # Ensure a QApplication exists before constructing Editors.
    catalog = EditorCatalog(_registry("editor.a"))
    source = _area("area.left", Placement.LEFT)
    target = _area()
    source.add_editor(DummyEditor(editor_id="editor.a"))

    assert tuple(descriptor.editor_id for descriptor in catalog.editors_for_area(target)) == (
        "editor.a",
    )


def test_descriptor_and_compatibility_reject_unknown_editor() -> None:
    catalog = EditorCatalog.empty(_registry("editor.a"))

    with pytest.raises(KeyError, match="not registered"):
        catalog.descriptor("editor.unknown")
    with pytest.raises(KeyError, match="not registered"):
        catalog.is_compatible("editor.unknown", _area())


def test_empty_catalog_uses_registry_order_and_defaults() -> None:
    catalog = EditorCatalog.empty(_registry("editor.z", "editor.y"))

    descriptors = catalog.descriptors()

    assert tuple(descriptor.editor_id for descriptor in descriptors) == (
        "editor.z",
        "editor.y",
    )
    assert all(descriptor.category == DEFAULT_EDITOR_CATEGORY for descriptor in descriptors)
    assert all(descriptor.enabled for descriptor in descriptors)


def test_default_metadata_defines_user_facing_editors() -> None:
    registry = _registry(
        TOMOGRAPHY_EDITOR_ID,
        PROFESSIONAL_EDITOR_ID,
        OBJECT_LIST_EDITOR_ID,
        PLACEHOLDER_EDITOR_ID,
        VIEWPORT_3D_EDITOR_ID,
    )
    catalog = EditorCatalog(
        registry,
        compatibility=EDITOR_COMPATIBILITY,
        categories=EDITOR_CATEGORIES,
        titles=EDITOR_TITLES,
        descriptions=EDITOR_DESCRIPTIONS,
        tags=EDITOR_TAGS,
    )

    tomography = catalog.descriptor(TOMOGRAPHY_EDITOR_ID)
    professional = catalog.descriptor(PROFESSIONAL_EDITOR_ID)
    object_list = catalog.descriptor(OBJECT_LIST_EDITOR_ID)

    assert tomography.category == "Volume"
    assert tomography.title == "Tomography"
    assert tomography.tags == ("imaging", "dicom", "mpr", "3d")
    assert professional.category == "Professional"
    assert professional.title == "Professional"
    assert professional.tags == ("profile", "settings")
    assert object_list.category == "Lists"
    assert object_list.title == "Objects"
    assert object_list.tags == ("scene", "objects", "outliner", "left")

    central = _area()
    assert tuple(descriptor.editor_id for descriptor in catalog.editors_for_area(central)) == (
        TOMOGRAPHY_EDITOR_ID,
        PROFESSIONAL_EDITOR_ID,
    )
    for placement in (Placement.LEFT, Placement.RIGHT, Placement.BOTTOM):
        area = _area(area_id=f"area.{placement.value}", placement=placement)
        candidates = {descriptor.editor_id for descriptor in catalog.editors_for_area(area)}
        assert TOMOGRAPHY_EDITOR_ID not in candidates
        assert PROFESSIONAL_EDITOR_ID not in candidates
        assert PLACEHOLDER_EDITOR_ID not in candidates
        assert VIEWPORT_3D_EDITOR_ID not in candidates
        assert (OBJECT_LIST_EDITOR_ID in candidates) is (placement is Placement.LEFT)
