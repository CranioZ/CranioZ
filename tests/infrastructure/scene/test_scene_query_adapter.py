"""Tests for SceneQueryAdapter — real SceneQuery backed by a Scene."""

from __future__ import annotations

from cranioz.domain.geometry.transform_composition import compose_transform_chain
from cranioz.domain.scene.scene import Scene
from cranioz.domain.scene.transform import (
    Quaternion,
    Transform,
    Vector3,
)
from cranioz.infrastructure.scene.scene_query_adapter import SceneQueryAdapter


def _make_transform(translation=(0.0, 0.0, 0.0), rotation=(1.0, 0.0, 0.0, 0.0)) -> Transform:
    return Transform(
        translation=Vector3(*translation),
        rotation=Quaternion(*rotation),
    )


def test_get_world_transform_root_returns_identity() -> None:
    """A root object with identity local transform gets identity world transform."""
    scene = Scene(scene_id="scene.test")
    scene.add_object("root")
    adapter = SceneQueryAdapter(scene)
    assert adapter.get_world_transform("root") == Transform.identity()


def test_get_world_transform_child_composes_parent_and_child() -> None:
    """World transform of child = parent local · child local."""
    scene = Scene(scene_id="scene.test")
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")

    parent_t = Transform(translation=Vector3(x=10.0, y=0.0, z=0.0))
    child_t = Transform(translation=Vector3(x=1.0, y=0.0, z=0.0))
    scene.set_transform("parent", parent_t)
    scene.set_transform("child", child_t)

    adapter = SceneQueryAdapter(scene)
    expected = compose_transform_chain([parent_t, child_t])
    result = adapter.get_world_transform("child")
    assert result is not None
    assert result == expected


def test_get_world_transform_not_in_scene_returns_none() -> None:
    """Unknown object returns None."""
    scene = Scene(scene_id="scene.test")
    adapter = SceneQueryAdapter(scene)
    assert adapter.get_world_transform("missing") is None


def test_get_world_transform_deep_hierarchy() -> None:
    """Three-level hierarchy composes correctly."""
    scene = Scene(scene_id="scene.test")
    scene.add_object("a")
    scene.add_object("b")
    scene.add_object("c")
    scene.set_parent("b", "a")
    scene.set_parent("c", "b")

    ta = Transform(translation=Vector3(x=1.0, y=0.0, z=0.0))
    tb = Transform(translation=Vector3(x=2.0, y=0.0, z=0.0))
    tc = Transform(translation=Vector3(x=3.0, y=0.0, z=0.0))
    scene.set_transform("a", ta)
    scene.set_transform("b", tb)
    scene.set_transform("c", tc)

    adapter = SceneQueryAdapter(scene)
    expected = compose_transform_chain([ta, tb, tc])
    result = adapter.get_world_transform("c")
    assert result is not None
    assert result == expected


def test_get_transform_and_get_world_transform_consistent_for_root() -> None:
    """For a root object, world transform equals local transform."""
    scene = Scene(scene_id="scene.test")
    scene.add_object("root")
    t = Transform(translation=Vector3(x=5.0, y=5.0, z=5.0))
    scene.set_transform("root", t)

    adapter = SceneQueryAdapter(scene)
    assert adapter.get_transform("root") == t
    assert adapter.get_world_transform("root") == t


def test_get_parent_returns_parent_or_none() -> None:
    scene = Scene(scene_id="scene.test")
    scene.add_object("parent")
    scene.add_object("child")
    scene.set_parent("child", "parent")
    adapter = SceneQueryAdapter(scene)

    assert adapter.get_parent("child") == "parent"
    assert adapter.get_parent("parent") is None
    assert adapter.get_parent("missing") is None
