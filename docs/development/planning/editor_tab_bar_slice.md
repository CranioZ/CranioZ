# Editor Tab Bar Slice — Diagnosis and Plan

**Document type:** Development plan and handoff
**Status:** In progress — Delivery 1 complete 2026-12-01
**Created:** 2026-12-01
**Scope:** Phase 4B parallel Workspace slice
**Predecessor:** Phase 4B slice — Editor attach/detach (closed 2026-11-30, `next_steps.md` §2.6)

---

## 1. Purpose

This document records the diagnosis and the implementation plan for
materializing the Editor Tab Bar inside an Area, as shown in the UI
prototype (Slide 63) and described by the developer on 2026-12-01.

It exists because the infrastructure is already implemented
(`EditorStack`, `EditorStackSwitcher`, `EditorLayoutSpec` with
`stacked=True`, `AreaEditorController` with spec reconciliation), but
the runtime behavior does not match the prototype: the Tab Bar is not
rendered for the active Editor, the `+` button is a floating overlay
in the top-right corner instead of being part of the Tab Bar, and the
`AreaEditorController` produces a `SPLIT` spec when it should produce
a `STACK` spec.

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

### 2.2 Gaps (each with the file and method responsible)

| # | Gap | File / method |
|---|---|---|
| 1 | `_reconcile` produces `SPLIT` when spec was `LEAF` and 2+ editors exist, instead of `STACK`. | `area_editor_controller.py::_reconcile` |
| 2 | `_flat_spec` produces `SPLIT` for 2+ editors. | `area_editor_controller.py::_flat_spec` |
| 3 | `EditorStack` raises `ValueError` when `len(editors) < 2`. A single-editor Area cannot use the Tab Bar (expand/close). | `editor_stack.py::EditorStack.__init__` |
| 4 | `AreaWidget._build_plus_overlay` places the `+` as a floating overlay in the top-right corner. The prototype places it in the Tab Bar, at the bottom, right of the layout icons. | `area_widget.py::_build_plus_overlay`, `_position_plus_overlay` |
| 5 | `AreaLayoutRenderer._build_editor_header` renders a `close` button at the top of each Editor container. This duplicates the `close` that belongs to the active editor in the Tab Bar. | `area_layout_renderer.py::_build_editor_header` |
| 6 | `EditorStack` does not expose `add_requested`, `expand_toggled`, or `close_requested`. The `AreaWidget` cannot inject the attach handler into the Tab Bar. | `editor_stack.py::EditorStack`, `EditorStackSwitcher` |
| 7 | `AreaLayoutRenderer._materialize_stack` does not connect `EditorStack.active_editor_changed` back to `Area.set_active_editor`. Selecting a tab in the UI does not update the model. | `area_layout_renderer.py::_materialize_stack` |
| 8 | `Workspace._wire_area_editors` uses `available[0]` for attach, so the Editor List Dialog (Slide 63) does not exist. | `workspace.py::_wire_area_editors`, `_on_attach_requested` |
| 9 | No icons for expand/collapse in `EditorStackSwitcher`. The active editor should show `expand_content` (which becomes `minimize` when maximized) and `close`. | `editor_stack.py::EditorStackSwitcher` |

### 2.3 Behavior expected by the prototype

- Each Area has **one or more Editor Stacks**. A Stack is a set of
  Editors sharing the same region of the Area, switchable via tabs.
- The Tab Bar sits at the **bottom** of the Stack (default
  `EditorStackOrientation.BOTTOM`).
- The active Editor's tab shows the Editor title plus two icons:
  `expand_content` / `minimize` and `close`.
- To the right of the tabs, the Tab Bar shows layout icons
  (`horizontal_view`, `view_column`, `grid`) and `+`.
- Splitting the Area (horizontal or vertical) creates a **second
  Stack**, with its own Tab Bar. This is Phase 4B work and is not
  part of this slice; this slice only enables the single-Stack
  behavior and the Tab Bar.
- Each Editor may host multiple **Views** (Axial/Coronal/Sagittal/3D
  in a grid). The grid is internal to the Editor (ADR-0013 §2.3).
  This slice does not touch Views.

### 2.4 Confirmed behavior — 2026-12-01

- After an Area is split, both Tab Bars expose the same Editor catalog
  but maintain independent active selections.
- The same Editor type can be open in multiple regions. Each opening is
  an independent Editor instance with its own `editor_id`, Views,
  Active View, Toolbars, presentation state, and lifecycle. The
  instances do not know about one another.
- The layout icons in the Tab Bar control the Views of that region's
  active Editor. They do not create or resize the Area split.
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

**Goal:** the Tab Bar renders the active Editor with expand/collapse
and close icons, matching the prototype.

**Files:**
- `src/cranioz/ui/workspace/areas/editor_stack.py` (extend
  `EditorStackSwitcher`)
- `src/cranioz/ui/workspace/areas/area_layout_renderer.py` (remove
  `_build_editor_header` for editors rendered inside a Stack)
- `src/cranioz/ui/icons/catalog.py` (only if the icons are not yet
  registered)

**Changes:**
1. `EditorStackSwitcher`: the active Editor's button gains two
   inline icons: `expand_content` (which becomes `minimize` when
   maximized) and `close`. Inactive Editor buttons do not show them.
2. `EditorStackSwitcher`: to the right of all tabs, add the `+`
   button and the layout icons (`horizontal_view`, `view_column`,
   `grid`). These are **local actions of the switcher**, not Tools.
   ADR-0003 §2.3 governs icon-based actions *inside an Editor*, not
   the Area-level Tab Bar.
3. `EditorStack`: emit `add_requested`, `expand_toggled(editor_id)`,
   `close_requested(editor_id)`.
4. `AreaLayoutRenderer._build_editor_header`: removed. The close
   action lives in the Tab Bar. Editors rendered as a single leaf
   outside a Stack (only relevant if the model permits it) keep no
   header.
5. `AreaWidget`: remove `_build_plus_overlay` and
   `_position_plus_overlay`. The `+` is now part of the Tab Bar.

**Tests:**
- `tests/unit/ui/workspace/areas/test_editor_stack.py`: the three
  signals are emitted when the corresponding buttons are clicked.
- Visual review: the Tab Bar matches the prototype.

### Delivery 3 — Wire `EditorStack` ↔ `Area` ↔ `AreaEditorController`

**Goal:** the UI and the model stay in sync, and the attach/detach
handlers reach the Tab Bar.

**Files:**
- `src/cranioz/ui/workspace/areas/area_layout_renderer.py`
- `src/cranioz/ui/workspace/areas/area_widget.py`
- `src/cranioz/ui/workspace/workspace.py`
- `src/cranioz/ui/workspace/areas/area.py` (only if a maximized
  editor id needs to be stored; see question §4.3)

**Changes:**
1. `AreaLayoutRenderer._materialize_stack`: connect
   `stack.active_editor_changed` → `area.set_active_editor(editor_id)`.
2. `AreaLayoutRenderer`: accept `attach_handler`, `detach_handler`,
   and `expand_handler` in `__init__`, and forward them to every
   materialized `EditorStack`.
3. `AreaWidget`: construct `AreaLayoutRenderer` with the handlers
   instead of the current fixed `close_handler`. The `AreaWidget`
   already receives `attach_handler` and `detach_handler`; add
   `expand_handler`.
4. `Workspace._wire_area_editors`: connect `add_requested` and
   `close_requested` from the `EditorStack` to the controller.
5. `Workspace`: connect `expand_handler` to a toggle stored in the
   `Area` (e.g., `Area.maximized_editor_id`) that the
   `AreaLayoutRenderer` reads to render only one Editor maximized.

**Tests:**
- `tests/unit/ui/workspace/areas/test_area_widget.py`: tab switch
  updates `Area.active_editor_id`.
- `tests/unit/ui/workspace/test_workspace.py`: attach/detach through
  the Tab Bar reaches the controller.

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

## 4. Open Questions

These must be answered before Delivery 1 begins.

### 4.1 Icons

Confirm that `expand_content`, `close`, `plus` (or `add_module`),
`horizontal_view`, `view_column`, and `grid` are registered in
`src/cranioz/ui/icons/catalog.py` and point to existing SVGs under
`src/cranioz/assets/icons/workspace/areas/` and
`src/cranioz/assets/icons/widgets/`. If any is missing, the delivery
must add the catalog entry and the fallback Unicode mapping.

**Proposed default:** use the existing SVGs (`workspace/areas/` and
`widgets/`). No new SVG is created in this slice.

**Verified 2026-12-01:** the required SVGs exist under
`src/cranioz/assets/icons/workspace/areas/`, but they are not yet
registered in `src/cranioz/ui/icons/catalog.py`. Delivery 2 must add
the catalog entries and Unicode fallbacks.

### 4.2 Editor category for the list dialog

`Editor` has no `category` attribute. Two options:

- **Option A (minimal change):** a local `dict[str, str]` mapping
  `editor_id` to a category name inside `EditorListDialog`.
- **Option B:** add `category: str = "Geral"` to `Editor`.

**Proposed default:** Option A. It keeps the ABC untouched and is
easy to promote to Option B once a second consumer of the category
appears (consistent with ADR-0003 §2.6, "no premature creation").

### 4.3 Expand/collapse ownership

Is the "maximized" state of an Editor:

- **Option A:** presentation state of the `AreaWidget` /
  `AreaLayoutRenderer` (not persisted).
- **Option B:** model state of `Area` (e.g.,
  `Area.maximized_editor_id`), so it is queryable by the controller.

**Proposed default:** Option B. It keeps the state in the model,
which is where `active_editor_id` already lives, and it is easy to
persist later (Phase 5 / ADR-0010) without touching the widget.

### 4.4 Expand/collapse as Tool or as local action

ADR-0003 §2.3 states that icon-based actions inside an Editor are
Tools. The expand/collapse icon lives in the Area-level Tab Bar, not
inside an Editor. The interpretation adopted by this plan is that it
is a **local action of the `EditorStackSwitcher`**, not a Tool.
Confirm.

---

## 5. Validation Baseline

Last recorded baseline (`next_steps.md` §2.2, 2026-12-01, after
Delivery 1):

- 2071 passed, 2 skipped, 0 failed, 0 errors.
- `ruff check` clean.
- `ruff format --check` clean (674 files).
- `mypy src` clean (333 source files).

Each delivery must keep this baseline and record the new baseline in
`next_steps.md` §2.2 after completion, following the procedure in
`next_steps.md` §9.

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
2. Resolve the remaining decisions in §4.2–§4.4 before the deliveries
   that depend on them.
3. [Completed 2026-12-01] Execute Delivery 1.
4. Execute Delivery 2 after implementing the icon catalog entries.
5. Run the full validation suite after each delivery
   (`next_steps.md` §9).
6. Update `next_steps.md` §2.2 with the new baseline and add a line
   under §2.6 referencing this slice's completion.
