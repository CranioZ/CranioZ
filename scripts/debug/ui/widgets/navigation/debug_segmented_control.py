"""Visual debug harness for the SegmentedControl widget.

Run with::

    uv run python scripts/debug/ui/widgets/navigation/debug_segmented_control.py

This is a manual inspection tool, not an automated test. It demonstrates
``SegmentedControl`` across both visual variants (``accent`` and ``tonal``),
including a simulated theme selector (Sistema / Claro / Escuro) using the SVG
assets in ``src/cranioz/assets/icons/settings/``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.theme.compiler import ThemeCompiler
from cranioz.ui.theme.tokens import DARK_TOKENS, LIGHT_TOKENS, ThemeMode, ThemeName, ThemeTokens
from cranioz.ui.widgets.navigation import SegmentedControl, SegmentItem

_SETTINGS_ICONS_DIR = (
    Path(__file__).resolve().parents[5] / "src" / "cranioz" / "assets" / "icons" / "settings"
)
_FILL_ATTR_RE = re.compile(r'fill="(?:currentColor|current_color|system)"')


def _resolve_system_theme() -> ThemeName:
    app = QGuiApplication.instance()
    if not isinstance(app, QGuiApplication):
        return ThemeName.DARK
    try:
        scheme = app.styleHints().colorScheme()
    except AttributeError:
        return ThemeName.DARK
    scheme_name = getattr(scheme, "name", str(scheme))
    if scheme_name == "Light":
        return ThemeName.LIGHT
    return ThemeName.DARK


class SettingsPreviewIconProvider(IconProvider):
    """Local icon provider for previewing assets under ``assets/icons/settings``.

    Normalizes non-standard ``fill`` placeholders found in the source SVGs
    (``fill="system"`` and ``fill="current_color"``) so all three theme icons
    can be tinted cleanly during manual inspection.
    """

    def __init__(self, tokens: ThemeTokens, *, selected_uses_inverse: bool = True) -> None:
        self._tokens = tokens
        self._selected_uses_inverse = selected_uses_inverse
        self._cache: dict[tuple[str, int, ThemeName, IconState], QIcon] = {}

    def set_tokens(self, tokens: ThemeTokens) -> None:
        self._tokens = tokens
        self._cache.clear()

    def icon(
        self,
        name: str,
        size: int | None = None,
        state: IconState = IconState.DEFAULT,
    ) -> QIcon:
        resolved_size = size if size is not None else 18
        key = (name, resolved_size, self._tokens.name, state)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        path = _SETTINGS_ICONS_DIR / f"{name}.svg"
        if not path.is_file():
            return QIcon()

        color = self._color_for_state(state)
        source = path.read_text(encoding="utf-8")
        tinted = _FILL_ATTR_RE.sub(f'fill="{color}"', source)
        renderer = QSvgRenderer(QByteArray(tinted.encode("utf-8")))
        if not renderer.isValid():
            return QIcon()

        ratio = 1.0
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            ratio = max(1.0, screen.devicePixelRatio())

        pixel_size = max(1, round(resolved_size * ratio))
        pixmap = QPixmap(pixel_size, pixel_size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        try:
            renderer.render(painter, QRectF(0, 0, pixel_size, pixel_size))
        finally:
            painter.end()
        pixmap.setDevicePixelRatio(ratio)

        icon = QIcon(pixmap)
        self._cache[key] = icon
        return icon

    def text_glyph(self, name: str) -> str:
        return {"system": "◐", "light_mode": "☀", "dark_mode": "☾"}.get(name, "?")

    def invalidate_cache(self) -> None:
        self._cache.clear()

    def _color_for_state(self, state: IconState) -> str:
        if state == IconState.SELECTED:
            return (
                self._tokens.colors.text_inverse
                if self._selected_uses_inverse
                else self._tokens.colors.text_primary
            )
        if state == IconState.DISABLED:
            return self._tokens.colors.text_disabled
        return self._tokens.colors.text_secondary


class DebugWindow(QWidget):
    def __init__(self, compiler: ThemeCompiler) -> None:
        super().__init__()
        self._compiler = compiler
        self._current_mode = ThemeMode.DARK
        self._current_tokens: ThemeTokens = DARK_TOKENS

        self._accent_icons = SettingsPreviewIconProvider(
            self._current_tokens,
            selected_uses_inverse=True,
        )
        self._tonal_icons = SettingsPreviewIconProvider(
            self._current_tokens,
            selected_uses_inverse=False,
        )

        self.setWindowTitle("CranioZ — SegmentedControl Visual Debug")
        self.resize(780, 620)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # --- Header / controls --------------------------------------
        header = QHBoxLayout()
        title = QLabel("SegmentedControl Preview")
        title.setProperty("role", "title")
        header.addWidget(title)
        header.addStretch(1)

        self._animated_checkbox = QCheckBox("Animated indicator")
        self._animated_checkbox.setChecked(True)
        self._animated_checkbox.toggled.connect(self._toggle_animation)
        header.addWidget(self._animated_checkbox)
        root.addLayout(header)

        # --- Status label -------------------------------------------
        self._status = QLabel("theme_mode: dark | selection_changed: —")
        self._status.setProperty("role", "caption")

        # --- Simulated Theme Setting (icon + text, accent) ----------
        theme_items = [
            SegmentItem("system", "Sistema", icon_name="system", tooltip="Seguir tema do sistema"),
            SegmentItem("light", "Claro", icon_name="light_mode", tooltip="Tema claro"),
            SegmentItem("dark", "Escuro", icon_name="dark_mode", tooltip="Tema escuro"),
        ]
        self._theme_selector = SegmentedControl(
            theme_items,
            icon_provider=self._accent_icons,
            variant="accent",
        )
        self._theme_selector.set_selected("dark")
        self._theme_selector.selection_changed.connect(self._on_theme_selected)

        # --- Simulated Theme Setting (icon + text, tonal) -----------
        self._theme_selector_tonal = SegmentedControl(
            theme_items,
            icon_provider=self._tonal_icons,
            variant="tonal",
        )
        self._theme_selector_tonal.set_selected("dark")
        self._theme_selector_tonal.selection_changed.connect(self._on_theme_selected)

        # --- Icon-only Theme Setting --------------------------------
        self._theme_icon_only = SegmentedControl(
            [
                SegmentItem("system", "", icon_name="system", tooltip="Sistema"),
                SegmentItem("light", "", icon_name="light_mode", tooltip="Claro"),
                SegmentItem("dark", "", icon_name="dark_mode", tooltip="Escuro"),
            ],
            icon_provider=self._accent_icons,
            variant="accent",
            equal_width=False,
        )
        self._theme_icon_only.set_selected("dark")
        self._theme_icon_only.selection_changed.connect(self._on_theme_selected)

        # --- Text-only example (view planes) ------------------------
        self._accent = SegmentedControl(
            [
                SegmentItem("axial", "Axial"),
                SegmentItem("coronal", "Coronal"),
                SegmentItem("sagittal", "Sagittal"),
                SegmentItem("volume", "3D View"),
            ],
            variant="accent",
        )
        self._accent.set_selected("axial")
        self._accent.selection_changed.connect(
            lambda key: self._set_status(f"selection_changed (planes): {key}")
        )

        # --- Tonal variant (text + disabled) ------------------------
        self._tonal = SegmentedControl(
            [
                SegmentItem("day", "Day"),
                SegmentItem("week", "Week"),
                SegmentItem("month", "Month"),
                SegmentItem("year", "Year", enabled=False, tooltip="Unavailable in preview"),
            ],
            variant="tonal",
        )
        self._tonal.set_selected("week")
        self._tonal.selection_changed.connect(
            lambda key: self._set_status(f"selection_changed (tonal): {key}")
        )

        # --- Programmatic controls ----------------------------------
        programmatic_row = QHBoxLayout()
        for key in ("axial", "coronal", "sagittal", "volume"):
            btn = QPushButton(f"Select {key}")
            btn.setProperty("class", "secondary")
            btn.clicked.connect(
                lambda _checked=False, k=key: self._accent.set_selected(k, emit=True)
            )
            programmatic_row.addWidget(btn)
        programmatic_row.addStretch(1)

        # --- Assemble sections --------------------------------------
        self._controls = (
            self._theme_selector,
            self._theme_selector_tonal,
            self._theme_icon_only,
            self._accent,
            self._tonal,
        )
        root.addLayout(
            self._section(
                "Tema — Ícone + Texto (accent)",
                self._theme_selector,
            )
        )
        root.addLayout(
            self._section(
                "Tema — Ícone + Texto (tonal)",
                self._theme_selector_tonal,
            )
        )
        root.addLayout(
            self._section(
                "Tema — Somente Ícones (accent, largura compacta)",
                self._theme_icon_only,
                align_left=True,
            )
        )
        root.addLayout(self._section("Planos — Somente Texto (accent)", self._accent))
        root.addLayout(self._section("Período — Com item desabilitado (tonal)", self._tonal))
        root.addLayout(programmatic_row)
        root.addWidget(self._status)
        root.addStretch(1)

    @staticmethod
    def _section(
        label_text: str,
        widget: QWidget,
        *,
        align_left: bool = False,
    ) -> QVBoxLayout:
        layout = QVBoxLayout()
        layout.setSpacing(6)
        label = QLabel(label_text)
        label.setProperty("role", "subtitle")
        layout.addWidget(label)
        if align_left:
            row = QHBoxLayout()
            row.addWidget(widget)
            row.addStretch(1)
            layout.addLayout(row)
        else:
            layout.addWidget(widget)
        return layout

    def _toggle_animation(self, checked: bool) -> None:
        for control in self._controls:
            control.set_animated(checked)

    def _on_theme_selected(self, key: str) -> None:
        mode = ThemeMode(key)
        self._current_mode = mode
        resolved = (
            ThemeName.LIGHT
            if mode is ThemeMode.LIGHT
            else ThemeName.DARK
            if mode is ThemeMode.DARK
            else _resolve_system_theme()
        )
        self._current_tokens = LIGHT_TOKENS if resolved is ThemeName.LIGHT else DARK_TOKENS
        self._compiler.apply(self._compiler.compile(self._current_tokens))

        self._accent_icons.set_tokens(self._current_tokens)
        self._tonal_icons.set_tokens(self._current_tokens)

        for selector in (self._theme_selector, self._theme_selector_tonal, self._theme_icon_only):
            if selector.selected_key() != key:
                selector.set_selected(key, emit=False)
            selector.refresh_icons()

        self._set_status(f"theme_mode: {mode.value} (resolved: {resolved.value})")

    def _set_status(self, message: str) -> None:
        self._status.setText(f"theme_mode: {self._current_mode.value} | {message}")


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    compiler = ThemeCompiler()
    compiler.apply(compiler.compile(DARK_TOKENS))
    window = DebugWindow(compiler)
    window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
