"""DomainObjectStore — canonical registry of domain objects.

The DomainObjectStore is Project-scoped. It is the single source of
truth for object identity and lifecycle. It does NOT own spatial state
(that is the Scene's responsibility).

Responsibilities:
- Register objects by stable ID.
- Retrieve objects by ID (payload only) or by record (payload +
  display metadata).
- Retain canonical Material Definition references owned by objects.
- Remove objects (only if not referenced by any Scene).
- List all objects.

Invariants:
- Every object has a unique stable ID.
- Removing an object that is referenced by any Scene is rejected.

See ADR-0008, scene.md §4.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from cranioz.domain.material.assignment import MaterialAssignment
from cranioz.domain.scene.object_classification import ObjectClassification
from cranioz.domain.scene.object_provenance import ImportMetadata


class DomainObjectStoreError(Exception):
    """Base of all DomainObjectStore errors."""


class ObjectAlreadyExists(DomainObjectStoreError):
    """Raised when adding an object with an existing ID."""


class ObjectNotFound(DomainObjectStoreError):
    """Raised when an object ID does not exist."""


class ObjectInUse(DomainObjectStoreError):
    """Raised when removing an object that is referenced by a Scene."""


@dataclass(frozen=True, kw_only=True)
class StoredObject:
    """Canonical record of a stored object.

    Carries display name, classification, and display properties so the
    Object Manager and Views never inspect arbitrary payload attributes.

    Display properties (4B.4.1) are optional with safe defaults that
    preserve the pre-4B.4.1 presentation: ``color=None`` means "derive
    a per-object color in the presentation layer".

    ``import_metadata`` holds the import provenance (source name, format,
    reference/path, timestamp, hash, units, coordinate system, processing
    notes). It is set once at import time and is immutable afterwards:
    it is not part of ``_UPDATABLE_FIELDS``.
    """

    display_name: str
    payload: Any
    classification: ObjectClassification | None = None
    visible: bool = True
    color: str | None = None
    manipulation_locked: bool = False
    opacity: float = 1.0
    tags: tuple[str, ...] = ()
    material_id: str | None = None
    material_version: int | None = None
    import_metadata: ImportMetadata | None = None


class DomainObjectStore:
    """Project-scoped canonical registry of domain objects."""

    _UPDATABLE_FIELDS = frozenset(
        {
            "display_name",
            "visible",
            "color",
            "manipulation_locked",
            "opacity",
            "tags",
        }
    )

    def __init__(self) -> None:
        self._records: dict[str, StoredObject] = {}
        self._pending_material_assignments: dict[str, MaterialAssignment] = {}
        self._material_assignment_revision = 0

    # ----- Add / Remove ---------------------------------------------

    def add(
        self,
        object_id: str,
        obj: Any,
        *,
        display_name: str | None = None,
        classification: ObjectClassification | None = None,
        visible: bool = True,
        color: str | None = None,
        manipulation_locked: bool = False,
        opacity: float = 1.0,
        tags: tuple[str, ...] = (),
        material_id: str | None = None,
        material_version: int | None = None,
        import_metadata: ImportMetadata | None = None,
    ) -> None:
        """Register a new object.

        display_name defaults to object_id when not provided. Callers
        that have a user-facing name must pass it explicitly.

        Display properties default to the legacy presentation; pass them
        explicitly when the caller has canonical values.

        ``import_metadata`` carries the import provenance and is stored
        immutably on the record.

        Raises:
            ObjectAlreadyExists: an object with the same ID exists.
        """
        if not object_id:
            raise ValueError("object_id must not be empty")
        if object_id in self._records:
            raise ObjectAlreadyExists(f"object already exists: {object_id!r}")
        pending_assignment = self._pending_material_assignments.get(object_id)
        if material_id is None:
            material_id = pending_assignment.material_id if pending_assignment is not None else None
            material_version = (
                pending_assignment.material_version if pending_assignment is not None else None
            )
        elif (
            material_version is None
            and pending_assignment is not None
            and pending_assignment.material_id == material_id
        ):
            material_version = pending_assignment.material_version
        self._validate_material_reference(material_id, material_version)
        self._pending_material_assignments.pop(object_id, None)
        if material_id is not None and (
            pending_assignment is None
            or pending_assignment.material_id != material_id
            or pending_assignment.material_version != material_version
        ):
            self._material_assignment_revision += 1
        name = display_name if display_name is not None else object_id
        self._records[object_id] = StoredObject(
            display_name=name,
            payload=obj,
            classification=classification,
            visible=visible,
            color=color,
            manipulation_locked=manipulation_locked,
            opacity=opacity,
            tags=tags,
            material_id=material_id,
            material_version=material_version,
            import_metadata=import_metadata,
        )

    def update_record(self, object_id: str, **changes: Any) -> StoredObject:
        """Replace the record's display fields and return the new record.

        Only display-property fields and ``display_name`` may be changed.
        ``payload`` and ``classification`` are not mutable through this
        method: the payload is not presentation, and classification
        changes by re-import, not by mutation.

        The store keeps ``StoredObject`` frozen; this method replaces the
        whole record atomically.

        Raises:
            ObjectNotFound: the ID does not exist.
            ValueError: a change targets a field that is not updatable.
        """
        record = self._records.get(object_id)
        if record is None:
            raise ObjectNotFound(f"object not found: {object_id!r}")
        unknown = set(changes) - self._UPDATABLE_FIELDS
        if unknown:
            raise ValueError(f"cannot update fields: {sorted(unknown)!r}")
        updated = replace(record, **changes)
        self._records[object_id] = updated
        return updated

    def set_material_assignment(
        self,
        object_id: str,
        material_id: str | None,
        material_version: int | None = None,
    ) -> StoredObject:
        """Assign or remove the material definition of an existing object."""
        self._validate_material_reference(material_id, material_version)
        if material_id is None:
            material_version = None
        record = self.get_record(object_id)
        if record.material_id == material_id and record.material_version == material_version:
            return record
        updated = replace(
            record,
            material_id=material_id,
            material_version=material_version,
        )
        self._records[object_id] = updated
        self._material_assignment_revision += 1
        return updated

    def remove(self, object_id: str) -> None:
        """Remove an object.

        The caller (Application layer) is responsible for checking
        Scene membership before calling remove().

        Raises:
            ObjectNotFound: the ID does not exist.
        """
        record = self._records.get(object_id)
        if record is None:
            raise ObjectNotFound(f"object not found: {object_id!r}")
        del self._records[object_id]
        pending_assignment = self._pending_material_assignments.pop(object_id, None)
        if record.material_id is not None or pending_assignment is not None:
            self._material_assignment_revision += 1

    # ----- Query ----------------------------------------------------

    def get(self, object_id: str) -> Any:
        """Return the payload, or raise ObjectNotFound."""
        record = self._records.get(object_id)
        if record is None:
            raise ObjectNotFound(f"object not found: {object_id!r}")
        return record.payload

    def get_record(self, object_id: str) -> StoredObject:
        """Return the canonical record, or raise ObjectNotFound."""
        record = self._records.get(object_id)
        if record is None:
            raise ObjectNotFound(f"object not found: {object_id!r}")
        return record

    def contains(self, object_id: str) -> bool:
        return object_id in self._records

    def list_ids(self) -> tuple[str, ...]:
        return tuple(self._records.keys())

    # ----- Material assignments -------------------------------------

    @property
    def material_assignment_revision(self) -> int:
        """Revision incremented when an active object's assignment changes."""
        return self._material_assignment_revision

    def replace_material_assignments(
        self,
        assignments: tuple[MaterialAssignment, ...],
    ) -> None:
        """Replace all persisted material references and reset dirty state.

        References for objects whose payloads have not yet been restored are
        retained as pending metadata. They are attached when the corresponding
        object is added to the store.
        """
        mapping: dict[str, MaterialAssignment] = {}
        for assignment in assignments:
            self._validate_material_reference(
                assignment.material_id,
                assignment.material_version,
            )
            if assignment.material_id is None:
                continue
            if assignment.object_id in mapping:
                raise ValueError(
                    f"duplicate material assignment for object {assignment.object_id!r}"
                )
            mapping[assignment.object_id] = assignment

        for object_id, record in tuple(self._records.items()):
            active_assignment = mapping.pop(object_id) if object_id in mapping else None
            replacement = replace(
                record,
                material_id=(
                    active_assignment.material_id if active_assignment is not None else None
                ),
                material_version=(
                    active_assignment.material_version if active_assignment is not None else None
                ),
            )
            self._records[object_id] = replacement
        self._pending_material_assignments = mapping
        self._material_assignment_revision = 0

    def material_assignments(self) -> tuple[MaterialAssignment, ...]:
        """Return all active and pending material references."""
        assignments: dict[str, MaterialAssignment] = {}
        for object_id, record in self._records.items():
            if record.material_id is None:
                continue
            assignments[object_id] = MaterialAssignment(
                object_id=object_id,
                material_id=record.material_id,
                material_version=record.material_version,
            )
        for object_id, assignment in self._pending_material_assignments.items():
            assignments.setdefault(object_id, assignment)
        return tuple(assignment for _, assignment in sorted(assignments.items()))

    def references_material(self, material_id: str) -> bool:
        """Return whether an active or pending object references a material."""
        for record in self._records.values():
            if record.material_id == material_id:
                return True
        return any(
            assignment.material_id == material_id
            for assignment in self._pending_material_assignments.values()
        )

    def material_reference_ids(self, material_id: str) -> tuple[str, ...]:
        """Return identifiers of objects that reference a material."""
        references = [
            object_id
            for object_id, record in self._records.items()
            if record.material_id == material_id
        ]
        references.extend(
            object_id
            for object_id, assignment in self._pending_material_assignments.items()
            if assignment.material_id == material_id and object_id not in references
        )
        return tuple(sorted(references))

    @staticmethod
    def _validate_material_reference(
        material_id: str | None,
        material_version: int | None,
    ) -> None:
        if material_id is not None and (
            not isinstance(material_id, str) or not material_id.strip()
        ):
            raise ValueError("material_id must be a non-empty string or None")
        if material_id is None and material_version is not None:
            raise ValueError("material_version must be None without material_id")
        if material_id is not None and material_version is None:
            raise ValueError("material_version is required when material_id is set")
        if material_version is not None and material_version < 1:
            raise ValueError("material_version must be >= 1")

    def __len__(self) -> int:
        return len(self._records)

    def __repr__(self) -> str:
        return f"DomainObjectStore(objects={len(self._records)})"
