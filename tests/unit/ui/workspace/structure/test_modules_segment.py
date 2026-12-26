"""Tests for ModulesSegment (Phase 2, §10.10)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from tests.conftest import make_icon_provider, make_theme_service

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.workspace.structure.modules_segment import ModulesSegment


@pytest.fixture
def segment(qtbot) -> ModulesSegment:
    """A ModulesSegment with a dark-theme IconProvider, registered with qtbot."""
    theme_service = make_theme_service(ThemeMode.DARK)
    icon_provider: IconProvider = make_icon_provider(theme_service)
    widget = ModulesSegment(icon_provider)
    qtbot.addWidget(widget)
    return widget


@pytest.mark.qt
def test_is_transparent_content_layer(segment: ModulesSegment) -> None:
    assert segment.property("class") == "top-overlay-content"


@pytest.mark.qt
def test_starts_empty(segment: ModulesSegment) -> None:
    assert segment.module_ids() == ()
    assert segment.selected_module_id() is None


@pytest.mark.qt
def test_add_button_emits_signal(qtbot, segment: ModulesSegment) -> None:
    with qtbot.waitSignal(segment.add_module_requested, timeout=1000):
        segment._add_button.click()  # noqa: SLF001


@pytest.mark.qt
def test_set_modules_populates(segment: ModulesSegment) -> None:
    segment.set_modules((("tomography", "Tomography"), ("osteotomy", "Osteotomy")))

    assert segment.module_ids() == ("tomography", "osteotomy")


@pytest.mark.qt
def test_set_modules_replaces_existing(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"), ("b", "B")))
    segment.set_modules((("c", "C"),))

    assert segment.module_ids() == ("c",)


@pytest.mark.qt
def test_clicking_module_emits_signal(qtbot, segment: ModulesSegment) -> None:
    segment.set_modules((("tomography", "Tomography"),))

    with qtbot.waitSignal(segment.module_selected, timeout=1000) as blocker:
        segment._module_buttons["tomography"].click()  # noqa: SLF001

    assert blocker.args[0] == "tomography"
    assert segment.selected_module_id() == "tomography"


@pytest.mark.qt
def test_clicking_selected_module_deselects(segment: ModulesSegment) -> None:
    segment.set_modules((("tomography", "Tomography"),))

    # First click: select.
    segment._module_buttons["tomography"].click()  # noqa: SLF001
    assert segment.selected_module_id() == "tomography"

    # Second click: deselect.
    segment._module_buttons["tomography"].click()  # noqa: SLF001
    assert segment.selected_module_id() is None


@pytest.mark.qt
def test_set_selected_marks_button(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"), ("b", "B")))

    segment.set_selected("b")

    assert segment.selected_module_id() == "b"
    assert segment._module_buttons["b"].isChecked() is True  # noqa: SLF001
    assert segment._module_buttons["a"].isChecked() is False  # noqa: SLF001


@pytest.mark.qt
def test_set_selected_none_clears(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"),))
    segment.set_selected("a")

    segment.set_selected(None)

    assert segment.selected_module_id() is None
    assert segment._module_buttons["a"].isChecked() is False  # noqa: SLF001


@pytest.mark.qt
def test_set_selected_unknown_raises(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"),))

    with pytest.raises(KeyError, match="unknown module_id"):
        segment.set_selected("unknown")


@pytest.mark.qt
def test_set_modules_preserves_selection_when_present(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"), ("b", "B")))
    segment.set_selected("b")

    segment.set_modules((("a", "A"), ("b", "B"), ("c", "C")))

    assert segment.selected_module_id() == "b"


@pytest.mark.qt
def test_set_modules_clears_selection_when_absent(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"), ("b", "B")))
    segment.set_selected("b")

    segment.set_modules((("a", "A"),))

    assert segment.selected_module_id() is None


@pytest.mark.qt
def test_only_one_module_selected_at_a_time(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"), ("b", "B")))

    segment.set_selected("a")
    segment.set_selected("b")

    assert segment.selected_module_id() == "b"
    assert segment._module_buttons["a"].isChecked() is False  # noqa: SLF001
    assert segment._module_buttons["b"].isChecked() is True  # noqa: SLF001


@pytest.mark.qt
def test_unavailable_module_is_disabled(segment: ModulesSegment) -> None:
    segment.set_modules(
        (("a", "A"), ("b", "B")),
        unavailable_ids=frozenset({"b"}),
    )

    assert segment.available_module_ids() == ("a",)
    assert segment._module_buttons["a"].isEnabled() is True  # noqa: SLF001
    assert segment._module_buttons["b"].isEnabled() is False  # noqa: SLF001


@pytest.mark.qt
def test_unavailable_module_cannot_be_selected(segment: ModulesSegment) -> None:
    segment.set_modules(
        (("a", "A"), ("b", "B")),
        unavailable_ids=frozenset({"b"}),
    )

    with pytest.raises(ValueError, match="unavailable"):
        segment.set_selected("b")


@pytest.mark.qt
def test_required_selection_survives_clicking_selected_module(
    segment: ModulesSegment,
) -> None:
    segment.set_modules((("a", "A"), ("b", "B")))
    segment.set_selection_required(True)
    segment.set_selected("a")

    segment._module_buttons["a"].click()  # noqa: SLF001

    assert segment.selected_module_id() == "a"
    assert segment._module_buttons["a"].isChecked() is True  # noqa: SLF001


@pytest.mark.qt
def test_add_button_uses_icon_without_text(segment: ModulesSegment) -> None:
    assert segment._add_button.text() == ""  # noqa: SLF001
    assert not segment._add_button.icon().isNull()  # noqa: SLF001


@pytest.mark.qt
def test_clicking_close_button_emits_signal_without_selecting(
    qtbot,
    segment: ModulesSegment,
) -> None:
    segment.set_modules((("a", "A"), ("b", "B")))
    segment.set_selected("a")
    selected_emissions: list[str] = []
    segment.module_selected.connect(selected_emissions.append)

    close_button = segment._close_buttons["b"]  # noqa: SLF001
    assert not close_button.icon().isNull()
    assert close_button.isEnabled() is True

    with qtbot.waitSignal(segment.module_close_requested, timeout=1000) as blocker:
        close_button.click()

    assert blocker.args[0] == "b"
    assert selected_emissions == []
    assert segment.selected_module_id() == "a"


@pytest.mark.qt
def test_unavailable_module_close_button_is_enabled(
    qtbot,
    segment: ModulesSegment,
) -> None:
    segment.set_modules(
        (("a", "A"), ("b", "B")),
        unavailable_ids=frozenset({"b"}),
    )

    close_button = segment._close_buttons["b"]  # noqa: SLF001
    assert segment._module_buttons["b"].isEnabled() is False  # noqa: SLF001
    assert close_button.isEnabled() is True

    with qtbot.waitSignal(segment.module_close_requested, timeout=1000) as blocker:
        close_button.click()

    assert blocker.args[0] == "b"


@pytest.mark.qt
def test_add_button_remains_when_all_modules_removed(segment: ModulesSegment) -> None:
    segment.set_modules((("a", "A"),))
    segment.set_modules(())

    assert segment.module_ids() == ()
    assert segment.selected_module_id() is None
    assert segment._layout.count() == 1  # noqa: SLF001
    assert segment._layout.itemAt(0).widget() is segment._add_button  # noqa: SLF001


@pytest.mark.qt
def test_module_tab_exposes_styled_background_and_state_properties(
    segment: ModulesSegment,
) -> None:
    segment.set_modules(
        (("a", "A"), ("b", "B")),
        unavailable_ids=frozenset({"b"}),
    )

    tab_a = segment._module_tabs["a"]  # noqa: SLF001
    tab_b = segment._module_tabs["b"]  # noqa: SLF001

    assert tab_a.testAttribute(Qt.WidgetAttribute.WA_StyledBackground) is True
    assert tab_b.testAttribute(Qt.WidgetAttribute.WA_StyledBackground) is True
    assert tab_a.property("selected") is False
    assert tab_a.property("unavailable") is False
    assert tab_b.property("selected") is False
    assert tab_b.property("unavailable") is True

    segment.set_selected("a")
    assert tab_a.property("selected") is True
    assert tab_b.property("selected") is False

    segment.set_selected(None)
    assert tab_a.property("selected") is False
