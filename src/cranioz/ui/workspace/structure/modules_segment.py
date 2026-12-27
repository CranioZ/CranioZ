"""ModulesSegment — the center zone of the Workspace Top Bar.

Displays the modules of the active clinical Flow as selectable buttons,
followed by a "+" button to add a module.

The segment does not know what a Flow is. It receives (module_id,
display_label) pairs via ``set_modules`` and reflects the selected
module via ``set_selected``. Each user intention emits a signal:

- ``module_selected(module_id)`` — a module button was clicked.
- ``module_close_requested(module_id)`` — a module's close button was clicked.
- ``add_module_requested()`` — the "+" button was clicked.

The MainWindow supplies the modules declared by the selected Flow.
Modules without a ``ModuleUISpec`` are shown as unavailable.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QWidget,
)

from cranioz.infrastructure.i18n import tr
from cranioz.ui.icons.provider import IconProvider


class ModulesSegment(QWidget):
    """Center zone of the Workspace Top Bar."""

    module_selected = Signal(str)
    module_close_requested = Signal(str)
    add_module_requested = Signal()
    modules_changed = Signal()

    def __init__(
        self,
        icon_provider: IconProvider,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_provider = icon_provider
        self.setObjectName("workspace.top_bar.modules_segment")
        self.setProperty("class", "top-overlay-content")

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(2)

        self._add_button = QPushButton(self)
        self._add_button.setObjectName("workspace.top_bar.modules_segment.add")
        self._add_button.setFlat(True)
        self._add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._add_button.setIcon(self._icon_provider.icon("new"))
        self._add_button.setIconSize(QSize(12, 12))
        self._add_button.setToolTip(tr("workspace.top_bar.add_module", "Add module"))
        self._add_button.setAccessibleName(tr("workspace.top_bar.add_module", "Add module"))
        self._add_button.setFixedSize(24, 24)
        self._add_button.clicked.connect(self.add_module_requested)
        self._layout.addWidget(self._add_button)

        self._module_tabs: dict[str, QWidget] = {}
        self._module_buttons: dict[str, QPushButton] = {}
        self._close_buttons: dict[str, QPushButton] = {}
        self._unavailable_ids: frozenset[str] = frozenset()
        self._selected_id: str | None = None
        self._selection_required = False

    # ----- Public API -----------------------------------------------

    def set_modules(
        self,
        modules: tuple[tuple[str, str], ...],
        *,
        unavailable_ids: frozenset[str] = frozenset(),
    ) -> None:
        """Rebuild the segment from (module_id, display_label) pairs.

        The current selection is preserved when the selected module is
        still present. Otherwise the selection is cleared.

        Block 5.5: emits ``modules_changed`` once at the end, so the
        Workspace can reapply splitter sizes (the Top Bar's minimum
        width depends on the number of modules).
        """
        # Remove existing module tabs (keep the add button at the end).
        for tab in self._module_tabs.values():
            self._layout.removeWidget(tab)
            tab.setParent(None)
            tab.deleteLater()
        self._module_tabs.clear()
        self._module_buttons.clear()
        self._close_buttons.clear()
        self._unavailable_ids = unavailable_ids

        previous = self._selected_id
        self._selected_id = None

        close_text = tr("workspace.top_bar.close_module", "Close module")

        for module_id, label in modules:
            tab, button, close_button = self._build_module_tab(
                module_id,
                label,
                is_unavailable=module_id in unavailable_ids,
                close_text=close_text,
            )
            # Insert before the add button so it stays at the end.
            self._layout.insertWidget(self._layout.count() - 1, tab)
            self._module_tabs[module_id] = tab
            self._module_buttons[module_id] = button
            self._close_buttons[module_id] = close_button

        if (
            previous is not None
            and previous in self._module_buttons
            and previous not in self._unavailable_ids
        ):
            self.set_selected(previous)

        # Emit once at the end. The selection restoration above may
        # already have emitted via set_selected(); a second emission
        # is harmless (the Workspace handler is idempotent) but
        # skipping it when no selection was restored keeps the
        # no-op case quiet.
        if (
            previous is None
            or previous not in self._module_buttons
            or previous in self._unavailable_ids
        ):
            self.modules_changed.emit()

    def set_selection_required(self, required: bool) -> None:
        """Keep one module selected when the caller owns module activation."""
        self._selection_required = required

    def set_selected(self, module_id: str | None) -> None:
        """Mark a module as selected.

        The selection is mutually exclusive: selecting one button
        unchecks all others. ``None`` clears the selection.

        Block 5.5: emits ``modules_changed`` once at the end, so the
        Workspace can reapply splitter sizes.
        """
        if module_id is not None and module_id not in self._module_buttons:
            raise KeyError(f"unknown module_id: {module_id!r}")
        if module_id is not None and module_id in self._unavailable_ids:
            raise ValueError(f"module_id is unavailable: {module_id!r}")
        self._selected_id = module_id
        for mid, button in self._module_buttons.items():
            is_selected = mid == module_id
            button.setChecked(is_selected)
            tab = self._module_tabs[mid]
            if tab.property("selected") != is_selected:
                tab.setProperty("selected", is_selected)
                style = tab.style()
                style.unpolish(tab)
                style.polish(tab)
                tab.update()
        self.modules_changed.emit()

    def selected_module_id(self) -> str | None:
        return self._selected_id

    def module_ids(self) -> tuple[str, ...]:
        return tuple(self._module_buttons.keys())

    def available_module_ids(self) -> tuple[str, ...]:
        return tuple(mid for mid in self._module_buttons if mid not in self._unavailable_ids)

    # ----- Internals ------------------------------------------------

    def _build_module_tab(
        self,
        module_id: str,
        label: str,
        *,
        is_unavailable: bool,
        close_text: str,
    ) -> tuple[QWidget, QPushButton, QPushButton]:
        tab = QWidget(self)
        tab.setObjectName(f"workspace.top_bar.modules_segment.tab.{module_id}")
        tab.setProperty("class", "module-tab")
        tab.setProperty("selected", False)
        tab.setProperty("unavailable", is_unavailable)
        tab.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        tab_layout = QHBoxLayout(tab)
        tab_layout.setContentsMargins(0, 0, 2, 0)
        tab_layout.setSpacing(0)

        button = QPushButton(label, tab)
        button.setObjectName(f"workspace.top_bar.modules_segment.module.{module_id}")
        button.setProperty("role", "module-tab-button")
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        if is_unavailable:
            button.setEnabled(False)
            unavailable_text = tr(
                "workspace.top_bar.module_unavailable",
                "Module not implemented yet",
            )
            button.setToolTip(unavailable_text)
            button.setAccessibleName(label)
        button.clicked.connect(lambda _checked=False, mid=module_id: self._on_module_clicked(mid))

        close_button = QPushButton(tab)
        close_button.setObjectName(f"workspace.top_bar.modules_segment.close.{module_id}")
        close_button.setProperty("role", "module-tab-close")
        close_button.setFlat(True)
        close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        close_button.setIcon(self._icon_provider.icon("close_module"))
        close_button.setIconSize(QSize(12, 12))
        close_button.setFixedSize(16, 16)
        close_button.setToolTip(close_text)
        close_button.setAccessibleName(
            tr(
                "workspace.top_bar.close_module_accessible_name",
                "Close module: {module}",
                module=label,
            )
        )
        close_button.clicked.connect(
            lambda _checked=False, mid=module_id: self.module_close_requested.emit(mid)
        )

        tab_layout.addWidget(button)
        tab_layout.addWidget(close_button)
        return tab, button, close_button

    def _on_module_clicked(self, module_id: str) -> None:
        # setCheckable(True) already toggled the button. If the user
        # clicked the currently-selected module, Qt unchecks it; we
        # interpret that as "deselect" and keep it consistent.
        button = self._module_buttons[module_id]
        if self._selection_required and module_id == self._selected_id:
            button.setChecked(True)
            return
        if not button.isChecked():
            self.set_selected(None)
            return
        self.set_selected(module_id)
        self.module_selected.emit(module_id)
