"""Identifier generation for Project-owned material definitions."""

from __future__ import annotations

import uuid
from collections.abc import Iterable

_PROJECT_MATERIAL_PREFIX = "material."


def new_project_material_id(existing_ids: Iterable[str] = ()) -> str:
    """Return a new unique identifier that does not collide with ``existing_ids``."""
    existing = set(existing_ids)
    while True:
        candidate = f"{_PROJECT_MATERIAL_PREFIX}{uuid.uuid4().hex}"
        if candidate not in existing:
            return candidate
