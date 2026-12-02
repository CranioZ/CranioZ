# Editor Tab Bar Slice — Diagnosis and Plan

**Document type:** Development plan and handoff
**Status:** Delivery 3 complete, including Workspace refinements;
Delivery 4 pending.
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

Delivery 3 was completed on 2026-12-02 (model, signals, and handlers).
Visual verification then established that the prototype requires the
maximized Editor to cover the whole Workspace, hiding the other Areas.
The final implementation isolates the active `EditorStack` in a
Workspace-level surface. Section §8 records the diagnosis, the adopted
solution, and the verification evidence.

Follow-up refinements completed the same day: Tab Bars are temporarily
hidden in LEFT, RIGHT, and BOTTOM; Area sizing honors the Workspace
ratios; and the Top Bar supports double-click maximize/restore.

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
  `Workspace`, which refreshes the Area and either shows the isolated
  Editor surface or restores the normal composition.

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
`ruff format --check` (674 files), and `mypy src` (333 files) are clean.

**Implementation record:** the functional flow is complete. The
signal reaches the model, the Area refreshes to a single-tab Stack,
and the Workspace reparents that Stack to an isolated surface covering
the entire Workspace. Minimize and close release the isolated Stack,
refresh the Area, and restore the normal splitter composition.
Verification with the TomographyEditor confirmed a 1000×700 isolated
Stack, a preserved 2×2 View grid, and restoration to the original
two-Area layout.

### Delivery 4 — `EditorListDialog` (Slide 63)

**Status:** Next.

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

---

## 5. Validation Baseline

Last recorded baseline (`next_steps.md` §2.2, 2026-12-02, after the
Workspace refinements):

- 2123 passed, 2 skipped, 0 failed, 0 errors.
- `ruff check` clean.
- `ruff format --check` clean (674 files).
- `mypy src` clean (333 source files).

Each delivery must keep this baseline and record the new baseline in
`next_steps.md` §2.2 after completion, following the procedure in
`next_steps.md` §9.

The visual correction preserved this baseline and added tests for
Workspace coverage, resize behavior, restoration, and closing the
maximized Editor.

---

## 6. Constraints

- Follow `AGENTS.md` §2 (minimal, targeted changes).
- Reuse `EditorStack` and `EditorStackSwitcher`; do not create a
  parallel tab bar.
- Reuse the existing SVG icons; do not create a second icon
  management system (`next_steps.md` §7.2).
- Do not implement Flow mutation, `WorkflowEngine`, `PanelRegistry`,
  or layout persistence. Those remain Phase 5.
- Area split duplicates the active Editor as a new independent
  instance. Do not silently redistribute or clone tabs between panes.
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
6. [Next] Resolve §4.2 before Delivery 4. Proposed default: Option A.
7. [Completed 2026-12-02] Execute the visual correction in §8.
8. [Completed 2026-12-02] Wire Split Horizontal/Vertical to duplicate
   the active Editor as an independent instance.
9. Implement Delivery 4: real Editor catalog, grouped dialog, attach the
   confirmed Editor, and cover cancel/empty/i18n paths.
10. Run the full validation suite after Delivery 4
   (`next_steps.md` §9).
11. Update `next_steps.md` §2.2 with the new baseline and close this
    slice.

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
Change	File	Result
outer.addWidget(self._stack, 1) + _stack.setSizePolicy(Expanding, Expanding) + setMinimumSize(0, 0)	editor_stack.py _build	✅ The _stack receives the full Area height (confirmed by DEBUG_LAYOUT ... _stack=992×642).
content.setSizePolicy(Expanding, Expanding) + content.setMinimumSize(0, 0) before insertWidget	editor_stack.py _set_active	✅ The content widget receives the full _stack height (confirmed by DEBUG_LAYOUT ... content=992×642).
outer_layout.addWidget(outer_splitter, 1)	view_layout_renderer.py _render_2x2_grid	✅ In the isolated debug script (scripts/debug/ui/workspace/debug_workspace_geometry.py), the outer splitter fills 1000×700.
_apply_maximized_editor_layout with _force_full_size_for_area	workspace.py	❌ The QSplitter does not collapse the lateral Areas because the AreaWidget's wrapper (not the AreaWidget itself) is the direct child of the splitter; the wrapper keeps its minimumSize.
setStretchFactor(index, 1) instead of setSizes([500, 500])	view_layout_renderer.py _render_2x2_grid	⚠️ Not yet re-validated visually in the running app; the isolated debug script shows the splitter fills the container, but the app's TomographyEditor is behind an EditorStack and the layout is re-applied on every refresh().
### 8.2 Evidence from the original debug log

DEBUG_LAYOUT and DEBUG_EXPAND logs added temporarily to AreaWidget.refresh() and AreaLayoutRenderer._on_expand_toggled show:
text

DEBUG_EXPAND: area='area.central' editor='editor.tomography' -> new_maximized='editor.tomography'
DEBUG_LAYOUT [area.central]: refresh | maximized='editor.tomography' | widget.size=992×642 | content.size=640×480
DEBUG_LAYOUT [area.central]: post-layout | stack=992×642 | _stack=992×642 | content=992×642
DEBUG_LAYOUT [area.left]:   refresh | maximized=None | widget.size=640×480 | content.size=640×480
DEBUG_LAYOUT [area.right]:  refresh | maximized=None | widget.size=640×480 | content.size=640×480
DEBUG_LAYOUT [area.bottom]: refresh | maximized=None | widget.size=640×480 | content.size=640×480

Interpretation:

    The Area.maximized_editor_id flow is correct: the signal reaches the model, the model updates, and the EditorStack reduces to one tab.

    The AreaWidget, the _stack, and the content widget all report 992×642, matching the Area's actual size. The Area-level layout is correct.

    area.left, area.right, and area.bottom still refresh with their normal sizes. They are not being hidden by the maximization. This confirms that the maximization state is not coordinated at the Workspace level.

### 8.3 Original root causes

Two independent issues compound the visual gap:

    The maximized Editor does not coordinate with the Workspace. The state lives in Area.maximized_editor_id, but the Workspace does not react to it. The other Areas stay visible and the top-level QSplitter keeps the original proportions. The prototype requires the maximized Editor to occupy the whole Workspace.

    The TomographyEditor's internal 2×2 grid does not stretch. ViewLayoutRenderer._render_2x2_grid calls splitter.setSizes([500, 500]) on a splitter whose children have no setStretchFactor. The QSplitter respects the children's sizeHint and the grid collapses to its intrinsic height (~370 px), leaving empty space above the Tab Bar. The isolated debug script confirms the fix (addWidget(..., 1)) works at the EditorStack level, but the app's grid is inside the EditorStack's content widget and is re-applied on every refresh(). The setSizes([500, 500]) is the strongest suspect for the residual gap.

### 8.4 Evaluated solutions

Two viable approaches were identified. Solution A is the developer's preferred direction (see the recommendation in §8.5); Solution B is the fallback.
Solution A — Standalone Editor (reparent the EditorStack)

When a maximized_editor_id is set in any Area, the Workspace:

    Removes the EditorStack from the AreaWidget (stack.setParent(None)).

    Inserts it directly under the Workspace's root layout (self._layout.addWidget(stack)).

    Sets its geometry to self.rect() so it covers the entire Workspace.

    Raises the TopOverlay above it (self._top_overlay.widget().raise_()).

    Hides the original AreaWidget so the QSplitter collapses it.

On Minimize, the reverse is performed: the EditorStack is re-parented back to its original AreaWidget, the Workspace layout is restored, and _apply_default_splitter_sizes recalculates the splitter sizes.

Advantages:

    Bypasses the QSplitter math entirely. Reparenting is an atomic Qt operation.

    Guarantees 100% coverage of the Workspace by construction (setGeometry(self.rect())).

    Matches the prototype's mental model (the maximized Editor behaves as a standalone surface).

    Does not require changes to _apply_default_splitter_sizes or the splitter's minimumSize handling.

Risks / open questions:

    The TopOverlay is a child of the Workspace. After reparenting, the overlay must be re-raised so the Top Bar stays visible. If the overlay is reparented accidentally, the Top Bar disappears.

    The AreaWidget's _root_layout must be left consistent: after the EditorStack is removed, the AreaWidget renders an empty Area. On restore, the EditorStack must be re-inserted into the original AreaWidget (not into a new one — the widget identity must be preserved).

    The Workspace.clear() and Workspace.load_spec() teardown paths must handle a standalone EditorStack (dispose it if it is still reparented).

    A signal must be introduced so the Workspace reacts to Area.maximized_editor_id changes. The current expand_handler is wired per-Area; it should call a single Workspace method that centralizes the logic.

Sketch:
python

# In Workspace.__init__:
self._standalone_stack: EditorStack | None = None
self._standalone_origin: tuple[AreaWidget, QWidget] | None = None

# In the expand_handler wired by _wire_area_editors:
def handler(_aid: str, _eid: str | None) -> None:
    w.refresh()
    self._apply_maximized_editor_layout()

Solution B — Splitter collapse (keep the Editor inside the AreaWidget)

The Workspace walks the QSplitter ancestors of the AreaWidget and, for each splitter that contains it:

    Sets setChildrenCollapsible(True).

    Zeroes the siblings' minimumSize (and restores them on Minimize).

    Calls setSizes([1_000_000 if i == target_index else 0]) on the splitter.

Advantages:

    No reparenting; the widget tree is unchanged.

    Easier to revert if the behavior proves wrong.

    Reuses the existing _apply_default_splitter_sizes for restoration.

Risks:

    The QSplitter respects minimumSize of its direct children. The direct child of the splitter is a RegionWidget (wrapper), not the AreaWidget; zeroing the AreaWidget's minimum does not help. The wrapper's minimum must be found (via parentWidget() walking) and zeroed.

    The splitter's setChildrenCollapsible(False) in LayoutRenderer prevents collapsing the child to zero, even with setSizes([0]). This must be toggled to True before the call and restored afterwards.

    The isolated debug script does not reproduce this path because it uses a single Area. The behavior must be validated against a multi-Area ModuleUISpec (e.g., the PROFESSIONAL_UI_SPEC).

### 8.5 Adopted solution

Solution A was adopted. It matches the developer's mental model, is
simpler to reason about (one reparenting operation instead of two
splitter manipulations), and guarantees full-Workspace coverage
without fighting `QSplitter` semantics. The implementation reparents
the refreshed single-Editor `EditorStack` into a persistent
Workspace-level surface, hides the normal root composition and the
TopOverlay, and leaves only the selected Editor visible. Minimize,
close, `clear()`, and `load_spec()` release the isolated Stack and
restore the normal composition.

The TomographyEditor's internal 2×2 grid was corrected independently
in `ViewLayoutRenderer._render_2x2_grid`, replacing fixed sizes with
equal stretch factors. This benefits every Editor that uses the grid.

### 8.6 Implemented verification

- The multi-Area debug harness uses a TomographyEditor Stack in the
  Central Area and a second Area. It captures before, expanded, and
  restored geometry/screenshots in the system temporary directory.
- `test_maximized_editor_covers_workspace_and_restores_layout` verifies
  that the isolated Stack matches the Workspace geometry, follows a
  resize, hides the normal root and Top Bar, and restores the previous
  Area visibility and Top Bar on Minimize.
- `test_closing_maximized_editor_restores_workspace` verifies detach
  cleanup without leaving the isolated surface active.
- `test_render_2x2_splitters_share_available_space` verifies that the
  internal grid consumes its available dimensions.
- Visual run: the isolated Stack measured 1000×700 for a 1000×700
  Workspace; the 2×2 grid remained intact; Minimize restored the
  original two-Area composition.
- Full validation: 2123 passed, 2 skipped, `ruff check` clean,
  `ruff format --check` clean (674 files), and `mypy src` clean (333
  source files).

### 8.7 Scope boundary

- Changing the Editor's internal View layout (ADR-0013 §2.3).
- EditorListDialog, Flow mutation, and layout persistence.
- The `setSizes([500, 500])` → `setStretchFactor(index, 1)` replacement
  was included in this correction because it was the residual grid-size
  root cause and is now complete.

### 8.8 Workspace refinements — 2026-12-02

- The Tab Bar remains enabled in the Central Area. LEFT, RIGHT, and
  BOTTOM hide the switcher temporarily; `EditorStack` keeps the
  capability for later use in those Areas.
- `AreaWidget.minimumSizeHint()` now returns `QSize(0, 0)`. This lets
  the Workspace apply its documented 20% / 25% / 20% ratios instead of
  forcing every Area to the Editors' 404×404 intrinsic minimum. The
  Central Area now receives the remaining width.
- Double-clicking a non-button region of the Workspace Top Bar toggles
  the MainWindow between maximized and normal states. Double-clicks on
  action buttons are ignored.
- The visual harness with LEFT, CENTER, RIGHT, and BOTTOM visible
  measured widths 200 / 534 / 250 in a 1000 px Workspace and a 140 px
  BOTTOM Area. Only CENTER displayed its Tab Bar.
- Split Horizontal/Vertical create a new independent Editor instance
  with a unique `.2`, `.3`, ... instance ID and a fresh
  `EditorContext`. A leaf becomes a two-pane split; an existing Stack
  remains intact on one side and the duplicate occupies the other.
- The split icons were corrected: `split_horizontal` now uses the
  side-by-side columns asset and `split_vertical` uses the stacked rows
  asset. Unicode fallbacks follow the same mapping.
