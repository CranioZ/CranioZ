"""Tests for SceneBridge (the RenderingAdapter role)."""

from cranioz.application.event_bus import EventBus
from cranioz.domain.scene.scene import Scene
from cranioz.infrastructure.rendering.scene_bridge import SceneBridge
from cranioz.infrastructure.rendering.vtk_scene_renderer import (
    VTKSceneRenderer,
)


def _make_bridge() -> tuple[SceneBridge, VTKSceneRenderer, Scene]:
    renderer = VTKSceneRenderer()
    bridge = SceneBridge(renderer=renderer, event_bus=EventBus())
    scene = Scene()
    return bridge, renderer, scene


def test_attach_scene_performs_initial_sync() -> None:
    bridge, renderer, scene = _make_bridge()
    scene.add_object("o-1")

    bridge.attach_scene(scene)

    assert renderer.actor_registry.contains("o-1")


def test_sync_if_dirty_returns_false_without_scene() -> None:
    bridge, _, _ = _make_bridge()

    assert bridge.sync_if_dirty() is False


def test_sync_if_dirty_returns_false_when_revision_unchanged() -> None:
    bridge, _, scene = _make_bridge()
    scene.add_object("o-1")
    bridge.attach_scene(scene)

    assert bridge.sync_if_dirty() is False


def test_sync_if_dirty_synchronizes_after_mutation() -> None:
    bridge, renderer, scene = _make_bridge()
    scene.add_object("o-1")
    bridge.attach_scene(scene)

    scene.add_object("o-2")
    assert bridge.sync_if_dirty() is True
    assert renderer.actor_registry.contains("o-2")


def test_sync_if_dirty_is_idempotent() -> None:
    bridge, renderer, scene = _make_bridge()
    scene.add_object("o-1")
    bridge.attach_scene(scene)

    scene.add_object("o-2")
    assert bridge.sync_if_dirty() is True
    # Second call without further mutation performs no refresh.
    assert bridge.sync_if_dirty() is False
    assert renderer.actor_registry.contains("o-2")


def test_sync_if_dirty_removes_actor_after_object_removed() -> None:
    bridge, renderer, scene = _make_bridge()
    scene.add_object("o-1")
    bridge.attach_scene(scene)

    scene.remove_object("o-1")
    assert bridge.sync_if_dirty() is True
    assert not renderer.actor_registry.contains("o-1")


def test_detach_scene_clears_dirty_tracking() -> None:
    bridge, renderer, scene = _make_bridge()
    scene.add_object("o-1")
    bridge.attach_scene(scene)

    bridge.detach_scene()

    assert renderer.scene is None
    assert not renderer.actor_registry.contains("o-1")
    # After detach, there is no Scene to synchronize.
    assert bridge.sync_if_dirty() is False


def test_refresh_forces_sync_and_updates_revision() -> None:
    bridge, renderer, scene = _make_bridge()
    scene.add_object("o-1")
    bridge.attach_scene(scene)

    scene.add_object("o-2")
    bridge.refresh()

    assert renderer.actor_registry.contains("o-2")
    # Revision baseline is now current, so the next dirty check is a no-op.
    assert bridge.sync_if_dirty() is False
