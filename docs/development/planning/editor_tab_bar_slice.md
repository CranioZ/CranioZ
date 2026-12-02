# Editor Tab Bar Slice — Diagnosis and Plan

**Document type:** Development plan and handoff
**Status:** In progress — Delivery 2 complete; Delivery 3 complete with a pending visual correction (2026-12-02)
**Created:** 2026-12-01
**Scope:** Phase 4B parallel Workspace slice
**Predecessor:** Phase 4B slice — Editor attach/detach (closed 2026-11-30, `next_steps.md` §2.6)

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
were removed. Synchronizing the active tab and expand state with the Area
model remains for Delivery 3.

Delivery 3 was completed on 2026-12-02 (model, signals, and handlers),
but visual verification revealed that a maximized Editor does not
expand to fill the Area. Section §8 records the diagnosis, the
hypothesis, and the instructions for the future correction. The
functional contract of Delivery 3 is correct; the visual gap is a
layout issue inside `EditorStack`.

This document must not redefine phase scope. `implementation_plan.md`
remains authoritative; `next_steps.md` remains the priority index.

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
  `Workspace`, which calls `AreaWidget.refresh()`.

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
| 8 | `+` attaches `available[0]`; the Editor List Dialog does not exist. | `workspace.py::_wire_area_editors`, `_on_attach_requested` | Delivery 4 |
| 9 | The switcher has no expand/minimize or close icons. | `editor_stack.py::EditorStackSwitcher` | Resolved in Delivery 2 |
| 10 | A maximized Editor does not fill the Area; the content keeps its intrinsic size and the Area shows empty space above the Tab Bar. | `editor_stack.py::EditorStack._build`, `EditorStack._set_active` | **Pending visual correction — see §8** |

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
- Splitting the Area (horizontal or vertical) creates a **second
  Stack**, with its own Tab Bar. This is Phase 4B work and is not
  part of this slice; this slice only enables the single-Stack
  behavior and the Tab Bar.
- Each Editor may host multiple **Views** (Axial/Coronal/Sagittal/3D
  in a grid). The grid is internal to the Editor (ADR-0013 §2.3).
  This slice does not touch Views.
- A maximized Editor occupies the **entire Area**, preserving its
  internal grid of Views. The maximize action belongs to the Area;
  it must not modify the Editor's internal View layout. The Tab Bar
  remains visible, showing a single tab with `minimize` and `close`.

### 2.4 Confirmed behavior — 2026-12-01

- After an Area is split, both Tab Bars expose the same Editor catalog
  but maintain independent active selections.
- The same Editor type can be open in multiple regions. Each opening is
  an independent Editor instance with its own `editor_id`, Views,
  Active View, Toolbars, presentation state, and lifecycle. The
  instances do not know about one another.
- The horizontal and vertical split controls are local Tab Bar
  actions. Their functional Area-split wiring remains future work.
- Area split remains a later Workspace operation and is still outside
  this slice.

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
`ruff format --check` (674 files), and `mypy src` (333 files) are clean.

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
`ruff format --check` (674 files), and `mypy src` (333 files) are clean.

**Implementation record:** the visual adjustments required during
review were kept in Delivery 2 because they share the same widget and
model boundary. Functional behavior remains explicitly divided:

- Delivery 4 owns the full Editor catalog and the dialog opened by `+`.
  Until then, a removed Editor remains available for reattachment.
- A later Area-split increment owns the horizontal and vertical split
  actions and their resulting Stacks.
- The empty Stack is UI-only. The Area does not gain a synthetic
  Editor instance.

### Delivery 3 — Wire `EditorStack` ↔ `Area` ↔ `AreaEditorController`

**Status:** Functional contract complete 2026-12-02. Visual correction
pending — see §8.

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
`ruff format --check` (674 files), and `mypy src` (333 files) are clean.

**Implementation record:** the functional flow is complete — the
signal reaches the model, the model updates, the handler is invoked,
and the Area re-renders. A debug probe confirmed that
`Area.maximized_editor_id` becomes `'editor.tomography'`, the
`EditorStack` reduces to one tab, and the tooltip becomes
`'Restore editor'`. However, the maximized Editor's content does not
fill the Area; the content keeps its intrinsic height and leaves
empty space above the floating Tab Bar. The root cause and the
proposed correction are recorded in §8. This visual correction does
not change the functional contract of Delivery 3.

### Delivery 4 — `EditorListDialog` (Slide 63)

**Goal:** the `+` opens a dialog to choose an Editor from
`controller.available_editors()`.

**Files:**
- `src/cranioz/ui/workspace/areas/editor_list_dialog.py` (new)
- `src/cranioz/ui/workspace/workspace.py` (integration)
- `src/cranioz/translations/en/workspace.json` and
  `src/cranioz/translations/pt-BR/workspace.json` (new keys, if the
  dialog uses `TranslationService`)

**Changes:**
1. `EditorListDialog`: a `QDialog` populated from
   `controller.available_editors()`, grouped by category. The
   prototype shows: Paciente, Volume (Tomografia, Segmentação,
   Panorâmica, ATM, Vias Aéreas), Malhas 3D (3D Editor, Registro),
   Ortognática (Osteotomia, Guia para Ortognática), Implantes
   Dentários. Buttons `Cancelar` and `Adicionar`.
2. `Workspace._on_attach_requested`: open the dialog; on
   confirmation, call `controller.attach(editor, area_id)`.
3. Category mapping: see question §4.2.

**Tests:**
- `tests/unit/ui/workspace/areas/test_editor_list_dialog.py`: the
  dialog lists the available editors in the expected categories.

---

## 4. Decisions and Remaining Questions

The structural and interoperability decisions were confirmed on
2026-12-01. The remaining questions affect Delivery 3 or Delivery 4,
not Delivery 2.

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

**Status:** Open; required before Delivery 4.

`Editor` has no `category` attribute. Two options:

- **Option A (minimal change):** a local `dict[str, str]` mapping
  `editor_id` to a category name inside `EditorListDialog`.
- **Option B:** add `category: str = "Geral"` to `Editor`.

**Proposed default:** Option A. It keeps the ABC untouched and is
easy to promote to Option B once a second consumer of the category
appears (consistent with ADR-0003 §2.6, "no premature creation").

### 4.3 Expand/collapse ownership

**Status:** Resolved 2026-12-02 — Option B.

The "maximized" state of an Editor is model state of `Area`
(`Area.maximized_editor_id`). It is queryable by the controller and
persistable in Phase 5 (ADR-0010) without touching the widget. The
`AreaLayoutRenderer` reads it during `render()`. The
`AreaWidget`/`Workspace` only trigger the refresh; they do not own
the state.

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

---

## 5. Validation Baseline

Last recorded baseline (`next_steps.md` §2.2, 2026-12-02, after
Delivery 3):

- 2102 passed, 2 skipped, 0 failed, 0 errors.
- `ruff check` clean.
- `ruff format --check` clean (674 files).
- `mypy src` clean (333 source files).

Each delivery must keep this baseline and record the new baseline in
`next_steps.md` §2.2 after completion, following the procedure in
`next_steps.md` §9.

The pending visual correction in §8 must preserve this baseline. It
should add tests that cover the maximized layout, without removing or
weakening existing tests.

---

## 6. Constraints

- Follow `AGENTS.md` §2 (minimal, targeted changes).
- Reuse `EditorStack` and `EditorStackSwitcher`; do not create a
  parallel tab bar.
- Reuse the existing SVG icons; do not create a second icon
  management system (`next_steps.md` §7.2).
- Do not implement Flow mutation, `WorkflowEngine`, `PanelRegistry`,
  or layout persistence. Those remain Phase 5.
- Do not implement the Area split (horizontal/vertical creating a
  second Stack). That is subsequent Phase 4B work; this slice only
  enables the single-Stack Tab Bar.
- Do not touch the Views (Axial/Coronal/Sagittal/3D grid). Views are
  internal to the Editor (ADR-0013 §2.3).
- The `EditorListDialog` belongs to `ui/workspace/areas/`, not to
  `ui/widgets/`: it consumes `AreaEditorController` and is specific
  to the Workspace.
- Consult `widget_catalog.md` before creating any reusable widget.
- Preserve the `Editor` ABC; do not add `category` unless §4.2 is
  answered with Option B.

---

## 7. Next Step on Resume

1. Read this document.
2. [Completed 2026-12-01] Execute Delivery 1.
3. [Completed 2026-12-01] Execute Delivery 2.
4. [Completed 2026-12-02] Execute Delivery 3 (functional contract).
5. [Resolved 2026-12-02] Resolve §4.3.
6. Resolve §4.2 before Delivery 4.
7. Execute the pending visual correction in §8 before starting
   Delivery 4.
8. Run the full validation suite after each delivery
   (`next_steps.md` §9).
9. Update `next_steps.md` §2.2 with the new baseline and add a line
   under §2.7 referencing this slice's completion.

---

## 8. Pending visual correction — maximized Editor does not fill the Area

**Status:** Open. Recorded on 2026-12-02 after visual review of
Delivery 3. Required before Delivery 4.

**Symptom.** After clicking `expand_content` on the active tab:

- The model is correct: `Area.maximized_editor_id` is set,
  `AreaLayoutRenderer.render` produces a single-tab `EditorStack`,
  and the active tab's tooltip becomes `'Restore editor'`.
- The `EditorStack` is placed correctly: the switcher floats at the
  bottom of the Area (`y` near `Area.height() - switcher_height`).
- The Editor content does **not** expand to fill the Area. The
  editor's internal grid remains at its intrinsic height; empty
  space appears above the floating Tab Bar.
- The `TomographyEditor` grid splits evenly into a top and bottom
  viewport, but the total height is the content's preferred height,
  not the Area's height.

**Diagnosis (from the debug probe).** The probe printed:

- `AreaWidget.geometry = (0, 0, 1280, 749)`.
- `EditorStackSwitcher.geometry = (514, 695, 252, 46)` — the
  switcher is anchored at the bottom of the Area, which confirms the
  `EditorStack` itself occupies the full Area.
- The `TomographyEditor`'s internal vertical splitter has
  `sizes=[371, 370]`, meaning the content is laid out with a total
  height of ~741 but is only visible where the editor places it.
- `view_layout_grid_<id>_top.geometry = (0, 0, 1280, 371)` and
  `_bottom.geometry = (0, 379, 1280, 370)` — the editor's grid
  occupies the top ~741 pixels of the `_stack` but the `_stack` is
  taller, so the extra space is empty.

Conclusion: the `_stack` (a `QStackedWidget`) inside `EditorStack`
does not stretch its content. The `EditorStack` places `_stack` in a
`QVBoxLayout` without an explicit stretch factor, and the content
widget (the Editor's `content_widget()`) is added to the `_stack`
without an expanding size policy. The `_stack` therefore receives
the content's `sizeHint`, and the content receives its own preferred
size, leaving the remaining Area height empty.

**Hypothesis (ordered).**

1. `EditorStack._build`: `outer.addWidget(self._stack)` has no
   stretch factor. A `QVBoxLayout` treats a child with default
   stretch as fixed relative to its `sizeHint`. The `_stack` should
   be added with `stretch=1`.
2. `EditorStack._set_active`: the content widget
   (`active_editor.content_widget()`) is inserted into `_stack`
   without `QSizePolicy.Expanding` / `QSizePolicy.Expanding` and
   without `setMinimumSize(0, 0)`. The `QStackedWidget` respects the
   child's size policy, so a content widget with `Preferred` policy
   keeps its intrinsic size.
3. `TomographyEditor` itself may impose a `minimumSize` or
   `sizeHint` on its content. If steps 1 and 2 are not sufficient,
   the Editor's own view layout may need an expanding size policy.
4. `AreaWidget.refresh` calls `_clear_layout` and rebuilds the
   `EditorStack`. The `_root_layout` (`QVBoxLayout` in `AreaWidget`)
   adds the `EditorStack` as the only child, so the `EditorStack`
   already receives the full Area. The issue is inside the
   `EditorStack`, not in `AreaWidget`.

**Proposed correction (minimum, targeted).**

Apply to `src/cranioz/ui/workspace/areas/editor_stack.py`:

1. In `EditorStack._build`:

   ```python
   outer = QVBoxLayout(self)
   outer.setContentsMargins(0, 0, 0, 0)
   outer.setSpacing(0)
   outer.addWidget(self._stack, 1)

   self._stack.setSizePolicy(
       QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
   )
   self._stack.setMinimumSize(0, 0)