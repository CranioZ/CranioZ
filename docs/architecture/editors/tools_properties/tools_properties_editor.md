# Tool Properties Editor
## Architectural Specification

**Status:** Architectural Specification
**Scope:** Tool Properties Editor and Tool Configuration
**Related documents:** Tool System, Tool Catalog, Editor System, Project, Settings, and Command Specifications

---

## 1. Purpose

The **Tool Properties Editor** is a contextual Editor responsible for presenting and modifying the configurable properties of the active InteractiveTool.

Hosted by the Workspace's Right Area, it provides a generic interface for configuring Tool behavior without requiring individual Tools to implement their own configuration interfaces.

Its responsibilities are to:

- Identify the active InteractiveTool within its Editor context.
- Retrieve and present its declared properties.
- Allow users to modify configurable values.
- Display the effective value and its configuration source.
- Propagate accepted changes according to each property's application mode.

The editor does not implement Tool-specific logic, manage Tool lifecycle, execute Commands, or own configuration persistence.

## 2. Architectural Position

The Tool Properties Editor is a regular Editor within the Editor System.

It communicates with the Tool System and configuration infrastructure through application-level interfaces.

Its responsibilities are distinct from those of the other components:

| Component | Responsibility |
|---|---|
| Tool | Defines interaction behavior and configurable properties |
| ToolManager | Manages Tool activation and deactivation |
| ToolSession | Maintains temporary interaction state |
| Tool Properties Editor | Presents and modifies Tool settings |
| Application Layer | Coordinates configuration updates and contextual validation |
| Settings Infrastructure | Persists user preferences |
| Project Infrastructure | Persists project-specific overrides |

The editor does not own Tool definitions, Tool registration, ToolSession lifecycle, or persistent storage.

## 3. Relationship with the Tool System

The editor primarily works with InteractiveTools.

An InteractiveTool may optionally declare configurable properties. When an eligible InteractiveTool becomes active, the editor presents its configuration.

| Tool Type | Editor Behavior |
|---|---|
| ActionTool | Does not normally populate the editor |
| InteractiveTool without configurable properties | Displays an empty state |
| InteractiveTool with configurable properties | Displays the declared properties |

The editor follows the active Tool within its associated Editor context, independently of whether activation originated from a Toolbar, Menu, Shortcut, or another compatible mechanism.

Tools presented in the Right Toolbar do not populate the Tool Properties Editor. The editor is intended for interaction Tools associated with the Left Toolbar.

The editor must not depend directly on Toolbar selection, visibility, or expansion state.

### 3.1 Tool Identity and Shared Configuration

Configurations are associated with the stable Tool identifier, not with its label, icon, Toolbar position, or Editor location.

When the same Tool implementation is reused in different contexts, its configuration is shared according to the applicable persistence scope.

Context-specific overrides should only be introduced when required by a genuine functional difference.

### 3.2 Multiple Editors

Tool settings are shared by Tool identifier and configuration scope. They are not independently stored for each Editor.

Each Editor maintains its own active Tool context and ToolSession.

If the same Tool is active in multiple Editors, those sessions use the same effective settings while maintaining independent temporary interaction states.

Configuration changes are communicated to affected sessions according to the property's `applyMode`.

## 4. Tool Property Specification

Tools may optionally declare configurable properties through their metadata or associated property specification.

The specification is declarative and independent of the visual implementation of the Tool Properties Editor.

Each property may define:

- `id`: stable property identifier.
- `label`: display name.
- `description`: explanatory text.
- `type`: data type.
- `default`: default value.
- `minimum` / `maximum`: allowed range.
- `step` / `precision`: numeric input constraints.
- `unit`: measurement unit, when applicable.
- `options`: available enumeration values.
- `group`: logical presentation group.
- `enabledWhen`: optional dependency on other properties.
- `applyMode`: when changes take effect.
- `persistence`: applicable configuration scope.

Supported property types may include Boolean, Integer, Float, Enumeration, Range, Color, and Vector.

The editor interprets these declarations and generates the corresponding controls. It must not contain hardcoded property definitions for individual Tools.

### 4.1 Property Categories

Properties are classified by their operational purpose:

**Interaction Properties:** values consumed during direct interaction, such as brush diameter, intensity, precision, and placement tolerance.

**Behavior Properties:** values controlling interaction behavior, such as smoothing, snapping, sensitivity, and axis constraints.

**Operation Parameters:** values consumed by a specific operation or Command, such as plate thickness or implant dimensions.

The classification criterion is the point at which the value is consumed:

- If the value is consumed during continuous interaction, it is a ToolSetting.
- If the value is consumed only when an operation is executed or committed, it is a Command Parameter.

Values adjustable during interaction may be ToolSettings even when they also influence the final Command.

Command Parameters are collected through the appropriate operation workflow and are not automatically persisted as Tool settings.

## 5. Property Dependencies and Context

Property specifications may declare dependencies between properties using simple declarative conditions.

For example, selecting a rectangular brush may enable width and height while disabling diameter.

Conditions must be restricted to comparisons and dependencies between declared property identifiers. Arbitrary expressions or executable scripts are not permitted.

Some constraints depend on external context.

For example, the maximum brush diameter may depend on the dimensions of the loaded volume.

In these cases, the property specification declares the contextual dependency, and the Application Layer resolves the applicable constraints.

The editor presents the resolved values and states but does not query the Scene or implement contextual rules directly.

## 6. Tool Settings and ToolSession

ToolSettings represent reusable configuration values. ToolSession represents temporary state associated with a specific interaction.

| ToolSettings | ToolSession |
|---|---|
| Brush diameter | Cursor position |
| Brush intensity | Active gesture |
| Smoothing preference | Current stroke |
| Axis constraint | Temporary preview |
| Placement tolerance | Provisional geometry |

The Tool Properties Editor modifies ToolSettings. ToolSession consumes the effective settings but does not own or persist them.

### 6.1 Applying Configuration Changes

Each configurable property declares an `applyMode`:

| Mode | Behavior |
|---|---|
| `immediate` | Applies the accepted change immediately, including during an active session when safe |
| `nextInteraction` | Applies the change to the next interaction, preserving the current one |

For example, changing brush diameter during an active stroke must not retroactively modify that stroke when the property uses `nextInteraction`.

The configured value and the value currently consumed by a session may therefore differ temporarily.

The Tool System and application layer coordinate this propagation. The editor does not manipulate ToolSession state directly.

## 7. Configuration and Persistence

Tool configuration is resolved through three levels:

1. **Tool Default:** baseline value declared by the Tool.
2. **User Preference:** persistent user-level override.
3. **Project Override:** project-specific override.

The effective value follows:

`Project Override > User Preference > Tool Default`

### 7.1 Writing Configuration Changes

When a project is open, modifications made in the Tool Properties Editor are stored as Project Overrides by default.

Users may explicitly save a value as a User Preference when they want it to apply across projects.

The editor must indicate the source of each effective value:

- Default
- User
- Project

It must also provide the following configuration actions:

- **Reset to User Preference:** removes the project override and resolves the user preference or Tool Default.
- **Reset to Tool Default:** removes user and project overrides.
- **Save as User Preference:** stores the current value as a user-level preference.

The persistence scope may be restricted by the property specification. Temporary or context-dependent values must not be persisted unless explicitly supported.

### 7.2 Persistence Responsibilities

The Tool Properties Editor does not implement storage.

The Application Layer coordinates configuration resolution and updates, while Settings and Project infrastructure persist their respective values.

Changes may be maintained in memory and persisted through the established settings and project save mechanisms. The implementation should avoid unnecessary writes for every individual adjustment.

Tool configuration is not stored in the Scene.

## 8. Validation and Rejection

Validation is divided between the editor and the Application Layer.

**Declarative validation — Editor**

The editor applies the restrictions explicitly declared by the property specification, including:

- Data type.
- Minimum and maximum.
- Numeric step and precision.
- Available options.
- Basic value formatting.

**Contextual validation — Application Layer**

The application performs authoritative validation based on the current context, including Editor state, Scene contents, selected objects, available capabilities, and applicable clinical or geometric constraints.

The editor's validation does not replace application-level validation.

If a value is rejected:

1. The last accepted value is restored in the interface.
2. The rejected value is not persisted.
3. The user receives an explanatory validation message.

The application layer remains authoritative even when the editor's preliminary validation accepts the value.

## 9. Versioning and Migration

Each Tool property specification must have a `configurationSchemaVersion`.

Property identifiers must remain stable across label changes and presentation changes.

When a Tool's configuration schema evolves:

| Change | Required Behavior |
|---|---|
| Label or description changed | No migration required |
| Property added | Use its declared default |
| Property renamed | Preserve the existing property ID |
| Property removed | Preserve its stored value as a legacy entry |
| Property type changed | Require an explicit migration |
| Property unit changed | Require an explicit conversion when applicable |

Unknown or obsolete configuration keys must not be silently discarded.

Legacy values may be retained without being exposed to the current Tool specification.

If migration cannot be performed safely, the affected property uses its default value and the system records a diagnostic.

Migration belongs to the configuration infrastructure or Application Layer, not to the Tool Properties Editor.

## 10. Lifecycle and Presentation

The editor updates when the active InteractiveTool changes within its associated Editor context.

The expected flow is:

```text
InteractiveTool Activated
          |
          v
       ToolManager
          |
          v
     Editor Context
          |
          v
   Resolve Property Specification
          |
          v
   Resolve Effective Configuration
          |
          v
  Present Tool Properties
          |
          v
     User Modification
          |
          v
   Application Validation
          |
          v
    Update and Propagate
```

When another Tool becomes active, the editor presents its properties without resetting the previous Tool's configuration.

When no eligible Tool is active, or the active Tool has no configurable properties, the editor displays an empty state.

Property grouping, ordering, units, visibility, and enablement are determined by the property specification and presentation rules.

Toolbar expansion or contraction does not affect Tool activation or editor lifecycle.

## 11. Undo and Redo

Tool configuration changes are not included in the Command History by default.

They do not represent Scene modifications and must not be reverted automatically when a clinical Command is undone.

A separate configuration history may be considered in the future, independently of the Command History.

## 12. Architectural Constraints

The implementation must preserve the following principles:

1. The Tool Properties Editor is a generic Editor, independent of individual Tool implementations.
2. It follows the active eligible InteractiveTool within its associated Editor context.
3. Tool settings are shared by Tool identifier and configuration scope, not by Editor.
4. ToolSession state remains independent for each interaction context.
5. Property specifications are declarative and independent of visual controls.
6. ToolSettings remain distinct from Command Parameters and temporary ToolSession state.
7. The editor does not own Tool lifecycle, Command execution, or persistence.
8. Configuration is not stored in the Scene.
9. Property changes follow their declared `applyMode`.
10. Contextual validation is performed by the Application Layer.
11. Configuration precedence and writing scope must remain explicit.
12. Configuration migrations must preserve unknown or legacy values.
13. Configuration changes do not enter Command History by default.
14. New Tools must expose configurable properties without requiring changes to the generic editor.

## 13. Final Definition

The **Tool Properties Editor** is a contextual Editor that presents and modifies the configurable properties declared by the active eligible InteractiveTool.

Tools define their configurable properties and application modes. The editor presents and modifies them. The Application Layer validates changes and coordinates their propagation. Settings and Project infrastructure persist configurations. ToolSession maintains temporary interaction state.

The fundamental principle is:

> Tools declare their properties. The Tool Properties Editor presents them. The Application Layer validates and coordinates changes. Configuration infrastructure preserves them. ToolSession manages temporary interaction state.