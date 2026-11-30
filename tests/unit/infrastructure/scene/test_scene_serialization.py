"""Tests for Scene serialization round-trip."""

from cranioz.domain.scene.scene import Scene
from cranioz.domain.scene.transform import Transform, Vector3
from cranioz.infrastructure.scene.scene_serialization import (
    scene_from_dict,
    scene_to_dict,
)


def test_round_trip() -> None:
    scene = Scene(scene_id="scene.test")
    scene.add_object("o-1")
    scene.add_object("o-2")
    scene.set_parent("o-2", "o-1")
    scene.set_transform("o-1", Transform(translation=Vector3(1.0, 2.0, 3.0)))
    reconstructed = scene_from_dict(scene_to_dict(scene))
    assert reconstructed.scene_id == "scene.test"
    assert set(reconstructed.list_objects()) == {"o-1", "o-2"}
    assert reconstructed.get_parent("o-2") == "o-1"
    assert reconstructed.get_transform("o-1").translation == Vector3(1.0, 2.0, 3.0)


# ----- revision (dirty tracking) — not serialized -------------------


def test_scene_to_dict_excludes_revision() -> None:
    """``revision`` is in-memory only; it must not leak into the
    serialized form. This guards against accidentally persisting the
    dirty-tracking counter (which would make every load look dirty).
    """
    scene = Scene(scene_id="scene.test")
    scene.add_object("o-1")
    assert scene.revision == 1

    data = scene_to_dict(scene)

    assert "revision" not in data


def test_scene_from_dict_starts_at_revision_zero() -> None:
    """A Scene reconstructed from disk is the persisted baseline; it
    must start at ``revision == 0`` so the autosave does not save
    immediately after loading a clean project.
    """
    source = Scene(scene_id="scene.test")
    source.add_object("o-1")
    source.add_object("o-2")
    source.set_parent("o-2", "o-1")
    assert source.revision == 3

    reconstructed = scene_from_dict(scene_to_dict(source))

    assert reconstructed.revision == 0
