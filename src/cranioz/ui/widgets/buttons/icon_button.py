"""Reusable icon-only action button widget."""

from __future__ import annotations

from typing import override

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QToolButton, QWidget

from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState

_DEFAULT_BUTTON_SIZE = 28
_MIN_ICON_SIZE = 12
_ICON_PADDING = 8


class IconButton(QToolButton):
    """Compact icon button styled through the global theme stylesheet.

    Supports optional checkable state, configurable square dimensions, and
    logical icon resolution via an injected :class:`IconProvider`. When no
    provider is supplied or the resolved icon is null, falls back to a text
    glyph so the control remains legible.
    """

    def __init__(
        self,
        icon_name: str,
        icon_provider: IconProvider | None = None,
        tooltip: str = "",
        *,
        size: int = _DEFAULT_BUTTON_SIZE,
        checkable: bool = False,
        checked: bool = False,
        enabled: bool = True,
        accessible_name: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_name = icon_name
        self._icon_provider = icon_provider
        self._button_size = size

        self.setProperty("class", "icon-button")
        self.setAutoRaise(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(checkable)
        self.setChecked(checked)
        self.setEnabled(enabled)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)

        if tooltip:
            self.setToolTip(tooltip)
        self.setAccessibleName(accessible_name or tooltip or icon_name)

        self.set_button_size(size)
        self.refresh_icon()

    def icon_name(self) -> str:
        """Return the logical icon name currently configured."""
        return self._icon_name

    def set_icon_name(self, icon_name: str) -> None:
        """Change the logical icon name and refresh the rendered icon."""
        if icon_name == self._icon_name:
            return
        self._icon_name = icon_name
        if not self.accessibleName():
            self.setAccessibleName(icon_name)
        self.refresh_icon()

    def set_icon_provider(self, icon_provider: IconProvider | None) -> None:
        """Replace the icon provider and refresh the rendered icon."""
        self._icon_provider = icon_provider
        self.refresh_icon()

    def button_size(self) -> int:
        """Return the square button dimension in device-independent pixels."""
        return self._button_size

    def set_button_size(self, size: int) -> None:
        """Resize the button and its icon proportionally."""
        if size <= 0:
            raise ValueError(f"IconButton size must be positive, got {size}")
        self._button_size = size
        icon_dim = max(_MIN_ICON_SIZE, size - _ICON_PADDING)
        self.setFixedSize(size, size)
        self.setIconSize(QSize(icon_dim, icon_dim))
        self.refresh_icon()

    def refresh_icon(self) -> None:
        """Re-resolve the icon from the provider or apply a text fallback."""
        state = IconState.DISABLED if not self.isEnabled() else IconState.DEFAULT
        icon_dim = max(_MIN_ICON_SIZE, self._button_size - _ICON_PADDING)

        if self._icon_provider is not None and self._icon_name:
            resolved = self._icon_provider.icon(self._icon_name, size=icon_dim, state=state)
            if not resolved.isNull():
                self.setIcon(resolved)
                self.setText("")
                self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
                return
            glyph = self._icon_provider.text_glyph(self._icon_name)
            if glyph:
                self.setIcon(QIcon())
                self.setText(glyph)
                self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
                return

        self.setIcon(QIcon())
        fallback = self._icon_name[:1].upper() if self._icon_name else ""
        self.setText(fallback)
        self.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextOnly
            if fallback
            else Qt.ToolButtonStyle.ToolButtonIconOnly
        )

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self.refresh_icon()
