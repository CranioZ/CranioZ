"""Reusable primary action button widget."""

from __future__ import annotations

from typing import override

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QPushButton, QWidget

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState

_DEFAULT_ICON_SIZE = 16


class PrimaryButton(QPushButton):
    """Primary call-to-action button styled through global theme tokens.

    Optionally renders a logical icon resolved via :class:`IconProvider` while
    keeping styling centralized in ``ThemeCompiler``.
    """

    def __init__(
        self,
        text: str = "",
        *,
        icon_name: str = "",
        icon_provider: IconProvider | None = None,
        tooltip: str = "",
        enabled: bool = True,
        accessible_name: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._icon_name = icon_name
        self._icon_provider = icon_provider

        self.setProperty("class", "primary-button")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAutoDefault(False)
        self.setEnabled(enabled)
        self.setIconSize(QSize(_DEFAULT_ICON_SIZE, _DEFAULT_ICON_SIZE))

        if tooltip:
            self.setToolTip(tooltip)
        if accessible_name:
            self.setAccessibleName(accessible_name)
        elif text:
            self.setAccessibleName(text)

        self.refresh_icon()

    def icon_name(self) -> str:
        """Return the logical icon name currently configured."""
        return self._icon_name

    def set_icon(
        self,
        icon_name: str,
        icon_provider: IconProvider | None = None,
    ) -> None:
        """Set the logical icon name and optionally update the provider."""
        self._icon_name = icon_name
        if icon_provider is not None:
            self._icon_provider = icon_provider
        self.refresh_icon()

    def set_icon_provider(self, icon_provider: IconProvider | None) -> None:
        """Replace the icon provider and refresh the button icon."""
        self._icon_provider = icon_provider
        self.refresh_icon()

    def refresh_icon(self) -> None:
        """Re-resolve the icon from the provider."""
        if self._icon_provider is None or not self._icon_name:
            self.setIcon(QIcon())
            return

        state = IconState.DISABLED if not self.isEnabled() else IconState.DEFAULT
        resolved = self._icon_provider.icon(
            self._icon_name,
            size=_DEFAULT_ICON_SIZE,
            state=state,
        )
        self.setIcon(resolved if not resolved.isNull() else QIcon())

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self.refresh_icon()
