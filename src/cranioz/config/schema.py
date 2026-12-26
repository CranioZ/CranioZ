"""Configuration schema and validation.

Defines required keys and accepted types for packaged system
configuration, plus the configuration setting definition model used by
the configuration subsystem. No external dependencies; explicit
validation only.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any


class ConfigError(Exception):
    """Configuration error: missing key, invalid type, or inconsistent value."""


class ConfigurationSchemaError(ConfigError):
    """Raised when a configuration setting definition is invalid."""


class ConfigurationScope(Enum):
    """Persistence scope of a configuration setting."""

    APPLICATION = "application"
    MACHINE = "machine"
    PROJECT = "project"
    STUDY = "study"


class SettingOwnerType(Enum):
    """Kind of component that owns a configuration setting."""

    CORE = "core"
    MODULE = "module"
    EXTENSION = "extension"


class ApplicationPolicy(Enum):
    """Lifecycle policy describing when a committed change is applied."""

    PREVIEW = "preview"
    IMMEDIATE = "immediate"
    DEFERRED = "deferred"
    RESTART_REQUIRED = "restart_required"


class SettingDataType(Enum):
    """JSON-compatible value type accepted by a configuration setting."""

    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    STRING_LIST = "string_list"


SettingValidator = Callable[[Any], str | None]


def _check_data_type(data_type: SettingDataType, value: Any) -> str | None:
    valid = False
    if data_type is SettingDataType.STRING:
        valid = isinstance(value, str)
    elif data_type is SettingDataType.INTEGER:
        valid = isinstance(value, int) and not isinstance(value, bool)
    elif data_type is SettingDataType.FLOAT:
        valid = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif data_type is SettingDataType.BOOLEAN:
        valid = isinstance(value, bool)
    elif data_type is SettingDataType.STRING_LIST:
        valid = isinstance(value, list) and all(isinstance(item, str) for item in value)
    if not valid:
        return f"expected {data_type.value}, got {type(value).__name__}"
    return None


def validate_setting_value(definition: SettingDefinition, value: Any) -> str | None:
    """Validate ``value`` against a definition.

    Returns:
        ``None`` when the value is valid; otherwise a human-readable
        validation reason.
    """
    type_error = _check_data_type(definition.data_type, value)
    if type_error is not None:
        return type_error
    if definition.validation is not None:
        reason = definition.validation(value)
        if reason is not None:
            return reason if isinstance(reason, str) and reason else "validation failed"
    return None


def _require_identifier(value: Any, label: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ConfigurationSchemaError(f"{label} must be a non-empty string")


def _validate_definition_scalars(definition: SettingDefinition) -> None:
    if not isinstance(definition.owner_type, SettingOwnerType):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: owner_type must be a SettingOwnerType"
        )
    if not isinstance(definition.data_type, SettingDataType):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: data_type must be a SettingDataType"
        )
    if not isinstance(definition.application_policy, ApplicationPolicy):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: application_policy must be an ApplicationPolicy"
        )
    if not isinstance(definition.snapshot_on_create, bool):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: snapshot_on_create must be a boolean"
        )
    if definition.validation is not None and not callable(definition.validation):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: validation must be callable or None"
        )
    if not isinstance(definition.metadata, Mapping):
        raise ConfigurationSchemaError(f"setting {definition.id!r}: metadata must be a mapping")


def _validate_definition_scopes(definition: SettingDefinition) -> None:
    scopes = definition.allowed_scopes
    if not isinstance(scopes, frozenset) or not scopes:
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: allowed_scopes must be a non-empty frozenset"
        )
    if any(not isinstance(scope, ConfigurationScope) for scope in scopes):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: allowed_scopes must contain only ConfigurationScope values"
        )
    if definition.machine_local and scopes != frozenset({ConfigurationScope.MACHINE}):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: machine-local settings must allow only MACHINE"
        )
    if not definition.machine_local and ConfigurationScope.MACHINE in scopes:
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: MACHINE scope requires machine_local=True"
        )


def _validate_definition_dependencies(definition: SettingDefinition) -> None:
    dependencies = definition.depends_on
    if not isinstance(dependencies, tuple) or any(
        not isinstance(dependency, str) or not dependency.strip() for dependency in dependencies
    ):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: depends_on must be a tuple of non-empty setting ids"
        )
    if definition.id in dependencies:
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: a setting must not depend on itself"
        )
    if len(set(dependencies)) != len(dependencies):
        raise ConfigurationSchemaError(
            f"setting {definition.id!r}: depends_on must not contain duplicates"
        )


@dataclass(frozen=True)
class SettingDefinition:
    """Metadata and validation contract for one configuration setting.

    Definitions are pure data and never depend on a UI or persistence
    adapter. ``allowed_scopes`` declares where overrides may be stored;
    ``machine_local`` definitions are restricted to the Machine scope
    and cannot be overridden by Project or Study values.
    """

    id: str
    owner_id: str
    owner_type: SettingOwnerType
    data_type: SettingDataType
    default: Any
    allowed_scopes: frozenset[ConfigurationScope]
    application_policy: ApplicationPolicy
    validation: SettingValidator | None = None
    machine_local: bool = False
    snapshot_on_create: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)
    depends_on: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_identifier(self.id, "setting id")
        _require_identifier(self.owner_id, f"setting {self.id!r} owner_id")
        _validate_definition_scalars(self)
        _validate_definition_scopes(self)
        _validate_definition_dependencies(self)

        default = copy.deepcopy(self.default)
        object.__setattr__(self, "default", default)
        reason = validate_setting_value(self, default)
        if reason is not None:
            raise ConfigurationSchemaError(f"setting {self.id!r}: invalid default: {reason}")

        metadata = MappingProxyType(copy.deepcopy(dict(self.metadata)))
        object.__setattr__(self, "metadata", metadata)


@dataclass(frozen=True)
class AppConfig:
    name: str
    language: str
    theme: str
    recent_projects_limit: int


@dataclass(frozen=True)
class PathsConfig:
    project_root: str | None
    flows_root: str | None
    cache_root: str | None
    settings_root: str | None
    professional_root: str | None = None


@dataclass(frozen=True)
class LoggingConfig:
    level: str
    format: str


@dataclass(frozen=True)
class Config:
    app: AppConfig
    paths: PathsConfig
    logging: LoggingConfig


def _require(data: dict[str, Any], key: str, context: str) -> Any:
    if key not in data:
        raise ConfigError(f"missing key: {context}.{key}")
    return data[key]


def _require_type(value: Any, expected: type | tuple[type, ...], context: str) -> None:
    if not isinstance(value, expected):
        raise ConfigError(f"invalid type at {context}: expected {expected}, got {type(value)}")


def build_config(app_data: dict[str, Any], paths_data: dict[str, Any]) -> Config:
    app_section = _require(app_data, "app", "root")
    _require_type(app_section, dict, "root.app")

    logging_section = _require(app_data, "logging", "root")
    _require_type(logging_section, dict, "root.logging")

    paths_section = _require(paths_data, "paths", "root")
    _require_type(paths_section, dict, "root.paths")

    app = AppConfig(
        name=_require(app_section, "name", "app"),
        language=_require(app_section, "language", "app"),
        theme=_require(app_section, "theme", "app"),
        recent_projects_limit=_require(app_section, "recent_projects_limit", "app"),
    )

    _require_type(app.recent_projects_limit, int, "app.recent_projects_limit")

    logging_cfg = LoggingConfig(
        level=_require(logging_section, "level", "logging"),
        format=_require(logging_section, "format", "logging"),
    )

    paths = PathsConfig(
        project_root=paths_section.get("project_root"),
        flows_root=paths_section.get("flows_root"),
        cache_root=paths_section.get("cache_root"),
        settings_root=paths_section.get("settings_root"),
        professional_root=paths_section.get("professional_root"),
    )

    return Config(app=app, paths=paths, logging=logging_cfg)
