"""Load import definitions from TOML files.

Production uses importlib.resources to read the packaged categories.
Tests inject a base_path pointing at a tmp_path directory.

The loader returns categories in file-name order for deterministic
iteration. Schema validation is applied to every loaded category.
"""

from __future__ import annotations

import tomllib
from importlib import resources
from pathlib import Path

from cranioz.application.importing.contracts import (
    CategoryId,
    GeometricType,
    HandlerId,
    ImportOrigin,
    SourceStructure,
    SubcategoryId,
)
from cranioz.application.importing.definitions.model import (
    ImportCategoryDefinition,
    ImportSubcategoryDefinition,
)
from cranioz.application.importing.definitions.schema import (
    validate_category_definition,
)
from cranioz.application.importing.errors import ImportDefinitionError

_CATEGORIES_PACKAGE = "cranioz.application.importing.definitions.categories"


def load_categories(
    *,
    base_path: Path | None = None,
) -> tuple[ImportCategoryDefinition, ...]:
    """Load all category definitions.

    If base_path is None, reads the packaged categories via
    importlib.resources. Otherwise, reads .toml files from base_path.
    """
    if base_path is not None:
        return _load_from_directory(base_path)
    return _load_from_package()


def _load_from_package() -> tuple[ImportCategoryDefinition, ...]:
    try:
        package = resources.files(_CATEGORIES_PACKAGE)
    except (ModuleNotFoundError, TypeError) as exc:
        raise ImportDefinitionError(f"cannot locate packaged categories: {exc}") from exc

    categories: list[ImportCategoryDefinition] = []
    for entry in sorted(package.iterdir(), key=lambda p: p.name):
        if not entry.is_file() or not entry.name.endswith(".toml"):
            continue
        data = _load_toml(entry.read_text(encoding="utf-8"), source=entry.name)
        categories.append(_parse_category(data, source=entry.name))
    return tuple(categories)


def _load_from_directory(base_path: Path) -> tuple[ImportCategoryDefinition, ...]:
    if not base_path.exists() or not base_path.is_dir():
        raise ImportDefinitionError(f"categories directory not found: {base_path}")
    categories: list[ImportCategoryDefinition] = []
    for entry in sorted(base_path.glob("*.toml")):
        if not entry.is_file():
            continue
        data = _load_toml(entry.read_text(encoding="utf-8"), source=entry.name)
        categories.append(_parse_category(data, source=entry.name))
    return tuple(categories)


def _load_toml(raw_text: str, *, source: str) -> dict[str, object]:
    try:
        return tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as exc:
        raise ImportDefinitionError(f"invalid TOML in {source}: {exc}") from exc


def _parse_default_tags(raw: dict[str, object], *, source: str) -> tuple[str, ...]:
    """Parse optional ``default_tags`` from a subcategory table.

    Absence yields ``()``. Non-list values or non-string items raise
    ``ImportDefinitionError``.
    """
    raw_default_tags = raw.get("default_tags")
    if raw_default_tags is None:
        return ()
    if not isinstance(raw_default_tags, list) or not all(
        isinstance(t, str) for t in raw_default_tags
    ):
        raise ImportDefinitionError(f"'default_tags' must be a list of strings in {source}")
    return tuple(raw_default_tags)


def _parse_category(
    data: dict[str, object],
    *,
    source: str,
) -> ImportCategoryDefinition:
    try:
        category_id = CategoryId(str(data["id"]))
        label = str(data["label"])
    except KeyError as exc:
        raise ImportDefinitionError(f"missing required key {exc.args[0]!r} in {source}") from exc

    raw_subs = data.get("subcategory", [])
    if not isinstance(raw_subs, list):
        raise ImportDefinitionError(f"'subcategory' must be an array of tables in {source}")

    subcategories = tuple(_parse_subcategory(raw, source=source) for raw in raw_subs)

    try:
        category = ImportCategoryDefinition(
            id=category_id,
            label=label,
            subcategories=subcategories,
        )
    except ValueError as exc:
        raise ImportDefinitionError(f"invalid category definition in {source}: {exc}") from exc

    validate_category_definition(category)
    return category


def _parse_subcategory(
    raw: object,
    *,
    source: str,
) -> ImportSubcategoryDefinition:
    if not isinstance(raw, dict):
        raise ImportDefinitionError(f"each subcategory must be a table in {source}")
    try:
        sub_id = SubcategoryId(str(raw["id"]))
        label = str(raw["label"])
        enabled = bool(raw["enabled"])
        handler = HandlerId(str(raw["handler"]))
        geometric_type = GeometricType(str(raw["geometric_type"]))
        raw_formats = raw["accepted_formats"]
        if not isinstance(raw_formats, list) or not all(isinstance(f, str) for f in raw_formats):
            raise ImportDefinitionError(f"'accepted_formats' must be a list of strings in {source}")
        accepted_formats = tuple(raw_formats)
        source_structure = SourceStructure(str(raw["source_structure"]))
    except KeyError as exc:
        raise ImportDefinitionError(
            f"missing required subcategory key {exc.args[0]!r} in {source}"
        ) from exc
    except ValueError as exc:
        raise ImportDefinitionError(f"invalid subcategory value in {source}: {exc}") from exc

    raw_source_types = raw.get("source_types", ())
    if not isinstance(raw_source_types, (list, tuple)) or not all(
        isinstance(t, str) for t in raw_source_types
    ):
        raise ImportDefinitionError(f"'source_types' must be a list of strings in {source}")
    source_types = tuple(raw_source_types)

    raw_origins = raw.get("origins", None)
    if raw_origins is not None:
        if not isinstance(raw_origins, list) or not all(isinstance(o, str) for o in raw_origins):
            raise ImportDefinitionError(f"'origins' must be a list of strings in {source}")
        origins = tuple(ImportOrigin(o) for o in raw_origins)
    else:
        origins = None

    default_tags = _parse_default_tags(raw, source=source)

    try:
        return ImportSubcategoryDefinition(
            id=sub_id,
            label=label,
            enabled=enabled,
            handler=handler,
            geometric_type=geometric_type,
            accepted_formats=accepted_formats,
            source_structure=source_structure,
            source_types=source_types,
            origins=origins,
            default_tags=default_tags,
        )
    except ValueError as exc:
        raise ImportDefinitionError(f"invalid subcategory definition in {source}: {exc}") from exc
    except TypeError as exc:
        raise ImportDefinitionError(f"invalid subcategory definition in {source}: {exc}") from exc
