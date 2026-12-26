"""Central configuration manager.

Coordinates definition registration, context-aware resolution, pending
changes, previews, atomic commits, restore-defaults, and committed
change notifications. It never accesses the filesystem directly; every
persistence operation goes through ``ConfigurationStoreProvider``.
"""

from __future__ import annotations

import copy
import logging
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import (
    ConfigurationDependencyError,
    ConfigurationError,
    ConfigurationRollbackError,
    ConfigurationStoreError,
    ConfigurationValidationError,
    InvalidConfigurationContext,
    SettingDefinitionError,
    UnsupportedScopeError,
)
from cranioz.application.configuration.events import (
    CommittedChange,
    ConfigurationCommitted,
)
from cranioz.application.configuration.ports import (
    ConfigurationDocument,
    ConfigurationStore,
    ConfigurationStoreProvider,
)
from cranioz.application.configuration.registry import SettingDefinitionRegistry
from cranioz.application.events.base import EventPublisher
from cranioz.config.migration import CURRENT_CONFIGURATION_SCHEMA_VERSION
from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDefinition,
    validate_setting_value,
)

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResolvedSetting:
    """Effective committed value and provenance for one setting."""

    setting_id: str
    value: Any
    source_scope: ConfigurationScope | None
    application_policy: ApplicationPolicy
    machine_local: bool


@dataclass(frozen=True)
class PendingChange:
    """One pending value or override removal for an explicit context."""

    setting_id: str
    scope: ConfigurationScope
    value: Any
    application_policy: ApplicationPolicy
    is_removal: bool = False


class ConfigurationManager:
    """Central, UI-independent coordinator for configuration operations."""

    def __init__(
        self,
        *,
        store_provider: ConfigurationStoreProvider,
        event_publisher: EventPublisher,
        registry: SettingDefinitionRegistry | None = None,
    ) -> None:
        self._registry = registry if registry is not None else SettingDefinitionRegistry()
        self._store_provider = store_provider
        self._event_publisher = event_publisher
        self._pending: dict[
            ConfigurationContext,
            dict[tuple[str, ConfigurationScope], PendingChange],
        ] = {}

    # ----- Definitions ------------------------------------------------

    def register_definition(self, definition: SettingDefinition) -> None:
        """Register one setting definition."""
        if not isinstance(definition, SettingDefinition):
            raise SettingDefinitionError("definition must be a SettingDefinition")
        self._registry.register(definition)

    def get_definition(self, setting_id: str) -> SettingDefinition:
        """Return the definition for ``setting_id``."""
        return self._registry.get(setting_id)

    def list_definitions(self, owner_id: str | None = None) -> tuple[SettingDefinition, ...]:
        """Return registered definitions sorted by id, optionally by owner."""
        return self._registry.list(owner_id=owner_id)

    # ----- Resolution -------------------------------------------------

    def get(self, setting_id: str, *, context: ConfigurationContext) -> Any:
        """Return the effective committed value for ``setting_id``."""
        return self.resolve(setting_id, context=context).value

    def resolve(self, setting_id: str, *, context: ConfigurationContext) -> ResolvedSetting:
        """Resolve the effective committed value and its source scope.

        Precedence is ``Study -> Project -> Application -> Schema
        Default``. Machine-local settings resolve only
        ``MACHINE -> Schema Default``. Pending values are reflected only
        for ``PREVIEW`` settings; other pending changes wait for commit.
        """
        self._require_context(context)
        definition = self.get_definition(setting_id)
        pending_for_context = self._pending.get(context, {})
        for scope in self._candidate_scopes(definition, context):
            pending = pending_for_context.get((setting_id, scope))
            if pending is not None and pending.application_policy is ApplicationPolicy.PREVIEW:
                if pending.is_removal:
                    continue
                return ResolvedSetting(
                    setting_id=setting_id,
                    value=copy.deepcopy(pending.value),
                    source_scope=scope,
                    application_policy=definition.application_policy,
                    machine_local=definition.machine_local,
                )
            store = self._store_provider.store(scope, context)
            document = store.load(definition.owner_id)
            if document is None or setting_id not in document.values:
                continue
            value = copy.deepcopy(document.values[setting_id])
            reason = validate_setting_value(definition, value)
            if reason is not None:
                raise ConfigurationValidationError(
                    setting_id,
                    f"invalid persisted value in {scope.value} scope: {reason}",
                )
            return ResolvedSetting(
                setting_id=setting_id,
                value=value,
                source_scope=scope,
                application_policy=definition.application_policy,
                machine_local=definition.machine_local,
            )
        return ResolvedSetting(
            setting_id=setting_id,
            value=copy.deepcopy(definition.default),
            source_scope=None,
            application_policy=definition.application_policy,
            machine_local=definition.machine_local,
        )

    # ----- Editing and pending state ----------------------------------

    def set_value(
        self,
        setting_id: str,
        value: Any,
        *,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> None:
        """Validate and queue (or immediately persist) a setting value."""
        self._require_context(context)
        definition = self.get_definition(setting_id)
        self._require_scope(definition, scope, context)
        reason = validate_setting_value(definition, value)
        if reason is not None:
            raise ConfigurationValidationError(setting_id, reason)

        change = PendingChange(
            setting_id=setting_id,
            scope=scope,
            value=copy.deepcopy(value),
            application_policy=definition.application_policy,
        )
        if definition.application_policy is ApplicationPolicy.IMMEDIATE:
            self._validate_dependencies((definition,))
            self._persist_changes(context, (change,))
            self._drop_pending_change(context, setting_id, scope)
            self._publish_committed(context, (change,))
            return
        self._pending.setdefault(context, {})[(setting_id, scope)] = change

    def pending_changes(self, context: ConfigurationContext) -> tuple[PendingChange, ...]:
        """Return copies of all pending changes for ``context``."""
        self._require_context(context)
        entries = self._pending.get(context, {})
        changes = [
            PendingChange(
                setting_id=entry.setting_id,
                scope=entry.scope,
                value=copy.deepcopy(entry.value),
                application_policy=entry.application_policy,
                is_removal=entry.is_removal,
            )
            for entry in entries.values()
        ]
        changes.sort(key=lambda change: (change.setting_id, change.scope.value))
        return tuple(changes)

    def discard_pending(self, context: ConfigurationContext) -> None:
        """Drop all pending changes for ``context``, reverting previews."""
        self._require_context(context)
        self._pending.pop(context, None)

    def commit(self, context: ConfigurationContext) -> None:
        """Validate and atomically persist all pending changes for ``context``."""
        self._require_context(context)
        entries_map = self._pending.get(context)
        if not entries_map:
            return
        entries = tuple(
            entries_map[key]
            for key in sorted(entries_map, key=lambda item: (item[0], item[1].value))
        )

        definitions: list[SettingDefinition] = []
        for entry in entries:
            definition = self.get_definition(entry.setting_id)
            self._require_scope(definition, entry.scope, context)
            if not entry.is_removal:
                reason = validate_setting_value(definition, entry.value)
                if reason is not None:
                    raise ConfigurationValidationError(entry.setting_id, reason)
            definitions.append(definition)
        self._validate_dependencies(tuple(definitions))

        self._persist_changes(context, entries)
        self._pending.pop(context, None)
        self._publish_committed(context, entries)

    def restore_defaults(
        self,
        setting_ids: Iterable[str],
        *,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> None:
        """Remove persisted overrides for ``setting_ids`` at ``scope``.

        Non-``IMMEDIATE`` restorations remain pending until commit;
        ``IMMEDIATE`` restorations are persisted and published at once.
        Only the requested explicit scope is affected; lower scopes and
        schema defaults remain part of the normal resolution chain.
        """
        self._require_context(context)
        targets = self._restore_targets(setting_ids, scope, context)
        if not targets:
            return
        self._validate_dependencies(tuple(definition for _, definition in targets))
        persisted = self._restore_persisted(targets, scope, context)

        immediate_changes = tuple(
            PendingChange(
                setting_id=setting_id,
                scope=scope,
                value=None,
                application_policy=ApplicationPolicy.IMMEDIATE,
                is_removal=True,
            )
            for setting_id, definition in targets
            if definition.application_policy is ApplicationPolicy.IMMEDIATE
            and persisted[setting_id]
        )
        if immediate_changes:
            self._persist_changes(context, immediate_changes)
            for change in immediate_changes:
                self._drop_pending_change(context, change.setting_id, change.scope)
            self._publish_committed(context, immediate_changes)

        for setting_id, definition in targets:
            if definition.application_policy is ApplicationPolicy.IMMEDIATE:
                continue
            if persisted[setting_id]:
                pending = PendingChange(
                    setting_id=setting_id,
                    scope=scope,
                    value=None,
                    application_policy=definition.application_policy,
                    is_removal=True,
                )
                self._pending.setdefault(context, {})[(setting_id, scope)] = pending
            else:
                self._drop_pending_change(context, setting_id, scope)

    # ----- Internal helpers -------------------------------------------

    @staticmethod
    def _require_context(context: ConfigurationContext) -> None:
        if not isinstance(context, ConfigurationContext):
            raise InvalidConfigurationContext("context must be a ConfigurationContext")

    def _restore_targets(
        self,
        setting_ids: Iterable[str],
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> list[tuple[str, SettingDefinition]]:
        targets: list[tuple[str, SettingDefinition]] = []
        seen: set[str] = set()
        for setting_id in setting_ids:
            if setting_id in seen:
                continue
            seen.add(setting_id)
            definition = self.get_definition(setting_id)
            self._require_scope(definition, scope, context)
            targets.append((setting_id, definition))
        return targets

    def _restore_persisted(
        self,
        targets: list[tuple[str, SettingDefinition]],
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> dict[str, bool]:
        docs_by_owner: dict[str, ConfigurationDocument | None] = {}
        for _, definition in targets:
            owner_id = definition.owner_id
            if owner_id not in docs_by_owner:
                store = self._store_provider.store(scope, context)
                docs_by_owner[owner_id] = store.load(owner_id)
        persisted: dict[str, bool] = {}
        for setting_id, definition in targets:
            document = docs_by_owner[definition.owner_id]
            persisted[setting_id] = document is not None and setting_id in document.values
        return persisted

    def _candidate_scopes(
        self,
        definition: SettingDefinition,
        context: ConfigurationContext,
    ) -> tuple[ConfigurationScope, ...]:
        if definition.machine_local:
            return (ConfigurationScope.MACHINE,)
        scopes: list[ConfigurationScope] = []
        if (
            context.study_id is not None
            and context.project_id is not None
            and ConfigurationScope.STUDY in definition.allowed_scopes
        ):
            scopes.append(ConfigurationScope.STUDY)
        if (
            context.project_id is not None
            and ConfigurationScope.PROJECT in definition.allowed_scopes
        ):
            scopes.append(ConfigurationScope.PROJECT)
        if ConfigurationScope.APPLICATION in definition.allowed_scopes:
            scopes.append(ConfigurationScope.APPLICATION)
        return tuple(scopes)

    @staticmethod
    def _require_scope(
        definition: SettingDefinition,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> None:
        if not isinstance(scope, ConfigurationScope):
            raise InvalidConfigurationContext("scope must be a ConfigurationScope")
        if scope not in definition.allowed_scopes:
            raise UnsupportedScopeError(definition.id, scope)
        if scope is ConfigurationScope.PROJECT and context.project_id is None:
            raise InvalidConfigurationContext(
                f"project_id is required to access PROJECT setting {definition.id!r}"
            )
        if scope is ConfigurationScope.STUDY and (
            context.project_id is None or context.study_id is None
        ):
            raise InvalidConfigurationContext(
                f"project_id and study_id are required to access STUDY setting {definition.id!r}"
            )

    def _validate_dependencies(self, definitions: tuple[SettingDefinition, ...]) -> None:
        visited: set[str] = set()
        stack: list[str] = []

        def visit(definition: SettingDefinition) -> None:
            if definition.id in stack:
                cycle_start = stack.index(definition.id)
                cycle = " -> ".join([*stack[cycle_start:], definition.id])
                raise ConfigurationDependencyError(
                    f"cyclic configuration dependency: {cycle}",
                    setting_id=definition.id,
                )
            if definition.id in visited:
                return
            stack.append(definition.id)
            for dependency_id in definition.depends_on:
                if not self._registry.contains(dependency_id):
                    raise ConfigurationDependencyError(
                        f"setting {definition.id!r} depends on unknown setting {dependency_id!r}",
                        setting_id=definition.id,
                        dependency_id=dependency_id,
                    )
                visit(self._registry.get(dependency_id))
            stack.pop()
            visited.add(definition.id)

        for definition in definitions:
            visit(definition)

    def _drop_pending_change(
        self,
        context: ConfigurationContext,
        setting_id: str,
        scope: ConfigurationScope,
    ) -> None:
        entries = self._pending.get(context)
        if entries is None:
            return
        entries.pop((setting_id, scope), None)
        if not entries:
            self._pending.pop(context, None)

    def _persist_changes(
        self,
        context: ConfigurationContext,
        changes: tuple[PendingChange, ...],
    ) -> None:
        groups: dict[tuple[ConfigurationScope, str], list[PendingChange]] = {}
        for change in changes:
            definition = self.get_definition(change.setting_id)
            groups.setdefault((change.scope, definition.owner_id), []).append(change)

        stores: dict[tuple[ConfigurationScope, str], ConfigurationStore] = {}
        previous: dict[tuple[ConfigurationScope, str], ConfigurationDocument | None] = {}
        prepared: list[tuple[tuple[ConfigurationScope, str], ConfigurationDocument]] = []

        for group_key in sorted(groups, key=lambda item: (item[0].value, item[1])):
            scope, owner_id = group_key
            store = self._store_provider.store(scope, context)
            stores[group_key] = store
            previous_document = store.load(owner_id)
            previous[group_key] = previous_document
            if previous_document is not None:
                values = copy.deepcopy(dict(previous_document.values))
                schema_version = previous_document.schema_version
            else:
                values = {}
                schema_version = CURRENT_CONFIGURATION_SCHEMA_VERSION
            for change in groups[group_key]:
                if change.is_removal:
                    values.pop(change.setting_id, None)
                else:
                    values[change.setting_id] = copy.deepcopy(change.value)
            prepared.append(
                (
                    group_key,
                    ConfigurationDocument(
                        owner_id=owner_id,
                        schema_version=schema_version,
                        values=values,
                    ),
                )
            )

        saved: list[tuple[ConfigurationScope, str]] = []
        try:
            for group_key, document in prepared:
                stores[group_key].save(document)
                saved.append(group_key)
        except Exception as exc:
            rollback_failures = self._rollback(stores, previous, saved)
            if rollback_failures:
                raise ConfigurationRollbackError(
                    f"configuration commit failed and rollback was incomplete: {exc}"
                ) from exc
            if isinstance(exc, ConfigurationError):
                raise
            raise ConfigurationStoreError(f"configuration commit failed: {exc}") from exc

    @staticmethod
    def _rollback(
        stores: Mapping[tuple[ConfigurationScope, str], ConfigurationStore],
        previous: Mapping[tuple[ConfigurationScope, str], ConfigurationDocument | None],
        saved: list[tuple[ConfigurationScope, str]],
    ) -> bool:
        failed = False
        for group_key in reversed(saved):
            store = stores[group_key]
            previous_document = previous[group_key]
            try:
                if previous_document is None:
                    store.delete(group_key[1])
                else:
                    store.save(previous_document)
            except Exception:
                failed = True
                _logger.exception(
                    "failed to roll back configuration document owner=%s scope=%s",
                    group_key[1],
                    group_key[0].value,
                )
        return failed

    def _publish_committed(
        self,
        context: ConfigurationContext,
        changes: tuple[PendingChange, ...],
    ) -> None:
        committed_changes = tuple(
            CommittedChange(
                setting_id=change.setting_id,
                scope=change.scope,
                value=None if change.is_removal else copy.deepcopy(change.value),
                application_policy=change.application_policy,
                restored_default=change.is_removal,
            )
            for change in changes
        )
        self._event_publisher.publish(
            ConfigurationCommitted(context=context, changes=committed_changes)
        )
