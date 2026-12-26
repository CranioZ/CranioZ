"""Explicit, validated configuration context."""

from __future__ import annotations

from dataclasses import dataclass

from cranioz.application.configuration.errors import InvalidConfigurationContext


@dataclass(frozen=True)
class ConfigurationContext:
    """Immutable identifiers supplied by the application lifecycle.

    The configuration manager never infers contextual identifiers from
    global application state. ``study_id`` requires ``project_id``
    because Studies are persisted within a Project.
    """

    application_id: str
    project_id: str | None = None
    study_id: str | None = None
    module_id: str | None = None
    extension_id: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.application_id, str) or not self.application_id.strip():
            raise InvalidConfigurationContext("application_id must be a non-empty string")
        for field_name in ("project_id", "study_id", "module_id", "extension_id"):
            value = getattr(self, field_name)
            if value is None:
                continue
            if not isinstance(value, str) or not value.strip():
                raise InvalidConfigurationContext(
                    f"{field_name} must be a non-empty string when supplied"
                )
        if self.study_id is not None and self.project_id is None:
            raise InvalidConfigurationContext("study_id requires project_id")
