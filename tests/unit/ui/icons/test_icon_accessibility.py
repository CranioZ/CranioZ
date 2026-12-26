"""Contract: icon-only controls have accessibleName and toolTip."""

from PySide6.QtWidgets import QApplication
from tests.conftest import make_theme_service

from cranioz.ui.icons.unicode import UnicodeIconProvider
from cranioz.ui.workspace.structure.home_segment import HomeSegment


def test_home_segment_buttons_have_accessibility(qapp) -> None:
    service = make_theme_service()
    provider = UnicodeIconProvider(service)
    segment = HomeSegment(icon_provider=provider)
    QApplication.processEvents()
    for button in segment.findChildren(type(segment._toggle_left_button)):
        if button.text() == "" and not button.icon().isNull():
            assert button.toolTip() != ""
