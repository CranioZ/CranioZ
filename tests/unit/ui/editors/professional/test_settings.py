"""Tests for the Professional Editor presentation settings."""

from __future__ import annotations

import logging
from typing import Any

import pytest
from tests.conftest import make_configuration_manager

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationDocument,
    ConfigurationManager,
    ConfigurationStorageError,
    ConfigurationStore,
    ConfigurationValidationError,
)
from cranioz.config.migration import CURRENT_CONFIGURATION_SCHEMA_VERSION
from cranioz.config.schema import ConfigurationScope
from cranioz.editors.builtin.professional.settings import (
    DEFAULT_SECTION,
    ProfessionalEditorSettings,
)
from cranioz.settings.preferences import (
    PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID,
    PROFESSIONAL_LAST_SECTION_SETTING_ID,
    PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID,
    PROFESSIONAL_OWNER_ID,
    PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID,
    builtin_setting_definitions,
)


def _make_settings() -> tuple[
    ProfessionalEditorSettings,
    ConfigurationManager,
    ConfigurationContext,
    Any,
]:
    manager, context, provider = make_configuration_manager()
    settings = ProfessionalEditorSettings(
        configuration_manager=manager,
        configuration_context=context,
    )
    return settings, manager, context, provider


def test_defaults_come_from_registered_definitions() -> None:
    settings, _, _, _ = _make_settings()

    assert settings.last_section() == DEFAULT_SECTION
    assert settings.navigation_order() == ()
    assert settings.collapsed_sections() == ()
    assert settings.visible_sections() == ()


def test_setters_persist_immediately_in_application_scope() -> None:
    settings, manager, context, _ = _make_settings()

    settings.set_last_section("budgets")
    settings.set_navigation_order(("identification", "address"))
    settings.set_collapsed_sections(("address",))
    settings.set_visible_sections(("identification", "budgets"))

    assert manager.get(PROFESSIONAL_LAST_SECTION_SETTING_ID, context=context) == "budgets"
    assert manager.get(PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID, context=context) == [
        "identification",
        "address",
    ]
    assert manager.get(PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID, context=context) == [
        "address",
    ]
    assert manager.get(PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID, context=context) == [
        "identification",
        "budgets",
    ]
    assert manager.pending_changes(context) == ()
    assert settings.last_section() == "budgets"
    assert settings.navigation_order() == ("identification", "address")
    assert settings.collapsed_sections() == ("address",)
    assert settings.visible_sections() == ("identification", "budgets")


def test_empty_section_is_rejected_before_persisting() -> None:
    settings, manager, context, _ = _make_settings()

    with pytest.raises(ValueError, match="section must not be empty"):
        settings.set_last_section("")

    assert (
        manager.resolve(PROFESSIONAL_LAST_SECTION_SETTING_ID, context=context).source_scope is None
    )


def test_invalid_list_item_is_rejected_by_definition_validation() -> None:
    settings, manager, context, _ = _make_settings()

    with pytest.raises(ConfigurationValidationError):
        settings.set_navigation_order(("identification", ""))

    assert (
        manager.resolve(PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID, context=context).source_scope
        is None
    )


def test_invalid_persisted_value_falls_back_to_default(
    caplog: pytest.LogCaptureFixture,
) -> None:
    settings, _, context, provider = _make_settings()
    store = provider.store(ConfigurationScope.APPLICATION, context)
    store.save(
        ConfigurationDocument(
            owner_id=PROFESSIONAL_OWNER_ID,
            schema_version=CURRENT_CONFIGURATION_SCHEMA_VERSION,
            values={PROFESSIONAL_LAST_SECTION_SETTING_ID: "   "},
        )
    )

    with caplog.at_level("WARNING", logger="cranioz.editors.builtin.professional.settings"):
        section = settings.last_section()

    assert section == DEFAULT_SECTION
    assert "cannot read persisted setting" in caplog.text


class _FailingStore:
    def load(self, owner_id: str) -> ConfigurationDocument | None:
        raise ConfigurationStorageError("injected load failure", owner_id=owner_id)

    def save(self, document: ConfigurationDocument) -> None:
        raise ConfigurationStorageError(
            "injected save failure",
            owner_id=document.owner_id,
        )

    def delete(self, owner_id: str) -> None:
        raise ConfigurationStorageError("injected delete failure", owner_id=owner_id)


class _FailingProvider:
    def store(
        self,
        scope: ConfigurationScope,
        context: ConfigurationContext,
    ) -> ConfigurationStore:
        del scope, context
        return _FailingStore()


class _NoopPublisher:
    def publish(self, event: object) -> None:
        del event


def test_storage_failures_are_logged_without_breaking_interaction(
    caplog: pytest.LogCaptureFixture,
) -> None:
    manager = ConfigurationManager(
        store_provider=_FailingProvider(),
        event_publisher=_NoopPublisher(),
    )
    for definition in builtin_setting_definitions():
        manager.register_definition(definition)
    settings = ProfessionalEditorSettings(
        configuration_manager=manager,
        configuration_context=ConfigurationContext(application_id="cranioz"),
    )

    with caplog.at_level(logging.WARNING, logger="cranioz.editors.builtin.professional.settings"):
        assert settings.last_section() == DEFAULT_SECTION
        settings.set_last_section("budgets")

    assert "cannot read persisted setting" in caplog.text
    assert "cannot persist setting" in caplog.text
