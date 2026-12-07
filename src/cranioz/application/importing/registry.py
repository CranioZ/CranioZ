"""ImportRegistry — resolves categories, subcategories, and handlers.

The registry exposes only subcategories that are both enabled and
backed by a registered handler. Missing handlers for enabled
subcategories are logged as developer warnings and the subcategory is
omitted.

The registry is a pure in-memory structure. It does not read files;
the loader does that and passes the categories in.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping

from cranioz.application.importing.contracts import (
    CategoryId,
    HandlerId,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.errors import (
    ImportDefinitionError,
    ImportHandlerUnavailable,
)
from cranioz.application.importing.handler import ImportHandler

_logger = logging.getLogger(__name__)


class ImportRegistry:
    """Read-only registry of import definitions and handlers."""

    def __init__(
        self,
        categories: tuple[ImportCategoryDefinition, ...],
        handlers: Mapping[HandlerId, ImportHandler],
    ) -> None:
        self._categories = categories
        self._handlers = dict(handlers)
        self._validate_and_index()
        _logger.info(
            "Import registry ready: categories=%d available_subcategories=%d",
            len(self._by_category),
            sum(len(subcategories) for subcategories in self._available.values()),
        )

    def _validate_and_index(self) -> None:
        self._by_category: dict[str, ImportCategoryDefinition] = {}
        self._available: dict[str, tuple[ImportSubcategoryDefinition, ...]] = {}
        for category in self._categories:
            if category.id in self._by_category:
                raise ImportDefinitionError(f"duplicate category id {category.id!r}")
            self._by_category[category.id] = category
            available: list[ImportSubcategoryDefinition] = []
            for sub in category.subcategories:
                if not sub.enabled:
                    continue
                if sub.handler not in self._handlers:
                    _logger.warning(
                        "import subcategory %s.%s enabled but handler %r "
                        "is not registered; omitting",
                        category.id,
                        sub.id,
                        sub.handler,
                    )
                    continue
                available.append(sub)
            if available:
                self._available[category.id] = tuple(available)

    def categories(self) -> tuple[ImportCategoryDefinition, ...]:
        """Return categories that have at least one available subcategory."""
        return tuple(self._by_category[cid] for cid in self._by_category if cid in self._available)

    def available_subcategories(
        self, category: CategoryId
    ) -> tuple[ImportSubcategoryDefinition, ...]:
        """Return available subcategories for a category (may be empty)."""
        return self._available.get(category, ())

    def definition(
        self, category: CategoryId, subcategory: SubcategoryId
    ) -> ImportSubcategoryDefinition:
        """Return the definition for a category/subcategory pair."""
        cat = self._by_category.get(category)
        if cat is None:
            raise ImportDefinitionError(f"unknown category {category!r}")
        for sub in cat.subcategories:
            if sub.id == subcategory:
                return sub
        raise ImportDefinitionError(f"unknown subcategory {subcategory!r} in category {category!r}")

    def handler_for(self, category: CategoryId, subcategory: SubcategoryId) -> ImportHandler:
        """Return the handler for a category/subcategory pair."""
        definition = self.definition(category, subcategory)
        handler = self._handlers.get(definition.handler)
        if handler is None:
            raise ImportHandlerUnavailable(
                f"no handler registered for {category}.{subcategory} "
                f"(handler id {definition.handler!r})"
            )
        return handler
