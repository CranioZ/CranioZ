"""Coordinates workspace module selection with ModuleUISpec materialization."""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cranioz.application.flows.definition import FlowDefinition
from cranioz.ui.workspace.specs.module_ui_spec import ModuleUISpec

if TYPE_CHECKING:
    from cranioz.ui.workspace.structure.modules_segment import ModulesSegment
    from cranioz.ui.workspace.workspace import Workspace

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WorkspaceModule:
    """A module entry exposed by the Workspace Top Bar."""

    module_id: str
    label: str
    ui_spec: ModuleUISpec | None

    @property
    def available(self) -> bool:
        return self.ui_spec is not None


class WorkspaceModuleController:
    """Binds module selection to atomic Workspace composition changes."""

    def __init__(
        self,
        *,
        workspace: Workspace,
        segment: ModulesSegment,
        modules: tuple[WorkspaceModule, ...],
        fallback_spec: ModuleUISpec,
    ) -> None:
        module_ids = [module.module_id for module in modules]
        if len(module_ids) != len(set(module_ids)):
            raise ValueError("workspace modules must have unique module_ids")

        self._workspace = workspace
        self._segment = segment
        self._modules = {module.module_id: module for module in modules}
        self._modules_in_order = modules
        self._open_modules: list[WorkspaceModule] = list(modules)
        self._fallback_spec = fallback_spec
        self._active_module_id: str | None = None

        self._segment.set_selection_required(True)
        self._segment.module_selected.connect(self._on_module_selected)
        self._segment.module_close_requested.connect(self._on_module_close_requested)

    def bind_initial(self) -> str | None:
        """Populate the Top Bar and activate the first available module."""
        self._open_modules = list(self._modules_in_order)
        self._sync_segment_modules()

        first_available = next(
            (module.module_id for module in self._open_modules if module.available),
            None,
        )
        if first_available is None:
            self._workspace.load_spec(self._fallback_spec)
            self._segment.set_selected(None)
            _logger.info("Workspace module selection: no available module; using fallback")
            return None

        self.activate(first_available)
        return first_available

    def activate(self, module_id: str) -> bool:
        """Materialize one module's UI spec, preserving the prior one on failure."""
        module = self._modules.get(module_id)
        if module is None:
            raise KeyError(f"unknown module_id: {module_id!r}")
        if module.ui_spec is None:
            return False

        previous = self._active_module_id
        try:
            self._workspace.load_spec(module.ui_spec)
        except Exception:
            if previous is None:
                self._segment.set_selected(None)
            else:
                self._segment.set_selected(previous)
            raise

        self._active_module_id = module_id
        self._segment.set_selected(module_id)
        _logger.info("Workspace module activated: module_id=%s", module_id)
        return True

    def close_module(self, module_id: str) -> bool:
        """Close a module tab, activating the previous available module if active."""
        if module_id not in self._modules:
            raise KeyError(f"unknown module_id: {module_id!r}")

        index = next(
            (idx for idx, module in enumerate(self._open_modules) if module.module_id == module_id),
            None,
        )
        if index is None:
            return False

        was_active = self._active_module_id == module_id
        self._open_modules.pop(index)
        self._sync_segment_modules()

        if not was_active:
            _logger.info("Workspace module closed: module_id=%s", module_id)
            return True

        target_id = self._next_available_after_close(index)
        if target_id is None:
            self._active_module_id = None
            self._workspace.load_spec(self._fallback_spec)
            self._segment.set_selected(None)
            _logger.info("Workspace module closed: module_id=%s; using fallback", module_id)
            return True

        try:
            self.activate(target_id)
        except Exception:
            self._active_module_id = None
            self._workspace.load_spec(self._fallback_spec)
            self._segment.set_selected(None)
            raise

        _logger.info("Workspace module closed: module_id=%s; activated=%s", module_id, target_id)
        return True

    @property
    def active_module_id(self) -> str | None:
        return self._active_module_id

    def modules(self) -> tuple[WorkspaceModule, ...]:
        return self._modules_in_order

    def open_modules(self) -> tuple[WorkspaceModule, ...]:
        return tuple(self._open_modules)

    def dispose(self) -> None:
        """Disconnect the Top Bar binding before the Workspace is destroyed."""
        with contextlib.suppress(RuntimeError, TypeError):
            self._segment.module_selected.disconnect(self._on_module_selected)
        with contextlib.suppress(RuntimeError, TypeError):
            self._segment.module_close_requested.disconnect(self._on_module_close_requested)

    def _sync_segment_modules(self) -> None:
        unavailable = frozenset(
            module.module_id for module in self._open_modules if not module.available
        )
        self._segment.set_modules(
            tuple((module.module_id, module.label) for module in self._open_modules),
            unavailable_ids=unavailable,
        )

    def _next_available_after_close(self, closed_index: int) -> str | None:
        for idx in range(min(closed_index, len(self._open_modules)) - 1, -1, -1):
            if self._open_modules[idx].available:
                return self._open_modules[idx].module_id
        for idx in range(closed_index, len(self._open_modules)):
            if self._open_modules[idx].available:
                return self._open_modules[idx].module_id
        return None

    def _on_module_selected(self, module_id: str) -> None:
        try:
            self.activate(module_id)
        except Exception:
            _logger.exception("cannot activate workspace module %r", module_id)

    def _on_module_close_requested(self, module_id: str) -> None:
        try:
            self.close_module(module_id)
        except Exception:
            _logger.exception("cannot close workspace module %r", module_id)


def workspace_modules_from_flow(
    flow: FlowDefinition,
    ui_specs: Mapping[str, ModuleUISpec],
    *,
    translate: Callable[[str, str], str],
) -> tuple[WorkspaceModule, ...]:
    """Build ordered module entries from a flow's first occurrence of each module."""
    modules: list[WorkspaceModule] = []
    seen: set[str] = set()

    for step in flow.steps:
        if step.module_id in seen:
            continue
        seen.add(step.module_id)
        fallback_label = step.module_id.replace("_", " ").replace(".", " ").title()
        modules.append(
            WorkspaceModule(
                module_id=step.module_id,
                label=translate(step.name_key, fallback_label),
                ui_spec=ui_specs.get(step.module_id),
            )
        )

    return tuple(modules)
