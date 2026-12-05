# CranioZ Menu System
## Architectural Specification

**Status:** Architectural Specification  
**Scope:** Menu Definitions, Composition, Integration, and Presentation  
**Architectural Layer:** UI  
**Technology:** Qt Widgets

---

# 1. Purpose and Architecture

The Menu System provides a centralized mechanism for defining, composing, and presenting menus throughout CranioZ.

Its purpose is to ensure consistent visual presentation, interaction behavior, and integration with the application's existing infrastructure.

The Menu System is a shared UI capability. It is not owned by MainWindow, Workspace, Editors, or individual Modules.

Its fundamental principle is:

> **The Menu System defines and presents actions. It does not implement or execute them.**

### 1.1 Responsibilities

The Menu System is responsible for:

- Declarative menu definitions and item contracts.
- Registration and composition of menu contributions.
- Presentation of action states.
- Consistent rendering and interaction.
- Integration with the Command/Action System.
- Integration with IconProvider, Design Tokens, and localization.
- Keyboard navigation and accessibility.

It is not responsible for:

- Implementing or executing application operations.
- Maintaining clinical or domain logic.
- Accessing or modifying the Scene.
- Managing Workspace structure or Editor lifecycle.
- Maintaining an independent shortcut or icon registry.
- Implementing independent menu systems inside Modules.

### 1.2 Architectural Position

The Menu System belongs to the UI layer and integrates with existing application infrastructure.

    CranioZ
    |
    +-- Application Layer
    |   +-- Command System
    |   +-- CommandDispatcher
    |   +-- CommandBus
    |   +-- EventBus
    |
    +-- UI Layer
    |   +-- Menu System
    |   +-- MainWindow
    |   +-- Workspace
    |   +-- Editors
    |
    +-- Modules / Plugins
        +-- Menu Contributions

The Menu System must preserve the existing execution flow:

    Menu Item
        -> Command / Action Integration
        -> CommandDispatcher
        -> CommandBus
        -> CommandHandler
        -> Transaction
        -> Domain / Scene

The exact integration contract must follow the existing Command System architecture.

---

# 2. Menu Definitions and Composition

Menu content must be declarative, independent of Qt widgets, and separate from visual presentation.

### 2.1 Core Contracts

The initial conceptual contracts are:

```python
@dataclass(frozen=True)
class MenuItemDef:
    id: str
    kind: MenuItemKind
    label_key: str

    icon_id: str | None = None
    action_id: str | None = None

    children: tuple["MenuItemDef", ...] = ()

    group: str | None = None
    order: int = 0


@dataclass(frozen=True)
class MenuDef:
    id: str
    items: tuple[MenuItemDef, ...]
```

`MenuItemKind` defines the semantic behavior of an item:

| Category | Types | Purpose |
|---|---|---|
| Actionable | `ACTION`, `CHECKABLE`, `RADIO` | Invoke or represent an action state |
| Structural | `SEPARATOR`, `SECTION` | Organize menu content |
| Navigation | `SUBMENU` | Navigate to nested menu content |

A `SECTION` is a structural label, not an actionable item.

A `CHECKABLE` item represents a checked state associated with an action. A `RADIO` item belongs to a mutually exclusive group.

A `SUBMENU` contains child items or references another menu definition.

The contracts must not contain callbacks, QWidget instances, visual styling, or shortcut strings.

### 2.2 Contributions

Modules and application components may contribute menu content through a declarative mechanism.

Conceptual contract:

```python
@dataclass(frozen=True)
class MenuContribution:
    target_menu_id: str
    items: tuple[MenuItemDef, ...]

    group: str | None = None
    order: int = 0
    priority: int = 0
```

The Menu Registry maintains menu definitions and contributions.

The Menu Composer combines them into a complete menu.

Composition must be deterministic and define:

- Group ordering.
- Item ordering.
- Contribution priority.
- Duplicate identifier handling.
- Invalid target handling.
- Contribution registration and removal.

Invalid or conflicting contributions must not be silently accepted.

The final conflict-resolution and lifecycle rules must be established before implementation.

### 2.3 Definition and Presentation Separation

Menu definitions describe *what* appears.

The presentation layer determines *how* it appears.

Dimensions, colors, typography, spacing, opacity, and positioning must never be embedded in menu definitions.

---

# 3. Command and Action Integration

Actionable menu items reference actions through a stable identifier.

The Menu System does not own action execution, shortcut registration, or contextual availability rules.

### 3.1 Action Identity

`action_id` represents a reference to an action exposed by the existing Command/Action infrastructure.

It must not be assumed to be equivalent to a Command class name or Command type identifier.

Before implementation, the existing architecture must be inspected to establish:

- Action registration and identity.
- Action-to-Command resolution.
- Shortcut registration and retrieval.
- Contextual action availability.
- Enabled and checked state resolution.
- Access to the appropriate CommandDispatcher.

The Menu System must adapt to these contracts rather than introduce duplicate registries.

### 3.2 Execution

When the user activates an item, the Menu System forwards the request through the appropriate integration boundary.

It must not directly instantiate CommandHandlers, access the CommandBus, create Transactions, or modify the Scene.

### 3.3 Dynamic State

The Command/Action infrastructure is the authoritative source for action availability and state.

The Menu System presents the resulting state:

| State | Meaning |
|---|---|
| `Enabled` | Action can be invoked |
| `Disabled` | Action is unavailable |
| `Visible` | Item is included in the menu |
| `Checked` | Action is currently checked |
| `Hovered` | Pointer is over the item |
| `Focused` | Item has keyboard focus |

`Hovered`, `Focused`, and `Checked` must remain distinct.

Action state should be resolved when the menu opens and refreshed while it remains open when the existing infrastructure supports it.

The Menu System must not duplicate application or clinical rules.

### 3.4 Shortcuts

Shortcuts are owned by the existing shortcut/action infrastructure.

The Menu System only displays the effective shortcut associated with an action.

Formatting must be platform-aware, for example:

- Windows/Linux: `Ctrl`
- macOS: `⌘`

Menu definitions must not store independent shortcut strings.

---

# 4. Presentation and Interaction

All menus must follow a centralized visual and interaction specification.

### 4.1 Visual Layout

The standard menu item uses three columns:

    +------------------------------------------------------+
    | Icon       | Label                    | Shortcut     |
    +------------------------------------------------------+

- **Icon:** Functional icon or state indicator.
- **Label:** Localized item description.
- **Shortcut:** Effective keyboard shortcut, when available.

The icon column must retain its width even when no functional icon is present.

Check and radio indicators must be visually distinct from functional icons.

### 4.2 Visual Style

Menus must have:

- Slightly rounded corners.
- Subtle background translucency.
- Consistent typography and spacing.
- Restrained borders.
- Clear hover and keyboard-focus states.
- Readable disabled items.
- Consistent submenu indicators.

The visual system must consume centralized Design Tokens for colors, typography, dimensions, spacing, borders, and opacity.

Exact dimensions must be established through the UI prototype and visual validation, not independently defined by each menu.

### 4.3 Icon Integration

The Menu System must reuse the existing `IconProvider`.

Menu definitions reference icons through `icon_id`.

The presentation layer handles rendering, sizing, and visual states.

Future SVG rendering must use the existing icon infrastructure rather than introducing a separate menu-specific icon manager.

### 4.4 Keyboard and Accessibility

Menus must support:

| Key | Behavior |
|---|---|
| Up / Down | Navigate enabled items |
| Right / Left | Open submenu / return to parent |
| Enter / Space | Activate or toggle |
| Escape | Close menu or submenu |
| Home / End | Navigate to first / last enabled item |

The system should also support:

- Mnemonic access keys.
- Type-to-search where appropriate.
- Predictable focus restoration.
- Screen-reader descriptions.
- Accessible names and roles.
- Sufficient contrast.

Keyboard focus must remain distinguishable from pointer hover.

### 4.5 Submenus

Submenus must provide consistent opening, closing, and positioning behavior.

The presentation layer must handle:

- Hover delay.
- Keyboard navigation.
- Screen-edge detection and repositioning.
- Maximum visible height and scrolling.
- Nested menu navigation.
- Pointer transitions between parent and submenu.

### 4.6 Rendering Technology

The implementation must use Qt Widgets; QML is not part of the proposed architecture.

The initial candidate is `QMenu` combined with `QWidgetAction` and custom item widgets.

This approach must be evaluated against the required three-column layout, translucency, rounded corners, keyboard behavior, and submenu positioning.

A custom QWidget-based menu implementation should only be considered if the initial approach cannot satisfy these requirements reliably.

Platform validation must consider Windows, macOS, and Linux, including Wayland where applicable.

---

# 5. Integration with CranioZ Components

The Menu System provides shared infrastructure. Each application component uses it according to its own architectural responsibility.

| Component | Responsibility |
|---|---|
| MainWindow | Hosts application-level menus |
| Workspace | Hosts menu entry points and contextual overlays where appropriate |
| Editors | Request or contribute Editor-specific menus |
| Modules / Plugins | Provide declarative menu contributions |
| Menu System | Defines, composes, and presents menus |

### 5.1 MainWindow

Application-level menus belong to MainWindow's UI composition.

MainWindow uses the shared Menu System and does not implement an independent menu framework.

### 5.2 Workspace

The Top Bar belongs to the Workspace and may expose menu entry points.

Contextual menus anchored to Workspace content or selections may use the existing Overlay mechanism.

However, the Workspace does not own the global Menu System, menu definitions, or action-state resolution.

### 5.3 Editors

Editors may request menus or contribute declarative content.

They must not implement independent menu widgets, styling, or shortcut systems.

The existing EditorContext and CommandDispatcher integration must be preserved.

### 5.4 Modules and Plugins

Modules and plugins may contribute menu content through the MenuContribution mechanism.

Menu contributions remain separate from `ModuleUISpec`, which is responsible for structural UI composition such as Areas and Overlays.

The Menu System must not introduce menu ownership into Workspace structural composition.

---

# 6. Implementation Constraints and Validation

Before implementation, the following decisions must be resolved:

| Topic | Required validation |
|---|---|
| Action identity | Inspect existing Command/Action contracts |
| Shortcut integration | Identify the authoritative shortcut infrastructure |
| State resolution | Establish enabled, checked, and visible state APIs |
| Execution | Define the adapter to CommandDispatcher |
| Composition | Establish ordering and conflict-resolution rules |
| Lifecycle | Define contribution registration and removal |
| Rendering | Validate QMenu + QWidgetAction |
| Dimensions | Establish values from the UI prototype |

Implementation should proceed incrementally:

1. Inspect existing architecture and dependencies.
2. Finalize menu contracts.
3. Implement Registry and Composer.
4. Integrate action execution and state.
5. Validate the Qt rendering strategy.
6. Implement shared presentation and interaction.
7. Integrate MainWindow, Workspace, Editors, and Modules.
8. Complete automated and visual validation.

Essential tests must cover:

- Definition validation and immutability.
- Registry and deterministic composition.
- Duplicate identifiers and invalid contributions.
- Action activation through the established dispatcher.
- Enabled, disabled, checked, and visible states.
- Shortcut presentation.
- Keyboard and submenu behavior.
- Three-column alignment and visual states.
- HiDPI and supported platform behavior.

The Menu System must preserve the following architectural boundaries:

- Menu definitions remain declarative and independent of Qt widgets.
- Application operations remain owned by the Command/Action infrastructure.
- Domain and Scene state remain outside the Menu System.
- Workspace remains responsible for structural UI composition, not global menu management.
- Modules contribute content without implementing independent menu systems.
- Visual presentation remains centralized through the CranioZ Design System.

**Final Principle**

The CranioZ Menu System is a shared UI infrastructure for defining, composing, and presenting menus consistently across the application, while preserving the independence of the Command System, Domain, Workspace, Editors, and Modules.