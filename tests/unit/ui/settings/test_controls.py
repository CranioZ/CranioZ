"""Unit tests for reusable settings controls and badges."""

from __future__ import annotations

from typing import Any

import pytest
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
)

from cranioz.config.schema import (
    ApplicationPolicy,
    ConfigurationScope,
    SettingDataType,
    SettingDefinition,
    SettingOwnerType,
)
from cranioz.ui.settings import (
    BooleanSettingEditor,
    FloatSettingEditor,
    IntegerSettingEditor,
    SettingField,
    StringListSettingEditor,
    StringSettingEditor,
    create_setting_editor,
    policy_label,
    scope_label,
)
from cranioz.ui.settings.descriptors import SettingsItemDescriptor


def _definition(
    data_type: SettingDataType,
    default: Any,
    *,
    policy: ApplicationPolicy = ApplicationPolicy.DEFERRED,
    machine_local: bool = False,
) -> SettingDefinition:
    scopes = (
        frozenset({ConfigurationScope.MACHINE})
        if machine_local
        else frozenset({ConfigurationScope.APPLICATION})
    )
    return SettingDefinition(
        id="test.setting",
        owner_id="test.owner",
        owner_type=SettingOwnerType.CORE,
        data_type=data_type,
        default=default,
        allowed_scopes=scopes,
        application_policy=policy,
        machine_local=machine_local,
    )


def _descriptor(
    *,
    choices: tuple[str, ...] = (),
    minimum: float | None = None,
    maximum: float | None = None,
    decimals: int | None = None,
) -> SettingsItemDescriptor:
    return SettingsItemDescriptor(
        setting_id="test.setting",
        title_key="",
        title="Test Setting",
        description_key="",
        description="A test setting.",
        choices=choices,
        minimum=minimum,
        maximum=maximum,
        decimals=decimals,
    )


def test_create_setting_editor_maps_each_data_type(qtbot) -> None:
    cases = (
        (SettingDataType.STRING, "text", StringSettingEditor),
        (SettingDataType.INTEGER, 3, IntegerSettingEditor),
        (SettingDataType.FLOAT, 1.5, FloatSettingEditor),
        (SettingDataType.BOOLEAN, True, BooleanSettingEditor),
        (SettingDataType.STRING_LIST, ["a"], StringListSettingEditor),
    )
    for data_type, default, expected in cases:
        editor = create_setting_editor(
            _definition(data_type, default),
            _descriptor(),
        )
        qtbot.addWidget(editor)
        assert isinstance(editor, expected)
        editor.set_value(default)
        assert editor.value() == default


def test_string_editor_with_choices_uses_combo_and_emits(qtbot) -> None:
    editor = StringSettingEditor(
        _descriptor(choices=("dark", "light")),
    )
    qtbot.addWidget(editor)
    editor.set_value("light")
    assert editor.value() == "light"
    combo = editor.findChild(QComboBox)
    assert combo is not None
    assert combo.currentText() == "Light"
    assert combo.itemData(0) == "dark"

    emitted: list[object] = []
    editor.value_changed.connect(emitted.append)
    editor.set_value("dark")
    assert emitted == []
    combo.setCurrentIndex(1)
    assert emitted == ["light"]


def test_string_editor_without_choices_uses_line_edit(qtbot) -> None:
    editor = StringSettingEditor(_descriptor())
    qtbot.addWidget(editor)
    assert editor.findChild(QComboBox) is None
    assert editor.findChild(QLineEdit) is not None


def test_numeric_editors_enforce_descriptor_bounds(qtbot) -> None:
    integer = IntegerSettingEditor(_descriptor(minimum=1, maximum=8))
    qtbot.addWidget(integer)
    integer.set_value(99)
    assert integer.value() == 8
    spin = integer.findChild(QSpinBox)
    assert spin is not None
    assert spin.minimum() == 1

    floating = FloatSettingEditor(_descriptor(minimum=0.0, maximum=2.5, decimals=2))
    qtbot.addWidget(floating)
    floating.set_value(-1.0)
    assert floating.value() == 0.0
    double_spin = floating.findChild(QDoubleSpinBox)
    assert double_spin is not None
    assert double_spin.decimals() == 2


def test_boolean_editor_round_trip_and_label(qtbot) -> None:
    editor = BooleanSettingEditor()
    qtbot.addWidget(editor)
    checkbox = editor.findChild(QCheckBox)
    assert checkbox is not None
    assert checkbox.text() == "Enabled"
    editor.set_value(False)
    assert editor.value() is False
    emitted: list[object] = []
    editor.value_changed.connect(emitted.append)
    checkbox.setChecked(True)
    assert emitted == [True]


def test_string_list_editor_round_trip_and_emits(qtbot) -> None:
    editor = StringListSettingEditor()
    qtbot.addWidget(editor)
    editor.set_value(["one", "two"])
    assert editor.value() == ["one", "two"]
    emitted: list[object] = []
    editor.value_changed.connect(emitted.append)
    text_edit = editor.findChild(QPlainTextEdit)
    assert text_edit is not None
    editor.set_value(["three"])
    assert emitted == []
    assert editor.value() == ["three"]
    text_edit.setPlainText("four\nfive")
    assert emitted == [["four", "five"]]


def test_field_sets_dirty_and_error_state(qtbot) -> None:
    definition = _definition(
        SettingDataType.STRING,
        "dark",
        policy=ApplicationPolicy.PREVIEW,
        machine_local=True,
    )
    field = SettingField(
        definition,
        _descriptor(choices=("dark", "light")),
        "dark",
        scope=ConfigurationScope.MACHINE,
        dirty=False,
    )
    qtbot.addWidget(field)
    assert field.setting_id == "test.setting"
    assert field.scope is ConfigurationScope.MACHINE
    assert field.is_dirty is False
    assert field.has_error() is False
    assert field.value() == "dark"

    field.set_dirty(True)
    assert field.is_dirty is True

    field.set_error("invalid value")
    assert field.has_error() is True
    assert field.error_text == "invalid value"
    field.clear_error()
    assert field.has_error() is False


def test_badges_are_localized() -> None:
    assert scope_label(ConfigurationScope.MACHINE, machine_local=True) == "Machine-local"
    assert scope_label(ConfigurationScope.APPLICATION, machine_local=False) == "Application"
    assert policy_label(ApplicationPolicy.PREVIEW) == "Preview"
    assert policy_label(ApplicationPolicy.DEFERRED) == "Deferred"
    assert policy_label(ApplicationPolicy.RESTART_REQUIRED) == "Requires restart"
    assert policy_label(ApplicationPolicy.IMMEDIATE) == "Applies immediately"


@pytest.mark.parametrize("choice", ["dark", "light", "system"])
def test_theme_choices_are_localized(qtbot, choice: str) -> None:
    editor = StringSettingEditor(_descriptor(choices=("dark", "light", "system")))
    qtbot.addWidget(editor)
    combo = editor.findChild(QComboBox)
    assert combo is not None
    index = combo.findData(choice)
    assert index >= 0
    assert combo.itemText(index) == choice.capitalize()
