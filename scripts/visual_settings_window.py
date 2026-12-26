#!/usr/bin/env python
"""Visual debugging script for the Settings window.

Usage:
    uv run python scripts/visual_settings_window.py

Opens the Preferences Window on the Appearance page and allows toggling the
application stylesheet between DARK and LIGHT for manual inspection.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
)

from cranioz.application.configuration import (
    ConfigurationContext,
    ConfigurationManager,
)
from cranioz.application.event_bus import EventBus
from cranioz.infrastructure.configuration import InMemoryConfigurationStoreProvider
from cranioz.settings.preferences import builtin_setting_definitions
from cranioz.ui.dialogs.settings import SettingsDialog
from cranioz.ui.icons.svg import SvgIconProvider, default_svg_icons_root
from cranioz.ui.icons.unicode import UnicodeIconProvider
from cranioz.ui.theme.compiler import ThemeCompiler
from cranioz.ui.theme.service import ThemeService
from cranioz.ui.theme.tokens import THEME_TOKENS, ThemeMode, ThemeName


def main() -> int:
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(sys.argv)

    configuration = ConfigurationManager(
        store_provider=InMemoryConfigurationStoreProvider(),
        event_publisher=EventBus(),
    )
    for definition in builtin_setting_definitions():
        configuration.register_definition(definition)
    context = ConfigurationContext(application_id="cranioz")
    theme_service = ThemeService(
        configuration_manager=configuration,
        configuration_context=context,
        default_mode=ThemeMode.DARK,
    )
    icon_provider = SvgIconProvider(
        theme_service=theme_service,
        icons_root=default_svg_icons_root(),
        fallback_provider=UnicodeIconProvider(theme_service=theme_service),
    )
    compiler = ThemeCompiler()

    dialog = SettingsDialog(
        icon_provider=icon_provider,
        configuration_manager=configuration,
        configuration_context=context,
    )

    host = QDialog()
    host.setWindowTitle("Settings visual debug")
    layout = QVBoxLayout(host)
    dialog.setWindowFlag(Qt.WindowType.Widget, True)
    dialog.setModal(False)
    layout.addWidget(dialog, 1)

    controls = QHBoxLayout()
    for name, theme_name in (("Dark", ThemeName.DARK), ("Light", ThemeName.LIGHT)):
        button = QPushButton(name)
        button.clicked.connect(
            lambda _checked=False, name=theme_name: app.setStyleSheet(
                compiler.compile(THEME_TOKENS[name]).qss
            )
        )
        controls.addWidget(button)
    controls.addStretch(1)
    layout.addLayout(controls)

    app.setStyleSheet(compiler.compile(THEME_TOKENS[ThemeName.DARK]).qss)
    host.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
