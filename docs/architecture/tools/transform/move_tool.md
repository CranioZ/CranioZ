# Move Tool — Architectural Specification

**Status:** Draft Specification  
**Scope:** Interactive Translation of Scene Objects  
**Identifier:** `core.move`  
**Related documents:**
- `docs/architecture/tools/tools.md`
- `docs/architecture/tools/list_tools.md`
- `docs/architecture/tools/tool_properties_editor.md`
- `docs/architecture/editors/transform/transform_editor.md`
- `docs/architecture/scene/scene.md`
- `docs/architecture/commands/commands.md`

## 1. Purpose

The **Move Tool** (`core.move`) is an `InteractiveTool` that provides interactive spatial translation of selected objects in the Scene.

It belongs to the Global Core Tools set. Its category, presentation region, localized labels, and icon are defined by the central Tool catalog (`list_tools.md`). Its identity is independent of its presentation position or user-facing properties.

The Move Tool does not own transforms, implement geometric domain operations, or mutate the Scene directly. It captures user interaction, prepares a translation operation, and dispatches a Command through the Application infrastructure.

The Move Tool and Transform Editor share the same canonical translation Command (`TranslateObjectsCommand`), ensuring consistent transformation behavior across interactive manipulation and numerical editing.

## 2. Architectural Position

| Component | Responsibility |
|---|---|
| Scene | Owns Scene-specific object transforms and spatial hierarchy |
| SelectionService | Provides the current selection |
| Application layer | Resolves effective targets and validates operation eligibility |
| Move Tool | Captures interaction and prepares translation operations |
| ToolManager | Manages Tool activation and ToolSession lifecycle |
| TransformPreviewService | Coordinates temporary transformation previews |
| CommandDispatcher | Dispatches the translation Command |
| CommandHandler | Authorizes and validates the operation |
| Application Core | Coordinates transactions, Undo/Redo, and events |
| Rendering Adapter | Presents temporary previews and committed spatial state |

The Tool receives its dependencies through `ToolContext`, including the Scene, selection, editor, and applicable permissions.

The Move Tool must not access CommandHandlers, CommandBus, transaction infrastructure, or rendering actors directly.

Temporary visual manipulation must use the preview infrastructure. Persistent translations must always follow the Command architecture.

## 3. Tool Identity

| Property | Definition |
|---|---|
| Identifier | `core.move` |
| Type | `InteractiveTool` |
| Category | Modeling |
| Presentation | Defined by the Tool catalog |
| Localization | Defined through the localization system |
| Operation | Rigid translation |
| Confirmation | Automatic on pointer release |

The identifier is stable and independent of the localized label, icon, presentation region, and configurable properties.

The Tool catalog is the authoritative source for presentation metadata. This document defines the Tool's behavior and architectural responsibilities.

## 4. Transformation Model

The Move Tool supports rigid translation only.

It does not expose rotation, scaling, shear, or mirroring.

Translation represents a spatial displacement applied to an object or group of objects in a defined reference frame.

The following invariants apply:

- Translation values are expressed in millimetres (mm).
- Object transforms are Scene-specific.
- The same Domain Object may have different transforms in different Scenes.
- The Scene is authoritative for persistent spatial transforms.
- Transform representation and coordinate conventions follow the Geometry architecture.
- Hierarchical transformations propagate through spatial composition without independently modifying descendant local transforms.

The Move Tool operates on translation deltas rather than maintaining an independent authoritative transform representation.

## 5. Selection Context and Tool Availability

The Move Tool operates on the current `SelectionContext` provided through `ToolContext.selection`.

Selection is Application/UI state and is not stored in the Scene Core.

### 5.1 Availability, Activation, and Interaction Readiness

Three distinct conditions govern Tool operation:

| Condition | Meaning |
|---|---|
| Available | The Tool is registered and permitted in the current application context |
| Activated | The Tool is the current interaction mode |
| Interaction-ready | A valid set of transformable targets is available for manipulation |

Activation does not require an existing selection.

The Tool may remain activated while the user changes the selection. When no valid targets exist, the Tool displays no manipulator and cannot initiate a drag.

A selection change may make the Tool interaction-ready without requiring reactivation.

The absence of a selection or the presence of ineligible objects does not, by itself, deactivate the Tool.

### 5.2 Manipulator Presentation

| Selection context | Behavior |
|---|---|
| No selection | No manipulator is displayed |
| Selection without effective transformable targets | No manipulator is displayed; the restriction is communicated when applicable |
| One transformable hierarchy root | Manipulator displayed at the object's transform position |
| Multiple transformable hierarchy roots | Manipulator displayed at the center of their combined bounding box |

For multiple selection, the bounding box is calculated from the effective transformation targets.

The manipulator is an interaction representation and does not alter the underlying object transforms.

## 6. Reference Frames and Manipulator Orientation

The Move Tool supports two interaction reference frames:

- **Local:** Manipulator