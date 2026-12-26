"""Tests for material-related project path resolution."""

from pathlib import Path

from cranioz.domain.project.project_id import ProjectId
from cranioz.infrastructure.project.project_path_resolver import ProjectPathResolver


def test_material_paths_are_separated_by_owner(tmp_path: Path) -> None:
    resolver = ProjectPathResolver(
        projects_root=tmp_path,
        project_id=ProjectId("project.material"),
    )

    assert resolver.material_library_file == (
        tmp_path / "project.material" / "materials" / "library.json"
    )
    assert resolver.material_assignments_file == (
        tmp_path / "project.material" / "objects" / "material_assignments.json"
    )
