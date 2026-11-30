"""Tests for Scene."""

from __future__ import annotations

import pytest

from cranioz.domain.scene.relationship import SpatialRelationship
from cranioz.domain.scene.scene import (
    HierarchyCycle,
    ObjectAlreadyInScene,
    ObjectNotInScene,
    Scene,
)
from cranioz.domain.scene.transform import Transform, Vector3


def test_add_and_contains() -> None:
    scene = Scene()
    scene.add_object("o-1")
    assert scene.contains("o-1")
    assert len(scene) == 1


def test_add_duplicate_raises() -> None:
    scene = Scene()
    scene.add_object("o-1")
    with pytest.raises(ObjectAlreadyInScene):
        scene.add_object("o-1")


def test_remove() -> None:
    scene = Scene()
    scene.add_object("o-1")
    scene.remove_object("o-1")
    assert not scene.contains("o-1")


def test_set_parent() -> None:
    scene = Scene()
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")
    assert scene.get_parent("child") == "parent"
    assert scene.iter_children("parent") == ("child",)


def test_set_parent_cycle_raises() -> None:
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    scene.set_parent("b", "a")
    with pytest.raises(HierarchyCycle):
        scene.set_parent("a", "b")


def test_set_parent_unknown_raises() -> None:
    scene = Scene()
    scene.add_object("a")
    with pytest.raises(ObjectNotInScene):
        scene.set_parent("a", "unknown")


def test_set_transform() -> None:
    scene = Scene()
    scene.add_object("o-1")
    t = Transform(translation=Vector3(1.0, 2.0, 3.0))
    scene.set_transform("o-1", t)
    assert scene.get_transform("o-1") == t


def test_add_relationship() -> None:
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    rel = SpatialRelationship(
        relationship_type="attached_to",
        source_id="a",
        target_id="b",
    )
    scene.add_relationship(rel)
    assert rel in scene.list_relationships()


def test_remove_object_clears_relationships() -> None:
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    scene.add_relationship(
        SpatialRelationship(
            relationship_type="rel",
            source_id="a",
            target_id="b",
        )
    )
    scene.remove_object("a")
    assert scene.list_relationships() == ()


# ----- revision (dirty tracking) ------------------------------------


def test_revision_starts_at_zero() -> None:
    scene = Scene()
    assert scene.revision == 0


def test_revision_bumps_on_add_object() -> None:
    scene = Scene()
    scene.add_object("o-1")
    assert scene.revision == 1


def test_revision_bumps_on_remove_object() -> None:
    scene = Scene()
    scene.add_object("o-1")
    scene.remove_object("o-1")
    assert scene.revision == 2


def test_revision_bumps_on_set_parent() -> None:
    scene = Scene()
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")
    assert scene.revision == 3


def test_revision_does_not_bump_on_set_parent_when_same() -> None:
    scene = Scene()
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")
    before = scene.revision

    scene.set_parent("child", "parent")

    assert scene.revision == before


def test_revision_bumps_on_clear_parent() -> None:
    scene = Scene()
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")
    scene.clear_parent("child")
    assert scene.revision == 4


def test_revision_does_not_bump_on_clear_parent_when_already_root() -> None:
    scene = Scene()
    scene.add_object("root")
    before = scene.revision

    scene.clear_parent("root")

    assert scene.revision == before


def test_revision_bumps_on_set_transform() -> None:
    scene = Scene()
    scene.add_object("o-1")
    scene.set_transform("o-1", Transform(translation=Vector3(1.0, 2.0, 3.0)))
    assert scene.revision == 2


def test_revision_does_not_bump_on_identical_transform() -> None:
    scene = Scene()
    scene.add_object("o-1")
    scene.set_transform("o-1", Transform(translation=Vector3(1.0, 2.0, 3.0)))
    before = scene.revision

    scene.set_transform("o-1", Transform(translation=Vector3(1.0, 2.0, 3.0)))

    assert scene.revision == before


def test_revision_bumps_on_add_relationship() -> None:
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    scene.add_relationship(
        SpatialRelationship(
            relationship_type="rel",
            source_id="a",
            target_id="b",
        )
    )
    assert scene.revision == 3


def test_revision_bumps_on_remove_relationship() -> None:
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    rel = SpatialRelationship(
        relationship_type="rel",
        source_id="a",
        target_id="b",
    )
    scene.add_relationship(rel)
    scene.remove_relationship(rel)
    assert scene.revision == 4


def test_revision_does_not_bump_on_remove_missing_relationship() -> None:
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    rel = SpatialRelationship(
        relationship_type="rel",
        source_id="a",
        target_id="b",
    )
    # `rel` was never added; removing it is a no-op.
    scene.remove_relationship(rel)
    assert scene.revision == 2


def test_revision_does_not_bump_on_add_duplicate() -> None:
    scene = Scene()
    scene.add_object("o-1")
    before = scene.revision
    with pytest.raises(ObjectAlreadyInScene):
        scene.add_object("o-1")
    assert scene.revision == before


def test_revision_does_not_bump_on_remove_unknown() -> None:
    scene = Scene()
    before = scene.revision
    with pytest.raises(ObjectNotInScene):
        scene.remove_object("missing")
    assert scene.revision == before


def test_revision_does_not_bump_on_set_parent_unknown() -> None:
    scene = Scene()
    scene.add_object("a")
    before = scene.revision
    with pytest.raises(ObjectNotInScene):
        scene.set_parent("a", "unknown")
    assert scene.revision == before


def test_revision_does_not_bump_on_hierarchy_cycle() -> None:
    scene = Scene()
    scene.add_object("a")
    scene.add_object("b")
    scene.set_parent("b", "a")
    before = scene.revision
    with pytest.raises(HierarchyCycle):
        scene.set_parent("a", "b")
    assert scene.revision == before


def test_revision_does_not_bump_on_set_transform_unknown() -> None:
    scene = Scene()
    before = scene.revision
    with pytest.raises(ObjectNotInScene):
        scene.set_transform("missing", Transform(translation=Vector3(0.0, 0.0, 0.0)))
    assert scene.revision == before


def test_revision_does_not_bump_on_add_relationship_unknown() -> None:
    scene = Scene()
    scene.add_object("a")
    before = scene.revision
    with pytest.raises(ObjectNotInScene):
        scene.add_relationship(
            SpatialRelationship(
                relationship_type="rel",
                source_id="a",
                target_id="missing",
            )
        )
    assert scene.revision == before


def test_revision_isolated_per_instance() -> None:
    first = Scene()
    second = Scene()
    first.add_object("o-1")
    assert first.revision == 1
    assert second.revision == 0


def test_mark_clean_resets_revision() -> None:
    scene = Scene(scene_id="scene.test")
    scene.add_object("o-1")
    scene.add_object("o-2")
    assert scene.revision > 0

    scene.mark_clean()

    assert scene.revision == 0


def test_mark_clean_is_idempotent() -> None:
    scene = Scene(scene_id="scene.test")
    scene.add_object("o-1")
    scene.mark_clean()
    scene.mark_clean()
    assert scene.revision == 0


def test_mark_clean_then_mutate_increments_from_zero() -> None:
    scene = Scene(scene_id="scene.test")
    scene.add_object("o-1")
    scene.mark_clean()
    scene.add_object("o-2")
    assert scene.revision == 1
