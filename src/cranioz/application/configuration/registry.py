"""Registry of configuration setting definitions."""

from __future__ import annotations

from collections.abc import Iterable

from cranioz.application.configuration.errors import (
    SettingDefinitionError,
    UnknownSettingError,
)
from cranioz.config.schema import SettingDefinition


class SettingDefinitionRegistry:
    """In-memory, UI-independent registry of setting definitions."""

    def __init__(self, definitions: Iterable[SettingDefinition] = ()) -> None:
        self._definitions: dict[str, SettingDefinition] = {}
        for definition in definitions:
            self.register(definition)

    def register(self, definition: SettingDefinition) -> None:
        """Register a definition; duplicate identifiers are rejected."""
        if not isinstance(definition, SettingDefinition):
            raise SettingDefinitionError("definition must be a SettingDefinition")
        if definition.id in self._definitions:
            raise SettingDefinitionError(
                f"setting already registered: {definition.id!r}",
                setting_id=definition.id,
            )
        self._definitions[definition.id] = definition

    def get(self, setting_id: str) -> SettingDefinition:
        """Return the registered definition for ``setting_id``."""
        try:
            return self._definitions[setting_id]
        except KeyError:
            raise UnknownSettingError(setting_id) from None

    def contains(self, setting_id: str) -> bool:
        """Return whether ``setting_id`` is registered."""
        return setting_id in self._definitions

    def list(self, *, owner_id: str | None = None) -> tuple[SettingDefinition, ...]:
        """Return definitions sorted by id, optionally filtered by owner."""
        definitions = (
            definition
            for definition in self._definitions.values()
            if owner_id is None or definition.owner_id == owner_id
        )
        return tuple(sorted(definitions, key=lambda definition: definition.id))

    def __len__(self) -> int:
        return len(self._definitions)
