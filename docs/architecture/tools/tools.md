# CranioZ Tool System
## Architectural Specification

**Status:** Architectural Specification  
**Scope:** Tool System, Toolbar Presentation, and Editor Tool Regions

---

# Part I — Tool System

## 1. Overview

The Tool System defines how user-facing operations and interactions are represented, registered, discovered, activated, and executed within CranioZ.

A Tool is an interaction interface between the user and the application. It exposes an operation or interaction mode without owning the underlying clinical, geometric, or business logic.

The Tool System must support:

- Discrete actions.
- Continuous interactive operations.
- Context-dependent availability.
- Reusable operations across different interface components.
- Tools provided by Core, Modules, and Plugins.
- Integration with Commands, Services, Workflows, Scripts, and MCP.
- Independent interaction lifecycle management.

The central principle is:

> A Tool defines what the user can do. It does not define where the Tool is presented or how the underlying operation is implemented.

## 2. Architectural Principles

The Tool System follows these principles:

1. A Tool is an interaction interface, not a domain object.
2. A Tool is not a Command.
3. A Tool does not structurally belong to an Area, Editor, or Toolbar.
4. A Tool must have a stable identity.
5. A Tool must be discoverable through the Tool Registry.
6. A Tool must be reusable across compatible interaction mechanisms.
7. A Tool may depend on contextual requirements.
8. Interactive Tools must have an independent lifecycle.
9. Temporary interaction state must be separated from the Tool definition.
10. Validation must not depend exclusively on the UI.
11. Modules and Plugins may provide Tools.
12. Tools must not depend on Workspace organization.
13. Commands must remain independent of Tools.
14. Tool execution must be compatible with automation mechanisms.

## 3. Tool, Command, and Service

These concepts have distinct responsibilities.

### Tool

Represents the user interaction or action interface.

Examples:

- Select.
- Move.
- Rotate.
- Measure.
- Add Landmark.
- Create Osteotomy.
- Place Implant.

### Command

Represents an application operation or state change.

Examples:

- AddLandmarkCommand.
- CreateOsteotomyCommand.
- MoveObjectCommand.
- CreateImplantCommand.

Commands must be independent of the UI and may be triggered by Tools, Workflows, Scripts, or MCP.

### Service

Provides specialized application functionality that may be used by Commands or other application components.

The relationship is:

'''text
User
  |
  v
Tool
  |
  v
Command
  |
  v
Application Service
  |
  v
Domain
  |
  v
Application State
'''

A Tool must not implement complex clinical, geometric, or persistence logic.

## 4. Tool Contracts

The Tool contract must remain small and stable.

Conceptually:

'''python
class Tool(Protocol):
    identifier: str
    label: str
    description: str
    icon: str
    category: str

    def is_available(self, context: ToolContext) -> bool: ...

    def is_enabled(self, context: ToolContext) -> bool: ...
'''

The contract may evolve as implementation requirements become clearer.

The framework must avoid unnecessary inheritance and excessive contract complexity.

### 4.1 ActionTool

An ActionTool represents a discrete action.

'''python
class ActionTool(Tool, Protocol):
    def execute(self, context: ToolContext) -> ToolResult: ...
'''

Examples:

- Save.
- Undo.
- Add Landmark.
- Create Plate.
- Calculate Cephalometry.
- Reset View.

### 4.2 InteractiveTool

An InteractiveTool represents a continuous interaction mode.

'''python
class InteractiveTool(Tool, Protocol):
    def activate(self, context: ToolContext) -> None: ...

    def deactivate(self, context: ToolContext) -> None: ...

    def handle_event(
        self,
        event: ToolEvent,
        context: ToolContext,
    ) -> None: ...
'''

Examples:

- Select.
- Move.
- Rotate.
- Measure.
- Place Landmark.
- Define Osteotomy Plane.
- Paint Segmentation.
- Sculpt.
- Place Implant.

### 4.3 Toggle and Stateful Behaviors

Toggle and Stateful describe behavioral characteristics rather than mandatory independent Tool classes.

A Toggle Tool may be modeled as an ActionTool that changes a state.

A Stateful Tool may be modeled as an InteractiveTool whose session maintains additional state.

The architecture should not create a separate class for every possible combination.

## 5. Tool Identity

Every Tool must have a unique and stable identifier.

Examples:

'''text
orthognathic.cephalometry.add_landmark
osteotomy.create_lefort_i
implant.place_implant
visualization.reset_view
'''

The identifier must:

- Remain stable across versions whenever possible.
- Be independent of the user-facing label.
- Be independent of interface position.
- Be independent of the Toolbar in which it appears.
- Be usable by menus, workflows, scripts, plugins, and automation.

Changing a Tool's label must not change its identity.

## 6. Tool Metadata and Presentation

A Tool defines its identity and functional characteristics.

The UI determines how and where it is presented.

Tool metadata may include:

- Identifier.
- Label.
- Description.
- Icon.
- Semantic category.
- Interaction modality.
- Context requirements.
- Parameter specification.

Presentation configuration may include:

- Toolbar region.
- Display order.
- Visual grouping.
- Tool Flyout association.
- Visibility conditions.
- Keyboard shortcuts.
- Menu placement.
- Tooltip configuration.
- Accessibility metadata.

Presentation metadata must not become part of the Tool's operational logic.

### 6.1 Tooltip and Description Presentation

The `description` field is the canonical human-readable explanation of a Tool. It must remain independent of any specific presentation mechanism.

Tooltips are the default mechanism for exposing the `description` in compact presentation contexts such as Toolbars, Tool Flyouts, and menus.

Tooltip behavior must respect the following rules:

- A Tooltip presents the Tool's `label` and `description`.
- A Tooltip may include the associated keyboard shortcut when one is defined.
- A Tooltip may indicate the Tool's current availability and enablement state.
- A Tooltip must not be the sole mechanism for communicating why a Tool is disabled; the reason must also be available through an accessible channel.
- Tooltips are a presentation concern and must not be defined inside the Tool's operational logic.

Presentation contexts that do not display Tools visually (such as a collapsed Toolbar) must not display Tooltips. The collapsed Toolbar remains an empty surface, as defined in Part III.

The exact visual styling, delay, and positioning of Tooltips are UI configuration concerns and must not affect Tool identity or execution.

### 6.2 Accessibility

Tool presentation must provide an accessible equivalent of the Tooltip information for users who cannot rely on hover-based disclosure.

Accessibility metadata may include:

- Accessible name.
- Accessible description.
- Keyboard focus indication.
- Screen-reader announcement of state changes.

Accessibility metadata is presentation configuration and must not alter the Tool contract.

### 6.3 Presentation Region as a Hint

The Toolbar region in which a Tool is intended to appear is a presentation hint, not a structural property of the Tool.

The same Tool may be presented in different regions or contexts when its contextual requirements are satisfied and the UI configuration permits it.

Region assignment must not create duplicated Tool definitions or independent execution mechanisms.

## 7. Tool and Editor

An Editor provides a specialized interaction and presentation environment.

A Tool provides an action or interaction mode that can be used within a compatible Editor.

Examples:

'''text
3D Editor
├── Select
├── Move
├── Rotate
├── Measure
└── Landmark

Cephalometric Editor
├── Add Landmark
├── Move Landmark
├── Remove Landmark
├── Measure Angle
└── Measure Distance
'''

The relationship is:

'''text
Editor → hosts / uses → Tools
'''

Not:

'''text
Tool → structurally belongs to → Editor
'''

An Editor may declare which Tools it requires or supports.

The same Tool may be presented in different Editors whenever its contextual requirements are satisfied.

An Editor may also contain internal Views. Those Views may have their own contextual Tool presentation regions when required by the Editor's functionality.

## 8. Execution Context

Tools may depend on the current application state.

For example, an osteotomy Tool may require:

- An active patient.
- A valid anatomical model.
- A compatible Editor.
- A valid selection.
- An active module.
- Required application capabilities.

ToolContext provides the execution context required by the Tool.

It should not become a monolithic global context.

Contexts may be separated according to functional responsibility.

Conceptually:

'''python
class ToolContext(Protocol):
    @property
    def scene(self) -> SceneContext: ...

    @property
    def selection(self) -> SelectionContext: ...

    @property
    def editor(self) -> EditorContext | None: ...

    @property
    def permissions(self) -> PermissionContext: ...
'''

The `SceneContext` exposed to Tools is a read-only view of the Scene, consistent with the Scene specification. Tools must not mutate Scene state directly. Mutations occur through Commands.

The `SelectionContext` is an Application/UI concern and must not be modeled as Scene state.

Sub-contexts should be resolved explicitly and immutably for the duration of a Tool interaction session. A Tool must not rely on implicit global lookups.

## 9. Availability, Enablement, and State

Availability and enablement are distinct.

**Available:** the Tool is relevant to the current context and may be presented.

**Enabled:** the Tool can be activated or executed immediately.

Example:

'''text
Create Le Fort I Osteotomy

Available: Yes
Enabled:   No
'''

The Tool may be available because the required module and patient are present, but disabled because no valid maxilla has been selected.

The framework should resolve these states.

The UI must not rely on improvised type checks or duplicated contextual logic.

The following states are conceptually distinct:

| State | Meaning |
|---|---|
| Registered | Tool is registered in the system |
| Available | Tool is relevant to the current context |
| Enabled | Tool can currently be activated |
| Active | Tool is executing an interaction session |
| Completed | Interaction has ended |

An ActionTool does not normally require a persistent Active state.

An InteractiveTool may remain active until completed, cancelled, or interrupted.

Availability and enablement evaluation may be frequent in dynamic contexts. Implementations should consider caching and invalidation strategies based on contextual signals rather than recomputing state on every query. Such strategies are implementation concerns and must not alter the Tool contract.

## 10. Tool Execution and Result

A Tool acts as an interaction layer.

It must not concentrate clinical, geometric, or infrastructure logic.

ToolResult represents the result of the Tool interaction, not necessarily the final result of the underlying Command.

Conceptually:

'''python
class ToolResult:
    interaction_status: Literal[
        "completed",
        "cancelled",
        "interrupted",
    ]

    command_result: CommandResult | None
    message: str | None
'''

A Tool may complete its interaction while an asynchronous Command continues executing.

The ToolResult and CommandResult must remain distinct concepts.

The `CommandResult` contract is defined by the Command specification. The Tool must not define its own parallel result model for command outcomes.

### 10.1 Threading and Asynchrony

Recommended policy:

- Interactive Tool input is managed in the UI thread.
- Lightweight Commands may execute synchronously.
- Long-running operations should be dispatched asynchronously when appropriate.
- Preview updates must be synchronized with the UI thread.
- Cancellation must be handled explicitly.
- Commands declare their execution mode.
- CommandExecutor determines how Commands are dispatched.

The Tool should not be responsible for deciding the execution thread of a Command.

### 10.2 Command Feedback and Notifications

Command outcomes may require user-facing feedback beyond the ToolResult itself.

The architecture distinguishes:

- **Interaction feedback:** reported by the Tool through `ToolResult`, covering the interaction lifecycle.
- **Command feedback:** reported by the Command mechanism through structured application errors, confirmation requirements, and command results.
- **Asynchronous feedback:** reported when a Command completes after the Tool interaction has already ended.

The UI layer is responsible for presenting this feedback. The Tool is not responsible for designing notification surfaces.

Notification formatting, severity levels, aggregation of multiple validation errors, and channel selection are defined by the Application notification specification and must not be embedded in individual Tools.

Tools may include a `message` in the ToolResult to communicate interaction-level information. This message must not be used as a substitute for structured Command errors.

## 11. Interactive Tool Lifecycle

Interactive Tools have their own lifecycle.

Conceptually:

'''text
Idle
  |
  v
Activated
  |
  v
Interacting
  |
  +------> Completed
  |
  +------> Cancelled
  |
  +------> Interrupted
  |
  v
Deactivated
'''

### 11.1 ToolSession

The Tool definition must be separated from an individual interaction session.

'''text
Tool        → Tool definition
ToolSession → State of a specific interaction
'''

A ToolSession may contain:

- Tool reference.
- Current interaction state.
- Execution context.
- Start timestamp.
- Finish timestamp.
- Temporary interaction data.

Temporary interaction data may include preview geometry or provisional spatial state. Such data must not be committed to the Scene or the DomainObjectStore unless explicitly confirmed through a Command.

### 11.2 ToolManager

ToolManager manages interactive Tool activation and deactivation.

Conceptually:

'''python
class ToolManager:
    def activate(
        self,
        identifier: str,
        context: ToolContext,
    ) -> None: ...

    def deactivate(self) -> None: ...

    def active_tool(self) -> Tool | None: ...
'''

The implementation must define:

- Whether only one InteractiveTool may be active per Editor.
- How the previous Tool is deactivated.
- How Editor switching affects active sessions.
- How module changes affect active sessions.
- How cancellation and interruption are propagated.

Tool activation state must remain independent of Toolbar expansion state.

## 12. Tool Categories and Groups

Tools may be classified semantically.

Initial categories may include:

- Selection.
- Navigation.
- Measurement.
- Annotation.
- Modeling.
- Planning.
- Segmentation.
- Analysis.
- Visualization.
- Documentation.

A category describes the general nature of a Tool.

A group may organize related Tools for presentation or discovery.

Example:

'''text
Category: Measurement
Group: Cephalometry
Tool: Measure Angle
'''

Grouping must not change Tool identity.

A Tool may also have a presentation-specific group without requiring a new Tool contract.

## 13. Tool Parameters

Some Tools require parameters.

Example:

'''text
Create Plate

thickness     = 1.5 mm
hole_diameter = 2.0 mm
locking       = true
'''

The responsibilities are:

'''text
Tool
  |
  v
Parameter Specification
  |
  v
UI collects values
  |
  v
Concrete Parameters
  |
  v
Command
  |
  v
Domain Validation
'''

The Tool defines or requests the parameters required for the interaction.

The UI collects concrete values.

The Command receives the values required for execution.

The Domain validates model-specific rules.

## 14. Tool Registry and Discovery

CranioZ must provide a Tool registration and discovery mechanism.

Conceptually:

'''python
class ToolRegistry:
    def register(self, tool: Tool) -> None: ...

    def unregister(self, identifier: str) -> None: ...

    def get(self, identifier: str) -> Tool | None: ...

    def find(self, ...) -> list[Tool]: ...

    def list(self) -> list[Tool]: ...
'''

The Registry allows:

- Modules to register Tools.
- Plugins to provide Tools.
- Editors to resolve compatible Tools.
- Toolbars to discover and present Tools.
- Automation systems to discover available operations.

The Registry is a management component, not a Tool contract.

Duplicate identifiers must be rejected unless an explicit override mechanism is defined.

When an override mechanism is defined, it must specify:

- The scope of the override.
- The precedence rules between competing registrations.
- Whether the override is explicit, logged, and reversible.

## 15. Tools Provided by Modules and Plugins

Modules may provide Tools required to expose their functionality.

Example:

'''text
Cephalometry Module
├── Add Landmark
├── Move Landmark
├── Delete Landmark
├── Measure Distance
└── Measure Angle
'''

Plugins may register Tools using the same contracts.

A Tool may be registered without being visible in the current interface.

Its presentation depends on context and UI configuration.

The Tool System must not require a Tool to belong structurally to a Module, Editor, or Toolbar.

## 16. Tool and Capability

A Capability describes a capability offered by a Module or application component.

A Tool represents a way for the user to access functionality through an action or interaction.

Example:

'''text
Capability: cephalometric_analysis

Tools:
├── Add Landmark
├── Measure Angle
└── Calculate Analysis
'''

A Capability may exist without a corresponding Tool.

A generic Tool such as Select does not necessarily represent a specific clinical Capability.

## 17. Tool and MCP

A CranioZ Tool and an MCP Tool are different abstractions.

A CranioZ Tool represents an application action or interaction.

An MCP Tool represents an operation exposed to an external agent through the MCP protocol.

Both may use the same application layer.

'''text
UI Tool                    MCP Tool
   |                          |
   v                          v
Command                    Command
   |                          |
   v                          v
Application Service       Application Service
   |                          |
   v                          v
Domain                     Domain
'''

MCP does not need to control the UI directly.

The same application operations and validations should be reusable by graphical interaction and automation.

## 18. Security and Validation

Tools are not the final security or validation boundary.

Important operations must be validated in the application and domain layers.

'''text
UI Tool
   |
   v
Command
   |
   v
Application Validation
   |
   v
Domain Validation
   |
   v
Operation
'''

The system should consider:

- Input validation.
- Permissions.
- Authorization.
- Auditing.
- Operational limits.
- Confirmation of destructive operations.

This is particularly important for operations triggered through Scripts, Workflows, or MCP.

## 19. Examples

### 19.1 Landmark Tool

'''text
Add Landmark Tool
        |
        v
User selects position
        |
        v
Landmark Position
        |
        v
AddLandmarkCommand
        |
        v
Application Service
        |
        v
Cephalometric Landmark
        |
        v
Scene / Project
'''

The Tool does not need to know persistence details.

### 19.2 Osteotomy Tool

'''text
Define Osteotomy Tool
        |
        v
User selects anatomical region
        |
        v
Interactive Preview
        |
        v
User confirms
        |
        v
CreateOsteotomyCommand
        |
        v
Application Service
        |
        v
Osteotomy Domain Object
        |
        v
Scene Update
'''

The same operation may be triggered by a Toolbar, Menu, Shortcut, Workflow, Script, or MCP.

---

# Part II — Toolbar Presentation System

## 20. Overview

A Toolbar is a UI presentation component responsible for organizing and displaying Tools in a contextual interaction environment.

A Toolbar does not implement the operations represented by its Tools.

It is a presentation space that makes Tools accessible to the user.

The Toolbar:

- Presents Tools.
- Organizes Tools into visual groups.
- Defines their visual order.
- Provides a consistent interaction surface.
- Supports contextual visibility.
- Supports compact and expanded presentation states.
- Supports Tool Flyouts.
- Provides Tooltip and accessibility presentation for its Tools.

The Toolbar does not own Tool identity, execution logic, clinical rules, or application state.

> A Toolbar is a presentation container for Tools, not an independent operational system.

## 21. Toolbar and Editor

Toolbars are associated with the functional context of an Editor.

An Editor may provide Toolbar presentation regions for its own interaction environment.

An Editor may also contain internal Views. When appropriate, those Views may expose contextual Tool presentation regions.

Example:

'''text
3D Editor
├── Toolbar Left
├── Content
│   ├── Viewport
│   └── Internal Views
└── Toolbar Right
'''

The Toolbar configuration is contextual to the Editor or View in which it is presented.

The Editor determines which Tools are relevant to its functionality.

The Toolbar determines how those Tools are presented.

A Tool does not structurally belong to the Editor or Toolbar.

## 22. Functional Toolbar Regions

The CranioZ interface defines two visually distinct Toolbar regions.

### 22.1 Left Toolbar — Tools

The left Toolbar presents Tools primarily responsible for direct interaction and operation.

Examples include:

- Selection.
- Navigation.
- Object manipulation.
- Measurement.
- Annotation.
- Modeling.
- Planning operations.
- Other contextual interaction Tools.

Visual specification:

- White translucent background.
- Gray border.
- Tools displayed inside the expanded Toolbar.
- Empty visual container when collapsed.

### 22.2 Right Toolbar — Controls and Visibility

The right Toolbar presents Tools whose functional role is to control or configure the current Editor, View, or displayed content.

Examples may include:

- Visibility controls.
- Show / Hide operations.
- Display configuration.
- View settings.
- Interaction constraints.
- Contextual presentation controls.

These are still regular CranioZ Tools.

The distinction is functional and presentational. It does not create a separate ControlTool contract, Registry, or execution system.

Visual specification:

- Dark translucent background.
- Gray border.
- Tools displayed inside the expanded Toolbar.
- Empty visual container when collapsed.

### 22.3 Shared Tool System

Both regions use the same Tool System.

'''text
                    Tool Registry
                         |
             +-----------+-----------+
             |                       |
             v                       v
       Left Toolbar             Right Toolbar
       Interaction Tools        Control Tools
             |                       |
             +-----------+-----------+
                         |
                         v
                    User Interface
'''

The distinction between the regions must not create duplicated Tool definitions or independent execution mechanisms.

A Tool's functional role determines its intended presentation region as a hint. The assignment is part of presentation configuration, consistent with Section 6.3.

---

# Part III — Toolbar Visual Behavior

## 23. Toolbar Presentation States

A Toolbar is a single component with two visual presentation states:

- COLLAPSED
- EXPANDED

These states describe the Toolbar's visual presentation only.

They do not describe whether a Tool is registered, enabled, selected, or active.

### 23.1 Collapsed State

In the collapsed state, the Toolbar is represented exclusively by an empty rectangular surface.

Visual requirements:

- White translucent background for the left Toolbar.
- Dark translucent background for the right Toolbar.
- Gray border.
- No Tools.
- No icons.
- No buttons.
- No indicators.
- No internal visual content.
- No Tooltips.

Dimensions:

| Property | Value |
|---|---:|
| Height | 4 cm |
| Width | 0.2 cm |

The collapsed Toolbar must not display a Tool icon or another control as an expansion indicator.

### 23.2 Expanded State

In the expanded state, the same rectangular Toolbar displays its Tools.

Visual requirements:

- Same background color family as its collapsed state.
- Gray border.
- Tools displayed inside the container.
- Consistent visual organization.
- Contextual Tool presentation.
- Tooltips available for each presented Tool.

Dimensions:

| Property | Value |
|---|---:|
| Height | 4 cm |
| Width | 1.57 cm |

### 23.3 State Comparison

| Property | Collapsed | Expanded |
|---|---|---|
| Component | Same Toolbar | Same Toolbar |
| Background | Region-specific | Region-specific |
| Border | Gray | Gray |
| Tools | None | Visible |
| Icons | None | Visible when defined by Tools |
| Tooltips | None | Available |
| Dimensions | 4 × 0.2 cm | 4 × 1.57 cm |

The dimensions represent the visual prototype specification and should be translated into the appropriate implementation units during UI development. Implementation must account for display scaling and DPI so that the Toolbar remains usable across screen configurations.

## 24. Toolbar Expansion and Contraction

The Toolbar supports automatic expansion and contraction.

Defined behavior:

1. The Toolbar initially presents its collapsed state.
2. When the mouse approaches the Toolbar, it expands.
3. When the user clicks outside the Toolbar, it contracts.
4. Expansion and contraction do not activate or deactivate any Tool.

The Toolbar presentation state and Tool activation state are independent.

Example:

'''text
Toolbar State: COLLAPSED
Active Tool: Select

        Mouse approaches
               |
               v

Toolbar State: EXPANDED
Active Tool: Select

        User selects Move
               |
               v

Toolbar State: EXPANDED
Active Tool: Move

        User clicks outside
               |
               v

Toolbar State: COLLAPSED
Active Tool: Move
'''

The example illustrates that Toolbar contraction must not, by itself, deactivate the active InteractiveTool.

The exact behavior for other pointer transitions and focus conditions should be defined during interaction prototyping rather than assumed here.

---

# Part IV — Tool Flyout

## 25. Tool Flyout

A Tool Flyout is a contextual expansion mechanism that presents additional Tool options associated with a parent presentation item.

It allows a compact Toolbar to expose related operations without displaying every available Tool simultaneously.

Example:

'''text
Add 3D Object
       |
       v
   Tool Flyout
       |
       +── Add Cube
       |
       +── Add Cylinder
       |
       +── Add Sphere
'''

Each option represents an independent Tool with its own identity and implementation.

The Flyout groups Tools for presentation purposes only.

It does not create a new Tool hierarchy or merge the identities of the presented Tools.

### 25.1 Responsibilities

The Tool Flyout:

- Presents related Tools.
- Organizes alternative operations.
- Provides contextual access to additional Tools.
- Provides Tooltip and accessibility presentation for its options.
- Maintains the separation between presentation and execution.

The Flyout does not:

- Implement the operations.
- Own the underlying Commands.
- Replace the Tool Registry.
- Create a separate Tool contract.
- Require the options to share the same implementation.

### 25.2 Parent and Child Relationship

The relationship between a parent presentation item and its Flyout options is presentational.

The options remain independent Tools.

The same Tools may be exposed through other compatible presentation mechanisms.

### 25.3 Interaction Semantics

Selecting an option invokes the corresponding Tool.

The presentation behavior of the Flyout after selection is a UI configuration concern. The following semantics must be preserved:

- The Flyout must not remain in a state that implies the parent item itself was executed when only an option was selected.
- The Flyout must not activate or deactivate Tools by virtue of being opened or closed.
- Nested Flyouts, if supported, must preserve the independence of each Tool identity.

Accessibility requirements from Section 6.2 apply to all Flyout options.

### 25.4 Example

'''text
Toolbar
└── Add 3D Object
    └── Tool Flyout
        ├── Cube
        ├── Cylinder
        └── Sphere
'''

Selecting an option invokes the corresponding Tool.

The Flyout is not responsible for the geometric creation operation.

---

# Part V — Architectural Constraints

## 26. Separation of Responsibilities

The architecture must preserve the following responsibilities:

| Component | Responsibility |
|---|---|
| Tool | Defines an action or interaction |
| Command | Represents an application operation or state change |
| Service | Executes specialized application functionality |
| Domain | Defines clinical and fundamental application rules |
| ToolRegistry | Registers and discovers Tools |
| ToolManager | Manages interactive Tool sessions |
| Editor | Provides a functional interaction environment |
| Toolbar | Presents and organizes Tools |
| Tool Flyout | Presents additional related Tools |
| UI Configuration | Defines visual placement and presentation |

## 27. Explicit Architectural Constraints

The implementation must not:

1. Create a separate ControlTool contract.
2. Create a separate Registry for control-oriented Tools.
3. Make Tools structurally belong to Editors or Toolbars.
4. Put clinical or geometric logic inside Toolbars.
5. Make Toolbar expansion activate or deactivate Tools.
6. Make Tool activation depend on Toolbar visibility.
7. Duplicate Tool definitions for different presentation regions.
8. Make Tool Flyouts responsible for executing operations.
9. Duplicate application state inside Toolbar components.
10. Couple Tool identity to its visual label or position.
11. Embed Tooltip content in the Tool's operational logic.
12. Treat Tooltip presentation as a substitute for structured Command feedback.

## 28. Conceptual Architecture

'''text
                         CranioZ Application
                                  |
                                  v
                            Tool System
                                  |
                 +----------------+----------------+
                 |                |                |
                 v                v                v
             ToolRegistry     ToolManager       ToolContext
                 |                |                |
                 +----------------+----------------+
                                  |
                                  v
                              Editors
                                  |
                   +--------------+--------------+
                   |                             |
                   v                             v
             Left Toolbar                  Right Toolbar
             Interaction Tools             Control Tools
                   |                             |
                   +--------------+--------------+
                                  |
                                  v
                              Tool Flyout
                                  |
                                  v
                             User Interaction
                                  |
                                  v
                               Commands
                                  |
                                  v
                         Application Services
                                  |
                                  v
                                Domain
'''

This architecture maintains a single Tool System while allowing different presentation regions and contextual interaction patterns.

## 29. Final Definition

The CranioZ Tool System provides a unified mechanism for defining, registering, discovering, activating, and executing user-facing operations and interactions.

The Toolbar is a presentation component associated with an Editor's functional context. It organizes and exposes Tools without owning their operational logic.

The interface provides two visually distinct Toolbar regions:

- The left Toolbar presents interaction and operational Tools using a white translucent background with gray borders.
- The right Toolbar presents control, configuration, and visibility Tools using a dark translucent background with gray borders.

Both regions use the same Tool System.

Each Toolbar supports collapsed and expanded visual states. The collapsed state contains only its empty rectangular surface. The expanded state displays its Tools and provides Tooltip and accessibility presentation.

Tool Flyouts provide contextual access to additional independent Tools without introducing a separate execution mechanism.

The fundamental architectural principle is:

> One Tool System, multiple presentation contexts, and a strict separation between interaction, presentation, execution, and domain logic.