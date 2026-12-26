"""Application configuration subsystem.

Public API:

- ``ConfigurationContext`` — immutable, validated context.
- ``ConfigurationDocument`` — versioned owner document.
- ``ConfigurationStore`` / ``ConfigurationStoreProvider`` — persistence ports.
- ``SettingDefinitionRegistry`` — definition registration and discovery.
- ``ConfigurationManager`` — resolution, pending changes, commits, restore defaults.
- ``ConfigurationCommitted`` / ``CommittedChange`` — frozen committed-change events.
- Typed errors under ``ConfigurationError``.
"""

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import (
    ConfigurationDependencyError,
    ConfigurationDocumentError,
    ConfigurationError,
    ConfigurationFutureSchemaError,
    ConfigurationMigrationError,
    ConfigurationRollbackError,
    ConfigurationStorageError,
    ConfigurationStoreError,
    ConfigurationStoreUnavailable,
    ConfigurationValidationError,
    InvalidConfigurationContext,
    SettingDefinitionError,
    UnknownSettingError,
    UnsupportedScopeError,
)
from cranioz.application.configuration.events import (
    CommittedChange,
    ConfigurationCommitted,
)
from cranioz.application.configuration.manager import (
    ConfigurationManager,
    PendingChange,
    ResolvedSetting,
)
from cranioz.application.configuration.ports import (
    ConfigurationDocument,
    ConfigurationStore,
    ConfigurationStoreProvider,
)
from cranioz.application.configuration.registry import SettingDefinitionRegistry

__all__ = [
    "CommittedChange",
    "ConfigurationCommitted",
    "ConfigurationContext",
    "ConfigurationDependencyError",
    "ConfigurationDocument",
    "ConfigurationDocumentError",
    "ConfigurationError",
    "ConfigurationFutureSchemaError",
    "ConfigurationManager",
    "ConfigurationMigrationError",
    "ConfigurationRollbackError",
    "ConfigurationStorageError",
    "ConfigurationStore",
    "ConfigurationStoreError",
    "ConfigurationStoreProvider",
    "ConfigurationStoreUnavailable",
    "ConfigurationValidationError",
    "InvalidConfigurationContext",
    "PendingChange",
    "ResolvedSetting",
    "SettingDefinitionError",
    "SettingDefinitionRegistry",
    "UnknownSettingError",
    "UnsupportedScopeError",
]
