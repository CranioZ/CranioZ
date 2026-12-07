# Editor Tab Bar Slice — Diagnosis and Plan

**Document type:** Development plan and handoff
**Status:** Delivery 4 complete; slice closed 2026-12-06.
**Created:** 2026-12-01
**Scope:** Phase 4B parallel Workspace slice
**Predecessor:** Phase 4B slice — Editor attach/detach (closed 2026-11-30; see the active execution handoff for the closure record)

---

## 1. Purpose

This document records the diagnosis and the implementation plan for
materializing the Editor Tab Bar inside an Area, as shown in the UI
prototype (Slide 63) and described by the developer on 2026-12-01.

The supporting infrastructure already existed (`EditorStack`,
`EditorStackSwitcher`, `EditorLayoutSpec` with `stacked=True`, and
`AreaEditorController` with spec reconciliation). Delivery 1 corrected
the controller to produce a `STACK` and relaxed `EditorStack` for one
Editor.

Delivery 2 closed the visual gap: every Editor leaf is rendered through
an `EditorStack`, the Tab Bar exposes the add, close, expand/minimize,
and split actions, and the floating `+` and duplicate close header
were removed.

Delivery 3 was completed on 2026-12-02 (model, signals, and handlers).
Visual verification then established that the prototype requires the
maximized Editor to cover the whole Workspace, hiding the other Areas.
The final implementation isolates the active `EditorStack` in a
Workspace-level surface. Section §8 records the diagnosis, the adopted
solution, and the verification evidence.

Follow-up refinements completed the same day: Tab Bars are temporarily
hidden in LEFT, RIGHT, and BOTTOM; Area sizing honors the Workspace
ratios; and the Top Bar supports double-click maximize/restore.

Delivery 4 was completed on 2026-12-03: the concrete `EditorCatalog`,
the shared `ItemSelectionDialog` composition, and `AddEditorDialog`
were implemented under `src/cranioz/ui/dialogs/`, and the Area `+`
workflow was wired to open the dialog and attach the confirmed Editor.
This slice is closed as of 2026-12-06, on the green full-suite
baseline recorded in Section §5.

This document must not redefine phase scope. `implementation_plan.md`
remains authoritative for phase sequence and Definition of Done; the
active execution handoff remains the priority index for current work.

---

## 2. Confirmed Diagnosis

The following gaps were confirmed by reading the current source files
(`area_widget.py`, `area_layout_renderer.py`, `area.py`,
`area_manager.py`, `area_editor_controller.py`, `editor_stack.py`,
`editor_layout_spec.py`, `layout_builder.py`, `layout_renderer.py`,
`workspace.py`, `base_editor.py`, `editor_registry.py`).

### 2.1 What already works

- `Area` carries `editor_layout_spec`, `active_editor_id`,
  `set_active_editor`.
- `AreaLayoutRenderer._materialize_stack` already instantiates
  `EditorStack` when `spec.stacked=True`.
- `EditorStack` already has `EditorStackSwitcher` (one button per
  Editor, orientation-aware).
- `AreaEditorController._sync_spec` reconciles the spec, preserving
  `stacked` and `orientation` when they exist.
- `EditorRegistry.create` / `resolve` work as documented.
- Delivery 1 reconciles multiple Editors into a bottom-oriented
  HORIZONTAL `STACK`.
- `EditorStack` accepts one Editor and declares the Tab Bar action
  signals.
- Delivery 2 materializes the visible Tab Bar for single- and
  multi-Editor Stacks, registers the SVG assets, and keeps the existing
  add/detach callbacks reachable from the Tab Bar.
- Delivery 3 synchronizes `active_editor_changed` with
  `Area.set_active_editor`, connects `expand_toggled` with
  `Area.set_maximized_editor`, and forwards the expand action to the
  `Workspace`, which refreshes the Area and either shows the isolated
  Editor surface or restores the normal composition.
- Delivery 4 provides the concrete `EditorCatalog`, the shared
  `ItemSelectionDialog` composition in `dialogs/base/`, the
  `AddEditorDialog` in `dialogs/workspace/`, and the Area `+` wiring
  in `Workspace._on_attach_requested`.

### 2.2 Diagnosis and delivery status

| # | Gap at diagnosis | File / method | Status |
|---|---|---|---|
| 1 | `_reconcile` produced `SPLIT` for a LEAF with 2+ Editors. | `area_editor_controller.py::_reconcile` | Resolved in Delivery 1 |
| 2 | `_flat_spec` produced `SPLIT` for 2+ Editors. | `area_editor_controller.py::_flat_spec` | Resolved in Delivery 1 |
| 3 | `EditorStack` rejected fewer than two Editors. | `editor_stack.py::EditorStack.__init__` | Resolved in Delivery 1 |
| 4 | `+` is a floating overlay instead of part of the Tab Bar. | `area_widget.py::_build_plus_overlay`, `_position_plus_overlay` | Resolved in Delivery 2 |
| 5 | Each Editor container renders a duplicate top close button. | `area_layout_renderer.py::_build_editor_header` | Resolved in Delivery 2 |
| 6 | Tab Bar action signals are declared but have no buttons or emissions. | `editor_stack.py::EditorStack`, `EditorStackSwitcher` | Resolved in Delivery 2 |
| 7 | Tab selection does not update `Area.active_editor_id`. | `area_layout_renderer.py::_materialize_stack` | Resolved in Delivery 3 |
| 8 | `+` attaches `available[0]`; no Editor selection dialog exists. | `workspace.py::_wire_area_editors`, `_on_attach_requested` | Resolved in Delivery 4 |
| 9 | The switcher has no expand/minimize or close icons. | `editor_stack.py::EditorStackSwitcher` | Resolved in Delivery 2 |
| 10 | A maximized Editor did not fill the Workspace; the other Areas remained visible. | `workspace.py`, `editor_stack.py`, `view_layout_renderer.py` | Resolved 2026-12-02 — see §8 |

### 2.3 Behavior expected by the prototype

- Each Area has an Editor Stack. A Stack is a set of Editors sharing
  the same region of the Area, switchable via tabs.
- The Tab Bar floats over the **bottom** of the Stack (default
  `EditorStackOrientation.BOTTOM`), with a small inset from the edges.
- The active Editor's tab shows the Editor title plus two icons:
  `expand_content` / `minimize` and `close`.
- To the right of the tabs, the Tab Bar shows, left to right:
  `split_horizontal`, `split_vertical`, then `+`. Grid View is not
  part of the accepted interface.
- An Area with no hosted Editors keeps an empty Editor Stack shell:
  the placeholder page and the Tab Bar controls remain available.
  This is a UI state, not an additional `PlaceholderEditor` instance
  in the Area model.
- Splitting the Area (horizontal or vertical) duplicates the active
  Editor into a second independent Stack with its own Tab Bar.
- Each Editor may host multiple **Views** (Axial/Coronal/Sagittal/3D
  in a grid). The grid is internal to the Editor (ADR-0013 §2.3).
  This slice does not touch Views.
- A maximized Editor occupies the **entire Workspace**, hiding the
  other Areas and the Workspace Top Bar while preserving its internal
  grid of Views. The maximize state belongs to the Area; the Workspace
  isolates and restores the active Stack. Only the selected Editor and
  its Tab Bar remain visible, with `minimize` and `close`.

### 2.4 Confirmed behavior — 2026-12-01

- After an Area is split, both Tab Bars expose the same Editor catalog
  but maintain independent active selections.
- The same Editor type can be open in multiple regions. Each opening is
  an independent Editor instance with its own `editor_id`, Views,
  Active View, Toolbars, presentation state, and lifecycle. The
  instances do not know about one another.
- The horizontal and vertical split controls are local Tab Bar actions.
  They duplicate the active Editor instance and preserve existing
  Stacks as part of the resulting split tree.

---

## 3. Plan — Four Deliveries

Each delivery is independently validatable. The baseline in §5 must
be preserved after each one.

### Delivery 1 — Backend reconciliation and `EditorStack` relaxation

**Status:** Complete 2026-12-01.

**Goal:** the model produces the correct spec, and the Tab Bar can
exist for a single Editor.

**Files:**
- `src/cranioz/ui/workspace/areas/area_editor_controller.py`
- `src/cranioz/ui/workspace/areas/editor_stack.py`

**Changes:**
1. `_reconcile`: when the current spec is `LEAF` or `None` and the
   Area has 2+ Editors, produce
   `EditorLayoutSpec.stack(children, direction=HORIZONTAL,
   orientation=BOTTOM)`. Preserve `stacked=True` and `orientation`
   when the current spec is already a Stack.
2. `_flat_spec`: same change — use `stack(...)` for 2+ Editors,
   `leaf(...)` for 1.
3. `EditorStack.__init__`: relax the guard from `len(editors) < 2`
   to `len(editors) < 1`. A single-Editor `EditorStack` renders as
   a Tab Bar with one tab (the active Editor). This is the minimal
   change required to host the expand/close icons for a single
   Editor.
4. `EditorStack`: add signals `add_requested = Signal(str)` (area_id),
   `expand_toggled = Signal(str)` (editor_id), and
   `close_requested = Signal(str)` (editor_id). Connect them from
   `EditorStackSwitcher` in Delivery 2.

**Validation:** 2071 passed, 2 skipped, 0 failed. `ruff check`,
`ruff format --check` (674 files), and `mypy src` (333 files) clean.

**Tests:**
- `tests/unit/ui/workspace/areas/test_area_editor_controller.py`:
  attaching a second Editor produces `STACK`, not `SPLIT`.
- `tests/unit/ui/workspace/areas/test_editor_stack.py`: a
  single-Editor `EditorStack` can be constructed and renders one tab.

### Delivery 2 — Tab Bar with expand/close icons on the active Editor

**Status:** Complete 2026-12-01.

**Goal:** the Tab Bar renders the active Editor with expand/collapse
and close icons, matching the prototype.

**Files:**
- `src/cranioz/ui/workspace/areas/editor_stack.py` (extend
  `EditorStackSwitcher`)
- `src/cranioz/ui/workspace/areas/area_layout_renderer.py` (render
  leaves through an `EditorStack` and remove `_build_editor_header`)
- `src/cranioz/ui/icons/catalog.py` (only if the icons are not yet
  registered)

**Changes:**
1. `EditorStackSwitcher`: the active Editor's button gains two
   inline icons: `expand_content` (which becomes `minimize` when
   maximized) and `close`. Inactive Editor buttons do not show them.
2. `EditorStackSwitcher`: to the right of all tabs, add the
   `split_horizontal`, `split_vertical`, and `+` controls, in that
   left-to-right order. These are **local actions of the switcher**,
   not Tools. ADR-0003 §2.3 governs icon-based actions *inside an
   Editor*, not the Area-level Tab Bar.
3. `EditorStack`: emit `add_requested`, `expand_toggled(editor_id)`,
   `close_requested(editor_id)`.
4. `AreaLayoutRenderer`: materialize every Editor leaf through an
   `EditorStack`, including a single-Editor Stack, so the Tab Bar
   exists in both cases. Remove `_build_editor_header`; the close
   action lives in the Tab Bar.
5. `AreaWidget`: remove `_build_plus_overlay` and
   `_position_plus_overlay`. The `+` is now part of the Tab Bar.
6. `EditorStack`: render the switcher as a raised overlay rather than
   a layout row, and accept zero Editors so an empty Area retains the
   Tab Bar controls and an empty placeholder page.

**Tests:**
- `tests/unit/ui/workspace/areas/test_editor_stack.py`: the three
  signals are emitted when the corresponding buttons are clicked.
- The same tests cover the zero-Editor shell, control set, and raised
  Tab Bar geometry.
- `tests/integration/ui/workspace/areas/`: empty and populated Areas
  render the expected shell.
- `tests/integration/ui/workspace/workspace/test_workspace.py`:
  removing the last Editor keeps the shell and the `+` action can
  restore the removed Editor instance.
- Visual review: the floating Tab Bar matches the accepted behavior.

**Validation:** 2086 passed, 2 skipped, 0 failed. `ruff check`,
`ruff format --check` (674 files), and `mypy src` (333 files) clean.

**Implementation record:** the visual adjustments required during
review were kept in Delivery 2 because they share the same widget and
model boundary. Functional behavior remains explicitly divided:

- Delivery 4 owns the full Editor catalog and the dialog opened by `+`.
  Until then, a removed Editor remains available for reattachment.
- Horizontal and vertical split duplicate the active Editor and create
  independent Stacks, as implemented in §8.8.
- The empty Stack is UI-only. The Area does not gain a synthetic
  Editor instance.

### Delivery 3 — Wire `EditorStack` ↔ `Area` ↔ `AreaEditorController`

**Status:** Complete 2026-12-02, including the visual correction.

**Goal:** the UI and the model stay in sync, and the attach/detach
handlers remain reached through the Tab Bar.

**Files:**
- `src/cranioz/ui/workspace/areas/area_layout_renderer.py`
- `src/cranioz/ui/workspace/areas/area_widget.py`
- `src/cranioz/ui/workspace/workspace.py`
- `src/cranioz/ui/workspace/areas/area.py`

**Changes:**
1. `AreaLayoutRenderer._materialize_stack`: connect
   `stack.active_editor_changed` → `area.set_active_editor(editor_id)`.
2. Preserve the add/close callbacks already forwarded by `AreaWidget`
   to `AreaLayoutRenderer` and `EditorStack`.
3. `Workspace`: connect `expand_handler` to a toggle stored in the
   `Area` (`Area.maximized_editor_id`) that the
   `AreaLayoutRenderer` reads to render only one Editor maximized.
4. `Area` gains `maximized_editor_id` and `set_maximized_editor`,
   cleared when the maximized Editor is removed.
5. `AreaWidget` exposes `set_expand_handler`, forwarding to
   `AreaLayoutRenderer`.
6. `AreaLayoutRenderer.render` short-circuits to a single-Editor
   `EditorStack` when `Area.maximized_editor_id` is set.

**Tests:**
- `tests/unit/ui/workspace/areas/test_area.py`: maximized state
  lifecycle.
- `tests/unit/ui/workspace/areas/test_area_widget.py`: tab switch
  updates `Area.active_editor_id`; expand/minimize toggles
  `Area.maximized_editor_id`; `expand_handler` is called.
- `tests/unit/ui/workspace/areas/test_area_layout_renderer.py`:
  maximized render produces a single-tab `EditorStack`; expand handler
  is invoked.
- `tests/integration/ui/workspace/workspace/test_workspace.py`:
  expand via the Tab Bar updates the model and refreshes the widget;
  attach/detach regression.

**Validation:** 2102 passed, 2 skipped, 0 failed. `ruff check`,
`ruff format --check` (674 files), and `mypy src` (333 files) clean.

**Implementation record:** the functional flow is complete. The
signal reaches the model, the Area refreshes to a single-tab Stack,
and the Workspace reparents that Stack to an isolated surface covering
the entire Workspace. Minimize and close release the isolated Stack,
refresh the Area, and restore the normal splitter composition.
Verification with the TomographyEditor confirmed a 1000×700 isolated
Stack, a preserved 2×2 View grid, and restoration to the original
two-Area layout.

### Delivery 4 — Editor selection dialog and Area `+` integration

**Status:** Complete 2026-12-03.

**Goal:** the `+` opens a dialog to choose an Editor from the
`EditorCatalog`, and the confirmed Editor is attached to the target
Area through the Workspace controller.

**Files:**
- `src/cranioz/ui/dialogs/base/item_selection_dialog.py` (shared
  selection composition; consumed, not redefined, by this slice)
- `src/cranioz/ui/dialogs/workspace/add_editor_dialog.py` (new)
- `src/cranioz/ui/workspace/editor_catalog.py` (new; concrete catalog)
- `src/cranioz/ui/workspace/workspace.py` (integration)
- `src/cranioz/translations/en/workspace.json` and
  `src/cranioz/translations/pt-BR/workspace.json` (new keys)

**Changes:**
1. `EditorCatalog`: concrete catalog exposing category metadata and
   `editors_for_area(area)`. Supersedes the local category-map approach
   evaluated in §4.2.
2. `AddEditorDialog`: a dialog under
   `src/cranioz/ui/dialogs/workspace/`, composed from the shared
   `ItemSelectionDialog` / `SelectionDialogBase`, populated from the
   `EditorCatalog`. The prototype groups: Paciente, Volume (Tomografia,
   Segmentação, Panorâmica, ATM, Vias Aéreas), Malhas 3D (3D Editor,
   Registro), Ortognática (Osteotomia, Guia para Ortognática),
   Implantes Dentários. Standard actions `Cancel` and `Add`.
3. `Workspace._on_attach_requested`: opens `AddEditorDialog`; on
   confirmation, validates the request against the current Workspace
   state and calls `controller.attach(editor, area_id)`. The dialog
   itself never calls `Area.add_editor()`.
4. The dialog path follows `dialogs.md` §4.3 and §9.2: one parameterized
   `AddEditorDialog` for all Areas; no per-Area subclasses.

**Tests:**
- `tests/unit/ui/dialogs/workspace/test_add_editor_dialog.py`: the
  dialog lists the available editors in the expected categories,
  returns an immutable request on acceptance, and returns `None` on
  cancellation.
- `tests/integration/ui/workspace/workspace/test_workspace.py`:
  `+` opens the dialog, a confirmed request attaches the Editor once,
  cancellation leaves the Area unchanged, and a stale selection is
  rejected with a translated inline explanation and refreshed
  candidates.

**Validation:** 2298 passed, 3 failed, 2 skipped on 2026-12-05 — the
failures were unrelated SVG/theme regressions resolved on 2026-12-06
(see §5). The dialog-specific tests were green as recorded in the
2026-12-03 focused evidence.

---

## 4. Decisions and Remaining Questions

The structural and interoperability decisions were confirmed on
2026-12-01. The remaining questions from that date are now resolved.

### 4.1 Icons

The Tab Bar requires `expand_content`, `minimize`, `close`, `plus`,
`split_horizontal`, and `split_vertical`. Their SVGs exist under
`src/cranioz/assets/icons/workspace/areas/`; the catalog entries and
Unicode fallbacks are added by Delivery 2. Grid View was removed.

**Decision 2026-12-01:** reuse the existing SVGs in `workspace/areas/`.
No new SVG is created in this slice. Delivery 2 registers the required
logical names in
`src/cranioz/ui/icons/catalog.py` and adds Unicode fallbacks.

### 4.2 Editor category for the list dialog

**Status:** Resolved 2026-12-03 — Option B.

A concrete `EditorCatalog` was adopted and supersedes the local
category-map approach evaluated earlier. The catalog is the single
source of truth for which Editors exist, their display categories, and
which Editors are compatible with a given Area. `AddEditorDialog`
consumes the catalog through the Workspace controller; it does not
carry a local `dict[str, str]` mapping. This decision is consistent
with `dialogs.md` §3 (compatibility is resolved before presentation)
and §9.2 (the editor compatibility rule belongs to the catalog or
controller, not to the dialog or the Editor implementation).

### 4.3 Expand/collapse ownership

**Status:** Resolved 2026-12-02 — Option B.

The "maximized" state of an Editor is model state of `Area`
(`Area.maximized_editor_id`). It is queryable by the controller and
persistable in Phase 5 (ADR-0010) without touching the widget. The
`AreaLayoutRenderer` reads it during `render()`. The `Workspace`
coordinates the presentation surface by isolating and restoring the
rendered `EditorStack`; it does not duplicate the maximized state.

### 4.4 Expand/collapse as Tool or as local action

ADR-0003 §2.3 states that icon-based actions inside an Editor are
Tools. The expand/collapse icon lives in the Area-level Tab Bar, not
inside an Editor.

**Decision 2026-12-01:** expand/collapse is a local action of the
`EditorStackSwitcher`, not a Tool. The adjacent horizontal and vertical
controls request an Area split; they do not modify the Editor's Views.

### 4.5 Empty Area representation

**Decision 2026-12-01:** an Area with no hosted Editors is represented
by an empty `EditorStack` shell. Its placeholder page and Tab Bar
remain visible, while `Area.editors()` remains empty. A synthetic
Editor instance is intentionally not added because Editor IDs are
unique hosting identities and the controller treats them as instances
that can be moved.

### 4.6 Dialog ownership and path

**Status:** Resolved 2026-12-03, reconciled with `dialogs.md` §4.3 and
§9.2.

The Editor selection dialog belongs under
`src/cranioz/ui/dialogs/workspace/`, not under `ui/workspace/areas/`
and not under `ui/widgets/`. The dialog is a temporary top-level
interaction surface that consumes the `AreaEditorController` (via the
Workspace controller) and is specific to Workspace composition; package
location follows architectural responsibility, not Qt inheritance
(`dialogs.md` §1). There is one `AddEditorDialog` implementation for
all Areas (`dialogs.md` §9.2); per-Area subclasses are introduced only
if an Area acquires materially different content or interaction
requirements.

---

## 5. Validation Baseline

The current green full-suite baseline is recorded in the active
execution handoff (`Next Steps.txt` §4) and supersedes the previous
2026-12-06 baseline. As of 2026-12-07, after closing Slice 4B.3.2
(Unified Import Window):

- 2484 passed, 2 skipped, 0 failed, 12 warnings.
- `ruff check .` clean (2 auto-fixes, 0 remaining).
- `ruff format` clean (758 files left unchanged).
- `mypy src` clean (376 source files checked).

The two skips are the known Block 5.5 toolbar tests in
`test_tomography_editor_active_view.py`. The twelve warnings are the
pre-existing VTK `GetData` deprecations in
`src/cranioz/infrastructure/geometry/io/stl.py`.

This slice (Editor Tab Bar) is closed and did not change after
2026-12-06; the 2026-12-07 baseline is the current authoritative
evidence and supersedes the 2301-pass baseline recorded here for
Delivery 4 closure. The editor-specific evidence below remains
historically valid and is not superseded by later deliveries.

The 2026-12-06 baseline (2301 passed, 2 skipped, 0 failed, 12
warnings; `ruff check .` clean; `ruff format --check` clean, 716 files
already formatted; `mypy src` clean, 355 source files) was the
baseline at the moment this slice closed. It is retained for history.

The 2026-12-05 full-suite attempt (2298 passed, 3 failed, 2 skipped,
46 files requiring Ruff formatting, 1 mypy error in
`src/cranioz/__main__.py`) is retained for history only; it is not a
baseline. The three pytest failures (SVG `currentColor`, top-bar
opacity, top-bar opacity spot check), the formatting deltas, and the
mypy error were resolved on 2026-12-06. The affected sources and
tests are recorded in the active execution handoff.

The 2026-12-02 baseline (2123 passed, 2 skipped) is superseded. It is
retained for history only.

Focused evidence from 2026-12-03 remains valid support for the dialog
and Editor implementation: 397 tests passed across dialog, widget,
theme, Workspace, MainWindow, and architecture regression coverage;
45 targeted MainWindow and Scene persistence tests passed; 208
integration UI tests passed with 2 skipped; Ruff, formatting, and
`mypy src` passed for the affected scope. These focused results are
now subsumed by the successive green full-suite baselines and
ultimately by the 2026-12-07 baseline recorded above.

---

## 6. Constraints

- Follow `AGENTS.md` §2 (minimal, targeted changes).
- Reuse `EditorStack` and `EditorStackSwitcher`; do not create a
  parallel tab bar.
- Reuse the existing SVG icons; do not create a second icon
  management system (`widget_catalog.md`; `appearance.md`).
- Do not implement Flow mutation, `WorkflowEngine`, `PanelRegistry`,
  or layout persistence. Those remain Phase 5.
- Area split duplicates the active Editor as a new independent
  instance. Do not silently redistribute or clone tabs between panes.
- Do not touch the Views (Axial/Coronal/Sagittal/3D grid). Views are
  internal to the Editor (ADR-0013 §2.3).
- The Editor selection dialog belongs to
  `src/cranioz/ui/dialogs/workspace/` (`dialogs.md` §4.3, §9.2), not
  to `ui/workspace/areas/` and not to `ui/widgets/`. The generic
  selection composition lives in `src/cranioz/ui/dialogs/base/`.
- Consult `widget_catalog.md` before creating any reusable widget.
- Preserve the `Editor` ABC; Editor category and Area compatibility
  are owned by the concrete `EditorCatalog`, not by the `Editor`
  implementation (`dialogs.md` §3, §9.2).
- The dialog presents; the Workspace controller validates and
  applies. The dialog never calls `Area.add_editor()` directly
  (`dialogs.md` §3, §7.3, §9.2).

---

## 7. Next Step on Resume

This slice is closed. All items below are recorded for history.

1. Read this document.
2. [Completed 2026-12-01] Execute Delivery 1.
3. [Completed 2026-12-01] Execute Delivery 2.
4. [Completed 2026-12-02] Execute Delivery 3 (functional contract).
5. [Resolved 2026-12-02] Resolve §4.3.
6. [Resolved 2026-12-03] Resolve §4.2 — Option B adopted.
7. [Completed 2026-12-02] Execute the visual correction in §8.
8. [Completed 2026-12-02] Wire Split Horizontal/Vertical to duplicate
   the active Editor as an independent instance.
9. [Completed 2026-12-03] Implement Delivery 4: concrete
   `EditorCatalog`, grouped `AddEditorDialog`, attach the confirmed
   Editor, and cover cancel/empty/i18n paths.
10. [Completed 2026-12-06] Run the full validation suite; the
    green full-suite baseline is recorded in the active execution
    handoff (`Next Steps.txt` §4) and summarized in §5 of this
    document.
11. [Completed 2026-12-06] Update the active execution handoff and
    `implementation_plan.md` with the new baseline and close this
    slice.

The next roadmap item is Slice 4B.3 — Unified Import Dialog — as
defined in `implementation_plan.md` §8.1. Its slice plan must be
converted from that scope and must respect `dialogs.md` §10: the
shared progress surface and `TaskManager` binding required by import
discovery must exist before `ImportObjectsDialog` is implemented.

---

## 8. Visual correction — maximized Editor covers the Workspace

**Status:** Resolved 2026-12-02. Delivery 4 is no longer blocked by
this item.

**Original symptom.** After clicking `expand_content` on the active tab:

    The model is correct: Area.maximized_editor_id is set, AreaLayoutRenderer.render produces a single-tab EditorStack, and the active tab's tooltip becomes 'Restore editor'.

    The EditorStack is placed correctly at the Area level (the debug probe prints EditorStack.size == AreaWidget.size, e.g. 992×642).

    The Editor content does not expand to fill the Workspace. The editor's internal 2×2 grid keeps its intrinsic height (~370 px), leaving empty space above the floating Tab Bar. The Area's content.size equals the Area's size in the log, but the QSplitter inside ViewLayoutRenderer does not stretch its children.

Confirmed scope (2026-12-02). The desired behavior, per the UI prototype (Slide 63 and the reference screenshots), is not "the maximized Editor fills its Area". It is "the maximized Editor fills the whole Workspace", hiding area.left, area.right, and area.bottom while it is maximized. When the user clicks Minimize, the normal multi-Area layout must be restored.

At diagnosis time, the implementation only handled the Area level. The
Workspace did not react to the maximization state, so the other Areas
remained visible and the splitter kept its original proportions.

### 8.1 Solutions evaluated before adoption

The corrections below were applied and validated by the automated suite (2108 passed, 2 skipped) but are not sufficient for the visual behavior.

| Change | File | Result |
|---|---|---|
| `outer.addWidget(self._stack, 1)` + `_stack.setSizePolicy(Expanding, Expanding)` + `setMinimumSize(0, 0)` | `editor_stack.py` `_build` | ✅ The `_stack` receives the full Area height (confirmed by DEBUG_LAYOUT ... `_stack=992×642`). |
| `content.setSizePolicy(Expanding, Expanding)` + `content.setMinimumSize(0, 0)` before `insertWidget` | `editor_stack.py` `_set_active` | ✅ The content widget receives the full `_stack` height (confirmed by DEBUG_LAYOUT ... `content=992×642`). |
| `outer_layout.addWidget(outer_splitter, 1)` | `view_layout_renderer.py` `_render_2x2_grid` | ✅ In the isolated debug script (`scripts/debug/ui/workspace/debug_workspace_geometry.py`), the outer splitter fills 1000×700. |
| `_apply_maximized_editor_layout` with `_force_full_size_for_area` | `workspace.py` | ❌ The QSplitter does not collapse the lateral Areas because the AreaWidget's wrapper (not the AreaWidget itself) is the direct child of the splitter; the wrapper keeps its `minimumSize`. |
| `setStretchFactor(index, 1)` instead of `setSizes([500, 500])` | `view_layout_renderer.py` `_render_2x2_grid` | ⚠️ Not yet re-validated visually in the running app; the isolated debug script shows the splitter fills the container, but the app's TomographyEditor is behind an EditorStack and the layout is re-applied on every `refresh()`. |

### 8.2 Evidence from the original debug log

DEBUG_LAYOUT and DEBUG_EXPAND logs added temporarily to `AreaWidget.refresh()` and `AreaLayoutRenderer._on_expand_toggled` show:

```text
DEBUG_EXPAND: area='area.central' editor='editor.tomography' -> new_maximized='editor.tomography'
DEBUG_LAYOUT [area.central]: refresh | maximized='editor.tomography' | widget.size=992×642 | content.size=640×480
DEBUG_LAYOUT [area.central]: post-layout | stack=992×642 | _stack=992×642 | content=992×642
DEBUG_LAYOUT [area.left]:   refresh | maximized=None | widget.size=640×480 | content.size=640×480
DEBUG_LAYOUT [area.right]:  refresh | maximized=None | widget.size=640×480 | content.size=640×480
DEBUG_LAYOUT [area.bottom]: refresh | maximized=None | widget.size=640×480 | content.size=640×480