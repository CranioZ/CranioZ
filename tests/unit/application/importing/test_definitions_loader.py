"""Tests for the import definitions loader."""

from pathlib import Path

import pytest

from cranioz.application.importing.definitions.loader import load_categories
from cranioz.application.importing.errors import ImportDefinitionError


def _write(tmp_path: Path, name: str, content: str) -> Path:
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return p


VALID = """
id = "scans"
label = "Scans"

[[subcategory]]
id = "arches"
label = "Arches"
enabled = false
handler = "stl_mesh"
geometric_type = "mesh"
accepted_formats = ["stl"]
source_structure = "file"
source_types = ["file"]
"""


def test_loads_valid_directory(tmp_path: Path) -> None:
    _write(tmp_path, "scans.toml", VALID)
    cats = load_categories(base_path=tmp_path)
    assert len(cats) == 1
    assert cats[0].id == "scans"
    assert cats[0].subcategories[0].id == "arches"


def test_invalid_toml_raises_with_file_name(tmp_path: Path) -> None:
    _write(tmp_path, "bad.toml", "not = [valid")
    with pytest.raises(ImportDefinitionError, match=r"bad\.toml"):
        load_categories(base_path=tmp_path)


def test_missing_required_key_raises(tmp_path: Path) -> None:
    _write(tmp_path, "bad.toml", 'id = "x"\n')
    with pytest.raises(ImportDefinitionError, match=r"bad\.toml"):
        load_categories(base_path=tmp_path)


def test_non_directory_base_raises(tmp_path: Path) -> None:
    f = tmp_path / "not_a_dir"
    f.write_text("")
    with pytest.raises(ImportDefinitionError):
        load_categories(base_path=f)


def test_missing_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(ImportDefinitionError):
        load_categories(base_path=tmp_path / "missing")


def test_packaged_categories_load() -> None:
    cats = load_categories()
    ids = {c.id for c in cats}
    assert "scans" in ids
    assert "volume" in ids


VALID_WITH_TAGS = """
id = "scans"
label = "Scans"

[[subcategory]]
id = "arches"
label = "Arches"
enabled = false
handler = "stl_mesh"
geometric_type = "mesh"
accepted_formats = ["stl"]
source_structure = "file"
source_types = ["file"]
default_tags = ["scan", "arch"]
"""


def test_loads_default_tags(tmp_path: Path) -> None:
    _write(tmp_path, "scans.toml", VALID_WITH_TAGS)
    cats = load_categories(base_path=tmp_path)
    sub = cats[0].subcategories[0]
    assert sub.default_tags == ("scan", "arch")


def test_default_tags_absent_yields_empty(tmp_path: Path) -> None:
    _write(tmp_path, "scans.toml", VALID)
    cats = load_categories(base_path=tmp_path)
    sub = cats[0].subcategories[0]
    assert sub.default_tags == ()


def _write_bad_tags(tmp_path: Path, default_tags_value: str) -> None:
    _write(
        tmp_path,
        "bad.toml",
        "\n".join(
            [
                'id = "x"',
                'label = "X"',
                "",
                "[[subcategory]]",
                'id = "s"',
                'label = "S"',
                "enabled = false",
                'handler = "h"',
                'geometric_type = "mesh"',
                'accepted_formats = ["stl"]',
                'source_structure = "file"',
                f"default_tags = {default_tags_value}",
                "",
            ]
        ),
    )


def test_default_tags_invalid_type_raises(tmp_path: Path) -> None:
    _write_bad_tags(tmp_path, "42")
    with pytest.raises(ImportDefinitionError, match=r"bad\.toml"):
        load_categories(base_path=tmp_path)


def test_default_tags_non_string_items_raise(tmp_path: Path) -> None:
    _write_bad_tags(tmp_path, '["a", 1, "b"]')
    with pytest.raises(ImportDefinitionError, match=r"bad\.toml"):
        load_categories(base_path=tmp_path)
