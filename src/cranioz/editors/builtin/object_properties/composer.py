"""Contextual composition of property groups for selected objects."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from cranioz.domain.geometry.mesh import Mesh
from cranioz.domain.imaging.volume import Volume
from cranioz.domain.scene.domain_object_store import DomainObjectStore, StoredObject
from cranioz.editors.builtin.object_properties.model import (
    MIXED_VALUE,
    PropertyAvailability,
    PropertyDefinition,
    PropertyGroup,
    PropertyValue,
    format_classification,
)

if TYPE_CHECKING:
    from cranioz.application.material.contracts import MaterialApplicationService


def _collapse_values(values: Sequence[Any]) -> Any:
    """Return the common value or ``MIXED_VALUE`` when values diverge."""
    if not values:
        return None
    first = values[0]
    for item in values[1:]:
        if item != first:
            return MIXED_VALUE
    return first


class PropertyComposer:
    """Resolves PropertyGroups for one or more selected domain objects.

    Composition follows:
        Object Type + Properties + Resolved Capabilities + Restrictions
        + Application Context -> Available Property Definitions
    """

    def __init__(
        self,
        domain_object_store: DomainObjectStore,
        material_service: MaterialApplicationService | None = None,
    ) -> None:
        self._store = domain_object_store
        self._material_service = material_service

    def compose(self, object_ids: Sequence[str]) -> tuple[PropertyGroup, ...]:
        """Compose contextual property groups for ``object_ids``."""
        records: list[tuple[str, StoredObject]] = []
        for object_id in object_ids:
            if self._store.contains(object_id):
                records.append((object_id, self._store.get_record(object_id)))

        if not records:
            return ()

        groups: list[PropertyGroup] = [
            self._build_information_group(records),
            self._build_visibility_group(records),
            self._build_appearance_group(records),
            self._build_material_group(records),
        ]
        return tuple(groups)

    # ----- Information ----------------------------------------------

    def _build_information_group(
        self,
        records: Sequence[tuple[str, StoredObject]],
    ) -> PropertyGroup:
        ids = [object_id for object_id, _ in records]
        names = [record.display_name for _, record in records]
        classifications = [format_classification(record.classification) for _, record in records]
        payloads = [record.payload for _, record in records]
        data_types = [type(payload).__name__ for payload in payloads]

        definitions: list[PropertyDefinition] = [
            PropertyDefinition(
                id="object_id",
                label="Object ID",
                data_type="String",
                persistence_scope="object",
                editable=False,
            ),
            PropertyDefinition(
                id="display_name",
                label="Name",
                data_type="String",
                persistence_scope="object",
                editable=len(records) == 1,
            ),
            PropertyDefinition(
                id="classification",
                label="Classification",
                data_type="String",
                persistence_scope="object",
                editable=False,
            ),
            PropertyDefinition(
                id="data_type",
                label="Data Type",
                data_type="String",
                persistence_scope="object",
                editable=False,
            ),
        ]
        name_availability: PropertyAvailability = "editable" if len(records) == 1 else "read_only"
        values: list[PropertyValue] = [
            PropertyValue("object_id", _collapse_values(ids), "object", "read_only"),
            PropertyValue("display_name", _collapse_values(names), "object", name_availability),
            PropertyValue(
                "classification",
                _collapse_values(classifications),
                "object",
                "read_only",
            ),
            PropertyValue("data_type", _collapse_values(data_types), "object", "read_only"),
        ]

        if all(isinstance(p, Mesh) for p in payloads):
            vertex_counts = [int(p.vertices.shape[0]) for p in payloads]
            face_counts = [int(p.faces.shape[0]) for p in payloads]
            definitions.extend(
                [
                    PropertyDefinition(
                        id="mesh_vertices",
                        label="Points",
                        data_type="Integer",
                        persistence_scope="object",
                        editable=False,
                    ),
                    PropertyDefinition(
                        id="mesh_faces",
                        label="Cells",
                        data_type="Integer",
                        persistence_scope="object",
                        editable=False,
                    ),
                ]
            )
            values.extend(
                [
                    PropertyValue(
                        "mesh_vertices",
                        _collapse_values(vertex_counts),
                        "object",
                        "read_only",
                    ),
                    PropertyValue(
                        "mesh_faces",
                        _collapse_values(face_counts),
                        "object",
                        "read_only",
                    ),
                ]
            )
        elif all(isinstance(p, Volume) for p in payloads):
            dimensions = [
                f"{p.data.shape[2]} x {p.data.shape[1]} x {p.data.shape[0]}"
                for p in payloads
            ]
            voxel_counts = [int(p.data.size) for p in payloads]
            spacings = [
                f"{p.geometry.spacing[0]:.3f}, {p.geometry.spacing[1]:.3f}, "
                f"{p.geometry.spacing[2]:.3f}"
                if hasattr(p.geometry, "spacing")
                else ""
                for p in payloads
            ]
            definitions.extend(
                [
                    PropertyDefinition(
                        id="volume_dimensions",
                        label="Dimensions",
                        data_type="String",
                        persistence_scope="object",
                        editable=False,
                    ),
                    PropertyDefinition(
                        id="volume_voxels",
                        label="Voxel Count",
                        data_type="Integer",
                        persistence_scope="object",
                        editable=False,
                    ),
                    PropertyDefinition(
                        id="volume_spacing",
                        label="Spacing",
                        data_type="String",
                        unit="mm",
                        persistence_scope="object",
                        editable=False,
                    ),
                ]
            )
            values.extend(
                [
                    PropertyValue(
                        "volume_dimensions",
                        _collapse_values(dimensions),
                        "object",
                        "read_only",
                    ),
                    PropertyValue(
                        "volume_voxels",
                        _collapse_values(voxel_counts),
                        "object",
                        "read_only",
                    ),
                    PropertyValue(
                        "volume_spacing",
                        _collapse_values(spacings),
                        "object",
                        "read_only",
                    ),
                ]
            )

        return PropertyGroup(
            id="information",
            label="Information",
            definitions=tuple(definitions),
            values=tuple(values),
        )

    # ----- Visibility -----------------------------------------------

    def _build_visibility_group(
        self,
        records: Sequence[tuple[str, StoredObject]],
    ) -> PropertyGroup:
        visibles = [record.visible for _, record in records]
        opacities = [record.opacity for _, record in records]
        locked = [record.manipulation_locked for _, record in records]

        definitions = (
            PropertyDefinition(
                id="visible",
                label="Visible",
                data_type="Boolean",
                default=True,
                persistence_scope="object",
                editable=True,
            ),
            PropertyDefinition(
                id="opacity",
                label="Opacity",
                data_type="Float",
                default=1.0,
                minimum=0.0,
                maximum=1.0,
                step=0.01,
                precision=2,
                persistence_scope="object",
                editable=True,
            ),
            PropertyDefinition(
                id="manipulation_locked",
                label="Transform Lock",
                description="Restricts manipulation while keeping the object inspectable.",
                data_type="Boolean",
                default=False,
                persistence_scope="object",
                editable=True,
            ),
        )
        values = (
            PropertyValue("visible", _collapse_values(visibles), "object", "editable"),
            PropertyValue("opacity", _collapse_values(opacities), "object", "editable"),
            PropertyValue(
                "manipulation_locked",
                _collapse_values(locked),
                "object",
                "editable",
            ),
        )
        return PropertyGroup(
            id="visibility",
            label="Visibility",
            definitions=definitions,
            values=values,
        )

    # ----- Appearance -----------------------------------------------

    def _build_appearance_group(
        self,
        records: Sequence[tuple[str, StoredObject]],
    ) -> PropertyGroup:
        colors = [record.color for _, record in records]
        tags = [record.tags for _, record in records]

        definitions = (
            PropertyDefinition(
                id="color",
                label="Color",
                data_type="Color",
                default=None,
                persistence_scope="object",
                editable=True,
            ),
            PropertyDefinition(
                id="tags",
                label="Tags",
                data_type="StringList",
                default=(),
                persistence_scope="object",
                editable=True,
            ),
        )
        values = (
            PropertyValue("color", _collapse_values(colors), "object", "editable"),
            PropertyValue("tags", _collapse_values(tags), "object", "editable"),
        )
        return PropertyGroup(
            id="appearance",
            label="Appearance",
            definitions=definitions,
            values=values,
        )

    # ----- Material ---------------------------------------------------

    def _build_material_group(
        self,
        records: Sequence[tuple[str, StoredObject]],
    ) -> PropertyGroup:
        """Resolve the Material Assignment group for the selected object(s)."""
        if self._material_service is None or len(records) != 1:
            return PropertyGroup(
                id="material",
                label="Material",
                definitions=(),
                values=(),
                available=False,
                reason=(
                    "Material assignment requires a single selected object and "
                    "an active Material Application Service."
                ),
            )

        object_id, _record = records[0]
        assignment = self._material_service.get_assignment(object_id)

        definition_id = "assigned_material"
        change_definition_id = "change_material"

        available_ids: list[str] = []
        available_labels: list[str] = []
        for definition in self._material_service.list_definitions():
            available_ids.append(definition.id)
            available_labels.append(definition.name)
        for definition in self._material_service.list_built_in_definitions():
            if definition.id not in available_ids:
                available_ids.append(definition.id)
                available_labels.append(definition.name)

        assigned_name = "—"
        if assignment is not None and assignment.material_id is not None:
            assigned_definition = self._material_service.get_definition(assignment.material_id)
            assigned_name = (
                assigned_definition.name
                if assigned_definition is not None
                else assignment.material_id
            )

        definitions = (
            PropertyDefinition(
                id=definition_id,
                label="Assigned Material",
                data_type="String",
                persistence_scope="object",
                editable=False,
            ),
            PropertyDefinition(
                id=change_definition_id,
                label="Change Material",
                data_type="Material",
                persistence_scope="object",
                editable=True,
            ),
        )
        values = (
            PropertyValue(definition_id, assigned_name, "object", "read_only"),
            PropertyValue(
                change_definition_id,
                assignment.material_id if assignment is not None else None,
                "object",
                "editable",
                options=tuple(available_ids),
                option_labels=tuple(available_labels),
            ),
        )
        return PropertyGroup(
            id="material",
            label="Material",
            definitions=definitions,
            values=values,
        )
