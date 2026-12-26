"""Tests for ConfigurationContext validation."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from cranioz.application.configuration.context import ConfigurationContext
from cranioz.application.configuration.errors import InvalidConfigurationContext


def test_minimal_context_is_valid_and_hashable() -> None:
    context = ConfigurationContext(application_id="cranioz")
    assert context.application_id == "cranioz"
    assert context.project_id is None
    assert hash(context) == hash(ConfigurationContext(application_id="cranioz"))


def test_full_context_is_valid() -> None:
    context = ConfigurationContext(
        application_id="cranioz",
        project_id="project-1",
        study_id="study-1",
        module_id="professional",
        extension_id="extension-1",
    )
    assert context.study_id == "study-1"


def test_context_is_frozen() -> None:
    context = ConfigurationContext(application_id="cranioz")
    with pytest.raises(FrozenInstanceError):
        context.project_id = "other"  # type: ignore[misc]


@pytest.mark.parametrize("bad_application_id", ["", "   ", None, 1])
def test_context_rejects_invalid_application_id(bad_application_id: Any) -> None:
    with pytest.raises(InvalidConfigurationContext, match="application_id"):
        ConfigurationContext(application_id=bad_application_id)


@pytest.mark.parametrize("field_name", ["project_id", "study_id", "module_id", "extension_id"])
@pytest.mark.parametrize("bad_value", ["", "   ", 1])
def test_context_rejects_invalid_optional_identifier(field_name: str, bad_value: Any) -> None:
    kwargs: dict[str, Any] = {"application_id": "cranioz", field_name: bad_value}
    if field_name == "study_id":
        kwargs["project_id"] = "project-1"
    with pytest.raises(InvalidConfigurationContext, match=field_name):
        ConfigurationContext(**kwargs)


def test_study_id_requires_project_id() -> None:
    with pytest.raises(InvalidConfigurationContext, match="study_id requires project_id"):
        ConfigurationContext(application_id="cranioz", study_id="study-1")
