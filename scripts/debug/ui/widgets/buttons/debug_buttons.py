"""Visual debug harness for CranioZ button widgets.

Run with::

    uv run python scripts/debug/ui/widgets/buttons/debug_buttons.py

This is a manual inspection tool, not an automated test. It previews
``IconButton`` and ``PrimaryButton`` across Dark and Light themes, with live
SVG icons from the application catalog, fallback text glyphs, interactive
state controls, and a signal log.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus
from cranioz.infrastructure.configuration import InMemoryConfigurationStoreProvider
from cranioz.settings.preferences import builtin_setting_definitions
from cranioz.ui.icons.svg import SvgIconProvider, default_svg_icons_root
from cranioz.ui.icons.unicode import UnicodeIconProvider
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import ThemeMode
from cranioz.ui.widgets.buttons import IconButton, PrimaryButton


def _make_card(title: str, description: str) -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setFrameShape(QFrame.Shape.StyledPanel)
    card.setProperty("class", "card")

    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(10)

    heading = QLabel(title)
    heading.setProperty("role", "title")
    layout.addWidget(heading)

    desc = QLabel(description)
    desc.setProperty("role", "caption")
    desc.setWordWrap(True)
    layout.addWidget(desc)
    return card, layout


class DebugButtonsWindow(QWidget):
    """Interactive visual showcase for IconButton and PrimaryButton."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CranioZ — Buttons Visual Debug")
        self.resize(860, 560)

        configuration = ConfigurationManager(
            store_provider=InMemoryConfigurationStoreProvider(),
            event_publisher=EventBus(),
        )
        for definition in builtin_setting_definitions():
            configuration.register_definition(definition)

        self._theme_service = ThemeService(
            configuration_manager=configuration,
            configuration_context=ConfigurationContext(application_id="cranioz"),
            default_mode=ThemeMode.DARK,
        )
        unicode_provider = UnicodeIconProvider(theme_service=self._theme_service)
        self._icon_provider = SvgIconProvider(
            theme_service=self._theme_service,
            icons_root=default_svg_icons_root(),
            fallback_provider=unicode_provider,
        )

        self._signal_label = QLabel("Last event: —")
        self._signal_label.setProperty("role", "caption")

        self._icon_buttons: list[IconButton] = []
        self._primary_buttons: list[PrimaryButton] = []

        self._theme_combo = QComboBox()
        self._theme_combo.addItem("Dark", ThemeMode.DARK)
        self._theme_combo.addItem("Light", ThemeMode.LIGHT)
        self._theme_combo.currentIndexChanged.connect(self._on_theme_changed)

        self._build_ui()
        self._apply_theme(ThemeMode.DARK)

    def _build_ui(self) -> None:
        header = QHBoxLayout()
        title = QLabel("Buttons Visual Debug")
        title.setProperty("role", "title")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(QLabel("Theme:"))
        header.addWidget(self._theme_combo)

        icon_card, icon_layout = _make_card(
            "IconButton",
            "Square transparent QToolButton supporting checkable state, configurable size, "
            "and IconProvider resolution with text fallback.",
        )
        icon_row = QHBoxLayout()
        icon_row.setSpacing(16)

        btn_home = IconButton("home", self._icon_provider, tooltip="Home")
        btn_home.clicked.connect(lambda: self._log("IconButton(home).clicked"))

        btn_settings = IconButton(
            "settings",
            self._icon_provider,
            tooltip="Settings",
            checkable=True,
        )
        btn_settings.toggled.connect(
            lambda checked: self._log(f"IconButton(settings).toggled({checked})")
        )

        btn_lock = IconButton(
            "object_list_lock",
            self._icon_provider,
            tooltip="Lock",
            checkable=True,
            checked=True,
        )
        btn_lock.toggled.connect(
            lambda checked: self._log(f"IconButton(object_list_lock).toggled({checked})")
        )

        btn_disabled = IconButton(
            "object_list_delete",
            self._icon_provider,
            tooltip="Delete (disabled)",
            enabled=False,
        )
        btn_disabled.clicked.connect(lambda: self._log("IconButton(delete).clicked"))

        btn_large = IconButton(
            "plus",
            self._icon_provider,
            tooltip="Add (size 36)",
            size=36,
        )
        btn_large.clicked.connect(lambda: self._log("IconButton(plus, 36).clicked"))

        btn_fallback = IconButton(
            "edit",
            tooltip="Fallback without provider",
        )
        btn_fallback.clicked.connect(lambda: self._log("IconButton(fallback).clicked"))

        self._icon_buttons.extend(
            [btn_home, btn_settings, btn_lock, btn_disabled, btn_large]
        )

        for label, button in (
            ("Default", btn_home),
            ("Checkable", btn_settings),
            ("Checked", btn_lock),
            ("Disabled", btn_disabled),
            ("Size 36", btn_large),
            ("No provider", btn_fallback),
        ):
            icon_row.addWidget(self._build_column(label, button))
        icon_row.addStretch(1)
        icon_layout.addLayout(icon_row)

        toggle_delete = QCheckBox("Enable Delete IconButton")
        toggle_delete.toggled.connect(btn_disabled.setEnabled)
        icon_layout.addWidget(toggle_delete, alignment=Qt.AlignmentFlag.AlignLeft)

        primary_card, primary_layout = _make_card(
            "PrimaryButton",
            "Primary call-to-action QPushButton styled via global theme tokens, "
            "with optional logical icon.",
        )
        primary_row = QHBoxLayout()
        primary_row.setSpacing(12)

        btn_continue = PrimaryButton("Continue")
        btn_continue.clicked.connect(lambda: self._log("PrimaryButton(Continue).clicked"))

        btn_start = PrimaryButton(
            "Start",
            icon_name="start",
            icon_provider=self._icon_provider,
            tooltip="Start workflow",
        )
        btn_start.clicked.connect(lambda: self._log("PrimaryButton(Start).clicked"))

        btn_add = PrimaryButton(
            "Add module",
            icon_name="plus",
            icon_provider=self._icon_provider,
        )
        btn_add.clicked.connect(lambda: self._log("PrimaryButton(Add module).clicked"))

        btn_primary_disabled = PrimaryButton(
            "Disabled",
            icon_name="settings",
            icon_provider=self._icon_provider,
            enabled=False,
        )
        btn_primary_disabled.clicked.connect(
            lambda: self._log("PrimaryButton(Disabled).clicked")
        )

        self._primary_buttons.extend(
            [btn_continue, btn_start, btn_add, btn_primary_disabled]
        )

        for button in self._primary_buttons:
            primary_row.addWidget(button)
        primary_row.addStretch(1)
        primary_layout.addLayout(primary_row)

        toggle_primary = QCheckBox("Enable Disabled PrimaryButton")
        toggle_primary.toggled.connect(btn_primary_disabled.setEnabled)
        primary_layout.addWidget(toggle_primary, alignment=Qt.AlignmentFlag.AlignLeft)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(14)
        root.addLayout(header)
        root.addWidget(icon_card)
        root.addWidget(primary_card)
        root.addStretch(1)
        root.addWidget(self._signal_label)

    def _build_column(self, label: str, widget: QWidget) -> QWidget:
        container = QWidget()
        col = QVBoxLayout(container)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(6)
        caption = QLabel(label)
        caption.setProperty("role", "caption")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col.addWidget(widget, alignment=Qt.AlignmentFlag.AlignCenter)
        col.addWidget(caption)
        return container

    def _on_theme_changed(self, _index: int) -> None:
        mode = self._theme_combo.currentData()
        if isinstance(mode, ThemeMode):
            self._apply_theme(mode)

    def _apply_theme(self, mode: ThemeMode) -> None:
        self._theme_service.set_theme_mode(mode)
        self._theme_service.apply()
        self._icon_provider.invalidate_cache()
        for button in self._icon_buttons:
            button.refresh_icon()
        for button in self._primary_buttons:
            button.refresh_icon()
        self._log(f"Theme changed to {mode.value}")

    def _log(self, message: str) -> None:
        self._signal_label.setText(f"Last event: {message}")


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = DebugButtonsWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
