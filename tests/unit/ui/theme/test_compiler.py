"""Tests for ThemeCompiler and CompiledStyles.

Block 5.7:
- The RGBA composition now emits the CSS/QSS percentage form
  (``rgba(r,g,b,X.XX%)``) instead of the non-standard decimal form.
- ``CompiledStyles`` wraps its maps in ``MappingProxyType``; mutation
  attempts raise ``TypeError``.
- ``_hex_to_rgb`` uses a regex, so invalid characters produce a
  useful error message.
"""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QApplication

from cranioz.ui.theme.compiler import (
    CompiledStyles,
    ThemeCompiler,
    _compose_rgba,
    _hex_to_rgb,
)
from cranioz.ui.theme.tokens import (
    DARK_TOKENS,
    LIGHT_TOKENS,
    ElevationSpec,
    ThemeName,
)

# ----- _hex_to_rgb ---------------------------------------------------


def test_hex_to_rgb_black() -> None:
    assert _hex_to_rgb("#000000") == (0, 0, 0)


def test_hex_to_rgb_white() -> None:
    assert _hex_to_rgb("#FFFFFF") == (255, 255, 255)


def test_hex_to_rgb_mixed() -> None:
    assert _hex_to_rgb("#1E1E1E") == (30, 30, 30)


def test_hex_to_rgb_rejects_short_hex() -> None:
    with pytest.raises(ValueError, match="Invalid color"):
        _hex_to_rgb("#FFF")


def test_hex_to_rgb_rejects_non_hash() -> None:
    with pytest.raises(ValueError, match="Invalid color"):
        _hex_to_rgb("1E1E1E")


def test_hex_to_rgb_rejects_invalid_chars() -> None:
    with pytest.raises(ValueError, match="Invalid color"):
        _hex_to_rgb("#GGGGGG")


def test_hex_to_rgb_rejects_long_string() -> None:
    with pytest.raises(ValueError, match="Invalid color"):
        _hex_to_rgb("#1E1E1E1E")


# ----- _compose_rgba -------------------------------------------------


def test_compose_rgba_full_opacity() -> None:
    assert _compose_rgba("#1E1E1E", 1.0) == "rgba(30,30,30,100.00%)"


def test_compose_rgba_half_opacity() -> None:
    assert _compose_rgba("#252526", 0.92) == "rgba(37,37,38,92.00%)"


def test_compose_rgba_zero_opacity() -> None:
    assert _compose_rgba("#000000", 0.0) == "rgba(0,0,0,0.00%)"


def test_compose_rgba_decimal_opacity() -> None:
    """A fractional opacity is formatted with two decimal places."""
    assert _compose_rgba("#000000", 0.333) == "rgba(0,0,0,33.30%)"


# ----- compile: happy path -------------------------------------------


def test_compile_dark_returns_compiled_styles() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    assert isinstance(styles, CompiledStyles)
    assert styles.theme_name is ThemeName.DARK
    assert styles.qss  # non-empty
    assert "toolbar" in styles.surface_colors
    assert "popover" in styles.surface_colors
    assert "modal_backdrop" in styles.surface_colors


def test_compile_light_returns_compiled_styles() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(LIGHT_TOKENS)
    assert styles.theme_name is ThemeName.LIGHT
    assert styles.qss


def test_compile_is_deterministic() -> None:
    compiler = ThemeCompiler()
    a = compiler.compile(DARK_TOKENS)
    b = compiler.compile(DARK_TOKENS)
    assert a.qss == b.qss
    assert a.surface_colors == b.surface_colors
    assert a.elevations == b.elevations


# ----- surface composition (Block 5.7 palette) -----------------------


def test_toolbar_surface_uses_background_panel_dark() -> None:
    """Dark toolbar = #2A3038 at 0.92."""
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    assert styles.surface_color("toolbar") == "rgba(42,48,56,92.00%)"


def test_toolbar_surface_uses_background_panel_light() -> None:
    """Light toolbar = #FFFFFF at 0.92."""
    compiler = ThemeCompiler()
    styles = compiler.compile(LIGHT_TOKENS)
    assert styles.surface_color("toolbar") == "rgba(255,255,255,92.00%)"


def test_popover_surface_uses_background_elevated_dark() -> None:
    """Dark popover = #353C46 at 0.96."""
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    assert styles.surface_color("popover") == "rgba(53,60,70,96.00%)"


def test_modal_backdrop_uses_different_opacity_per_theme() -> None:
    """Dark = #000000 at 60%, Light = #000000 at 40%."""
    compiler = ThemeCompiler()
    dark = compiler.compile(DARK_TOKENS)
    light = compiler.compile(LIGHT_TOKENS)
    assert dark.surface_color("modal_backdrop") == "rgba(0,0,0,60.00%)"
    assert light.surface_color("modal_backdrop") == "rgba(0,0,0,40.00%)"


def test_surface_color_unknown_role_raises() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    with pytest.raises(KeyError, match="unknown surface role"):
        styles.surface_color("not-a-role")


# ----- surface immutability (Block 5.7) ------------------------------


def test_surface_colors_mapping_is_immutable() -> None:
    """``surface_colors`` is a ``MappingProxyType``: mutation raises."""
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    with pytest.raises(TypeError):
        styles.surface_colors["toolbar"] = "red"  # type: ignore[index]


def test_elevations_mapping_is_immutable() -> None:
    """``elevations`` is a ``MappingProxyType``: mutation raises."""
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    with pytest.raises(TypeError):
        styles.elevations["panel"] = None  # type: ignore[index]


# ----- elevations ----------------------------------------------------


def test_elevations_are_exposed() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    assert isinstance(styles.elevation("panel"), ElevationSpec)
    assert isinstance(styles.elevation("dialog"), ElevationSpec)
    assert isinstance(styles.elevation("overlay"), ElevationSpec)


def test_elevation_panel_values_dark() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    panel = styles.elevation("panel")
    assert panel.offset_x == 0
    assert panel.offset_y == 1
    assert panel.blur_radius == 3
    assert panel.color == "rgba(0,0,0,0.40)"


def test_elevation_unknown_role_raises() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    with pytest.raises(KeyError, match="unknown elevation role"):
        styles.elevation("not-a-role")


# ----- QSS sanity ----------------------------------------------------


def test_qss_contains_background_color() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    assert DARK_TOKENS.colors.background_application in styles.qss


def test_qss_contains_border_radius() -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)
    assert f"border-radius: {DARK_TOKENS.borders.radius_control}px" in styles.qss


def test_qss_uses_caption_font_for_import_category_filter() -> None:
    compiler = ThemeCompiler()
    selector = "QLineEdit#cranioz\\.import_dialog\\.category_filter"

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = compiler.compile(tokens).qss
        assert selector in qss
        rule = qss.split(selector, 1)[1].split("}", 1)[0]
        assert f"font-size: {tokens.typography.size_caption}pt;" in rule


def test_qss_styles_import_dialog_regions_and_splitters() -> None:
    compiler = ThemeCompiler()
    region_selector = "QFrame#cranioz\\.import_dialog\\.categories_panel"

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = compiler.compile(tokens).qss
        assert region_selector in qss
        region_rule = qss.split(region_selector, 1)[1].split("}", 1)[0]
        assert f"border-radius: {tokens.borders.radius_control}px;" in region_rule
        assert "margin: 0px;" in region_rule

        assert 'QSplitter[class="import_dialog_splitter"]::handle' not in qss
        assert r"QSplitter#cranioz\.file_navigator\.splitter::handle" not in qss


def test_qss_uses_empty_two_pixel_splitter_handles() -> None:
    compiler = ThemeCompiler()

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = compiler.compile(tokens).qss

        handle_selector = "QSplitter::handle"
        handle_rule = qss.split(handle_selector, 1)[1].split("}", 1)[0]
        assert (
            f"background-color: {tokens.colors.background_application};" in handle_rule
        )
        assert "border:" not in handle_rule

        horizontal_selector = "QSplitter::handle:horizontal"
        horizontal_rule = qss.split(horizontal_selector, 1)[1].split("}", 1)[0]
        assert "width: 2px;" in horizontal_rule

        vertical_selector = "QSplitter::handle:vertical"
        vertical_rule = qss.split(vertical_selector, 1)[1].split("}", 1)[0]
        assert "height: 2px;" in vertical_rule


def test_qss_uses_caption_font_for_import_dialog_titles() -> None:
    selector = "QLabel#cranioz\\.import_dialog\\.selection_title"

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = ThemeCompiler().compile(tokens).qss
        rule = qss.split(selector, 1)[1].split("}", 1)[0]
        assert f"font-size: {tokens.typography.size_caption}pt;" in rule


def test_qss_standardizes_compact_dialog_font_size() -> None:
    selector = 'QDialog#cranioz\\.dialog[density="compact"] QWidget'

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = ThemeCompiler().compile(tokens).qss
        rule = qss.split(selector, 1)[1].split("}", 1)[0]
        assert f"font-size: {tokens.typography.size_caption}pt;" in rule


def test_qss_uses_compact_file_navigator_controls() -> None:
    title_selector = 'QFrame[density="compact"] QLabel#CraniozCollapsibleSectionTitle'
    button_selector = (
        'QToolButton#cranioz\\.file_navigator\\.back_button,\n'
        'QToolButton#cranioz\\.file_navigator\\.forward_button'
    )

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = ThemeCompiler().compile(tokens).qss
        title_rule = qss.split(title_selector, 1)[1].split("}", 1)[0]
        button_rule = qss.split(button_selector, 1)[1].split("}", 1)[0]
        assert f"font-size: {tokens.typography.size_caption}pt;" in title_rule
        assert "min-width: 18px;" in button_rule
        assert "qproperty-iconSize: 14px 14px;" in button_rule


def test_qss_differs_between_themes() -> None:
    compiler = ThemeCompiler()
    dark_qss = compiler.compile(DARK_TOKENS).qss
    light_qss = compiler.compile(LIGHT_TOKENS).qss
    assert dark_qss != light_qss


def test_qss_contains_home_button_variants() -> None:
    compiler = ThemeCompiler()
    qss = compiler.compile(DARK_TOKENS).qss

    assert 'QPushButton[class="icon"]' in qss
    assert 'QPushButton[class="sidebar-item"]' in qss


def test_qss_contains_reusable_floating_glass_surface() -> None:
    compiler = ThemeCompiler()

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = compiler.compile(tokens).qss
        assert 'QWidget[surface="floating_glass"]' in qss
        assert 'QWidget[surface="floating_glass"][role="top_bar"]' in qss
        top_bar_rule = qss.split(
            'QWidget[surface="floating_glass"][role="top_bar"]',
            1,
        )[1].split("}", 1)[0]
        assert "border: none;" in top_bar_rule
        assert "qlineargradient" in qss
        assert 'QWidget[class="top-overlay-content"]' in qss
        assert 'QWidget[class="editor-stack-switcher"][docked="true"]' in qss
        assert 'QPushButton[role="editor-tab"]:checked' in qss
        assert "QFrame#top_overlay" not in qss


def test_qss_styles_docked_editor_switchers_by_orientation() -> None:
    compiler = ThemeCompiler()

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = compiler.compile(tokens).qss

        top_selector = 'QWidget[class="editor-stack-switcher"][docked="true"][orientation="top"]'
        top_rule = qss.split(top_selector, 1)[1].split("}", 1)[0]
        assert f"border-bottom: {tokens.borders.width_default}px solid" in top_rule

        right_selector = (
            'QWidget[class="editor-stack-switcher"][docked="true"][orientation="right"]'
        )
        right_rule = qss.split(right_selector, 1)[1].split("}", 1)[0]
        assert f"border-left: {tokens.borders.width_default}px solid" in right_rule


def test_qss_allows_font_driven_height_for_east_editor_tabs() -> None:
    qss = ThemeCompiler().compile(DARK_TOKENS).qss
    selector = 'QPushButton[role="editor-tab"][tab_position="east"]'
    rule = qss.split(selector, 1)[1].split("}", 1)[0]

    assert "min-height: 0px;" in rule
    assert "max-height: 16777215px;" in rule


def test_qss_contains_compact_collapsible_section_padding() -> None:
    qss = ThemeCompiler().compile(DARK_TOKENS).qss

    assert 'QFrame[class="card"][variant="collapsible-section"]' in qss
    assert f"padding: {DARK_TOKENS.spacing.xs}px;" in qss


def test_qss_scopes_compact_typography_to_material_editor() -> None:
    compiler = ThemeCompiler()

    for tokens in (DARK_TOKENS, LIGHT_TOKENS):
        qss = compiler.compile(tokens).qss
        selector = r"QWidget#material_editor\.root QLabel,"
        rule = qss.split(selector, 1)[1].split("}", 1)[0]

        assert f"font-size: {tokens.typography.size_caption}pt;" in rule


def test_qss_styles_optional_in_window_dialog_header() -> None:
    qss = ThemeCompiler().compile(DARK_TOKENS).qss

    assert 'QDialog[cranioz_dialog="true"][in_window_header="true"]' in qss
    assert 'QWidget[class="dialog-window-header"]' in qss
    assert 'QPushButton[class="dialog-window-control"]' in qss
    assert r"QPushButton#cranioz\.dialog\.close:hover" in qss


# ----- apply: with QApplication (uses qapp fixture) ------------------


def test_apply_sets_application_stylesheet(qapp: QApplication) -> None:
    compiler = ThemeCompiler()
    styles = compiler.compile(DARK_TOKENS)

    # Reset any stylesheet from other tests.
    qapp.setStyleSheet("")
    assert qapp.styleSheet() == ""

    compiler.apply(styles)

    assert qapp.styleSheet() == styles.qss


def test_apply_replaces_previous_stylesheet(qapp: QApplication) -> None:
    compiler = ThemeCompiler()
    dark = compiler.compile(DARK_TOKENS)
    light = compiler.compile(LIGHT_TOKENS)

    compiler.apply(dark)
    assert qapp.styleSheet() == dark.qss

    compiler.apply(light)
    assert qapp.styleSheet() == light.qss


# ----- apply: no QApplication (documented as not unit-testable) -----
#
# NOTE: the "no QApplication" branch of ``ThemeCompiler.apply`` is
# defensive (it logs a warning and returns). It cannot be tested
# reliably in a PySide6 session because patching ``QApplication``
# (either the symbol or its ``instance`` static method) interacts
# with the Qt binding in ways that vary between PySide6 versions.
#
# The contract "apply() must not crash when called without a
# QApplication" is covered by:
#   1. the defensive ``if not isinstance(app, QApplication)`` in
#      ``ThemeCompiler.apply``;
#   2. the production boot order in ``__main__.py``, which creates
#      the QApplication before any ``apply()`` call.
#
# A unit test for this branch would test the mocking library, not
# the compiler. See Block 5.7 review notes.
