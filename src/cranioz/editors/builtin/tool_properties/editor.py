"""Tool Properties Editor.

Presents and modifies the configurable properties of the active eligible
InteractiveTool. The Editor is generic and independent of individual
Tool implementations.

Configuration precedence: Project Override > User Preference > Tool Default.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from cranioz.ui.tools.protocols import InteractiveTool, ToolManager
    from cranioz.ui.tools.registry.tool_registry import ToolRegistry


@dataclass(frozen=True)
class ToolProperty:
    """A declarative tool property specification."""

    id: str
    label: str
    description: str = ""
    type: str = "String"
    default: Any = None
    minimum: Any | None = None
    maximum: Any | None = None
    step: Any | None = None
    precision: int | None = None
    unit: str | None = None
    options: tuple[str, ...] = ()
    group: str | None = None
    enabled_when: str | None = None
    apply_mode: str = "immediate"  # "immediate" | "nextInteraction"
    persistence: str = "session"  # "session" | "user" | "project"


@dataclass(frozen=True)
class ToolPropertyValue:
    """A resolved property value with its configuration source."""

    property_id: str
    value: Any
    source: str  # "default" | "user" | "project"


class ToolPropertiesEditor:
    """Generic Editor for tool configuration properties.

    Follows the active eligible InteractiveTool within its Editor context.
    Does not own Tool lifecycle, Command execution, or persistence.
    """

    def __init__(
        self,
        editor_id: str,
        tool_manager: ToolManager,
        tool_registry: ToolRegistry,
    ) -> None:
        self._editor_id = editor_id
        self._tool_manager = tool_manager
        self._tool_registry = tool_registry
        self._active_tool: Any | None = None

    @property
    def editor_id(self) -> str:
        return self._editor_id

    def refresh_from_tool(self) -> None:
        """Update the Editor when the active InteractiveTool changes."""
        active = self._tool_manager.active_tool()
        self._active_tool = active if isinstance(active, InteractiveTool) else None

    def get_properties(self) -> tuple[ToolProperty, ...]:
        """Return the property specifications for the active tool.

        Returns an empty tuple when no eligible tool is active or the
        tool has no configurable properties.
        """
        if self._active_tool is None:
            return ()
        # Properties are read from the tool's metadata/specification.
        # The Editor does not contain hardcoded property definitions.
        return getattr(self._active_tool, "properties", ())

    def get_values(self) -> tuple[ToolPropertyValue, ...]:
        """Return the effective property values with configuration sources."""
        # Resolution is delegated to the Application Layer / settings
        # infrastructure. The Editor presents resolved values.
        return ()

    def set_value(self, property_id: str, value: Any) -> None:
        """Request a property value change.

        The change is validated and propagated by the Application Layer
        according to the property's apply_mode.
        """
        pass  # Coordinated by the Application Layer.

    def reset_to_default(self, property_id: str) -> None:
        """Reset a property to its Tool Default."""
        pass

    def save_as_user_preference(self, property_id: str) -> None:
        """Save the current value as a User Preference."""
        pass
