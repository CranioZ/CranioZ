"""Bootstrap tests for the configuration subsystem and legacy migration hook."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cranioz.__main__ import (
    _APPLICATION_CONFIGURATION_ID,
    _build_configuration_subsystem,
    _migrate_legacy_user_settings,
)
from cranioz.application.event_bus import EventBus
from cranioz.application.events import EventBusAdapter
from cranioz.config.schema import ConfigurationScope, PathsConfig
from cranioz.infrastructure.app.app_path_resolver import AppPathResolver
from cranioz.settings.preferences import (
    THEME_MODE_SETTING_ID,
    builtin_setting_definitions,
)


def _resolver(tmp_path: Path) -> AppPathResolver:
    resolver = AppPathResolver()
    resolver.initialize(
        PathsConfig(
            project_root=str(tmp_path / "projects"),
            flows_root=str(tmp_path / "flows"),
            cache_root=str(tmp_path / "cache"),
            settings_root=str(tmp_path / "settings"),
            professional_root=str(tmp_path / "professional"),
        )
    )
    return resolver


def test_build_configuration_subsystem_registers_definitions_and_provider(
    tmp_path: Path,
) -> None:
    resolver = _resolver(tmp_path)
    manager, context = _build_configuration_subsystem(
        resolver,
        EventBusAdapter(EventBus()),
    )

    assert context.application_id == _APPLICATION_CONFIGURATION_ID
    assert {definition.id for definition in manager.list_definitions()} == {
        definition.id for definition in builtin_setting_definitions()
    }

    manager.set_value(
        "professional.ui.last_section",
        "budgets",
        scope=ConfigurationScope.APPLICATION,
        context=context,
    )
    manager.set_value(
        THEME_MODE_SETTING_ID,
        "light",
        scope=ConfigurationScope.MACHINE,
        context=context,
    )
    manager.commit(context)

    assert (resolver.settings_root / "application" / "professional.json").is_file()
    assert (resolver.settings_root / "machine" / "cranioz.core.json").is_file()


def test_migrate_legacy_user_settings_runs_before_theme_consumption(
    tmp_path: Path,
) -> None:
    resolver = _resolver(tmp_path)
    manager, context = _build_configuration_subsystem(
        resolver,
        EventBusAdapter(EventBus()),
    )
    legacy_path = resolver.user_settings_path()
    legacy_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "appearance": {"theme_mode": "light"},
                "professional": {"ui.last_section": "schedule"},
            }
        ),
        encoding="utf-8",
    )

    _migrate_legacy_user_settings(resolver, manager, context)

    assert not legacy_path.exists()
    assert (resolver.settings_root / "settings.json.migrated").exists()
    theme = manager.resolve(THEME_MODE_SETTING_ID, context=context)
    assert theme.value == "light"
    assert theme.source_scope is ConfigurationScope.MACHINE
    assert manager.get("professional.ui.last_section", context=context) == "schedule"


def test_migrate_legacy_user_settings_does_not_break_startup_on_unexpected_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    resolver = _resolver(tmp_path)
    manager, context = _build_configuration_subsystem(
        resolver,
        EventBusAdapter(EventBus()),
    )
    legacy_path = resolver.user_settings_path()
    legacy_path.write_text("{}", encoding="utf-8")

    def _raise(**_kwargs: object) -> bool:
        raise RuntimeError("unexpected migration failure")

    monkeypatch.setattr("cranioz.__main__.migrate_legacy_settings", _raise)

    _migrate_legacy_user_settings(resolver, manager, context)

    assert legacy_path.exists()
