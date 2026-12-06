"""Tests for the import error taxonomy."""

import builtins

import pytest

from cranioz.application.importing import errors


@pytest.mark.parametrize(
    "name",
    [
        "ImportDefinitionError",
        "ImportHandlerUnavailable",
        "ImportSourceNotFound",
        "ImportSourceError",
        "UnsupportedImportFormat",
        "ImportGeometryError",
        "ImportCompatibilityError",
        "ImportClassificationError",
        "ImportIntegrationError",
        "ImportCancelled",
        "ImportStorageError",
    ],
)
def test_error_is_subclass_of_base(name: str) -> None:
    cls = getattr(errors, name)
    assert issubclass(cls, errors.ImportOperationError)


def test_base_is_not_builtin_import_error() -> None:
    assert not issubclass(errors.ImportOperationError, ImportError)


def test_no_name_collides_with_builtin() -> None:
    for name in dir(errors):
        if name.startswith("_"):
            continue
        assert not hasattr(builtins, name) or name == "ImportOperationError"
