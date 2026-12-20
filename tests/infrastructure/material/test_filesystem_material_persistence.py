"""Tests for project-scoped filesystem material persistence."""

import json

import pytest

from cranioz.application.project.errors import ProjectCorrupted
from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.material.classification import MaterialClassification
from cranioz.domain.material.definition import (
    MaterialDefinition,
    MaterialOrigin,
    MaterialProvenance,
    MechanicalProperties,
    VisualProperties,
)
from cranioz.domain.project.project_id import ProjectId
from cranioz.infrastructure.material.filesystem_persistence import (
    FilesystemMaterialPersistence,
)


def _definition() -> MaterialDefinition:
    return MaterialDefinition(
        id="material.custom",
        name="Custom Material",
        description="Imported by a test.",
        classification=MaterialClassification(("Metallic", "Custom")),
        visual_properties=VisualProperties(
            base_color=(0.1, 0.2, 0.3),
            opacity=0.75,
            roughness=0.4,
            metallic=0.8,
        ),
        mechanical_properties=MechanicalProperties(
            young_modulus=110_000_000_000.0,
            poisson_ratio=0.3,
            density=4430.0,
        ),
        provenance=MaterialProvenance(
            origin=MaterialOrigin.PROJECT,
            author="Test User",
        ),
        version=2,
        revision=3,
    )


def test_roundtrip_persists_definitions_and_object_assignments(tmp_path) -> None:
    persistence = FilesystemMaterialPersistence(projects_root=tmp_path)
    persistence.set_project(ProjectId("project.material"))
    definition = _definition()
    assignment = MaterialAssignment(
        "object.plate",
        definition.id,
        material_version=definition.version,
    )

    persistence.save_library((definition,))
    persistence.save_assignments((assignment,), ())
    loaded = persistence.load()

    assert loaded.definitions == (definition,)
    assert loaded.assignments == (assignment,)
    assert (tmp_path / "project.material" / "materials" / "library.json").is_file()
    assert (tmp_path / "project.material" / "objects" / "material_assignments.json").is_file()


def test_missing_files_return_empty_state(tmp_path) -> None:
    persistence = FilesystemMaterialPersistence(projects_root=tmp_path)
    persistence.set_project(ProjectId("project.empty"))

    state = persistence.load()

    assert state.definitions == ()
    assert state.assignments == ()


def test_builtin_recovery_snapshot_roundtrips(tmp_path) -> None:
    persistence = FilesystemMaterialPersistence(projects_root=tmp_path)
    persistence.set_project(ProjectId("project.snapshot"))
    definition = _definition()
    snapshot = MaterialDefinition(
        id="builtin.material.snapshot",
        name="Snapshot",
        description="Built-in recovery snapshot.",
        classification=definition.classification,
        visual_properties=definition.visual_properties,
        provenance=MaterialProvenance(origin=MaterialOrigin.BUILT_IN),
        version=4,
    )
    assignment = MaterialAssignment(
        "object.plate",
        snapshot.id,
        material_version=snapshot.version,
    )

    persistence.save_assignments((assignment,), (snapshot,))
    state = persistence.load()

    assert state.assignments == (assignment,)
    assert state.recovery_snapshots == (snapshot,)


def test_future_schema_is_rejected_without_partial_decode(tmp_path) -> None:
    project_dir = tmp_path / "project.corrupt"
    material_dir = project_dir / "materials"
    material_dir.mkdir(parents=True)
    (material_dir / "library.json").write_text(
        json.dumps({"schema_version": 2, "definitions": []}),
        encoding="utf-8",
    )
    persistence = FilesystemMaterialPersistence(projects_root=tmp_path)
    persistence.set_project(ProjectId("project.corrupt"))

    with pytest.raises(ProjectCorrupted, match="unsupported schema_version"):
        persistence.load()


def test_persistence_requires_project_binding(tmp_path) -> None:
    persistence = FilesystemMaterialPersistence(projects_root=tmp_path)

    with pytest.raises(RuntimeError, match="set_project"):
        persistence.load()
