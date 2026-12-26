"""Typed errors for the configuration subsystem.

Every failure the configuration manager or its persistence ports raise
derives from ``ConfigurationError`` so callers can catch the whole family
without accidentally conflating it with domain validation errors.
"""

from __future__ import annotations

from cranioz.config.schema import ConfigurationScope


class ConfigurationError(Exception):
    """Base of all configuration subsystem errors."""


class InvalidConfigurationContext(ConfigurationError):
    """Raised when a configuration context is malformed or incomplete."""


class UnknownSettingError(ConfigurationError):
    """Raised when a setting identifier is not registered."""

    def __init__(self, setting_id: str) -> None:
        self.setting_id = setting_id
        super().__init__(f"unknown setting: {setting_id!r}")


class SettingDefinitionError(ConfigurationError):
    """Raised when a definition cannot be registered in the registry."""

    def __init__(self, message: str, *, setting_id: str | None = None) -> None:
        self.setting_id = setting_id
        super().__init__(message)


class UnsupportedScopeError(ConfigurationError):
    """Raised when a setting does not allow the requested scope."""

    def __init__(self, setting_id: str, scope: ConfigurationScope) -> None:
        self.setting_id = setting_id
        self.scope = scope
        super().__init__(f"setting {setting_id!r} does not support scope {scope.value!r}")


class ConfigurationValidationError(ConfigurationError):
    """Raised when a value fails its setting definition or persisted value check."""

    def __init__(self, setting_id: str, reason: str) -> None:
        self.setting_id = setting_id
        self.reason = reason
        super().__init__(f"invalid value for setting {setting_id!r}: {reason}")


class ConfigurationDependencyError(ConfigurationError):
    """Raised when a setting dependency is missing, cyclic, or malformed."""

    def __init__(
        self,
        message: str,
        *,
        setting_id: str | None = None,
        dependency_id: str | None = None,
    ) -> None:
        self.setting_id = setting_id
        self.dependency_id = dependency_id
        super().__init__(message)


class ConfigurationStoreError(ConfigurationError):
    """Base of persistence failures raised by configuration stores."""

    def __init__(
        self,
        message: str,
        *,
        owner_id: str | None = None,
        scope: ConfigurationScope | None = None,
    ) -> None:
        self.owner_id = owner_id
        self.scope = scope
        super().__init__(message)


class ConfigurationStorageError(ConfigurationStoreError):
    """Raised when the underlying storage rejects an I/O operation."""


class ConfigurationDocumentError(ConfigurationStoreError):
    """Raised when a persisted configuration document is malformed."""


class ConfigurationMigrationError(ConfigurationStoreError):
    """Raised when a configuration document migration fails."""


class ConfigurationFutureSchemaError(ConfigurationMigrationError):
    """Raised when a document uses a schema newer than this application supports."""


class ConfigurationStoreUnavailable(ConfigurationStoreError):
    """Raised when no store is available for a scope/context."""


class ConfigurationRollbackError(ConfigurationError):
    """Raised when a failed commit could not restore all previous documents."""
