"""Object provenance — canonical provenance value object for stored objects.

Provides ``ImportMetadata``, the provenance record carried by ``StoredObject``
after an import. It lives in the domain layer so that ``StoredObject`` (also in
domain) can reference it without importing the application layer.

See ADR-0008 and architecture/scene/scene.md §12.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, kw_only=True)
class ImportMetadata:
    """Provenance of an imported object.

    Active-session only until Phase 8 persistence.
    """

    source_name: str
    source_format: str
    source_reference: str
    imported_at: datetime
    source_hash: str | None = None
    units: str | None = None
    coordinate_system: str | None = None
    processing_notes: tuple[str, ...] = ()
