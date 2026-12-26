"""Frozen configuration events.

Events are facts published through ``EventPublisher`` only after a
persisted change has been confirmed. They never carry mutating commands.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.config.schema import ApplicationPolicy, ConfigurationScope


@dataclass(frozen=True)
class CommittedChange:
    """One setting change included in a committed configuration batch.

    ``value`` is the value written at ``scope`` or ``None`` when an
    override was removed by restore-defaults (``restored_default=True``).
    Consumers that need the new effective value resolve it through the
    configuration manager.
    """

    setting_id: str
    scope: ConfigurationScope
    value: Any
    application_policy: ApplicationPolicy
    restored_default: bool = False


@dataclass(frozen=True)
class ConfigurationCommitted:
    """A configuration batch has been persisted successfully."""

    context: ConfigurationContext
    changes: tuple[CommittedChange, ...]
