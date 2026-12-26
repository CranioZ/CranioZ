"""Presentation settings owned by the Professional Editor."""

from __future__ import annotations

import logging
from typing import Any

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationManager,
    ConfigurationRollbackError,
    ConfigurationStoreError,
    ConfigurationValidationError,
)
from cranioz.config.schema import ConfigurationScope
from cranioz.settings.preferences import (
    PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID,
    PROFESSIONAL_LAST_SECTION_SETTING_ID,
    PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID,
    PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID,
)

DEFAULT_SECTION = "professional"

_logger = logging.getLogger(__name__)


class ProfessionalEditorSettings:
    """Typed access to the ``professional.*`` presentation namespace."""

    def __init__(
        self,
        *,
        configuration_manager: ConfigurationManager,
        configuration_context: ConfigurationContext,
    ) -> None:
        self._manager = configuration_manager
        self._context = configuration_context

    def last_section(self) -> str:
        value = self._read(PROFESSIONAL_LAST_SECTION_SETTING_ID, DEFAULT_SECTION)
        return value if isinstance(value, str) and value else DEFAULT_SECTION

    def set_last_section(self, section: str) -> None:
        if not section:
            raise ValueError("section must not be empty")
        self._write(PROFESSIONAL_LAST_SECTION_SETTING_ID, section)

    def navigation_order(self) -> tuple[str, ...]:
        value = self._read(PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID, [])
        return self._string_tuple(value)

    def set_navigation_order(self, section_ids: tuple[str, ...]) -> None:
        self._write(PROFESSIONAL_NAVIGATION_ORDER_SETTING_ID, list(section_ids))

    def collapsed_sections(self) -> tuple[str, ...]:
        value = self._read(PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID, [])
        return self._string_tuple(value)

    def set_collapsed_sections(self, section_ids: tuple[str, ...]) -> None:
        self._write(PROFESSIONAL_COLLAPSED_SECTIONS_SETTING_ID, list(section_ids))

    def visible_sections(self) -> tuple[str, ...]:
        value = self._read(PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID, [])
        return self._string_tuple(value)

    def set_visible_sections(self, section_ids: tuple[str, ...]) -> None:
        self._write(PROFESSIONAL_VISIBLE_SECTIONS_SETTING_ID, list(section_ids))

    # ----- Internal ---------------------------------------------------

    def _read(self, setting_id: str, default: Any) -> Any:
        try:
            return self._manager.get(setting_id, context=self._context)
        except (ConfigurationValidationError, ConfigurationStoreError) as exc:
            _logger.warning(
                "cannot read persisted setting %r (%s); using default %r",
                setting_id,
                exc,
                default,
            )
            return default

    def _write(self, setting_id: str, value: Any) -> None:
        try:
            self._manager.set_value(
                setting_id,
                value,
                scope=ConfigurationScope.APPLICATION,
                context=self._context,
            )
        except (ConfigurationStoreError, ConfigurationRollbackError) as exc:
            _logger.warning("cannot persist setting %r (%s)", setting_id, exc)

    @staticmethod
    def _string_tuple(value: object) -> tuple[str, ...]:
        if not isinstance(value, list):
            return ()
        return tuple(item for item in value if isinstance(item, str) and item)
