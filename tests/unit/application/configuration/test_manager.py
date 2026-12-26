"""Tests for ConfigurationManager behavior."""

from __future__ import annotations

from typing import Any

import pytest

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import (
    ConfigurationDependencyError,
    ConfigurationRollbackError,
    ConfigurationStorageError,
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
from cranioz.application.configuration.manager import ConfigurationManager, PendingChange
from cranioz.application.configuration.ports import ConfigurationDocument
from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
    SettingOwnerType,
)
from cranioz.infrastructure.configuration.in_memory_store import InMemoryConfigurationStore

APP = ConfigurationScope.APPLICATION
MACHINE = ConfigurationScope.MACHINE
PROJECT = ConfigurationScope.PROJECT
STUDY = ConfigurationScope.STUDY


class RecordingPublisher:
    def __init__(self) -> None:
        self.events: list[Any] = []

    def publish(self, event: Any) -> None:
        self.events.append(event)


class InMemoryStoreProvider:
    """In-memory provider keyed by scope and contextual identifiers."""

    def __init__(
        self, store_factory: type[InMemoryConfigurationStore] = InMemoryConfigurationStore
    ) -> None:
        self._factory = store_factory
        self.stores: dict[tuple[ConfigurationScope, str | None], InMemoryConfigurationStore] = {}
        self.store_calls: list[tuple[ConfigurationScope, ConfigurationContext]] = []

    def store(
        self,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> InMemoryConfigurationStore:
        self.store_calls.append((scope, context))
        if scope is PROJECT:
            if context.project_id is None:
                raise InvalidConfigurationContext("project_id is required")
            key: tuple[ConfigurationScope, str | None] = (scope, context.project_id)
        elif scope is STUDY:
            if context.project_id is None or context.study_id is None:
                raise InvalidConfigurationContext("project_id and study_id are required")
            key = (scope, f"{context.project_id}/{context.study_id}")
        elif scope in (APP, MACHINE):
            key = (scope, None)
        else:
            raise InvalidConfigurationContext(f"unsupported scope: {scope!r}")
        return self.stores.setdefault(key, self._factory())


class FailOnceStore(InMemoryConfigurationStore):
    def __init__(self) -> None:
        super().__init__()
        self.fail_owner_ids: set[str] = set()
        self.fail_on_save_calls: set[int] = set()
        self.save_calls = 0

    def save(self, document: ConfigurationDocument) -> None:
        self.save_calls += 1
        if document.owner_id in self.fail_owner_ids or self.save_calls in self.fail_on_save_calls:
            raise ConfigurationStorageError(
                f"injected failure for {document.owner_id!r}",
                owner_id=document.owner_id,
            )
        super().save(document)


def _definition(
    setting_id: str,
    *,
    owner_id: str = "cranioz.core",
    owner_type: SettingOwnerType = SettingOwnerType.CORE,
    data_type: SettingDataType = SettingDataType.STRING,
    default: Any = "default",
    scopes: frozenset[ConfigurationScope] = frozenset({APP}),
    policy: ApplicationPolicy = ApplicationPolicy.IMMEDIATE,
    validation: Any = None,
    machine_local: bool = False,
    depends_on: tuple[str, ...] = (),
) -> SettingDefinition:
    return SettingDefinition(
        id=setting_id,
        owner_id=owner_id,
        owner_type=owner_type,
        data_type=data_type,
        default=default,
        allowed_scopes=scopes,
        application_policy=policy,
        validation=validation,
        machine_local=machine_local,
        depends_on=depends_on,
    )


def _context(**overrides: str) -> ConfigurationContext:
    values: dict[str, Any] = {"application_id": "cranioz"}
    values.update(overrides)
    return ConfigurationContext(**values)


def _manager(
    definitions: tuple[SettingDefinition, ...] = (),
    *,
    provider: Any | None = None,
) -> tuple[ConfigurationManager, Any, RecordingPublisher]:
    actual_provider = provider if provider is not None else InMemoryStoreProvider()
    publisher = RecordingPublisher()
    manager = ConfigurationManager(
        store_provider=actual_provider,
        event_publisher=publisher,
    )
    for definition in definitions:
        manager.register_definition(definition)
    return manager, actual_provider, publisher


def _seed(
    provider: Any,
    scope: ConfigurationScope,
    context: ConfigurationContext,
    owner_id: str,
    values: dict[str, Any],
) -> None:
    store = provider.store(scope, context)
    document = store.load(owner_id)
    merged = dict(document.values) if document is not None else {}
    merged.update(values)
    store.save(
        ConfigurationDocument(
            owner_id=owner_id,
            schema_version=document.schema_version if document is not None else 1,
            values=merged,
        )
    )


# ----- Registration ------------------------------------------------------


def test_register_get_and_list_definitions() -> None:
    manager, _, _ = _manager()
    b = _definition("b.setting")
    a = _definition("a.setting")
    manager.register_definition(b)
    manager.register_definition(a)

    assert manager.get_definition("a.setting") is a
    assert [item.id for item in manager.list_definitions()] == ["a.setting", "b.setting"]
    assert manager.list_definitions("cranioz.core") == (a, b)
    assert manager.list_definitions("other") == ()


def test_register_definition_rejects_duplicates_and_non_definitions() -> None:
    manager, _, _ = _manager((_definition("a.setting"),))
    with pytest.raises(SettingDefinitionError, match="already registered"):
        manager.register_definition(_definition("a.setting"))
    with pytest.raises(SettingDefinitionError, match="SettingDefinition"):
        manager.register_definition("not a definition")  # type: ignore[arg-type]


def test_unknown_setting_operations_raise_typed_error() -> None:
    manager, _, _ = _manager()
    context = _context()
    with pytest.raises(UnknownSettingError):
        manager.get_definition("missing")
    with pytest.raises(UnknownSettingError):
        manager.resolve("missing", context=context)
    with pytest.raises(UnknownSettingError):
        manager.set_value("missing", "value", scope=APP, context=context)
    with pytest.raises(UnknownSettingError):
        manager.restore_defaults(["missing"], scope=APP, context=context)


# ----- Resolution --------------------------------------------------------


def test_resolves_schema_default_without_writing_store() -> None:
    definition = _definition("app.name", default="CranioZ")
    manager, provider, _ = _manager((definition,))
    context = _context()

    resolved = manager.resolve("app.name", context=context)

    assert resolved.value == "CranioZ"
    assert resolved.source_scope is None
    assert resolved.application_policy is definition.application_policy
    assert resolved.machine_local is False
    assert manager.get("app.name", context=context) == "CranioZ"
    assert provider.store(APP, context).load("cranioz.core") is None


def test_resolved_default_is_a_defensive_copy() -> None:
    definition = _definition(
        "list.setting",
        data_type=SettingDataType.STRING_LIST,
        default=["a"],
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, _, _ = _manager((definition,))
    context = _context()

    first = manager.get("list.setting", context=context)
    first.append("mutated")

    assert manager.get("list.setting", context=context) == ["a"]


def test_resolution_precedence_study_project_application_default() -> None:
    definition = _definition(
        "tiered.setting",
        default="default",
        scopes=frozenset({APP, PROJECT, STUDY}),
    )
    manager, provider, _ = _manager((definition,))
    app_context = _context()
    project_context = _context(project_id="project-1")
    study_context = _context(project_id="project-1", study_id="study-1")

    assert manager.get("tiered.setting", context=app_context) == "default"

    _seed(provider, APP, app_context, "cranioz.core", {"tiered.setting": "application"})
    assert manager.get("tiered.setting", context=app_context) == "application"
    assert manager.get("tiered.setting", context=project_context) == "application"
    assert manager.get("tiered.setting", context=study_context) == "application"

    _seed(provider, PROJECT, project_context, "cranioz.core", {"tiered.setting": "project"})
    assert manager.resolve("tiered.setting", context=project_context).source_scope is PROJECT
    assert manager.get("tiered.setting", context=study_context) == "project"

    _seed(provider, STUDY, study_context, "cranioz.core", {"tiered.setting": "study"})
    resolved = manager.resolve("tiered.setting", context=study_context)
    assert resolved.value == "study"
    assert resolved.source_scope is STUDY


def test_resolution_does_not_leak_between_projects_or_skip_missing_context() -> None:
    definition = _definition(
        "project.setting",
        default="default",
        scopes=frozenset({PROJECT}),
    )
    manager, provider, _ = _manager((definition,))
    project_one = _context(project_id="project-1")
    project_two = _context(project_id="project-2")
    _seed(provider, PROJECT, project_one, "cranioz.core", {"project.setting": "one"})

    assert manager.get("project.setting", context=project_one) == "one"
    assert manager.get("project.setting", context=project_two) == "default"
    assert manager.get("project.setting", context=_context()) == "default"


def test_resolution_ignores_scopes_not_allowed_by_definition() -> None:
    definition = _definition("app.only", default="default", scopes=frozenset({APP}))
    manager, provider, _ = _manager((definition,))
    project_context = _context(project_id="project-1")
    _seed(provider, PROJECT, project_context, "cranioz.core", {"app.only": "project"})

    assert manager.get("app.only", context=project_context) == "default"


def test_resolution_validates_persisted_value() -> None:
    definition = _definition("app.count", data_type=SettingDataType.INTEGER, default=1)
    manager, provider, _ = _manager((definition,))
    context = _context()
    _seed(provider, APP, context, "cranioz.core", {"app.count": "not-an-integer"})

    with pytest.raises(ConfigurationValidationError, match="invalid persisted value"):
        manager.resolve("app.count", context=context)


def test_resolution_raises_validation_error_for_invalid_persisted_custom_value() -> None:
    definition = _definition(
        "app.mode",
        default="dark",
        validation=lambda value: None if value in {"dark", "light"} else "unsupported mode",
    )
    manager, provider, _ = _manager((definition,))
    context = _context()
    _seed(provider, APP, context, "cranioz.core", {"app.mode": "purple"})

    with pytest.raises(ConfigurationValidationError, match="unsupported mode"):
        manager.resolve("app.mode", context=context)


def test_machine_local_resolution_uses_only_machine_scope() -> None:
    definition = _definition(
        "appearance.theme_mode",
        default="dark",
        scopes=frozenset({MACHINE}),
        machine_local=True,
        policy=ApplicationPolicy.PREVIEW,
    )
    manager, provider, _ = _manager((definition,))
    machine_context = _context()
    project_context = _context(project_id="project-1", study_id="study-1")
    _seed(provider, MACHINE, machine_context, "cranioz.core", {"appearance.theme_mode": "light"})
    provider.store_calls.clear()

    resolved = manager.resolve("appearance.theme_mode", context=project_context)
    assert resolved.value == "light"
    assert resolved.source_scope is MACHINE
    assert resolved.machine_local is True
    assert [scope for scope, _ in provider.store_calls] == [MACHINE]


def test_machine_local_rejects_writes_to_other_scopes() -> None:
    definition = _definition(
        "appearance.theme_mode",
        default="dark",
        scopes=frozenset({MACHINE}),
        machine_local=True,
        policy=ApplicationPolicy.PREVIEW,
    )
    manager, _, _ = _manager((definition,))
    context = _context(project_id="project-1", study_id="study-1")

    for scope in (APP, PROJECT, STUDY):
        with pytest.raises(UnsupportedScopeError):
            manager.set_value("appearance.theme_mode", "light", scope=scope, context=context)
        with pytest.raises(UnsupportedScopeError):
            manager.restore_defaults(["appearance.theme_mode"], scope=scope, context=context)


# ----- Scope and context enforcement -----------------------------------


@pytest.mark.parametrize("bad_context", [None, "context", 42])
def test_operations_reject_non_context(bad_context: Any) -> None:
    definition = _definition("app.setting")
    manager, _, _ = _manager((definition,))

    with pytest.raises(InvalidConfigurationContext, match="context"):
        manager.resolve("app.setting", context=bad_context)
    with pytest.raises(InvalidConfigurationContext, match="context"):
        manager.set_value("app.setting", "value", scope=APP, context=bad_context)
    with pytest.raises(InvalidConfigurationContext, match="context"):
        manager.commit(bad_context)
    with pytest.raises(InvalidConfigurationContext, match="context"):
        manager.pending_changes(bad_context)
    with pytest.raises(InvalidConfigurationContext, match="context"):
        manager.discard_pending(bad_context)


def test_set_value_rejects_unsupported_scope() -> None:
    definition = _definition("app.setting", scopes=frozenset({APP}))
    manager, _, _ = _manager((definition,))
    context = _context(project_id="project-1", study_id="study-1")

    for scope in (PROJECT, STUDY, MACHINE):
        with pytest.raises(UnsupportedScopeError):
            manager.set_value("app.setting", "value", scope=scope, context=context)


def test_set_value_requires_context_for_project_and_study_scopes() -> None:
    definition = _definition(
        "tiered.setting",
        scopes=frozenset({APP, PROJECT, STUDY}),
    )
    manager, _, _ = _manager((definition,))

    with pytest.raises(InvalidConfigurationContext, match="project_id"):
        manager.set_value(
            "tiered.setting",
            "value",
            scope=PROJECT,
            context=_context(),
        )
    with pytest.raises(InvalidConfigurationContext, match="project_id and study_id"):
        manager.set_value(
            "tiered.setting",
            "value",
            scope=STUDY,
            context=_context(project_id="project-1"),
        )


def test_set_value_rejects_invalid_scope_type() -> None:
    definition = _definition("app.setting")
    manager, _, _ = _manager((definition,))
    with pytest.raises(InvalidConfigurationContext, match="scope"):
        manager.set_value("app.setting", "value", scope="application", context=_context())  # type: ignore[arg-type]


def test_set_value_rejects_invalid_value_without_side_effects() -> None:
    definition = _definition(
        "app.count",
        data_type=SettingDataType.INTEGER,
        default=1,
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()

    with pytest.raises(ConfigurationValidationError, match="expected integer"):
        manager.set_value("app.count", "two", scope=APP, context=context)
    with pytest.raises(ConfigurationValidationError, match="expected integer"):
        manager.set_value("app.count", True, scope=APP, context=context)

    assert manager.pending_changes(context) == ()
    assert provider.store(APP, context).load("cranioz.core") is None
    assert publisher.events == []


# ----- Application policies --------------------------------------------


def test_immediate_policy_persists_and_publishes_immediately() -> None:
    definition = _definition("app.setting", policy=ApplicationPolicy.IMMEDIATE)
    manager, provider, publisher = _manager((definition,))
    context = _context()

    manager.set_value("app.setting", "changed", scope=APP, context=context)

    document = provider.store(APP, context).load("cranioz.core")
    assert document is not None
    assert document.values == {"app.setting": "changed"}
    assert manager.pending_changes(context) == ()
    assert manager.get("app.setting", context=context) == "changed"
    assert publisher.events == [
        ConfigurationCommitted(
            context=context,
            changes=(
                CommittedChange(
                    setting_id="app.setting",
                    scope=APP,
                    value="changed",
                    application_policy=ApplicationPolicy.IMMEDIATE,
                    restored_default=False,
                ),
            ),
        )
    ]


def test_deferred_and_restart_policies_wait_for_commit() -> None:
    deferred = _definition("deferred.setting", policy=ApplicationPolicy.DEFERRED)
    restart = _definition(
        "restart.setting",
        owner_id="other.owner",
        policy=ApplicationPolicy.RESTART_REQUIRED,
        default="old",
    )
    manager, provider, publisher = _manager((deferred, restart))
    context = _context()

    manager.set_value("deferred.setting", "new", scope=APP, context=context)
    manager.set_value("restart.setting", "new", scope=APP, context=context)

    assert manager.get("deferred.setting", context=context) == "default"
    assert manager.get("restart.setting", context=context) == "old"
    assert provider.store(APP, context).load("cranioz.core") is None
    assert provider.store(APP, context).load("other.owner") is None
    assert publisher.events == []

    pending = manager.pending_changes(context)
    assert [(entry.setting_id, entry.value) for entry in pending] == [
        ("deferred.setting", "new"),
        ("restart.setting", "new"),
    ]

    manager.commit(context)

    assert manager.get("deferred.setting", context=context) == "new"
    assert manager.get("restart.setting", context=context) == "new"
    assert manager.pending_changes(context) == ()
    assert len(publisher.events) == 1
    event = publisher.events[0]
    assert event.context == context
    assert [
        (change.setting_id, change.value, change.application_policy) for change in event.changes
    ] == [
        ("deferred.setting", "new", ApplicationPolicy.DEFERRED),
        ("restart.setting", "new", ApplicationPolicy.RESTART_REQUIRED),
    ]


def test_preview_policy_is_visible_temporarily_and_reverts_on_discard() -> None:
    definition = _definition("theme", default="dark", policy=ApplicationPolicy.PREVIEW)
    manager, provider, publisher = _manager((definition,))
    context = _context()

    manager.set_value("theme", "light", scope=APP, context=context)

    resolved = manager.resolve("theme", context=context)
    assert resolved.value == "light"
    assert resolved.source_scope == APP
    assert provider.store(APP, context).load("cranioz.core") is None
    assert publisher.events == []

    manager.discard_pending(context)

    assert manager.resolve("theme", context=context).value == "dark"
    assert manager.pending_changes(context) == ()
    assert provider.store(APP, context).load("cranioz.core") is None
    assert publisher.events == []


def test_preview_policy_persists_on_commit() -> None:
    definition = _definition("theme", default="dark", policy=ApplicationPolicy.PREVIEW)
    manager, provider, publisher = _manager((definition,))
    context = _context()
    manager.set_value("theme", "light", scope=APP, context=context)

    manager.commit(context)

    document = provider.store(APP, context).load("cranioz.core")
    assert document is not None
    assert document.values == {"theme": "light"}
    assert manager.resolve("theme", context=context).source_scope == APP
    assert len(publisher.events) == 1
    assert publisher.events[0].changes[0].application_policy is ApplicationPolicy.PREVIEW


def test_pending_is_isolated_per_explicit_context() -> None:
    definition = _definition(
        "tiered.setting",
        policy=ApplicationPolicy.DEFERRED,
        scopes=frozenset({APP, PROJECT}),
    )
    manager, provider, publisher = _manager((definition,))
    app_context = _context()
    project_one = _context(project_id="project-1")
    project_two = _context(project_id="project-2")

    manager.set_value("tiered.setting", "app-value", scope=APP, context=app_context)
    manager.set_value("tiered.setting", "one-value", scope=PROJECT, context=project_one)
    manager.set_value("tiered.setting", "two-value", scope=PROJECT, context=project_two)

    assert len(manager.pending_changes(app_context)) == 1
    assert manager.pending_changes(project_two)[-1].value == "two-value"

    manager.discard_pending(project_one)
    assert manager.pending_changes(project_one) == ()
    assert len(manager.pending_changes(project_two)) == 1
    assert len(manager.pending_changes(app_context)) == 1

    manager.commit(project_two)
    assert manager.get("tiered.setting", context=project_two) == "two-value"
    assert manager.get("tiered.setting", context=project_one) == "default"
    assert manager.pending_changes(project_two) == ()
    assert len(manager.pending_changes(app_context)) == 1
    assert provider.store(APP, app_context).load("cranioz.core") is None
    assert len(publisher.events) == 1


def test_pending_changes_return_defensive_copies() -> None:
    definition = _definition(
        "list.setting",
        data_type=SettingDataType.STRING_LIST,
        default=[],
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, _, _ = _manager((definition,))
    context = _context()
    manager.set_value("list.setting", ["a"], scope=APP, context=context)

    pending = manager.pending_changes(context)
    assert isinstance(pending[0], PendingChange)
    pending[0].value.append("mutated")

    assert manager.pending_changes(context)[0].value == ["a"]
    manager.commit(context)
    assert manager.get("list.setting", context=context) == ["a"]


# ----- Dependencies and validation at commit ---------------------------


def test_commit_fails_atomically_when_dependency_is_unknown() -> None:
    definition = _definition(
        "dependent.setting",
        policy=ApplicationPolicy.DEFERRED,
        depends_on=("missing.dependency",),
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()
    manager.set_value("dependent.setting", "value", scope=APP, context=context)

    with pytest.raises(ConfigurationDependencyError, match="unknown setting") as exc_info:
        manager.commit(context)

    assert exc_info.value.setting_id == "dependent.setting"
    assert exc_info.value.dependency_id == "missing.dependency"
    assert provider.store(APP, context).load("cranioz.core") is None
    assert manager.pending_changes(context) != ()
    assert publisher.events == []


def test_commit_rejects_dependency_cycle_without_persisting() -> None:
    first = _definition(
        "first.setting",
        policy=ApplicationPolicy.DEFERRED,
        depends_on=("second.setting",),
    )
    second = _definition(
        "second.setting",
        policy=ApplicationPolicy.DEFERRED,
        depends_on=("first.setting",),
    )
    manager, provider, publisher = _manager((first, second))
    context = _context()
    manager.set_value("first.setting", "one", scope=APP, context=context)
    manager.set_value("second.setting", "two", scope=APP, context=context)

    with pytest.raises(ConfigurationDependencyError, match="cyclic"):
        manager.commit(context)

    assert provider.store(APP, context).load("cranioz.core") is None
    assert len(manager.pending_changes(context)) == 2
    assert publisher.events == []


def test_immediate_policy_validates_dependencies_before_writing() -> None:
    definition = _definition(
        "dependent.setting",
        policy=ApplicationPolicy.IMMEDIATE,
        depends_on=("missing.dependency",),
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()

    with pytest.raises(ConfigurationDependencyError, match="unknown setting"):
        manager.set_value("dependent.setting", "value", scope=APP, context=context)

    assert provider.store(APP, context).load("cranioz.core") is None
    assert manager.pending_changes(context) == ()
    assert publisher.events == []


def test_immediate_policy_accepts_registered_dependency() -> None:
    dependency = _definition("dependency.setting", default="dep")
    dependent = _definition(
        "dependent.setting",
        default="dependent",
        policy=ApplicationPolicy.IMMEDIATE,
        depends_on=("dependency.setting",),
    )
    manager, provider, publisher = _manager((dependency, dependent))
    context = _context()

    manager.set_value("dependent.setting", "value", scope=APP, context=context)

    assert manager.get("dependent.setting", context=context) == "value"
    assert len(publisher.events) == 1
    assert provider.store(APP, context).load("cranioz.core") is not None


def test_commit_validates_all_pending_values_before_writing() -> None:
    definition = _definition(
        "app.count",
        data_type=SettingDataType.INTEGER,
        default=1,
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()
    manager.set_value("app.count", 2, scope=APP, context=context)
    pending = manager._pending[context]
    pending[("app.count", APP)] = PendingChange(
        setting_id="app.count",
        scope=APP,
        value="corrupted-pending",
        application_policy=ApplicationPolicy.DEFERRED,
    )

    with pytest.raises(ConfigurationValidationError, match="expected integer"):
        manager.commit(context)

    assert provider.store(APP, context).load("cranioz.core") is None
    assert publisher.events == []


def test_commit_with_no_pending_changes_is_noop() -> None:
    manager, _, publisher = _manager((_definition("app.setting"),))
    context = _context()

    manager.commit(context)
    manager.discard_pending(context)

    assert publisher.events == []


# ----- Atomic commit and rollback --------------------------------------


def test_commit_is_atomic_across_owner_documents_and_rolls_back_failure() -> None:
    provider = InMemoryStoreProvider(store_factory=FailOnceStore)
    first = _definition(
        "a.setting",
        owner_id="a.owner",
        default="a-old",
        policy=ApplicationPolicy.DEFERRED,
    )
    second = _definition(
        "b.setting",
        owner_id="b.owner",
        default="b-old",
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, _, publisher = _manager((first, second), provider=provider)
    context = _context()
    store = provider.store(APP, context)
    assert isinstance(store, FailOnceStore)
    _seed(provider, APP, context, "a.owner", {"a.setting": "a-old"})
    _seed(provider, APP, context, "b.owner", {"b.setting": "b-old"})
    b_before = store.load("b.owner")
    manager.set_value("a.setting", "a-new", scope=APP, context=context)
    manager.set_value("b.setting", "b-new", scope=APP, context=context)

    store.fail_owner_ids.add("b.owner")
    with pytest.raises(ConfigurationStorageError, match="injected failure"):
        manager.commit(context)

    a_after_failure = store.load("a.owner")
    assert a_after_failure is not None
    assert a_after_failure.values == {"a.setting": "a-old"}
    assert store.load("b.owner") == b_before
    assert len(manager.pending_changes(context)) == 2
    assert publisher.events == []
    assert manager.get("a.setting", context=context) == "a-old"
    assert manager.get("b.setting", context=context) == "b-old"

    store.fail_owner_ids.clear()
    manager.commit(context)
    assert manager.get("a.setting", context=context) == "a-new"
    assert manager.get("b.setting", context=context) == "b-new"
    assert len(publisher.events) == 1
    assert [change.setting_id for change in publisher.events[0].changes] == [
        "a.setting",
        "b.setting",
    ]


def test_rollback_deletes_documents_newly_created_by_failed_commit() -> None:
    provider = InMemoryStoreProvider(store_factory=FailOnceStore)
    first = _definition(
        "a.setting",
        owner_id="a.owner",
        policy=ApplicationPolicy.DEFERRED,
    )
    second = _definition(
        "b.setting",
        owner_id="b.owner",
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, _, publisher = _manager((first, second), provider=provider)
    context = _context()
    store = provider.store(APP, context)
    assert isinstance(store, FailOnceStore)
    manager.set_value("a.setting", "a-new", scope=APP, context=context)
    manager.set_value("b.setting", "b-new", scope=APP, context=context)

    store.fail_owner_ids.add("b.owner")
    with pytest.raises(ConfigurationStorageError):
        manager.commit(context)

    assert store.load("a.owner") is None
    assert store.load("b.owner") is None
    assert publisher.events == []


def test_rollback_failure_raises_rollback_error() -> None:
    provider = InMemoryStoreProvider(store_factory=FailOnceStore)
    first = _definition(
        "a.setting",
        owner_id="a.owner",
        policy=ApplicationPolicy.DEFERRED,
    )
    second = _definition(
        "b.setting",
        owner_id="b.owner",
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, _, publisher = _manager((first, second), provider=provider)
    context = _context()
    store = provider.store(APP, context)
    assert isinstance(store, FailOnceStore)
    _seed(provider, APP, context, "a.owner", {"a.setting": "old"})
    manager.set_value("a.setting", "new", scope=APP, context=context)
    manager.set_value("b.setting", "new", scope=APP, context=context)

    store.save_calls = 0
    # Call 1: save a.owner succeeds. Call 2: save b.owner fails.
    # Call 3: rollback of a.owner fails as well.
    store.fail_on_save_calls = {2, 3}
    with pytest.raises(ConfigurationRollbackError, match="rollback was incomplete"):
        manager.commit(context)

    assert len(manager.pending_changes(context)) == 2
    assert publisher.events == []


def test_failed_immediate_persistence_has_no_pending_or_event() -> None:
    provider = InMemoryStoreProvider(store_factory=FailOnceStore)
    definition = _definition("app.setting", policy=ApplicationPolicy.IMMEDIATE)
    manager, _, publisher = _manager((definition,), provider=provider)
    context = _context()
    store = provider.store(APP, context)
    assert isinstance(store, FailOnceStore)
    store.fail_owner_ids.add("cranioz.core")

    with pytest.raises(ConfigurationStorageError):
        manager.set_value("app.setting", "new", scope=APP, context=context)

    assert manager.pending_changes(context) == ()
    assert manager.get("app.setting", context=context) == "default"
    assert publisher.events == []


# ----- Restore defaults ------------------------------------------------


def test_restore_defaults_preview_is_pending_and_discard_reverts() -> None:
    definition = _definition(
        "theme",
        default="dark",
        policy=ApplicationPolicy.PREVIEW,
        scopes=frozenset({APP}),
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()
    _seed(provider, APP, context, "cranioz.core", {"theme": "light"})

    manager.restore_defaults(["theme"], scope=APP, context=context)

    assert manager.resolve("theme", context=context).value == "dark"
    assert manager.resolve("theme", context=context).source_scope is None
    assert manager.pending_changes(context)[0].is_removal is True
    assert publisher.events == []
    document = provider.store(APP, context).load("cranioz.core")
    assert document is not None
    assert document.values == {"theme": "light"}

    manager.discard_pending(context)

    assert manager.resolve("theme", context=context).value == "light"
    assert manager.pending_changes(context) == ()
    assert publisher.events == []


def test_restore_defaults_preview_persists_removal_on_commit() -> None:
    definition = _definition(
        "theme",
        default="dark",
        policy=ApplicationPolicy.PREVIEW,
        scopes=frozenset({APP}),
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()
    _seed(
        provider,
        APP,
        context,
        "cranioz.core",
        {"theme": "light", "unrelated": "keep"},
    )

    manager.restore_defaults(["theme"], scope=APP, context=context)
    manager.commit(context)

    document = provider.store(APP, context).load("cranioz.core")
    assert document is not None
    assert document.values == {"unrelated": "keep"}
    assert manager.resolve("theme", context=context).value == "dark"
    assert len(publisher.events) == 1
    event = publisher.events[0]
    assert event.changes == (
        CommittedChange(
            setting_id="theme",
            scope=APP,
            value=None,
            application_policy=ApplicationPolicy.PREVIEW,
            restored_default=True,
        ),
    )


def test_restore_defaults_deferred_is_not_visible_until_commit() -> None:
    definition = _definition(
        "deferred.setting",
        default="default",
        policy=ApplicationPolicy.DEFERRED,
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()
    _seed(provider, APP, context, "cranioz.core", {"deferred.setting": "persisted"})

    manager.restore_defaults(["deferred.setting"], scope=APP, context=context)

    assert manager.get("deferred.setting", context=context) == "persisted"
    assert manager.pending_changes(context)[0].is_removal is True
    assert (
        provider.store(APP, context).load("cranioz.core").values["deferred.setting"] == "persisted"
    )  # type: ignore[union-attr]
    assert publisher.events == []

    manager.commit(context)

    assert manager.get("deferred.setting", context=context) == "default"
    assert provider.store(APP, context).load("cranioz.core").values == {}  # type: ignore[union-attr]
    assert publisher.events[0].changes[0].restored_default is True


def test_restore_defaults_immediate_persists_and_publishes_now() -> None:
    definition = _definition(
        "immediate.setting",
        default="default",
        policy=ApplicationPolicy.IMMEDIATE,
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()
    _seed(
        provider,
        APP,
        context,
        "cranioz.core",
        {"immediate.setting": "persisted", "other.setting": "keep"},
    )

    manager.restore_defaults(["immediate.setting"], scope=APP, context=context)

    document = provider.store(APP, context).load("cranioz.core")
    assert document is not None
    assert document.values == {"other.setting": "keep"}
    assert manager.get("immediate.setting", context=context) == "default"
    assert manager.pending_changes(context) == ()
    assert publisher.events == [
        ConfigurationCommitted(
            context=context,
            changes=(
                CommittedChange(
                    setting_id="immediate.setting",
                    scope=APP,
                    value=None,
                    application_policy=ApplicationPolicy.IMMEDIATE,
                    restored_default=True,
                ),
            ),
        )
    ]


def test_restore_defaults_only_removes_override_at_explicit_scope() -> None:
    definition = _definition(
        "tiered.setting",
        default="default",
        policy=ApplicationPolicy.IMMEDIATE,
        scopes=frozenset({APP, PROJECT}),
    )
    manager, provider, publisher = _manager((definition,))
    app_context = _context()
    project_context = _context(project_id="project-1")
    _seed(provider, APP, app_context, "cranioz.core", {"tiered.setting": "application"})
    _seed(provider, PROJECT, project_context, "cranioz.core", {"tiered.setting": "project"})
    assert manager.get("tiered.setting", context=project_context) == "project"

    manager.restore_defaults(["tiered.setting"], scope=PROJECT, context=project_context)

    assert manager.get("tiered.setting", context=project_context) == "application"
    app_document = provider.store(APP, app_context).load("cranioz.core")
    assert app_document is not None
    assert app_document.values == {"tiered.setting": "application"}
    assert len(publisher.events) == 1
    assert publisher.events[0].changes[0].scope is PROJECT

    manager.restore_defaults(["tiered.setting"], scope=APP, context=app_context)
    assert manager.get("tiered.setting", context=project_context) == "default"
    assert len(publisher.events) == 2


def test_restore_defaults_without_override_is_noop() -> None:
    immediate = _definition(
        "immediate.setting",
        policy=ApplicationPolicy.IMMEDIATE,
    )
    preview = _definition(
        "preview.setting",
        policy=ApplicationPolicy.PREVIEW,
    )
    manager, provider, publisher = _manager((immediate, preview))
    context = _context()

    manager.restore_defaults(
        ["immediate.setting", "preview.setting"],
        scope=APP,
        context=context,
    )

    assert manager.pending_changes(context) == ()
    assert provider.store(APP, context).load("cranioz.core") is None
    assert publisher.events == []


def test_restore_defaults_deduplicates_ids_and_groups_immediate_events() -> None:
    first = _definition("a.setting", owner_id="cranioz.core")
    second = _definition("b.setting", owner_id="cranioz.core")
    manager, provider, publisher = _manager((first, second))
    context = _context()
    _seed(
        provider,
        APP,
        context,
        "cranioz.core",
        {"a.setting": "one", "b.setting": "two"},
    )

    manager.restore_defaults(
        ["a.setting", "a.setting", "b.setting"],
        scope=APP,
        context=context,
    )

    assert provider.store(APP, context).load("cranioz.core").values == {}  # type: ignore[union-attr]
    assert len(publisher.events) == 1
    assert [change.setting_id for change in publisher.events[0].changes] == [
        "a.setting",
        "b.setting",
    ]


def test_pending_restore_can_be_replaced_by_new_value_before_commit() -> None:
    definition = _definition(
        "preview.setting",
        default="default",
        policy=ApplicationPolicy.PREVIEW,
    )
    manager, provider, publisher = _manager((definition,))
    context = _context()
    _seed(provider, APP, context, "cranioz.core", {"preview.setting": "persisted"})
    manager.restore_defaults(["preview.setting"], scope=APP, context=context)

    manager.set_value("preview.setting", "new", scope=APP, context=context)

    assert manager.get("preview.setting", context=context) == "new"
    pending = manager.pending_changes(context)
    assert len(pending) == 1
    assert pending[0].is_removal is False
    assert pending[0].value == "new"
    manager.commit(context)
    document = provider.store(APP, context).load("cranioz.core")
    assert document is not None
    assert document.values == {"preview.setting": "new"}
    assert publisher.events[0].changes[0].restored_default is False


def test_discard_pending_on_context_without_pending_is_noop() -> None:
    manager, _, publisher = _manager((_definition("app.setting"),))
    manager.discard_pending(_context())
    assert publisher.events == []
