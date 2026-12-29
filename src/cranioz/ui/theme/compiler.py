"""Theme compilation.

Converts a ``ThemeTokens`` instance into ``CompiledStyles``: a QSS
string, a composed surface color map, and a typed elevation map.

The compiler is the single owner of global stylesheet main_window.
Widgets MUST NOT call ``QApplication.setStyleSheet`` themselves and
MUST NOT compose RGBA colors from tokens.

Specification: docs/architecture/appearance/themes-and-design-tokens.md §9

This module is the *only* place where token values are turned into
concrete Qt resources. The ``ThemeService`` delegates here.

Block 5.7 corrections:
- ``_compose_rgba`` emits ``rgba(r,g,b,X.XX%)`` (the CSS/QSS form
  documented by the Qt Style Sheets Reference). The previous decimal
  alpha form (``0.9200``) was accepted by Qt but was a non-standard
  extension.
- ``CompiledStyles`` wraps its maps in ``MappingProxyType`` so that
  consumers cannot mutate them. ``frozen=True`` alone was not enough
  (it freezes attribute reassignment, not the dicts themselves).
- ``_hex_to_rgb`` validates the exact 7-character ``#rrggbb`` shape
  with a regex, producing a useful error message instead of a
  generic ``int()`` ValueError.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from PySide6.QtWidgets import QApplication

from cranioz.ui.theme.tokens import (
    ElevationSpec,
    ThemeName,
    ThemeTokens,
)

_logger = logging.getLogger(__name__)


#: Surface roles whose base color is a fixed literal, independent of theme.
#: Per themes-and-design-tokens.md §6.2, the modal backdrop is always
#: black; only its opacity differs between themes.
_SURFACE_FIXED_BASE_COLOR: Mapping[str, str] = {
    "modal_backdrop": "#000000",
}

#: Surface roles whose base color comes from a ``ColorTokens`` attribute.
_SURFACE_BASE_COLOR_TOKEN: Mapping[str, str] = {
    "toolbar": "background_panel",
    "popover": "background_elevated",
}

#: Opacity token for each surface role. Every role in this map is a
#: supported surface; ``compile()`` iterates over its keys.
_SURFACE_OPACITY_TOKEN: Mapping[str, str] = {
    "toolbar": "opacity_toolbar",
    "popover": "opacity_popover",
    "modal_backdrop": "opacity_modal_backdrop",
}

#: Strict #rrggbb pattern. The token validation already enforces this
#: shape, but the compiler is defence-in-depth: it may receive tokens
#: from a test or a future source that bypasses ``validate_tokens``.
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    """Convert ``#rrggbb`` to an ``(r, g, b)`` tuple.

    Raises ``ValueError`` for anything else. Surface base colors are
    required to be ``#rrggbb`` by the token validation; this function
    is defence-in-depth for callers that bypass it.
    """
    if not _HEX_COLOR_RE.fullmatch(color):
        raise ValueError(f"Invalid color: {color!r}; expected #rrggbb")
    return (
        int(color[1:3], 16),
        int(color[3:5], 16),
        int(color[5:7], 16),
    )


def _compose_rgba(base: str, opacity: float) -> str:
    """Compose ``base`` with ``opacity`` into an ``rgba(r,g,b,X.XX%)`` string.

    Qt Style Sheets document the alpha channel as an integer 0-255 or
    a percentage. The decimal form (0.0-1.0) is a non-standard
    extension. We emit the percentage form for spec compliance.
    """
    r, g, b = _hex_to_rgb(base)
    alpha_percent = opacity * 100.0
    return f"rgba({r},{g},{b},{alpha_percent:.2f}%)"


def _base_color_for(tokens: ThemeTokens, role: str) -> str:
    """Return the base color for a surface role."""
    fixed = _SURFACE_FIXED_BASE_COLOR.get(role)
    if fixed is not None:
        return fixed
    token_name = _SURFACE_BASE_COLOR_TOKEN[role]
    value = getattr(tokens.colors, token_name)
    if not isinstance(value, str):
        raise TypeError(
            f"surface role {role!r} base color token {token_name!r} "
            f"is not a string: {type(value).__name__}"
        )
    return value


@dataclass(frozen=True)
class CompiledStyles:
    """Opaque compiled appearance resources.

    Consumers access surfaces and elevations through the methods; they
    MUST NOT rely on the raw maps. The raw maps are read-only
    ``MappingProxyType`` instances: attempting to mutate them raises
    ``TypeError``. This is the contract that ``frozen=True`` alone
    does not enforce (it freezes attribute reassignment, not the
    mutable dicts stored in those attributes).
    """

    theme_name: ThemeName
    qss: str
    surface_colors: Mapping[str, str]
    elevations: Mapping[str, ElevationSpec]

    def surface_color(self, role: str) -> str:
        try:
            return self.surface_colors[role]
        except KeyError as exc:
            raise KeyError(
                f"unknown surface role {role!r}; known roles: {sorted(self.surface_colors)}"
            ) from exc

    def elevation(self, role: str) -> ElevationSpec:
        try:
            return self.elevations[role]
        except KeyError as exc:
            raise KeyError(
                f"unknown elevation role {role!r}; known roles: {sorted(self.elevations)}"
            ) from exc


class ThemeCompiler:
    """Compiles ``ThemeTokens`` into ``CompiledStyles``."""

    def compile(self, tokens: ThemeTokens) -> CompiledStyles:
        surface_colors: dict[str, str] = {
            role: _compose_rgba(
                _base_color_for(tokens, role),
                getattr(tokens.surfaces, _SURFACE_OPACITY_TOKEN[role]),
            )
            for role in _SURFACE_OPACITY_TOKEN
        }
        elevations: dict[str, ElevationSpec] = {
            "panel": tokens.effects.elevation_panel,
            "dialog": tokens.effects.elevation_dialog,
            "overlay": tokens.effects.elevation_overlay,
        }
        qss = _build_qss(tokens)
        return CompiledStyles(
            theme_name=tokens.name,
            qss=qss,
            surface_colors=MappingProxyType(surface_colors),
            elevations=MappingProxyType(elevations),
        )

    def apply(self, styles: CompiledStyles) -> None:
        app = QApplication.instance()
        if not isinstance(app, QApplication):
            _logger.warning(
                "ThemeCompiler.apply() called before QApplication exists; "
                "skipping global stylesheet main_window"
            )
            return
        app.setStyleSheet(styles.qss)


def _build_qss(tokens: ThemeTokens) -> str:
    """Build the global QSS string.

    Covers the shell: base surfaces, standard controls, table + header,
    scrollbars, buttons (default and primary/secondary classes), labels
    with roles, cards, and the StartButton / FlowRow classes used by the
    Home Page. Also covers the Workspace Areas (Block 5.5): Central
    Area with ``background_elevated``, lateral Areas with
    ``background_panel``, rounded corners, and an 8px splitter handle
    that acts as the gap between Areas. And the window control buttons
    (Block 5.6.1) with a flat OS-like style: transparent in the default
    state, neutral hover for minimize/maximize, red hover for close.
    """
    c = tokens.colors
    t = tokens.typography
    d = tokens.dimensions
    b = tokens.borders
    s = tokens.spacing

    # Block 5.5: Area backgrounds and rounded corners. The Central
    # Area is the lightest (background_elevated); lateral and bottom
    # Areas are darker (background_panel). The splitter handle is
    # painted with the window's base background so the gap reads as
    # empty space, not as a divider.
    area_central_bg = c.background_elevated
    area_side_bg = c.background_panel
    splitter_handle_bg = c.background_application
    area_radius = b.radius_panel
    floating_glass_top = _compose_rgba(
        c.background_elevated,
        tokens.surfaces.opacity_toolbar,
    )
    floating_glass_bottom = _compose_rgba(
        c.background_panel,
        tokens.surfaces.opacity_toolbar,
    )
    top_bar_glass_top = _compose_rgba(
        c.background_elevated,
        tokens.surfaces.opacity_top_bar,
    )
    top_bar_glass_bottom = _compose_rgba(
        c.background_panel,
        tokens.surfaces.opacity_top_bar,
    )

    return f"""
/* ----- Base ------------------------------------------------------ */
QWidget {{
    background-color: {c.background_application};
    color: {c.text_primary};
    font-family: {t.family_interface};
    font-size: {t.size_body}pt;
}}

QMainWindow, QDialog {{
    background-color: {c.background_application};
}}

QDialog[cranioz_dialog="true"][in_window_header="true"] {{
    border: {b.width_default}px solid {c.border_default};
}}

QWidget[class="dialog-window-header"] {{
    background: transparent;
}}

QPushButton[class="dialog-window-control"] {{
    background-color: transparent;
    color: {c.text_primary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-width: 24px;
    max-width: 24px;
    min-height: 24px;
    max-height: 24px;
    padding: 0;
}}

QPushButton[class="dialog-window-control"]:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QPushButton[class="dialog-window-control"]:pressed {{
    background-color: {c.interactive_pressed};
    border-color: {c.interactive_default};
}}

QPushButton#cranioz\\.dialog\\.close:hover,
QPushButton#cranioz\\.dialog\\.close:pressed {{
    background-color: {c.feedback_error};
    border-color: {c.feedback_error};
}}

/* ----- Workspace Areas (Block 5.5) ------------------------------- */
QWidget[area_placement="central"] {{
    background-color: {area_central_bg};
    border-radius: {area_radius}px;
}}

QWidget[area_placement="left"],
QWidget[area_placement="right"],
QWidget[area_placement="bottom"] {{
    background-color: {area_side_bg};
    border-radius: {area_radius}px;
}}

QSplitter::handle {{
    background-color: {splitter_handle_bg};
}}

QSplitter::handle:horizontal {{
    width: 2px;
}}

QSplitter::handle:vertical {{
    height: 2px;
}}

/* ----- Import dialog regions and splitters ----------------------- */
QFrame[class="import_dialog_region"] {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
}}

/* ----- Panels ---------------------------------------------------- */
QFrame#Panel, QWidget#Panel {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
}}

/* ----- Cards ----------------------------------------------------- */
QFrame[class="card"] {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
    padding: {s.md}px;
}}

/* Collapsible sections use tighter vertical padding to keep their
   headers compact while preserving the standard horizontal inset. */
QFrame[class="card"][variant="collapsible-section"] {{
    padding: {s.xs}px;
}}

QFrame[class="card_elevated"] {{
    background-color: {c.background_elevated};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
    padding: {s.md}px;
}}

/* ----- Settings window ------------------------------------------- */
QWidget[role="settings-navigation"],
QWidget[role="settings-nav-container"],
QWidget[role="settings-page-container"],
QWidget[role="settings-sections"] {{
    background-color: transparent;
}}

QScrollArea[role="settings-nav-scroll"] {{
    background-color: transparent;
    border: none;
}}

QScrollArea[role="settings-nav-scroll"] > QWidget > QWidget,
QScrollArea[role="settings-page-scroll"] > QWidget > QWidget {{
    background-color: transparent;
}}

QWidget#cranioz\\.settings\\.search QToolButton {{
    background-color: transparent;
    color: {c.text_secondary};
    border: none;
    border-radius: {b.radius_control}px;
    min-width: 24px;
    max-width: 24px;
    min-height: 24px;
    max-height: 24px;
    padding: 0;
}}

QWidget#cranioz\\.settings\\.search QToolButton:hover {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
}}

QToolButton[role="settings-group-header"] {{
    background-color: transparent;
    color: {c.text_secondary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-height: 28px;
    padding: 0 {s.xs}px;
    text-align: left;
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_medium};
}}

QToolButton[role="settings-group-header"]:hover {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
}}

QToolButton[role="settings-group-header"][active="true"] {{
    color: {c.text_primary};
    font-weight: {t.weight_semibold};
}}

QToolButton[role="settings-group-header"]:focus {{
    border-color: {c.border_focus};
}}

QPushButton[role="settings-page-item"] {{
    background-color: transparent;
    color: {c.text_primary};
    border: {b.width_default}px solid transparent;
    border-left: {b.width_focus}px solid transparent;
    border-radius: {b.radius_control}px;
    min-height: 26px;
    padding: 0 {s.sm}px;
    text-align: left;
    font-size: {t.size_body}pt;
    font-weight: {t.weight_regular};
}}

QPushButton[role="settings-page-item"]:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QPushButton[role="settings-page-item"]:checked {{
    background-color: {tokens.effects.selection_highlight};
    color: {c.text_primary};
    border-color: transparent;
    border-left: {b.width_focus}px solid {c.interactive_default};
}}

QPushButton[role="settings-page-item"]:focus {{
    border-color: {c.border_focus};
}}

QFrame[role="settings-content-panel"] {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
}}

QScrollArea[role="settings-page-scroll"] {{
    background-color: transparent;
    border: none;
}}

QLabel[role="settings-page-title"] {{
    color: {c.text_primary};
    font-size: {t.size_label}pt;
    font-weight: {t.weight_semibold};
}}

QLabel[role="settings-page-description"] {{
    color: {c.text_secondary};
    font-size: {t.size_body}pt;
}}

QLabel[role="settings-section-placeholder"],
QLabel[role="settings-page-placeholder"],
QLabel[role="settings-no-matches"] {{
    color: {c.text_secondary};
    font-size: {t.size_caption}pt;
}}

QPushButton[role="settings-page-item"][has_error="true"] {{
    color: {c.feedback_error};
}}

QPushButton[role="settings-page-item"][has_pending="true"] {{
    font-weight: {t.weight_semibold};
}}

QLabel[role="settings-setting-label"] {{
    color: {c.text_primary};
    font-size: {t.size_body}pt;
    font-weight: {t.weight_medium};
}}

QLabel[role="settings-setting-description"] {{
    color: {c.text_secondary};
    font-size: {t.size_caption}pt;
}}

QLabel[role="settings-setting-error"] {{
    color: {c.feedback_error};
    font-size: {t.size_caption}pt;
}}

QLabel[role="settings-badge"] {{
    background-color: {c.background_elevated};
    color: {c.text_secondary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    padding: 0 {s.xs}px;
    font-size: {t.size_caption}pt;
}}

QLabel[role="settings-badge"][kind="dirty"] {{
    color: {c.feedback_information};
}}

QLabel#CraniozCollapsibleSectionSubtitle {{
    color: {c.text_secondary};
    font-size: {t.size_caption}pt;
}}

QLabel#CraniozCollapsibleSectionStatus {{
    color: {c.text_secondary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    padding: 0 {s.xs}px;
    font-size: {t.size_caption}pt;
}}

QLabel#CraniozCollapsibleSectionStatus[severity="error"] {{
    color: {c.feedback_error};
    border-color: {c.feedback_error};
}}

QLabel#CraniozCollapsibleSectionStatus[severity="pending"] {{
    color: {c.feedback_information};
}}

/* ----- Selection cards ------------------------------------------- */
QFrame[class="selection_card"] {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
}}

QFrame[class="selection_card"]:hover {{
    border-color: {c.border_focus};
}}

QFrame[class="selection_card"][selected="true"] {{
    background-color: {c.background_elevated};
    border: {b.width_focus}px solid {c.border_focus};
}}

QFrame[class="selection_card"][disabled="true"] {{
    background-color: {c.background_application};
    border-color: {c.border_subtle};
}}

QFrame[class="selection_card"][disabled="true"] QLabel {{
    color: {c.text_secondary};
}}

/* ----- Home Page Dashboard Containers ---------------------------- */
QWidget#home_page_project_table, QWidget#home_page_flow_list,
QWidget#home_page_community_sidebar, QWidget#home_page_project_management {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
    margin: {s.xs}px {s.sm}px;
    padding: {s.sm}px;
}}

QPushButton#home_page_project_management_back {{
    background-color: {c.interactive_default};
    border: {b.width_default}px solid {c.interactive_default};
    border-radius: 26px;
    min-width: 52px;
    max-width: 52px;
    min-height: 52px;
    max-height: 52px;
    padding: 0;
}}

QPushButton#home_page_project_management_back:hover {{
    background-color: {c.interactive_hover};
    border-color: {c.interactive_hover};
}}

/* ----- Toolbars -------------------------------------------------- */
QToolBar {{
    background-color: {c.background_panel};
    border: none;
    border-bottom: {b.width_default}px solid {c.border_default};
    spacing: {s.sm}px;
    padding: {s.xs}px {s.sm}px;
}}

QToolBar QToolButton {{
    background: transparent;
    border: none;
    border-radius: {b.radius_control}px;
    padding: {s.xs}px;
}}

QToolBar QToolButton:hover {{
    background-color: {c.background_elevated};
}}

QToolBar QToolButton:pressed {{
    background-color: {c.interactive_pressed};
}}

/* ----- Floating glass surfaces ---------------------------------- */
QWidget[surface="floating_glass"] {{
    background: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 {floating_glass_top},
        stop: 0.18 {floating_glass_top},
        stop: 1 {floating_glass_bottom}
    );
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_dialog}px;
}}

QWidget[surface="floating_glass"][role="top_bar"] {{
    background: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 {top_bar_glass_top},
        stop: 0.18 {top_bar_glass_top},
        stop: 1 {top_bar_glass_bottom}
    );
    border: none;
    border-radius: {b.radius_dialog}px;
}}

QWidget[class="top-overlay-content"] {{
    background: transparent;
    border: none;
}}

QWidget[class="module-tab"] {{
    background-color: transparent;
    border: {b.width_default}px solid {c.border_subtle};
    border-radius: {b.radius_control}px;
    min-height: {d.control_height}px;
}}

QWidget[class="module-tab"]:hover {{
    background-color: {tokens.effects.hover_overlay};
}}

QWidget[class="module-tab"][selected="true"] {{
    background-color: {c.interactive_default};
    border-color: {c.interactive_default};
}}

QWidget[class="module-tab"][selected="true"]:hover {{
    background-color: {c.interactive_hover};
    border-color: {c.interactive_hover};
}}

QWidget[class="module-tab"][unavailable="true"] {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QPushButton[role="module-tab-button"] {{
    background: transparent;
    color: {c.text_primary};
    border: none;
    border-radius: 0;
    min-height: {d.control_height}px;
    padding: 0 {s.xs}px 0 {s.sm}px;
    font-weight: {t.weight_medium};
}}

QPushButton[role="module-tab-button"]:hover,
QPushButton[role="module-tab-button"]:pressed {{
    background: transparent;
    border: none;
}}

QPushButton[role="module-tab-button"]:checked {{
    color: {c.text_inverse};
}}

QPushButton[role="module-tab-button"]:disabled {{
    background: transparent;
    color: {c.text_disabled};
    border: none;
}}

QPushButton[role="module-tab-close"] {{
    background: transparent;
    border: none;
    border-radius: {b.radius_control}px;
    min-height: 0px;
    padding: 0;
    margin: 0;
}}

QPushButton[role="module-tab-close"]:hover {{
    background-color: #D61F3C;
}}

QPushButton[role="module-tab-close"]:pressed {{
    background-color: #A6162E;
}}

QWidget[class="module-tab"][selected="true"] QPushButton[role="module-tab-close"] {{
    background-color: #D61F3C;
}}

QWidget[class="module-tab"][selected="true"] QPushButton[role="module-tab-close"]:hover {{
    background-color: #EF233C;
}}

QWidget[class="module-tab"][selected="true"] QPushButton[role="module-tab-close"]:pressed {{
    background-color: #A6162E;
}}

QPushButton#workspace\\.top_bar\\.modules_segment\\.add {{
    background: transparent;
    border: none;
    border-radius: {b.radius_control}px;
    padding: 0;
}}

QPushButton#workspace\\.top_bar\\.modules_segment\\.add:hover {{
    background-color: {tokens.effects.hover_overlay};
}}

QPushButton#workspace\\.top_bar\\.modules_segment\\.add:pressed {{
    background-color: {c.interactive_pressed};
}}

QWidget[class="editor-stack-switcher-section"],
QWidget[class="editor-stack-tab"] {{
    background: transparent;
    border: none;
}}

QWidget[class="editor-header"] {{
    background-color: {c.background_elevated};
    border-bottom: {b.width_default}px solid {c.border_subtle};
}}

QWidget[class="editor-header-controls"] {{
    background: transparent;
    border: none;
}}

QLabel[role="editor-header-title"] {{
    color: {c.text_secondary};
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_medium};
}}

QPushButton[role="editor-header-action"],
QToolButton[role="editor-header-action"] {{
    background-color: transparent;
    color: {c.text_secondary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-width: 20px;
    max-width: 20px;
    min-height: 20px;
    max-height: 20px;
    padding: 0;
}}

QPushButton[role="editor-header-action"]:hover,
QToolButton[role="editor-header-action"]:hover {{
    background-color: {tokens.effects.hover_overlay};
    color: {c.text_primary};
    border-color: {c.border_subtle};
}}

QPushButton[role="editor-header-action"]:pressed,
QToolButton[role="editor-header-action"]:pressed {{
    background-color: {tokens.effects.selection_highlight};
    border-color: {c.border_focus};
}}

QPushButton[role="editor-header-action"]:focus,
QToolButton[role="editor-header-action"]:focus {{
    border-color: {c.border_focus};
}}

QToolButton[role="editor-header-action"]::menu-indicator {{
    image: none;
    width: 0;
}}

QWidget[class="editor-stack-switcher"][docked="true"] {{
    background-color: {area_side_bg};
    border: none;
    border-radius: 0;
}}

QWidget[class="editor-stack-switcher"][docked="true"][orientation="top"] {{
    border-bottom: {b.width_default}px solid {c.border_subtle};
}}

QWidget[class="editor-stack-switcher"][docked="true"][orientation="right"] {{
    border-left: {b.width_default}px solid {c.border_subtle};
}}

QPushButton[role="editor-tab"] {{
    background-color: transparent;
    color: {c.text_secondary};
    border: {b.width_default}px solid transparent;
    border-bottom: {b.width_focus}px solid transparent;
    border-radius: {b.radius_control}px;
    min-height: 24px;
    max-height: 24px;
    padding: 0 {s.sm}px;
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_medium};
}}

QPushButton[role="editor-tab"][tab_position="east"] {{
    min-height: 0px;
    max-height: 16777215px;
}}

QPushButton[role="editor-tab"]:hover {{
    background-color: {tokens.effects.hover_overlay};
    color: {c.text_primary};
    border-color: transparent;
}}

QPushButton[role="editor-tab"]:checked {{
    background-color: {tokens.effects.hover_overlay};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_subtle};
    border-bottom: {b.width_focus}px solid {c.interactive_default};
}}

QWidget[class="editor-stack-switcher"][docked="true"] QPushButton[role="editor-tab"]:checked {{
    background-color: {c.interactive_default};
    color: {c.text_inverse};
    border-color: {c.interactive_default};
}}

QPushButton[role="editor-tab"]:focus {{
    border-color: {c.border_focus};
}}

/* Logs Monitor: stacked, left-aligned navigation with horizontal labels. */
QPushButton[role="logs-tab"] {{
    background-color: transparent;
    color: {c.text_secondary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-height: 32px;
    max-height: 32px;
    padding: 0 {s.sm}px;
    text-align: left;
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_medium};
}}

QPushButton[role="logs-tab"]:hover {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
    border-color: {c.border_default};
}}

QPushButton[role="logs-tab"]:checked {{
    background-color: {c.interactive_default};
    color: {c.text_inverse};
    border-color: {c.interactive_default};
}}

QPushButton[role="logs-tab"]:focus {{
    border-color: {c.border_focus};
}}

QPushButton[role="editor-action"] {{
    background-color: transparent;
    color: {c.text_secondary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-width: 20px;
    max-width: 20px;
    min-height: 20px;
    max-height: 20px;
    padding: 0;
}}

QPushButton[role="editor-action"]:hover {{
    background-color: {tokens.effects.hover_overlay};
    color: {c.text_primary};
    border-color: {c.border_subtle};
}}

QPushButton[role="editor-action"]:pressed {{
    background-color: {tokens.effects.selection_highlight};
    border-color: {c.border_focus};
}}

QPushButton[role="editor-action"]:disabled {{
    background-color: transparent;
    color: {c.text_disabled};
    border-color: transparent;
}}

/* ----- Buttons --------------------------------------------------- */
QPushButton, QToolButton {{
    background-color: {c.interactive_default};
    color: {c.text_inverse};
    border: {b.width_default}px solid {c.interactive_default};
    border-radius: {b.radius_control}px;
    min-height: {d.control_height}px;
    padding: 0 {s.sm}px;
    font-weight: {t.weight_medium};
}}

QPushButton:hover, QToolButton:hover {{
    background-color: {c.interactive_hover};
    border-color: {c.interactive_hover};
}}

QPushButton:pressed, QToolButton:pressed {{
    background-color: {c.interactive_pressed};
    border-color: {c.interactive_pressed};
}}

QPushButton:disabled, QToolButton:disabled {{
    background-color: {c.background_elevated};
    color: {c.text_disabled};
    border-color: {c.border_default};
}}

/* Home top-bar icons: quiet actions, distinct from primary buttons. */
QPushButton[class="icon"] {{
    background-color: transparent;
    color: {c.text_primary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-width: 32px;
    max-width: 32px;
    min-height: 32px;
    max-height: 32px;
    padding: 0;
}}

QPushButton[class="icon"]:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QPushButton[class="icon"]:pressed {{
    background-color: {c.background_input};
    border-color: {c.interactive_default};
}}

QPushButton[class="icon"]:focus {{
    border-color: {c.border_focus};
}}

/* Compact icon action used by dense editors and side panels. */
QToolButton[class="compact-icon"] {{
    background-color: transparent;
    color: {c.text_primary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-width: 24px;
    max-width: 24px;
    min-height: 24px;
    max-height: 24px;
    padding: 0;
    qproperty-iconSize: 16px 16px;
}}

QToolButton[class="compact-icon"]:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QToolButton[class="compact-icon"]:pressed {{
    background-color: {c.background_input};
    border-color: {c.interactive_default};
}}

QToolButton[class="compact-icon"]:focus {{
    border-color: {c.border_focus};
}}

/* Community sidebar: left-aligned navigation entries. */
QPushButton[class="sidebar-item"] {{
    background-color: transparent;
    color: {c.text_primary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-height: {d.control_height}px;
    padding: 6px {s.sm}px;
    text-align: left;
    font-weight: {t.weight_regular};
}}

QPushButton[class="sidebar-item"]:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QPushButton[class="sidebar-item"]:pressed {{
    background-color: {c.interactive_pressed};
    border-color: {c.interactive_pressed};
    color: {c.text_inverse};
}}

QPushButton[class="sidebar-item"]:focus {{
    border-color: {c.border_focus};
}}

/* Secondary buttons: outlined, neutral surface. */
QPushButton[class="secondary"], QToolButton[class="secondary"] {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
}}

QPushButton[class="secondary"]:hover, QToolButton[class="secondary"]:hover {{
    background-color: {c.background_panel};
    border-color: {c.interactive_hover};
}}

QPushButton[class="secondary"]:disabled, QToolButton[class="secondary"]:disabled {{
    background-color: {c.background_elevated};
    color: {c.text_disabled};
    border-color: {c.border_default};
}}

/* PrimaryButton: explicit primary call-to-action styling. */
QPushButton[class="primary-button"] {{
    background-color: {c.interactive_default};
    color: {c.text_inverse};
    border: {b.width_default}px solid {c.interactive_default};
    border-radius: {b.radius_control}px;
    min-height: {d.control_height}px;
    padding: 0 {s.md}px;
    font-weight: {t.weight_semibold};
}}

QPushButton[class="primary-button"]:hover {{
    background-color: {c.interactive_hover};
    border-color: {c.interactive_hover};
}}

QPushButton[class="primary-button"]:pressed {{
    background-color: {c.interactive_pressed};
    border-color: {c.interactive_pressed};
}}

QPushButton[class="primary-button"]:focus {{
    border: {b.width_focus}px solid {c.border_focus};
}}

QPushButton[class="primary-button"]:disabled {{
    background-color: {c.background_elevated};
    color: {c.text_disabled};
    border-color: {c.border_default};
}}

/* IconButton: square transparent action button with checkable state. */
QToolButton[class="icon-button"] {{
    background-color: transparent;
    color: {c.text_primary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-height: 0px;
    padding: 0;
}}

QToolButton[class="icon-button"]:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QToolButton[class="icon-button"]:pressed {{
    background-color: {c.background_input};
    border-color: {c.interactive_default};
}}

QToolButton[class="icon-button"]:checked {{
    background-color: {tokens.effects.selection_highlight};
    border-color: {c.interactive_default};
}}

QToolButton[class="icon-button"]:focus {{
    border: {b.width_focus}px solid {c.border_focus};
}}

QToolButton[class="icon-button"]:disabled {{
    background-color: transparent;
    color: {c.text_disabled};
    border-color: transparent;
}}

/* IconSidebar: borderless navigation items centered in a narrow rail. */
QToolButton#CraniozIconSidebarItem {{
    background-color: transparent;
    border: none;
    border-radius: {b.radius_control}px;
    min-width: {d.control_height}px;
    max-width: {d.control_height}px;
    min-height: {d.control_height}px;
    max-height: {d.control_height}px;
    padding: 0;
    qproperty-iconSize: {d.icon_size}px {d.icon_size}px;
}}

QToolButton#CraniozIconSidebarItem:hover {{
    background-color: {c.background_elevated};
}}

QToolButton#CraniozIconSidebarItem:checked {{
    background-color: {c.background_elevated};
    border: {b.width_default}px solid {c.interactive_hover};
}}

/* SegmentedControl: unified pill track with a QSS-styled sliding indicator. */
QFrame[class="segmented-control"] {{
    background-color: {c.background_input};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_dialog + b.radius_control * 2}px;
}}

QFrame[role="segmented-control-indicator"] {{
    background-color: {c.interactive_default};
    border: none;
    border-radius: {d.control_height // 2}px;
}}

QFrame[role="segmented-control-indicator"][variant="tonal"] {{
    background-color: {c.background_elevated};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {d.control_height // 2}px;
}}

QPushButton[role="segmented-control-item"] {{
    background-color: transparent;
    color: {c.text_secondary};
    border: {b.width_focus}px solid transparent;
    border-radius: {d.control_height // 2}px;
    min-height: {d.control_height}px;
    padding: 0 {s.sm}px;
    font-size: {t.size_body}pt;
    font-weight: {t.weight_medium};
}}

QPushButton[role="segmented-control-item"]:hover {{
    background-color: {tokens.effects.hover_overlay};
    color: {c.text_primary};
}}

QPushButton[role="segmented-control-item"]:checked {{
    background-color: transparent;
    color: {c.text_inverse};
    font-weight: {t.weight_semibold};
}}

QPushButton[role="segmented-control-item"]:checked:hover {{
    background-color: transparent;
}}

QPushButton[role="segmented-control-item"][variant="tonal"]:checked {{
    background-color: transparent;
    color: {c.text_primary};
    font-weight: {t.weight_semibold};
}}

QPushButton[role="segmented-control-item"]:focus {{
    border-color: {c.border_focus};
}}

QPushButton[role="segmented-control-item"]:disabled {{
    background-color: transparent;
    color: {c.text_disabled};
    border-color: transparent;
}}


/* FilePicker browse button: compact secondary variant.
   The objectName selector has higher specificity than the generic
   QToolButton rule, so it wins without needing !important. The
   fixed width set on the widget keeps the button from growing
   under the global padding. */
QToolButton#CraniozFilePickerBrowse {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    min-height: {d.control_height}px;
    max-height: {d.control_height}px;
    padding: 0;
    font-size: {t.size_body}pt;
}}

QToolButton#CraniozFilePickerBrowse:hover {{
    background-color: {c.background_panel};
    border-color: {c.interactive_hover};
}}

QToolButton#CraniozFilePickerBrowse:pressed {{
    background-color: {c.interactive_pressed};
    border-color: {c.interactive_pressed};
    color: {c.text_inverse};
}}


/* ----- Window control buttons (Block 5.6.1) --------------------- */
/* Flat buttons matching the Windows OS convention:
   - Transparent background in the default state.
   - Neutral hover for minimize and maximize.
   - Red hover for close.
   These selectors have higher specificity than the generic
   QPushButton rule, so the transparent background wins. */
QPushButton#home_page\\.top_bar\\.window_minimize,
QPushButton#home_page\\.top_bar\\.window_maximize,
QPushButton#workspace\\.top_bar\\.extras_segment\\.minimize,
QPushButton#workspace\\.top_bar\\.extras_segment\\.maximize {{
    background-color: transparent;
    border: none;
}}

QPushButton#home_page\\.top_bar\\.window_close,
QPushButton#workspace\\.top_bar\\.extras_segment\\.close {{
    background-color: transparent;
    border: none;
    color: {c.feedback_error};
}}

QPushButton#home_page\\.top_bar\\.window_minimize:hover,
QPushButton#home_page\\.top_bar\\.window_maximize:hover,
QPushButton#workspace\\.top_bar\\.extras_segment\\.minimize:hover,
QPushButton#workspace\\.top_bar\\.extras_segment\\.maximize:hover {{
    background-color: {c.background_elevated};
}}

QPushButton#home_page\\.top_bar\\.window_close:hover,
QPushButton#workspace\\.top_bar\\.extras_segment\\.close:hover {{
    background-color: {c.feedback_error};
}}

QPushButton#home_page\\.top_bar\\.window_minimize:pressed,
QPushButton#home_page\\.top_bar\\.window_maximize:pressed,
QPushButton#workspace\\.top_bar\\.extras_segment\\.minimize:pressed,
QPushButton#workspace\\.top_bar\\.extras_segment\\.maximize:pressed {{
    background-color: {c.interactive_pressed};
}}

QPushButton#home_page\\.top_bar\\.window_close:pressed,
QPushButton#workspace\\.top_bar\\.extras_segment\\.close:pressed {{
    background-color: {c.feedback_error};
}}

/* ----- StartButton (icon-only action) ---------------------------- */
QPushButton#home_page_start_button {{
    background: transparent;
    border: none;
    padding: 0;
}}

QPushButton#home_page_start_button:hover,
QPushButton#home_page_start_button:pressed,
QPushButton#home_page_start_button:disabled {{
    background: transparent;
    border: none;
}}

/* ----- Inputs ---------------------------------------------------- */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox {{
    background-color: {c.background_input};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    min-height: {d.control_height}px;
    padding: 0 {s.sm}px;
    selection-background-color: {c.interactive_selected};
    selection-color: {c.text_inverse};
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
    border: {b.width_focus}px solid {c.border_focus};
}}

QLineEdit#cranioz\\.import_dialog\\.category_filter {{
    font-size: {t.size_caption}pt;
}}

QLineEdit::placeholder, QPlainTextEdit::placeholder {{
    color: {c.text_secondary};
}}

QComboBox::drop-down {{
    border: none;
    width: {d.control_height}px;
}}

QComboBox QAbstractItemView {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    selection-background-color: {c.interactive_selected};
    selection-color: {c.text_inverse};
}}

/* ----- Object List tag buttons ----------------------------------- */
/* Tag button structure (border, radius, padding, states). Only surface
   colors come from tokens; per-tag background hues are applied
   dynamically by the Object List widget as inline background-color,
   not as full QSS rules. */
QToolButton[class="object_list_tag"] {{
    background-color: {c.tag_button_background};
    color: {c.tag_button_text};
    border: {b.width_default}px solid {c.tag_button_border};
    border-radius: {b.radius_control}px;
    min-height: {d.control_height}px;
    padding: 0 {s.sm}px;
    text-align: center;
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_medium};
}}

QToolButton[class="object_list_tag"]:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_focus};
}}

QToolButton[class="object_list_tag"]:checked {{
    background-color: {c.interactive_default};
    color: {c.text_inverse};
    border-color: {c.interactive_default};
    font-weight: {t.weight_semibold};
}}

QToolButton[class="object_list_tag"]:focus {{
    border-color: {c.border_focus};
}}

QToolButton[class="object_list_tag"]:disabled {{
    background-color: {c.background_elevated};
    color: {c.text_disabled};
    border-color: {c.border_subtle};
}}

/* ----- Import dialog regions ------------------------------------- */
QDialog#cranioz\\.dialog[density="compact"] QWidget {{
    font-size: {t.size_caption}pt;
}}

QFrame#cranioz\\.import_dialog\\.categories_panel,
QFrame#cranioz\\.import_dialog\\.origin_panel,
QFrame#cranioz\\.import_dialog\\.selection_area {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    margin: 0px;
}}

QFrame#cranioz\\.import_dialog\\.origin_panel {{
    background-color: {c.background_elevated};
    margin: 0px;
    border-width: 1px;
    border-radius: 4px;
}}

QLabel#cranioz\\.import_dialog\\.origin_title {{
    padding: 0px 2px 1px 2px;
}}

/* Títulos das regiões do import dialog */
QLabel#cranioz\\.import_dialog\\.categories_title,
QLabel#cranioz\\.import_dialog\\.origin_title,
QLabel#cranioz\\.import_dialog\\.selection_title {{
    color: {c.text_primary};
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_semibold};
    padding: 0px 2px 1px 2px;
}}

/* Labels secundários dentro das regiões */
QLabel#cranioz\\.import_dialog\\.categories_subtitle,
QLabel#cranioz\\.import_dialog\\.origin_subtitle,
QLabel#cranioz\\.import_dialog\\.selection_subtitle {{
    color: {c.text_secondary};
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_regular};
    padding: 0 {s.xs}px 0 {s.xs}px;
}}

QWidget#cranioz\\.import_dialog\\.category_toolbar,
QWidget#cranioz\\.import_dialog\\.toolbar_search_segment,
QWidget#cranioz\\.import_dialog\\.toolbar_actions_segment,
QTreeWidget#cranioz\\.import_dialog\\.category_tree,
QWidget#cranioz\\.import_dialog\\.source_panel,
QWidget#cranioz\\.import_dialog\\.source_selection {{
    background: transparent;
    border: none;
}}

QTreeWidget#cranioz\\.import_dialog\\.category_tree::item {{
    padding: 1px 2px;
    font-size: {t.size_caption}pt;
}}

QLineEdit#cranioz\\.import_dialog\\.category_filter {{
    min-height: 24px;
    max-height: 24px;
    padding: 0 4px;
    font-size: {t.size_caption}pt;
}}

QToolButton#cranioz\\.import_dialog\\.filter_toggle,
QToolButton#cranioz\\.import_dialog\\.toggle_expansion,
QToolButton#cranioz\\.import_dialog\\.more {{
    /* 18px content plus the 1px border on each side yields a 20px outer target. */
    min-width: 18px;
    max-width: 18px;
    min-height: 18px;
    max-height: 18px;
    padding: 0px;
    qproperty-iconSize: 14px 14px;
}}

/* ----- Import dialog origin cards -------------------------------- */
QPushButton#cranioz\\.import_dialog\\.origin_card {{
    background-color: {c.background_panel};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    min-height: 24px;
    max-height: 24px;
    padding: 0 4px;
    text-align: left;
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_medium};
}}

QPushButton#cranioz\\.import_dialog\\.origin_card:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_focus};
}}

QPushButton#cranioz\\.import_dialog\\.origin_card:checked {{
    background-color: {c.background_elevated};
    border: {b.width_focus}px solid {c.border_focus};
}}

QPushButton#cranioz\\.import_dialog\\.origin_card[disabled-origin="true"] {{
    background-color: {c.background_application};
    color: {c.text_disabled};
    border-color: {c.border_subtle};
}}

QPushButton#cranioz\\.import_dialog\\.origin_card:disabled {{
    background-color: {c.background_application};
    color: {c.text_disabled};
    border-color: {c.border_subtle};
}}

QToolButton#cranioz\\.import_dialog\\.more::menu-indicator {{
    image: none;
    width: 0px;
    height: 0px;
}}

/* ----- File navigator -------------------------------------------- */
QWidget#cranioz\\.file_navigator {{
    background: transparent;
    border: none;
}}

QWidget#cranioz\\.file_navigator QWidget {{
    font-size: {t.size_caption}pt;
}}

QWidget#cranioz\\.file_navigator\\.navigation {{
    background: transparent;
    border: none;
}}

QLineEdit#cranioz\\.file_navigator\\.path,
QLineEdit#cranioz\\.file_navigator\\.search {{
    min-height: 24px;
    max-height: 24px;
    padding: 0 4px;
    font-size: {t.size_caption}pt;
}}

QWidget#cranioz\\.file_navigator\\.sidebar {{
    background: transparent;
    border: none;
}}

QListWidget#cranioz\\.file_navigator\\.selection_summary {{
    background-color: {c.background_panel};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    outline: none;
    padding: 1px;
}}

QListWidget[role="file-navigator-sidebar-list"] {{
    background: transparent;
    color: {c.text_primary};
    border: none;
    border-radius: 0px;
    outline: none;
    padding: 0px;
}}

QListWidget[role="file-navigator-sidebar-list"]::item {{
    border-radius: {b.radius_control}px;
    padding: 1px 3px;
    font-size: {t.size_caption}pt;
}}

QListWidget#cranioz\\.file_navigator\\.selection_summary::item {{
    border-radius: {b.radius_control}px;
    padding: 1px 4px;
}}

QListWidget[role="file-navigator-sidebar-list"]::item:hover,
QListWidget#cranioz\\.file_navigator\\.selection_summary::item:hover {{
    background-color: {c.background_elevated};
}}

QListWidget[role="file-navigator-sidebar-list"]::item:selected {{
    background-color: {c.interactive_selected};
    color: {c.text_inverse};
}}

QListWidget#cranioz\\.file_navigator\\.selection_summary::item:selected {{
    background: transparent;
    color: {c.text_primary};
}}

/* Compact file-navigator sections preserve hierarchy without nested card spacing. */
QFrame[class="card"][variant="collapsible-section"][density="compact"] {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_subtle};
    border-radius: {b.radius_control}px;
    padding: 0px;
}}

QFrame[density="compact"] QWidget#CraniozCollapsibleSectionHeader {{
    background: transparent;
    border: none;
}}

QFrame[density="compact"] QWidget#CraniozCollapsibleSectionBody {{
    background: transparent;
    border: none;
}}

QFrame[density="compact"] QLabel#CraniozCollapsibleSectionTitle {{
    color: {c.text_primary};
    padding: 0px;
    font-size: {t.size_caption}pt;
    font-weight: {t.weight_medium};
    letter-spacing: 0px;
}}

QFrame[density="compact"] QToolButton[class="compact-icon"] {{
    min-width: 18px;
    max-width: 18px;
    min-height: 18px;
    max-height: 18px;
    qproperty-iconSize: 14px 14px;
}}

/* Tabela de arquivos do navigator: alinha com o visual dos painéis da área. */
QTableView#cranioz\\.file_navigator\\.files {{
    background-color: {c.background_panel};
    alternate-background-color: {c.background_application};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
    gridline-color: {c.border_subtle};
    selection-background-color: {c.interactive_selected};
    selection-color: {c.text_inverse};
    font-size: {t.size_caption}pt;
}}

QTableView#cranioz\\.file_navigator\\.files::item {{
    padding: 1px 4px;
    border: none;
}}

QTableView#cranioz\\.file_navigator\\.files::item:selected {{
    background-color: {c.interactive_selected};
    color: {c.text_inverse};
}}

QHeaderView#cranioz\\.file_navigator\\.files::section {{
    background-color: {c.background_elevated};
    color: {c.text_secondary};
    border: none;
    border-bottom: {b.width_default}px solid {c.border_default};
    border-right: {b.width_default}px solid {c.border_subtle};
    padding: 1px 4px;
    font-weight: {t.weight_medium};
    font-size: {t.size_caption}pt;
}}

QHeaderView#cranioz\\.file_navigator\\.files::section:last {{
    border-right: none;
}}

/* Botões de navegação: ícones silenciosos, sem preenchimento por padrão. */
QToolButton#cranioz\\.file_navigator\\.back_button,
QToolButton#cranioz\\.file_navigator\\.forward_button,
QToolButton#cranioz\\.file_navigator\\.up_button,
QToolButton#cranioz\\.file_navigator\\.refresh_button,
QToolButton#cranioz\\.file_navigator\\.bookmark_button,
QToolButton#cranioz\\.file_navigator\\.settings_button {{
    background-color: transparent;
    color: {c.text_primary};
    border: {b.width_default}px solid transparent;
    border-radius: {b.radius_control}px;
    min-width: 18px;
    max-width: 18px;
    min-height: 18px;
    max-height: 18px;
    padding: 0;
    qproperty-iconSize: 14px 14px;
}}

QToolButton#cranioz\\.file_navigator\\.back_button:hover,
QToolButton#cranioz\\.file_navigator\\.forward_button:hover,
QToolButton#cranioz\\.file_navigator\\.up_button:hover,
QToolButton#cranioz\\.file_navigator\\.refresh_button:hover,
QToolButton#cranioz\\.file_navigator\\.bookmark_button:hover,
QToolButton#cranioz\\.file_navigator\\.settings_button:hover {{
    background-color: {c.background_elevated};
    border-color: {c.border_default};
}}

QToolButton#cranioz\\.file_navigator\\.back_button:pressed,
QToolButton#cranioz\\.file_navigator\\.forward_button:pressed,
QToolButton#cranioz\\.file_navigator\\.up_button:pressed,
QToolButton#cranioz\\.file_navigator\\.refresh_button:pressed,
QToolButton#cranioz\\.file_navigator\\.bookmark_button:pressed,
QToolButton#cranioz\\.file_navigator\\.settings_button:pressed {{
    background-color: {c.background_input};
    border-color: {c.interactive_default};
}}

QToolButton#cranioz\\.file_navigator\\.back_button:disabled,
QToolButton#cranioz\\.file_navigator\\.forward_button:disabled,
QToolButton#cranioz\\.file_navigator\\.up_button:disabled,
QToolButton#cranioz\\.file_navigator\\.refresh_button:disabled,
QToolButton#cranioz\\.file_navigator\\.bookmark_button:disabled,
QToolButton#cranioz\\.file_navigator\\.settings_button:disabled {{
    color: {c.text_disabled};
}}

/* ----- View overlay controls ------------------------------------- */
QWidget[class="slice-control-overlay"] {{
    background: transparent;
}}

QFrame[class="slice-control-panel"] {{
    background-color: {c.background_panel};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
}}

QLabel[class="slice-control-value"] {{
    background: transparent;
    color: {c.text_secondary};
    font-size: {t.size_caption}pt;
}}

QSlider[class="slice-control-slider"] {{
    background: transparent;
    min-height: 20px;
    max-height: 20px;
}}

QSlider[class="slice-control-slider"]::groove:horizontal {{
    height: 2px;
    background-color: {c.background_input};
    border: none;
    border-radius: 1px;
}}

QSlider[class="slice-control-slider"]::sub-page:horizontal {{
    height: 2px;
    background-color: {c.interactive_default};
    border-radius: 1px;
}}

QSlider[class="slice-control-slider"]::add-page:horizontal {{
    height: 2px;
    background: transparent;
}}

QSlider[class="slice-control-slider"]::handle:horizontal {{
    width: 12px;
    margin: -5px 0;
    background-color: {c.text_primary};
    border: {b.width_default}px solid {c.background_elevated};
    border-radius: 6px;
}}

QSlider[class="slice-control-slider"]::handle:horizontal:hover {{
    background-color: {c.interactive_hover};
    border-color: {c.border_focus};
}}

/* ----- Labels ---------------------------------------------------- */
QLabel {{
    color: {c.text_primary};
    background: transparent;
}}

QLabel[role="title"] {{
    font-size: {t.size_label}pt;
    font-weight: {t.weight_semibold};
    color: {c.text_primary};
}}

QLabel[role="subtitle"] {{
    font-size: {t.size_body}pt;
    color: {c.text_secondary};
}}

QLabel[role="caption"] {{
    font-size: {t.size_caption}pt;
    color: {c.text_secondary};
}}

QLabel[class="arrow"] {{
    color: {c.text_secondary};
    padding: 0 2px;
}}

/* ----- Tables ---------------------------------------------------- */
QTableWidget, QTableView {{
    background-color: {c.background_panel};
    alternate-background-color: {c.background_application};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_panel}px;
    gridline-color: {c.border_subtle};
    selection-background-color: {c.interactive_selected};
    selection-color: {c.text_inverse};
}}

QTableWidget::item, QTableView::item {{
    padding: {s.xs}px {s.sm}px;
    border: none;
}}

QTableWidget::item:selected, QTableView::item:selected {{
    background-color: {c.interactive_selected};
    color: {c.text_inverse};
}}

QHeaderView {{
    background-color: {c.background_elevated};
    border: none;
}}

QHeaderView::section {{
    background-color: {c.background_elevated};
    color: {c.text_secondary};
    border: none;
    border-bottom: {b.width_default}px solid {c.border_default};
    border-right: {b.width_default}px solid {c.border_subtle};
    padding: {s.xs}px {s.sm}px;
    font-weight: {t.weight_medium};
}}

QHeaderView::section:last {{
    border-right: none;
}}

QTableCornerButton::section {{
    background-color: {c.background_elevated};
    border: none;
    border-bottom: {b.width_default}px solid {c.border_default};
}}

/* ----- Material Editor (compact density) ------------------------- */
QWidget#material_editor\\.root QLabel,
QWidget#material_editor\\.root QPushButton,
QWidget#material_editor\\.root QLineEdit,
QWidget#material_editor\\.root QPlainTextEdit,
QWidget#material_editor\\.root QComboBox,
QWidget#material_editor\\.root QDoubleSpinBox,
QWidget#material_editor\\.root QCheckBox,
QWidget#material_editor\\.root QTreeWidget,
QWidget#material_editor\\.root QHeaderView,
QWidget#material_editor\\.root QGroupBox {{
    font-size: {t.size_caption}pt;
}}

QWidget#material_editor\\.root QHeaderView::section {{
    font-size: {t.size_caption}pt;
}}

QWidget#material_editor\\.root QLabel[role="title"] {{
    font-size: {t.size_label}pt;
}}

QWidget#object_properties\\.root QLabel,
QWidget#object_properties\\.root QPushButton,
QWidget#object_properties\\.root QLineEdit,
QWidget#object_properties\\.root QPlainTextEdit,
QWidget#object_properties\\.root QComboBox,
QWidget#object_properties\\.root QDoubleSpinBox,
QWidget#object_properties\\.root QCheckBox,
QWidget#object_properties\\.root QTreeWidget,
QWidget#object_properties\\.root QHeaderView {{
    font-size: {t.size_caption}pt;
}}

QWidget#object_properties\\.root QHeaderView::section {{
    font-size: {t.size_caption}pt;
}}

/* ----- Scrollbars ------------------------------------------------ */
QScrollBar:vertical {{
    background-color: {c.background_panel};
    width: 12px;
    margin: 0;
    border: none;
}}

QScrollBar::handle:vertical {{
    background-color: {c.border_default};
    min-height: 24px;
    border-radius: 6px;
    margin: 2px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {c.text_secondary};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
    background: none;
    border: none;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
}}

QScrollBar:horizontal {{
    background-color: {c.background_panel};
    height: 12px;
    margin: 0;
    border: none;
}}

QScrollBar::handle:horizontal {{
    background-color: {c.border_default};
    min-width: 24px;
    border-radius: 6px;
    margin: 2px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {c.text_secondary};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
    background: none;
    border: none;
}}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: none;
}}

/* ----- FlowRow (Home Page flow list) ----------------------------- */
QFrame#home_page_flow_list_flow {{
    background-color: {c.background_elevated};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
}}

QFrame#home_page_flow_list_flow:hover {{
    border-color: {c.interactive_hover};
}}

QFrame#home_page_flow_list_flow[checked="true"] {{
    background-color: {c.background_panel};
    border: {b.width_focus}px solid {c.border_focus};
}}

QFrame#home_page_flow_list_flow[checked="false"] {{
    background-color: {c.background_elevated};
    border: {b.width_default}px solid {c.border_default};
}}

QLabel#home_page_flow_list_step {{
    background-color: {c.background_input};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_subtle};
    border-radius: {b.radius_control}px;
    padding: 4px 8px;
}}

QFrame#home_page_flow_list_separator {{
    color: {c.border_default};
}}

/* ----- Misc ------------------------------------------------------ */
QToolTip {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
    border-radius: {b.radius_control}px;
    padding: {s.xs}px {s.sm}px;
}}

QMenu {{
    background-color: {c.background_elevated};
    color: {c.text_primary};
    border: {b.width_default}px solid {c.border_default};
}}

QMenu::item:selected {{
    background-color: {c.interactive_selected};
    color: {c.text_inverse};
}}
""".strip()
