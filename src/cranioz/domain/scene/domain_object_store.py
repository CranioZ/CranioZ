"""DomainObjectStore — canonical registry of domain objects.

The DomainObjectStore is Project-scoped. It is the single source of
truth for object identity and lifecycle. It does NOT own spatial state
(that is the Scene's responsibility).

Responsibilities:
- Register objects by stable ID.
- Retrieve objects by ID (payload only) or by record (payload +
  display metadata).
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

from cranioz.domain.scene.object_classification import ObjectClassification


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
    """

    display_name: str
    payload: Any
    classification: ObjectClassification | None = None
    visible: bool = True
    color: str | None = None
    manipulation_locked: bool = False
    opacity: float = 1.0
    tags: tuple[str, ...] = ()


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
    ) -> None:
        """Register a new object.

        display_name defaults to object_id when not provided. Callers
        that have a user-facing name must pass it explicitly.

        Display properties default to the legacy presentation; pass them
        explicitly when the caller has canonical values.

        Raises:
            ObjectAlreadyExists: an object with the same ID exists.
        """
        if not object_id:
            raise ValueError("object_id must not be empty")
        if object_id in self._records:
            raise ObjectAlreadyExists(f"object already exists: {object_id!r}")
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

    def remove(self, object_id: str) -> None:
        """Remove an object.

        The caller (Application layer) is responsible for checking
        Scene membership before calling remove().

        Raises:
            ObjectNotFound: the ID does not exist.
        """
        if object_id not in self._records:
            raise ObjectNotFound(f"object not found: {object_id!r}")
        del self._records[object_id]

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

    def __len__(self) -> int:
        return len(self._records)

    def __repr__(self) -> str:
        return f"DomainObjectStore(objects={len(self._records)})"
