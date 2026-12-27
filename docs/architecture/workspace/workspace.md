# Workspace
## 1. Concept
The Workspace is the runtime environment where clinical work happens. It is not a single widget nor a single class. It is a composition of Areas — containers that host Editors — and Overlays — floating layers over regions.

### 1.1 What the Workspace is
* A container of Areas.
* A layout coordinator that arranges Areas in a split tree.
* A lifecycle manager for Areas, and a coordinator of the Editor lifecycle
* within those Areas.
* An Overlay manager.
* A configuration target whose layout is persisted per project and per Module.
* A materializer of UI compositions declared by Modules.

### 1.2 The single rule
The Workspace manages Areas and Overlays and coordinates their layout and lifecycle. It may depend on the platform contracts required to materialize and manage them, but it does not own clinical state, Tools, Toolbars, or Module behavior.

If something is not an Area and not an Overlay, the Workspace does not interpret it. Toolbars, Tools and Modules are invisible to the Workspace, but the Workspace may use platform services (LayoutRenderer, EditorRegistry, OverlayManager) to materialize and manage its elements.

The Workspace also does not own long-running work. Operations that can take more than a few milliseconds (DICOM import, segmentation,
registration, mesh processing, AI inference) are dispatched through the `TaskManager` by the component that initiates them (an Editor, a Tool,
or the Application layer). The Workspace cancels the Tasks it is responsible for when it is destroyed (§8), but it does not create or run them.

### 1.3 Module declares; Workspace materializes

The Module declares the UI composition. The Workspace materializes that
declaration.

The Module does not own Areas or Editors. It describes what it wants
through a `ModuleUISpec`.

The Workspace materializes it:

- Resolves `editor_id` values in the `EditorRegistry`.
- Requests the `EditorRegistry` to create Editor instances.
- Creates `Area` instances from the `AreaSpec`.
- Builds the Area Layout Tree.
- Delegates rendering to the `LayoutRenderer`, which materializes the
  tree as nested `QSplitter` widgets and hosts the Area widgets.
- Positions Overlays over Regions.

Each Area builds its own Editor Layout Tree from the resolved
`EditorLayoutSpec`. The Workspace does not build the Editor Layout Tree.

The Workspace does not know the Module. It only receives the specification.

## 2. Core Concept: Area
An Area is the fundamental building block of the Workspace.

This is Principle #7 (Panels Are Areas): there are no SidePanel, BottomPanel, CentralArea or ToolbarArea classes. There is only Area.

### 2.1 What an Area is

An Area is a container of Editors. It:

- Has a stable identifier within a layout context (e.g., `area.left`,
  `area.central`).
- Has a title (user-facing, translatable via i18n).
- Hosts one or more Editors, organized in its own internal
  Editor Layout Tree.
- Manages its Editors directly: it hosts them, organizes them in its
  internal Editor Layout Tree, and tracks which one is active.
- Has a visibility state (shown/hidden).
- Is positioned by the Area Layout Tree, never by itself.

Every Area follows the same model. There is no special type of Area.
Any Area (`LEFT`, `CENTRAL`, `RIGHT`, `BOTTOM`) may host one or
multiple Editors.

### 2.2 What an Area is NOT

- Not a Toolbar. A Toolbar is a widget inside an Editor (see ADR-0002).
- Not a Module. A Module declares which Areas it wants the Workspace
  to materialize.
- Not a state holder for clinical data. State lives in the Scene.
- Not a manager of other Areas.
- Not an `EditorHost`. There is no `EditorHost` abstraction. The Area
  manages its Editors directly, using its internal Editor Layout Tree
  (see ADR-0001).

### 2.3 Area lifecycle

| State | Meaning |
|---|---|
| `created` | Instance exists, not yet in the Workspace. |
| `registered` | Known to the `AreaManager`. |
| `placed` | Assigned to a position in the Area Layout Tree. |
| `activated` | Visible and receiving user input. |
| `deactivated` | Hidden but still registered. |
| `unregistered` | Removed from the `AreaManager`. |
| `destroyed` | Instance disposed. |

**Relationship with the Editor lifecycle.** The Area is the trigger for
the Editor lifecycle. When an Area is created from an `AreaSpec`, the
Editors declared in its `EditorLayoutSpec` are instantiated, registered,
and inserted. When an Area is destroyed, its Editors are removed and
disposed. Editor activation is independent of Area activation.

## 3. Workspace Architecture
### 3.1 High-level composition
The Workspace is a split tree of Areas, not a fixed set of panels.

```
+-----------------------------------------------------------------------+
|                             MainWindow                                |
+-----------------------------------------------------------------------+
|                                                                       |
|  +----------+-------------------------------------------+----------+  |
|  |          |  +-------------------------------------+  |          |  |
|  |          |  | [Menu][Home][Toggle L] | MÓDULOS | [..][Toggle R]||  |  
|  |          |  +-------------------------------------+  |          |  |
|  |  Area    |   (TopBar Translúcida Flutuante)          |  Area    |  |
|  |  Left    |                                           |  Right   |  |
|  |          |  +-------------------------------------+  |          |  |
|  |          |  |                                     |  |          |  |
|  |          |  |           Area Central              |  |          |  |
|  |          |  |         (Dividida em 2)             |  |          |  |
|  |          |  |                                     |  |          |  |
|  |          |  +-------------------------------------+  |          |  |
|  |          |                                           |          |  |
|  +----------+-------------------------------------------+----------+  |
|                                                                       |
|  +-----------------------------------------------------------------+  |
|  |                           Area Bottom                           |  |
|  +-----------------------------------------------------------------+  |
|                                                                       |
+-----------------------------------------------------------------------+
```

Every visible rectangle is an Area. Each Area hosts its own Editor Layout Tree, containing the Editors assigned to it.

Double-clicking empty space in an Editor hosted in the Right Area toggles the
same expanded-editor presentation controlled by the expand action. A second
double-click restores the normal Area layout. This follows the empty-space
gesture used by the Object Manager in the Left Area: interactive controls and
populated list items keep their own double-click behavior.

Editors hosted in the Right Area have a compact, theme-styled header with an
area-wide toggle for expanding or collapsing `CollapsibleSection` content
inside active Editors, the localized Editor title, and an overflow affordance
for Editor-specific options. The toggle icon reflects the next action. Section
headings remain visible while their content is collapsed. The overflow
affordance is always visible; Editors can provide a menu when they implement
relevant options.

The Workspace does not define a default layout. It is an empty skeleton until a Module declares the UI composition it wants.

Who decides how many and which Areas exist is the Module loaded by the Flow:

Module	UI composition
Patient	[central]
3D Mesh Editing	[left, central, right]
Tomography	[left, central, right, bottom]
The tree is the single source of truth for structure.

### 3.2 Relationship diagram
Key points:

- The Workspace knows `Area`, `AreaManager`, `LayoutTree`, `LayoutState`,
  `OverlayManager`, `EditorRegistry` and `EditorCatalog`.
- The Workspace has no reference to `Scene`, `Editor`, `Toolbar` or `Module`
  (see ADR-0001 and ADR-0002).
- The Workspace materializes a `ModuleUISpec`, but does not know the Module.
- `AreaSpec` references Editors via `EditorLayoutSpec`, which contains
  `editor_id` (string) at its leaves.
- The `EditorRegistry` resolves `editor_id` to concrete classes and creates
  instances.
- The `EditorCatalog` filters which Editors are available in the current
  context.
- The `LayoutTree` is an N-ary tree of `Leaf` and `Split`.
- Each Area builds and hosts its own internal Editor Layout Tree (same N-ary
  model). The Workspace does not build the Editor Layout Tree.
- Structure lives in the trees; presentation state lives in `LayoutState`.
- A Region is derived geometrically from the Area Layout Tree.
- An Overlay covers a Region.

The `AreaManager` is the registry of Areas within the Workspace. It handles
registration, unregistration, and lookup by `area_id`.

### 3.3 Application chrome
Some visual elements are neither Areas nor Overlays in the structural sense, but they compose the application frame:

* The native OS menu bar (if any), which belongs to the MainWindow.
* Native window controls (minimize, maximize, close). In CranioZ, these are typically embedded in the right segment of the Top Bar. When embedded in the Top Bar, they belong to the Workspace, not to the MainWindow. Only when they are not embedded (e.g., a frameless window fallback) do they belong to the MainWindow.
* The Top Bar (_Painel Superior_), which is a structural component of the Workspace. Unlike Areas, it is not part of the Area Layout Tree. Instead, it is materialized as a floating, translucent layer positioned over the Central Region. Its width dynamically adapts to the visibility of the Left and Right Areas: hiding the Left Area expands the Top Bar to occupy the freed space, and hiding the Right Area contracts it. The Top Bar is always present when the Workspace is active, regardless of the active Flow. For details on its three segments (Left, Center, Right), see top-bar.md.

There is no status bar. The traditional status bar role is served by the Console Editor, hosted in the Bottom Area, when the Module declares it. The steps_panel is a different kind of Overlay: it is flow-dependent and appears only while a clinical Flow is active. For details, see steps_panel.md.

### 3.4 Data flow

The Workspace does not mutate clinical state. It only presents it.

**Synchronous path** (state mutations, UI changes, short operations):

```text
User action → Editor → CommandDispatcher → CommandBus → CommandHandler
    → Transaction → Scene (mutation) → commit → EventBus
    → Editors redraw
```

Read/write separation:

- **Read:** the Editor accesses the Scene via `SceneQuery` (a read-only
  API over the Scene, provided by the `EditorContext`). It never
  receives a mutable reference.
- **Write:** the Editor dispatches `Command`s via the
  `CommandDispatcher` (also from the `EditorContext`). The
  `CommandDispatcher` routes them to the `CommandBus`; the Editor never
  mutates the Scene directly and never talks to the `CommandBus`
  itself.

The `CommandHandler` validates the Command, opens a transaction,
applies the changes to the Domain/Scene, commits, and publishes the
events. Editors and Tools never interact with the transaction
directly. This keeps the Scene as the single source of truth for
clinical data.

**Asynchronous path** (long-running operations: DICOM import,
segmentation, registration, mesh processing, AI inference):

```text
User action → Editor → TaskManager.dispatch(Task) → worker thread
    → Task.run → progress/result/error marshalled to the GUI thread
    → on_result callback → Command dispatch (if the task produces a
      persistent change) → synchronous path
```

- The Editor never creates threads, `QThread`, `ThreadPoolExecutor`,
  or `asyncio` loops. Off-thread work is dispatched exclusively
  through `EditorContext.task_manager` (ADR-0011).
- `Task.run` runs on a worker thread. It must not touch `QWidget`,
  VTK render objects, the Scene, or any GUI-thread state. It reads
  immutable snapshots and returns a value or raises an error.
- Progress, results, and errors are delivered to the `on_progress`,
  `on_result`, `on_error` callbacks, which the `TaskManager` invokes
  on the **GUI thread**. The Editor updates its UI from these
  callbacks.
- If the task produces a persistent change, the `on_result` callback
  dispatches a Command. The Command runs on the GUI thread through
  the synchronous path above. The `TaskManager` does not bypass
  Commands (ADR-0007 §2.6).

**UI operations** (switching active Areas, switching active Editors
within an Area, changing visibility, resizing) are not clinical
Commands. They update `LayoutState` and are persisted with the
project. They are not mixed with the clinical undo/redo history.

- The **Area** manages which Editor is active within it.
- The **Workspace** manages which Area is active globally.

**Task lifecycle on Workspace teardown.** When the Workspace is
destroyed, it cancels every Task it dispatched (or that its Editors
dispatched through the Workspace-scoped `TaskManager` binding) and
waits for them to reach a terminal state or the configured shutdown
timeout (ADR-0011 §2.4). A Task that outlives its Workspace is a bug,
not a feature. See §8.

### 3.5 The Module declares the UI composition
The Workspace does not decide which Areas exist. Each Module declares its UI composition through a ModuleUISpec.
```
@dataclass(frozen=True)
class ModuleUISpec:
    areas: list[AreaSpec]
    overlays: list[OverlaySpec]

@dataclass(frozen=True)
class AreaSpec:
    area_id: str
    title: str
    placement: Placement
    editor_layout: EditorLayoutSpec

@dataclass(frozen=True)
class EditorLayoutSpec:
    type: LayoutType                          # LEAF | SPLIT
    direction: SplitDirection | None = None   # HORIZONTAL | VERTICAL
    children: tuple["EditorLayoutSpec", ...] = ()
    editor_id: str | None = None              # when type == LEAF
```

Important points:

* Placement is semantic metadata. It is used to associate Areas with Regions and to build the initial tree.
* It is preserved after construction, because Regions depend on it.
* AreaSpec declares its Editors through an EditorLayoutSpec, not a flat list.
* The Module does not import the Editor classes.
* The EditorRegistry resolves the IDs to concrete classes.

Validation rules (enforced before materialization):

* LEAF must have editor_id and must not have children.
* SPLIT must have direction and at least two children, and must not have editor_id.
* Every editor_id must resolve in the EditorRegistry.
* Placement must be one of LEFT, CENTRAL, RIGHT, BOTTOM.
* A ModuleUISpec must declare at least CENTRAL.

If any rule is violated, the Workspace rejects the load with a clear error. It does not fall back silently.

`load_spec()` itself is synchronous and short. It does not dispatch Tasks; it validates the spec, builds the trees, and materializes the
widgets on the GUI thread. Any data loading that the new Editors need is dispatched by those Editors after `load_spec()` returns, through
their `EditorContext.task_manager` (ADR-0011 §2.4). The Workspace does not pre-load data on behalf of Editors.

Example:
```
text
Orthognathic Module declares:

ModuleUISpec(
    areas=[
        AreaSpec("area.left", "Lists", Placement.LEFT,
            EditorLayoutSpec.leaf("editor.object_list")),

        AreaSpec("area.central", "Editing", Placement.CENTRAL,
            EditorLayoutSpec.split(HORIZONTAL, (
                EditorLayoutSpec.leaf("editor.viewport_3d"),
                EditorLayoutSpec.split(VERTICAL, (
                    EditorLayoutSpec.leaf("editor.mpr_axial"),
                    EditorLayoutSpec.leaf("editor.mpr_sagittal"),
                )),
            ))),

        AreaSpec("area.right", "Tools", Placement.RIGHT,
            EditorLayoutSpec.split(VERTICAL, (
                EditorLayoutSpec.leaf("editor.properties"),
                EditorLayoutSpec.leaf("editor.material"),
            ))),

        AreaSpec("area.bottom", "Consoles", Placement.BOTTOM,
            EditorLayoutSpec.split(HORIZONTAL, (
                EditorLayoutSpec.leaf("editor.console"),
                EditorLayoutSpec.leaf("editor.history"),
                EditorLayoutSpec.leaf("editor.ai_assistant"),
            ))),
    ],
)
```
Placement rules:

* CENTRAL — the center of the Area Layout Tree. There may be multiple Central Areas in a complex composition.
* LEFT — flanks the central region on the left.
* RIGHT — flanks the central region on the right.
* BOTTOM — sits below the horizontal row.

Switching Modules: the Workspace receives a new ModuleUISpec and reconciles its current layout against it (see §6.4).

### 3.6 EditorRegistry

The `EditorRegistry` resolves `editor_id` to concrete Editor implementations.

```
python
class EditorRegistry:
    def register(self, editor_id: str, editor_type: type[Editor]) -> None: ...
    def resolve(self, editor_id: str) -> type[Editor]: ...
    def create(self, editor_id: str) -> Editor: ...
```
The Registry registers types, not instances. It answers:

"Which Editor types exist and how are they created?"

Error contracts:

* register: raises ValueError if editor_id is already registered.
* resolve: raises KeyError if editor_id is unknown.
* create: raises KeyError if editor_id is unknown.

Availability is a separate concern, handled by the EditorCatalog. The EditorCatalog filters registered Editors by:

* The active Scene.
* The active project.
* The current Area.
* Required capabilities and data.

Registry population:
* System Editors register at boot.
* Modules register their Editors when loaded.
* Plugins register their Editors when activated.
* 
When a Module or Plugin is unloaded or deactivated, its Editors are
unregistered from the EditorRegistry. Instances already created are
disposed following the Editor lifecycle.

## 4. Editor

An Editor is the functional unit hosted by an Area. There is no distinction
between "Viewport", "Panel" or "Editor". They are all Editors. A "Panel" is
a semantic specialization of an Editor (e.g., `editor_kind = PANEL`), not a
separate concept.

The relationship between Area and Editor is defined in ADR-0001. The
ownership of Toolbars is defined in ADR-0002.

For full details on the Editor lifecycle and catalog, see `editors.md`.

### 4.1 What an Editor is

An Editor is a widget that:

- Renders or edits a specific type of content.
- Receives Scene events via `SceneQuery` (read-only API).
- Emits user intent via `Command` (write).
- Declares and materializes its own Toolbar(s).

An Editor is responsible for:

- Defining a functional editing or visualization experience.
- Presenting a specific type of content.
- Declaring and materializing its own Toolbar(s).
- Translating user interactions into Commands.
- Reacting to relevant changes in application state.

An Editor is **not** responsible for:

- Determining its position in the interface.
- Creating or managing Areas.
- Defining the Workspace layout.
- Implementing clinical logic belonging to Modules.
- Directly modifying the clinical state of the Scene.

The Workspace does not know what an Editor does. In fact, it has no
reference to the Editor instance at all.

### 4.2 Editor lifecycle

The Editor lifecycle of a specific **instance**:

| Stage | Meaning |
|---|---|
| `instantiated` | The instance is created by the `EditorRegistry`. |
| `inserted` | The instance is added to an Area's Editor Layout Tree. |
| `activated` | The instance is the active Editor within the Area. |
| `deactivated` | The instance is no longer active but is still hosted. |
| `removed` | The instance is removed from the composition. |
| `disposed` | The instance is destroyed and its resources are released. |

Separately, the **type** is registered in the `EditorRegistry` when the
system, a Module, or a Plugin calls `register(editor_id, editor_type)`.

**Instance vs type:** the `EditorRegistry` maintains **types**; each
**Area** maintains the **instances** it hosts. The Workspace has no
reference to Editor instances.

Initialization with the Scene occurs at insertion (once). Later activations
sync the presentation state, without re-initializing heavy resources.

**Relationship with the Area lifecycle:** the Editor lifecycle is triggered
by the Area lifecycle. When an Area is created from an `AreaSpec`, the
Editors declared in its `EditorLayoutSpec` are instantiated and inserted.
When an Area is destroyed, its Editors are removed and disposed. Activation
is independent: an Editor can be activated or deactivated without the Area
being affected.

### 4.3 Editor catalog

The system maintains two related structures:

- **`EditorRegistry`** — the registry of all Editor **types** known to the
  system. It answers: "Which Editor types exist and how are they created?"
- **`EditorCatalog`** — the context-aware filter over the `EditorRegistry`.
  It answers: "Which registered Editors can be used in the current context?"

The `EditorRegistry` is populated by:

- System Editors, registered at boot.
- Editors registered by Modules, when loaded.
- Editors registered by Plugins, when activated.

The `EditorCatalog` presents the subset of registered Editors available in
the current context, respecting:

- The active Scene.
- The active project.
- The current Area.
- Required capabilities and data.

Editors are organized by category in the catalog:

| Category | Editors |
|---|---|
| View | `Viewport3DEditor`, `MPRViewerEditor` |
| Mesh | `MeshEditor`, `NodeEditor` |
| Data | `PropertiesEditor`, `SceneEditor`, `DocumentEditor` |
| Console | `ConsoleEditor` |
| Aux | `AIConsoleEditor`, `HistoryEditor`, `AnimationEditor` |

### 4.4 Where an Editor sits

The Editor does not decide where it sits. The Area hosts it. The Area's
internal Editor Layout Tree determines its position.

Who decides which Editor goes in which Area:

- The Module, when declaring its `AreaSpec` (initial composition).
- The user, when adding or removing an Editor in an existing Area.

The Area materializes the composition: it builds its internal Editor Layout
Tree from the resolved `EditorLayoutSpec` (initial) or from user actions
(subsequent changes).

Typical conventions (not rules):

| Editor | Where it typically sits |
|---|---|
| `PropertiesEditor` | Right or Bottom |
| `ConsoleEditor` | Bottom |
| `NodeEditor` | Central |
| `Viewport3DEditor` | Central |
| `MPRViewerEditor` | Central |

**Instance policy:** each Editor is a new instance. Two `Viewport3DEditor`
are two independent instances. If the same `editor_id` appears multiple
times in the same composition, multiple independent instances are created.
This is intentional: the user may want two independent Viewport3DEditors
showing different views.

### 4.5 Editor attach/detach in existing Areas

The Area owns its Editor Layout Tree. Attaching, detaching, and moving
Editors between Areas that already exist is orchestrated by
`AreaEditorController` (UI-only, no dependency on Workspace, Scene,
Commands, or Modules).

Rules (consistent with §5.5 and §6.5):

- **Attaching** moves an existing instance between Areas; it never
  duplicates an `editor_id`. Attaching an `editor_id` already hosted
  by the same Area is a no-op and logs a warning (ADR-0001 §4.1).
- **Detaching** never disposes the Editor. Disposal belongs to the
  Workspace teardown (`Workspace.clear()`).
- **The Editor Layout Tree is reconciled, not regenerated.** A LEAF
  becomes a HORIZONTAL SPLIT on the second attach; a SPLIT or STACK
  collapses to a LEAF when only one leaf remains. Existing SPLIT
  direction and STACK orientation are preserved.
- **User interactions update the model.** The renderer never
  silently alters structure to reflect a widget (§5.5).
- **The Workspace owns the available instances.** The controller
  exposes `set_available()`/`available_editors()` for the plus
  overlay; it never creates Editors implicitly.

The plus overlay on `AreaWidget` is a `QPushButton` (never a
`QLabel`, to avoid colliding with the empty placeholder). The close
button on each Editor container is added by `AreaLayoutRenderer`
only when a `close_handler` is injected; the default `None` preserves
the pre-existing rendering contract.

## 5. Layout Model — Dual N-ary Split Trees
### 5.1 The model
The Workspace has two kinds of layout trees, both following the same N-ary split tree model:

Area Layout Tree (external) — organizes the Areas of the Workspace.

Editor Layout Trees (internal) — each Area has its own, organizing the Editors hosted by that Area.

Node types (both trees):

A Leaf contains exactly one element (Area or Editor).

A Split contains two or more children and a direction (HORIZONTAL or VERTICAL).

```
text
Workspace
├── Area Layout Tree (external)
│   ├── Area LEFT      → Editor Layout Tree (internal)
│   ├── Area CENTRAL   → Editor Layout Tree (internal)
│   ├── Area RIGHT     → Editor Layout Tree (internal)
│   └── Area BOTTOM    → Editor Layout Tree (internal)
└── Overlays
```
This is the only layout mechanism. No slots, no predefined templates, no grid.

There is no special Area. LEFT, CENTRAL, RIGHT, and BOTTOM follow the same model.

### 5.2 Initial state
The Workspace starts empty. There is no pre-built tree.

Both trees are built when the first Module is loaded, from the ModuleUISpec.

Examples:

Patient Module ([central] with one Editor):
```
text
Area Layout Tree: Leaf(area.central)
Editor Layout Tree (area.central): Leaf(editor.patient)
```
Tomography Module (central with 2×2 Editors, right with 2 Editors, bottom with 3 Editors):
```
text
Area Layout Tree:
Split(VERTICAL)
├── Split(HORIZONTAL)
│   ├── Leaf(area.left)
│   ├── Leaf(area.central)
│   └── Leaf(area.right)
└── Leaf(area.bottom)
```

Editor Layout Tree (area.central):
```
Split(HORIZONTAL)
├── Leaf(editor.mpr_axial)
└── Split(VERTICAL)
    ├── Leaf(editor.mpr_sagittal)
    └── Leaf(editor.viewport_3d)
```

Editor Layout Tree (area.right):
```
Split(VERTICAL)
├── Leaf(editor.properties)
└── Leaf(editor.material)
```

Editor Layout Tree (area.bottom):
```
Split(HORIZONTAL)
├── Leaf(editor.console)
├── Leaf(editor.history)
└── Leaf(editor.ai_assistant)
```

### 5.3 Structure vs presentation state
The trees are the single source of truth for structure. They are not the single source of truth for all visual state.

The following are stored separately in LayoutState:

    State	            Purpose
    Proportions	        QSplitter sizes per node
    Visibility	        Which Areas are shown or hidden

Active Editor per Area	Which Editor receives input in each Area

The following are stored separately in OverlayState:

    State	        Purpose
    Presence	    Which Overlays exist
    Configuration	Overlay-specific settings
    Anchoring	    Which Region each Overlay targets

These state models may be serialized together with the trees, but their responsibilities are distinct.

### 5.4 Resizing and reconciliation
Each Split (in either tree) is rendered as a QSplitter. The user can drag the dividers to resize adjacent elements.

Reconciliation rule:

* The tree determines the structure.
* LayoutState stores proportions and preferences.
* The LayoutRenderer materializes both.
* User interactions update the model that owns the value.
* The renderer never silently alters structure to reflect a widget.

Without this rule, when a user drags a QSplitter divider, the new proportion would be lost on the next render.

### 5.5 Rendering
Rendering both trees into Qt widgets is the responsibility of the LayoutRenderer.

The layout trees are pure data models, with no Qt dependency. The LayoutRenderer is the Anti-Corruption Layer between the models and Qt.

The LayoutRenderer renders recursively:

* An Area Layout Tree Split → QSplitter at the Workspace level.
* An Area Layout Tree Leaf → the Area widget.
* Inside each Area, its Editor Layout Tree Split → QSplitter.
* Its Editor Layout Tree Leaf → the Editor widget.

### 5.6 Persistence
Layout persistence is keyed by context:
```

text
project_id + module_id + layout_schema_version
```
Reason: different Modules require different compositions. A tomography flow and an orthognathic planning flow need distinct layouts. The Workspace must remember the personalization for each Module independently.

Serialization format:
```
json
{
  "layout_schema_version": 1,
  "module_id": "orthognathic",
  "area_tree": {
    "type": "split",
    "direction": "vertical",
    "children": [
      {
        "type": "split",
        "direction": "horizontal",
        "children": [
          { "type": "leaf", "area_id": "area.left" },
          { "type": "leaf", "area_id": "area.central" },
          { "type": "leaf", "area_id": "area.right" }
        ]
      },
      { "type": "leaf", "area_id": "area.bottom" }
    ]
  },
  "editor_trees": {
    "area.left": { "type": "leaf", "editor_id": "editor.object_list" },
    "area.central": {
      "type": "split", "direction": "horizontal",
      "children": [
        { "type": "leaf", "editor_id": "editor.viewport_3d" },
        { "type": "split", "direction": "vertical",
          "children": [
            { "type": "leaf", "editor_id": "editor.mpr_axial" },
            { "type": "leaf", "editor_id": "editor.mpr_sagittal" }
          ]
        }
      ]
    }
  },
  "layout_state": {
    "proportions": { "central_split": [0.7, 0.3] },
    "visibility": { "area.left": true, "area.right": true },
    "active_editor_per_area": {
      "area.central": "editor.viewport_3d"
    }
  },
  "overlay_state": {
    "top_bar": { "visible": true }
  }
}
```
This JSON is stored inside the project file, not in user settings.

Precedence when opening a project:

* Persisted layout for (project_id, module_id) if compatible with the current ModuleUISpec.
* Default layout declared by the ModuleUISpec.
* System fallback (single central Area with a single Editor).

If the persisted layout is incompatible with the current ModuleUISpec, the Workspace reconciles it (see §6.4). If reconciliation is not possible, it rebuilds from the ModuleUISpec and reports the change.

If the ModuleUISpec itself is invalid, the Workspace rejects the load with a clear error. The system fallback is reserved for controlled recovery, not for masking configuration errors.

Layout persistence is not telemetry. The `LayoutState` and `OverlayState` are persisted with the project (ADR-0009, ADR-0010);
they are not emitted through the `TelemetrySink`. A `load_spec` call emits `workspace.load_spec` and `workspace.load_spec.duration`
(§9.1), but the serialized layout is not itself a telemetry attribute.

### 5.7 Why an N-ary tree
Simple: two node types.

Recursive: each subtree is a complete layout.

Composable: any element can be split; any split can be closed.

Persistable: JSON maps directly to the tree.

Direct mapping to Qt: each Split is rendered as a QSplitter; each Leaf as a widget.

### 5.8 Evolution
The tree model is stable. Future operations:

split and close of nodes.

Drag-and-drop to reorder Leaves.

Floating Areas.

Multiple Workspaces.

None of these operations changes the tree model.

## 6. Workspace Lifecycle
### 6.1 Startup
```
text
QApplication starts
    ↓
MainWindow created
    ↓
Workspace created (empty — no trees)
    ↓
Modules loaded via ModuleRegistry
    ↓
Initial Flow is selected
    ↓
First Module is loaded
    ↓
Workspace reads the Module's ModuleUISpec and validates it
    ↓
LayoutBuilder builds the Area Layout Tree + Editor Layout Trees
    ↓
LayoutRenderer renders as nested QSplitters
    ↓
Workspace positions Overlays over Regions
    ↓
Workspace shown to the user
```

### 6.2 Opening a project
```
text
Project opened
    ↓
Scene loaded from JSON
    ↓
Project Flow is selected
    ↓
Flow Module is loaded
    ↓
Persisted layout for (project_id, module_id) is loaded (if it exists)
    ↓
If compatible with the ModuleUISpec:
    Workspace reconciles the current trees against it
Else:
    LayoutBuilder builds the trees from the ModuleUISpec
    ↓
LayoutRenderer renders the trees
    ↓
Workspace positions Overlays over Regions
    ↓
Editors redraw from Scene state
```

### 6.3 Shutdown
```
text
User closes the window
    ↓
Workspace serializes:
    - Area Layout Tree
    - Editor Layout Trees
    - LayoutState
    - OverlayState
    ↓
Scene saved (if dirty)
    ↓
QApplication exits
```

### 6.4 Module switch — layout resolution
Rule: the layout is remembered per Module, not globally.
```
text
User selects another Module
    ↓
Workspace loads the ModuleUISpec and validates it
    ↓
If a persisted layout exists for (project_id, module_id):
    If compatible with the ModuleUISpec:
        Reuse the persisted layout
    Else:
        Rebuild from the ModuleUISpec and record the reason
Else:
    Build from the ModuleUISpec
    ↓
Reconcile the new trees against the current instances
    ↓
LayoutBuilder builds the trees
    ↓
LayoutRenderer renders the trees
    ↓
Workspace repositions Overlays
```

Precedence:

* First activation of the Module in the project: materialize the layout declared in the ModuleUISpec.
* Subsequent activations: restore the personalized layout for that Module, if it exists and is compatible.
* Missing or incompatible layout: rebuild from the ModuleUISpec.
* Invalid ModuleUISpec: report a clear error. Do not use the system fallback to hide configuration errors.

On Module switch, the previous Module's activation scope is closed by the Application layer, which cancels its Tasks (`modules.md` v10 §9).
The Workspace does not cancel Tasks on Module switch; it is not the owner of those Tasks. The Workspace's role is limited to the final teardown (§8).

### 6.5 Area and Editor reconciliation
Area identity is stable within a layout context (project_id + module_id). It does not imply that area.central is the same instance across all Modules.

Reconciliation rules:

* area_id identifies an Area within the current layout context.
* If the area_id remains, the Workspace reuses the container and reconciles its internal Editor Layout Tree.
* 
If the internal tree changes:

* Editors already present and compatible are preserved.
* Editors no longer needed are removed (not destroyed immediately) and follow the removal lifecycle.
* New Editors are instantiated and inserted.
* If an Area no longer exists in the new composition, it is removed from the layout and follows the disposal lifecycle.
* Compatibility is defined per Editor type, not by tree shape. Two different trees may share the same Editor instances.
* This avoids destroying an entire Area just because its internal composition changed.
* 
## 7. Overlays
### 7.1 Concept
An Overlay is a floating layer that the Workspace positions over a Region of Areas.

The Overlay:

* Does not interfere with the layout — it floats over the Areas.
* Is not an Area. It is not hosted by any Area.
* Is managed by the Workspace (via OverlayManager).

The Top Bar is a special case. It is a structural component of the Workspace (always present, regardless of the active Flow), but it is materialized as an Overlay so that it can float over the Central Region and adapt dynamically to the visibility of the Left and Right Areas. Its geometry is managed by the OverlayManager, but its lifecycle is tied to the Workspace, not to a Flow. The distinction between the Top Bar and other Overlays (like the steps_panel) is one of lifecycle and semantics, not of materialization mechanism.

### 7.2 Regions
A Region is a geometric area derived from the Area Layout Tree that groups related Areas.

A Region is not identified by coordinates alone. Region discovery must consistently determine which Areas compose a region and which bounds delimit it.

Discovery rules:

* Placement provides the initial association between Areas and Regions.
* Placement is preserved as semantic metadata after construction.
* If the user rearranges the tree, the association is revalidated against the current structure.
* Placement.CENTRAL may apply to multiple Central Areas in a complex composition.

```
python
@dataclass
class Region:
    id: str                # "central", "left", "right", "bottom"
    bounds: Rect           # rectangle that contains the Region
    areas: list[Area]      # Areas that belong to the Region
    semantic_role: Placement | None
```

Why geometric, with structural support:

* Allows arbitrary splits.
* Allows multiple Areas per region.
* Allows future floating areas.
* Avoids fragile inferences based on pixel coordinates.

7.3 Overlay geometry and interaction
Each Overlay defines:

* Target Region — the Region it floats over.
* Anchoring rules — how it aligns within the Region (top, bottom, left, right, margins).
* Resize behavior — how it adapts when the Region changes.
* Focus behavior — whether it can receive focus.
* Hit testing — how to distinguish interaction with the Overlay from interaction with content underneath.
* Positioning limits — minimum and maximum sizes, allowed regions.
* These contracts are documented in a dedicated specification (see top-bar.md for the Top Bar and steps_panel.md for the Steps Panel).

### 7.4 When the layout changes
Whenever the layout changes (new Module, split, window resize, visibility of lateral Areas), the Workspace:

* Recomputes the bounds of each Region.
* Repositions the Overlays.
* The Overlay is reactive.

### 7.5 Other Overlays
The Top Bar is an Overlay managed by the OverlayManager, but it has a distinct lifecycle: it is always present when the Workspace is active.

Future Overlays may include:

* Floating tool palettes.
* Context menus anchored to selection.
* Temporary informational panels.
* The steps_panel (a flow-dependent Overlay, already specified).

### 7.6 Persistence
The presence and configuration of flow-dependent Overlays (e.g., steps_panel) are persisted in OverlayState, alongside the layout trees, inside the project file.

The Top Bar is structural and its presence is not persisted in OverlayState. However, its visibility state (shown/hidden) may be persisted in LayoutState if the user explicitly toggles it.

## 8. Task lifecycle

The Workspace is the owner of its own Task scope. It does not dispatch
Tasks directly; Editors and Modules do, through their respective
contexts. However, the Workspace is responsible for cancelling Tasks
associated with it when the Workspace is torn down.

### 8.1 What "associated with the Workspace" means

A Task is associated with a Workspace when:

- It was dispatched through an `EditorContext` whose Editor is hosted
  by an Area in this Workspace, **and**
- The Task's `TaskManager` binding is the Workspace-scoped binding
  (the `TaskManager` instance injected into the Workspace by
  `MainWindow`, ADR-0011 §2.7).

A Task dispatched by an Editor is owned by that Editor, but the
Workspace is responsible for cancelling any Editor-owned Task that is
still pending when the Editor is disposed. The Editor's `deactivate()`
already cancels its own activation-scoped Tasks (`editors.md` §15.1);
the Workspace's responsibility is the final teardown: when the
Workspace is destroyed, every remaining Editor-owned Task is
cancelled and awaited before `Workspace` destruction completes.

### 8.2 Cancellation on Workspace teardown

When the Workspace is destroyed (e.g., when `MainWindow` switches from
a Workspace to another, or when the application closes):

1. Every Editor hosted by an Area in the Workspace is disposed. Each
   Editor's `dispose()` cancels and awaits its pending Tasks
   (`editors.md` §15.1).
2. Any Task that remains (dispatched through an `EditorContext` whose
   Editor was not properly disposed, e.g., because of an exception
   during teardown) is cancelled by the Workspace through the
   `TaskManager` binding it received from `MainWindow`.
3. The Workspace waits for cancelled Tasks to reach a terminal state,
   up to the shutdown timeout configured on the `TaskManager`
   (ADR-0011 §2.4).
4. The Workspace returns from `closeEvent` (if hosted in a window) or
   from its destruction path.

The Workspace does not call `TaskManager.shutdown()`. That is the
bootstrap's responsibility, after the `QApplication` event loop exits
(`main_window.md` §7.3).

### 8.3 Tasks and ModuleUISpec switching

A switch from one `ModuleUISpec` to another is not a Workspace
destruction. The Workspace remains alive; only its composition
changes. In this case:

- The previous Module's activation scope is closed by the Application
  layer, and its Tasks are cancelled (ADR-0011 §2.4; `modules.md` v10
  §9).
- The Workspace itself does not cancel Tasks on `ModuleUISpec` switch,
  because the Tasks are scoped to the Module/Editor, not to the
  Workspace. The Workspace's role is limited to the final teardown.

### 8.4 What the Workspace must not do

- It must not dispatch Tasks itself. Only Editors, Modules, and the
  Application layer dispatch Tasks.
- It must not call `QApplication.processEvents()` to wait for Tasks.
  The wait is done through `TaskHandle.wait()` (ADR-0011 §2.2) or by
  the bootstrap's `TaskManager.shutdown()`.
- It must not create `QThread`, `ThreadPoolExecutor`,
  `ProcessPoolExecutor`, `asyncio` loops, or raw threads.## 8. Task lifecycle

The Workspace is the owner of its own Task scope. It does not dispatch
Tasks directly; Editors and Modules do, through their respective
contexts. However, the Workspace is responsible for cancelling Tasks
associated with it when the Workspace is torn down.


## 9. Telemetry

The Workspace emits telemetry through the `TelemetrySink` it receives
from `MainWindow` (`main_window.md` §3.1). It does not emit events
directly to the `EventBus`; that is the `CommandBus`'s and the
Application layer's concern (ADR-0007, `modules.md` §9).

### 9.1 What the Workspace emits

The Workspace emits the following reserved events and measurements
(ADR-0012 §2.4, §2.5):

| Name | Type | When |
|---|---|---|
| `workspace.load_spec` | event | `load_spec()` completes successfully. |
| `workspace.load_spec.failure` | event | `load_spec()` raises (spec invalid, builder failure, renderer failure). |
| `workspace.load_spec.duration` | measurement (ms) | Duration of `load_spec()`. |
| `workspace.clear` | event | `clear()` completes. |
| `workspace.teardown` | event | `Workspace` destruction begins. |
| `workspace.teardown.duration` | measurement (ms) | Duration of the teardown (cancellation + disposal). |

The Workspace does not emit `command.*`, `task.*`, `module.*`, or
`app.*` events; those belong to their respective producers.

### 9.2 Correlation

`load_spec()` is initiated by the Application layer (typically the
`MainWindow` or the `WorkflowEngine`). The `correlation_id` for the
`load_spec()` call is provided by the caller and passed to
`telemetry.record_event(...)` and
`telemetry.record_measurement(...)`. If the caller does not provide a
`correlation_id`, the Workspace generates one and uses it for all
events emitted during that call, but the caller's correlation id (if
present) takes precedence.

### 9.3 What the Workspace does not emit

- It does not emit `Editor`-scoped events (`tool.invoked`,
  `viewport.camera.changed`). Those belong to the Editor
  (`editors.md` §15.2).
- It does not emit `Module`-scoped events (`module.activate`,
  `module.deactivate`). Those belong to the Application layer
  (`modules.md` v10 §9).
- It does not emit `Task`-scoped events (`task.dispatch`,
  `task.complete`). Those belong to the `TaskManager`
  (ADR-0011 §2.2).

### 9.4 PII

The Workspace does not emit patient-identifying information as
telemetry attributes (ADR-0012 §2.10). It does not emit project names,
patient names, file paths, or dates of birth. It may emit
`project_id` (a stable identifier) and `area_count` (a number).
