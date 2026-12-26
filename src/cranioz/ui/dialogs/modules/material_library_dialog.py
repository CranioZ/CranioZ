"""Dialog shell for managing and selecting material presets."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QSplitter, QVBoxLayout, QWidget

from cranioz.ui.dialogs.base.base_dialog import BaseDialog
from cranioz.ui.icons.catalog import svg_icon_path
from cranioz.ui.icons.provider import IconProvider
from cranioz.ui.icons.state import IconState
from cranioz.ui.icons.svg import default_svg_icons_root

_DEFAULT_WIDTH = 900
_DEFAULT_HEIGHT = 500
_MIN_WIDTH = 600
_MIN_HEIGHT = 400
_ACTION_ICON_SIZE = QSize(16, 16)


class MaterialLibraryDialog(BaseDialog[str]):
    """Split-pane dialog hosting a material library manager.

    The dialog remains decoupled from editor implementations by accepting
    pre-built browser and detail panels from its caller.
    """

    def __init__(
        self,
        title: str,
        *,
        browser_panel: QWidget,
        detail_panel: QWidget,
        primary_action: str = "Select",
        cancel_action: str = "Cancel",
        parent: QWidget | None = None,
        window_icon: QIcon | None = None,
        icon_provider: IconProvider | None = None,
    ) -> None:
        self._icon_provider = icon_provider
        resolved_window_icon = (
            window_icon
            if window_icon is not None
            else self._icon("object_list_material")
        )
        super().__init__(
            title,
            parent=parent,
            window_icon=resolved_window_icon,
        )
        self.setObjectName("cranioz.dialog.material_library")
        self._selected_material_id: str | None = None

        self._splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self._splitter.setObjectName("cranioz.dialog.material_library.splitter")
        self._splitter.setChildrenCollapsible(False)
        self._splitter.addWidget(browser_panel)
        self._splitter.addWidget(detail_panel)
        self._splitter.setStretchFactor(0, 2)
        self._splitter.setStretchFactor(1, 3)
        self._splitter.setSizes([340, 520])

        # The splitter owns all vertical space in the content: extra height
        # goes to the panes (and their scroll areas), so inspector sections
        # keep their natural heights instead of being compressed into a
        # short viewport.
        content_wrapper = QWidget(self)
        content_wrapper.setObjectName("cranioz.dialog.material_library.content")
        content_layout = QVBoxLayout(content_wrapper)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(self._splitter, 1)

        self.set_content(content_wrapper)

        cancel_button = self.add_cancel_action(cancel_action)
        cancel_button.setIcon(self._icon("material.close"))
        cancel_button.setIconSize(_ACTION_ICON_SIZE)

        primary_button = self.set_primary_action(primary_action, enabled=False)
        primary_button.setIcon(self._icon("material.select"))
        primary_button.setIconSize(_ACTION_ICON_SIZE)

        self.setMinimumSize(_MIN_WIDTH, _MIN_HEIGHT)
        self.resize(_DEFAULT_WIDTH, _DEFAULT_HEIGHT)

    def _icon(self, name: str) -> QIcon:
        if self._icon_provider is not None:
            icon = self._icon_provider.icon(
                name,
                size=_ACTION_ICON_SIZE.width(),
                state=IconState.DEFAULT,
            )
            if not icon.isNull():
                return icon
        return QIcon(str(svg_icon_path(name, default_svg_icons_root())))

    @property
    def splitter(self) -> QSplitter:
        """Return the main horizontal splitter hosting both panes."""
        return self._splitter

    def selected_material_id(self) -> str | None:
        """Return the identifier currently eligible for selection."""
        return self._selected_material_id

    def set_selected_material_id(self, material_id: str | None) -> None:
        """Update the selected material identifier and primary button state."""
        normalized = material_id if material_id else None
        self._selected_material_id = normalized
        if self._primary_button is not None:
            self.set_primary_action_enabled(normalized is not None)

    def _build_request(self) -> str | None:
        return self._selected_material_id
