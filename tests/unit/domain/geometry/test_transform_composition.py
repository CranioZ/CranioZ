"""Tests for transform composition utilities."""

from __future__ import annotations

from cranioz.domain.geometry.transform_composition import (
    compose_transform_chain,
    compose_transforms,
)
from cranioz.domain.scene.transform import Quaternion, Transform, Vector3


def test_compose_transforms_identity_parent_returns_child() -> None:
    """Composing identity as parent yields the child unchanged."""
    child = Transform(
        translation=Vector3(x=1.0, y=2.0, z=3.0),
        rotation=Quaternion(w=0.0, x=1.0, y=0.0, z=0.0),
    )
    result = compose_transforms(Transform.identity(), child)
    assert result.translation == child.translation
    assert result.rotation == child.rotation


def test_compose_transforms_identity_child_returns_parent() -> None:
    """Composing identity as child yields the parent unchanged."""
    parent = Transform(
        translation=Vector3(x=4.0, y=5.0, z=6.0),
        rotation=Quaternion(w=0.0, x=0.0, y=1.0, z=0.0),
    )
    result = compose_transforms(parent, Transform.identity())
    assert result.translation == parent.translation
    assert result.rotation == parent.rotation


def test_compose_transforms_translations_add_when_identity_rotation() -> None:
    """Pure translations add component-wise when rotations are identity."""
    parent = Transform(translation=Vector3(x=1.0, y=2.0, z=3.0))
    child = Transform(translation=Vector3(x=4.0, y=5.0, z=6.0))
    result = compose_transforms(parent, child)
    assert result.translation == Vector3(x=5.0, y=7.0, z=9.0)
    assert result.rotation == Quaternion()


def test_compose_transforms_rotation_applies_to_child_translation() -> None:
    """Parent rotation rotates the child's translation before adding."""
    # 180-degree rotation around Z: (x, y) -> (-x, -y)
    parent = Transform(
        translation=Vector3(x=10.0, y=0.0, z=0.0),
        rotation=Quaternion(w=0.0, x=0.0, y=0.0, z=1.0),
    )
    child = Transform(translation=Vector3(x=1.0, y=0.0, z=0.0))
    result = compose_transforms(parent, child)
    assert result.translation == Vector3(x=9.0, y=0.0, z=0.0)
    assert result.rotation == Quaternion(w=0.0, x=0.0, y=0.0, z=1.0)


def test_compose_transform_chain_empty_returns_identity() -> None:
    """An empty chain returns the identity transform."""
    assert compose_transform_chain([]) == Transform.identity()


def test_compose_transform_chain_single_returns_same() -> None:
    """A single-element chain returns that transform."""
    t = Transform(translation=Vector3(x=1.0, y=2.0, z=3.0))
    assert compose_transform_chain([t]) == t


def test_compose_transform_chain_associativity() -> None:
    """Chaining is associative: (A·B)·C == A·(B·C)."""
    a = Transform(
        translation=Vector3(x=1.0, y=0.0, z=0.0),
        rotation=Quaternion(w=0.0, x=1.0, y=0.0, z=0.0),
    )
    b = Transform(
        translation=Vector3(x=0.0, y=1.0, z=0.0),
        rotation=Quaternion(w=0.0, x=0.0, y=1.0, z=0.0),
    )
    c = Transform(
        translation=Vector3(x=0.0, y=0.0, z=1.0),
        rotation=Quaternion(w=0.0, x=0.0, y=0.0, z=1.0),
    )
    left = compose_transforms(compose_transforms(a, b), c)
    right = compose_transforms(a, compose_transforms(b, c))
    assert left.translation == right.translation
    assert left.rotation == right.rotation
