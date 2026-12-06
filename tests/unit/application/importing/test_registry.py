"""Tests for ImportRegistry."""

import logging

import pytest

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    SourceStructure,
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
from cranioz.application.importing.registry import ImportRegistry


class _StubHandler:
    def process(self, request, progress, cancel_token):  # noqa: ANN001
        raise NotImplementedError


def _sub(**overrides: object) -> ImportSubcategoryDefinition:
    base: dict[str, object] = {
        "id": SubcategoryId("arches"),
        "label": "Arches",
        "enabled": False,
        "handler": HandlerId("stl_mesh"),
        "geometric_type": GeometricType.MESH,
        "accepted_formats": ("stl",),
        "source_structure": SourceStructure.FILE,
    }
    base.update(overrides)
    return ImportSubcategoryDefinition(**base)  # type: ignore[arg-type]


def _cat(cat_id: str, *subs: ImportSubcategoryDefinition) -> ImportCategoryDefinition:
    return ImportCategoryDefinition(id=CategoryId(cat_id), label=cat_id, subcategories=tuple(subs))


def test_categories_omits_unavailable() -> None:
    reg = ImportRegistry(
        categories=(
            _cat(
                "a",
                _sub(id=SubcategoryId("x"), handler=HandlerId("h"), enabled=True),
                _sub(id=SubcategoryId("disabled"), handler=HandlerId("h"), enabled=False),
            ),
        ),
        handlers={HandlerId("h"): _StubHandler()},
    )
    assert [c.id for c in reg.categories()] == ["a"]


def test_categories_omits_category_with_no_available_subcategory() -> None:
    reg = ImportRegistry(
        categories=(
            _cat(
                "a",
                _sub(id=SubcategoryId("x"), handler=HandlerId("h"), enabled=False),
            ),
        ),
        handlers={HandlerId("h"): _StubHandler()},
    )
    assert reg.categories() == ()


def test_missing_handler_logs_and_omits(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        reg = ImportRegistry(
            categories=(
                _cat(
                    "a",
                    _sub(id=SubcategoryId("x"), handler=HandlerId("missing"), enabled=True),
                ),
            ),
            handlers={},
        )
    assert reg.categories() == ()
    assert any("not registered" in r.message for r in caplog.records)


def test_duplicate_category_raises() -> None:
    with pytest.raises(ImportDefinitionError):
        ImportRegistry(
            categories=(
                _cat("a", _sub(id=SubcategoryId("x"), handler=HandlerId("h"))),
                _cat("a", _sub(id=SubcategoryId("y"), handler=HandlerId("h"))),
            ),
            handlers={HandlerId("h"): _StubHandler()},
        )


def test_definition_lookup() -> None:
    reg = ImportRegistry(
        categories=(_cat("a", _sub(id=SubcategoryId("x"), handler=HandlerId("h"))),),
        handlers={HandlerId("h"): _StubHandler()},
    )
    assert reg.definition(CategoryId("a"), SubcategoryId("x")).id == "x"


def test_definition_unknown_category_raises() -> None:
    reg = ImportRegistry(categories=(), handlers={})
    with pytest.raises(ImportDefinitionError):
        reg.definition(CategoryId("a"), SubcategoryId("x"))


def test_handler_for_returns_registered() -> None:
    h = _StubHandler()
    reg = ImportRegistry(
        categories=(_cat("a", _sub(id=SubcategoryId("x"), handler=HandlerId("h"), enabled=True)),),
        handlers={HandlerId("h"): h},
    )
    assert reg.handler_for(CategoryId("a"), SubcategoryId("x")) is h


def test_handler_for_missing_raises() -> None:
    reg = ImportRegistry(
        categories=(_cat("a", _sub(id=SubcategoryId("x"), handler=HandlerId("h"), enabled=False)),),
        handlers={},
    )
    with pytest.raises(ImportHandlerUnavailable):
        reg.handler_for(CategoryId("a"), SubcategoryId("x"))
