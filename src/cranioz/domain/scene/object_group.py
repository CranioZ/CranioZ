"""ObjectGroup — organizational grouping node in a Scene.

A group has no geometric payload; it exists to organize other objects
through the Scene hierarchy (parent/child relationships). Its identity
and presentation metadata live in ``DomainObjectStore`` like any other
member.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ObjectGroup:
    """Marker payload for an organizational group object."""
