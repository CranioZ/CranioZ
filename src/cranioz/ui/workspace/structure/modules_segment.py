"""ModulesSegment — the center zone of the Workspace Top Bar.

Displays the modules of the active clinical Flow as selectable buttons,
followed by a "+" button to add a module.

The segment does not know what a Flow is. It receives (module_id,
display_label) pairs via ``set_modules`` and reflects the selected
module via ``set_selected``. Each user intention emits a signal:

- ``module_selected(module_id)`` — a module button was clicked.
- ``add_module_requested()`` — the "+" button was clicked.

The MainWindow supplies the modules declared by the selected Flow.
Modules without a ``ModuleUISpec`` are shown as unavailable.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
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
        self._layout.setSpacing(4)

        self._add_button = QPushButton(self)
        self._add_button.setObjectName("workspace.top_bar.modules_segment.add")
        self._add_button.setFlat(True)
        self._add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._add_button.setIcon(self._icon_provider.icon("new"))
        self._add_button.setToolTip(tr("workspace.top_bar.add_module", "Add module"))
        self._add_button.setAccessibleName(tr("workspace.top_bar.add_module", "Add module"))
        self._add_button.setFixedWidth(28)
        self._add_button.clicked.connect(self.add_module_requested)
        self._layout.addWidget(self._add_button)

        self._module_buttons: dict[str, QPushButton] = {}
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
        # Remove existing module buttons (keep the "+" button at the end).
        for button in self._module_buttons.values():
            self._layout.removeWidget(button)
            button.setParent(None)
            button.deleteLater()
        self._module_buttons.clear()
        self._unavailable_ids = unavailable_ids

        previous = self._selected_id
        self._selected_id = None

        for module_id, label in modules:
            button = QPushButton(label, self)
            button.setObjectName(f"workspace.top_bar.modules_segment.module.{module_id}")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            if module_id in unavailable_ids:
                button.setEnabled(False)
                unavailable_text = tr(
                    "workspace.top_bar.module_unavailable",
                    "Module not implemented yet",
                )
                button.setToolTip(unavailable_text)
                button.setAccessibleName(label)
            button.clicked.connect(
                lambda _checked=False, mid=module_id: self._on_module_clicked(mid)
            )
            # Insert before the "+" button so it stays at the end.
            self._layout.insertWidget(self._layout.count() - 1, button)
            self._module_buttons[module_id] = button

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
            button.setChecked(mid == module_id)
        self.modules_changed.emit()

    def selected_module_id(self) -> str | None:
        return self._selected_id

    def module_ids(self) -> tuple[str, ...]:
        return tuple(self._module_buttons.keys())

    def available_module_ids(self) -> tuple[str, ...]:
        return tuple(mid for mid in self._module_buttons if mid not in self._unavailable_ids)

    # ----- Internals ------------------------------------------------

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
