"""Tests for the WorkspaceSelectionService (Slice 4B.4.3)."""

from __future__ import annotations

from cranioz.application.selection.service import WorkspaceSelectionService


def test_selection_service_starts_with_no_selection():
    service = WorkspaceSelectionService()
    assert service.selected_object_id is None


def test_selection_service_set_and_get():
    service = WorkspaceSelectionService()
    service.set_selected_object_id("obj-1")
    assert service.selected_object_id == "obj-1"


def test_selection_service_set_same_id_does_not_emit():
    service = WorkspaceSelectionService()
    emissions = []
    service.selection_changed.connect(lambda oid: emissions.append(oid))

    service.set_selected_object_id("obj-1")
    service.set_selected_object_id("obj-1")  # same id, no re-emit

    assert emissions == ["obj-1"]


def test_selection_service_change_emits_signal():
    service = WorkspaceSelectionService()
    emissions = []
    service.selection_changed.connect(lambda oid: emissions.append(oid))

    service.set_selected_object_id("obj-1")
    service.set_selected_object_id("obj-2")

    assert emissions == ["obj-1", "obj-2"]


def test_selection_service_clear_selection():
    service = WorkspaceSelectionService()
    service.set_selected_object_id("obj-1")
    service.clear_selection()
    assert service.selected_object_id is None


def test_selection_service_clear_from_none_is_noop():
    service = WorkspaceSelectionService()
    emissions = []
    service.selection_changed.connect(lambda oid: emissions.append(oid))

    service.clear_selection()  # already None, no emit

    assert emissions == []
    assert service.selected_object_id is None
