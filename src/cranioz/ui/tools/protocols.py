"""Tool System protocols and contracts.

Defines ActionTool, InteractiveTool, ToolManager, ToolSession, and related
types for the CranioZ Tool System.

These protocols are intentionally small and dependency-free (no Qt).
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from cranioz.ui.tools.registry.tool_definition import Tool, ToolContext


@runtime_checkable
class ToolResult(Protocol):
    """Result of a Tool interaction.

    Distinct from CommandResult: covers the interaction lifecycle,
    not the final outcome of an underlying Command.
    """

    interaction_status: str  # "completed" | "cancelled" | "interrupted"
    command_result: Any | None
    message: str | None


@runtime_checkable
class ActionTool(Tool, Protocol):
    """A Tool representing a discrete action.

    Examples: Save, Undo, Add Landmark, Create Plate.
    """

    def execute(self, context: ToolContext) -> ToolResult: ...


@runtime_checkable
class InteractiveTool(Tool, Protocol):
    """A Tool representing a continuous interaction mode.

    Examples: Select, Move, Rotate, Measure, Place Landmark.
    """

    def activate(self, context: ToolContext) -> None: ...

    def deactivate(self, context: ToolContext) -> None: ...

    def handle_event(
        self,
        event: Any,
        context: ToolContext,
    ) -> None: ...


@runtime_checkable
class ToolSession(Protocol):
    """Temporary state associated with a specific Tool interaction.

    Separated from the Tool definition. Holds interaction-scoped data
    such as preview geometry or provisional spatial state.
    """

    tool: Tool
    context: ToolContext

    @property
    def is_active(self) -> bool: ...

    def begin(self) -> None: ...

    def end(self) -> None: ...

    def cancel(self) -> None: ...


@runtime_checkable
class ToolManager(Protocol):
    """Manages interactive Tool activation and deactivation.

    Owns ToolSession lifecycle within an Editor context.
    """

    def activate(self, identifier: str, context: ToolContext) -> None: ...

    def deactivate(self) -> None: ...

    def active_tool(self) -> Tool | None: ...

    def active_session(self) -> ToolSession | None: ...
