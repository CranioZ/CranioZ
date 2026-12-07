# Next Steps

**Document type:** Active execution handoff
**Status:** Active
**Active phase:** Phase 4B - Import & Visualization UI
**Current task:** Slice 4B.3.2 - Unified Import Window
**Next task:** Slice 4B.3.3 - Import application service and Mesh vertical slice
**Last updated:** 2026-12-07

## 1. Responsibility

This document contains only the current execution queue, immediate blockers,
recent validation evidence, and handoff notes. It does not define phase scope,
replace ADRs, or retain the full implementation history.

`implementation_plan.md` is authoritative for phase sequence, scope, and
Definition of Done. Architecture contracts remain authoritative in their
respective ADRs and architecture documents.

## 2. Current Snapshot

- Phases 0, 1, 2, 3, and 4A are complete.
- Phase 4B is in progress.
- Workspace/Editor integration, the Editor Tab Bar, maximization, duplicate
  splits, EditorCatalog, selection dialogs, AddEditorDialog, and the Area `+`
  integration are implemented.
- Integrated Editor refinements now include a canonical Scene-connected
  standalone 3D viewport, an Object List with display properties and responsive
  compact/expanded layouts, and double-click expansion of an MPR or 3D view to
  fill the tomography Editor, restoring the previous 2x2 layout on the second
  double-click.
- Delivery 4 is closed. The full-suite baseline was restored and verified on
  2026-12-06, and the Delivery 4 documentation reconciliation is complete.
  `implementation_plan.md`, the active handoff, and
  `editor_tab_bar_slice.md` now agree on the Delivery 4 status, the adopted
  Option B (concrete EditorCatalog), and the dialog path
  (`src/cranioz/ui/dialogs/workspace/`).
- **Slice 4B.3.0 is closed (2026-12-06).** The shared, import-agnostic
  `TaskProgressSurface` and `TaskProgressState` are implemented in
  `src/cranioz/ui/widgets/advanced/task_progress_surface.py`.
- **Slice 4B.3.1 is closed (2026-12-06).** The import contracts, error
  taxonomy, handler protocol, TOML definitions, schema validation, loader,
  registry, and canonical `StoredObject` are implemented.
- **Slice 4B.3.2 is closed (2026-12-07).** The Unified Import Window is
  complete: all UI components (Blocks A, B, C) and the `ImportObjectsDialog`
  itself (Block D) are implemented and validated. The dialog produces an
  immutable `ImportRequest` on acceptance and performs no category-specific
  processing. The translation catalogs (`en` and `pt-BR`
  `import_dialog.json`) were completed (Block E), and the integrated dialog
  tests pass (Block F).
- **Slice 4B.3.2 is closed (2026-12-07).** The Unified Import Window is
  complete: all UI components (Blocks A, B, C) and the `ImportObjectsDialog`
  itself (Block D) are implemented and validated. The dialog produces an
  immutable `ImportRequest` on acceptance and performs no category-specific
  processing. The translation catalogs (`en` and `pt-BR`
  `import_dialog.json`) were completed (Block E), and the integrated dialog
  tests pass (Block F).
- The current green full-suite baseline is **2484 passed, 2 skipped, 0 failed,
  12 warnings**, with clean `ruff check` (2 auto-fixes, 0 remaining), clean
  `ruff format` (758 files left unchanged), and `mypy src` (376 source files)
  results. Details are recorded in Section 4.
- The +8-test delta over the 4B.3.2 (Blocks A–C) baseline is the integrated
  `ImportObjectsDialog` test suite delivered in Block D. The `mypy` source
  count increased from 375 to 376 because of the new
  `import_objects_dialog.py`.

## 3. Immediate Queue

| Order | Work | State | Completion condition |
|---|---|---|---|
| 1 | 4B.3.0 shared progress surface | **Done 2026-12-06** | Non-modal progress surface covers running, cancelling, completed, failed, and cancelled states |
| 2 | 4B.3.1 import contracts, definitions, registry, and StoredObject | **Done 2026-12-06** | Contracts and TOML registry tests pass |
| 3 | 4B.3.2 Unified Import Window (UI components) | **In Progress** | Dialog produces an immutable `ImportRequest` and contains no category-specific processing. |
| 4 | 4B.3.3 STL Mesh vertical slice | Queued | `scans.arches` imports through the shared service into store + Scene |
| 5 | 4B.3.4 DICOM migration | Queued | Existing synthetic-DICOM coverage moves to the shared service |
| 6 | Begin 4B.4 Object Manager operations | Blocked by 4B.3 | Rename, delete, visibility, lock, grouping, copy/paste/duplicate use canonical metadata and Commands |

### 3.1 Slice 4B.3 execution constraints

The next roadmap item is the Unified Import Window, following the contracts
established in Slice 4B.3.1.

- Shared progress surface before the import dialog. **(Delivered in 4B.3.0.)**
- Contracts, definitions, Registry, and canonical object records before any
  handler. **(Delivered in 4B.3.1.)**
- Unified dialog before production wiring. **(In progress in 4B.3.2.)**
- STL/Mesh end-to-end before DICOM migration.
- DICOM migration before additional categories.

`ImportObjectsDialog` must not be implemented before the shared progress
surface exists. That precondition is satisfied (4B.3.0).

**Design Divergence Note:** The `ImportObjectsDialog` UI was adapted to match
the provided visual mockups. Instead of a separate category list and
subcategory panel on the right, the left panel uses an `ImportCategoryTree`
(`QTreeWidget`) that displays both categories and subcategories
hierarchically. The right panel is dedicated to source selection
(`ImportSourcePanel`), while origin selection (`ImportOriginSelector`) sits
below the tree on the left. Previews and "Current Project Items" cards are
deferred to 4B.3.3+ as they require file readers and `SceneQuery`.

### 3.2 Full validation

Run from the repository root:

  powershell
  .venv\Scripts\python.exe -m ruff check .
  .venv\Scripts\python.exe -m ruff format --check
  .venv\Scripts\python.exe -m mypy src
  .venv\Scripts\python.exe -m pytest -q

The current green baseline is recorded in Section 4. If any check fails:

Fix the relevant source, test, or contract, then rerun the complete sequence.

Do not describe focused validation or a red run as a green full-suite baseline.

Record the failure detail and the corrective action in this handoff before
closing the slice or delivery that depends on it.

On success:

Record the date, test counts, skips, and tool results in Section 4.

Update the baseline in `implementation_plan.md` only if the new evidence
supersedes the current recorded baseline.

## 4. Validation Evidence

**Latest full-suite baseline**
2026-12-07, after closing Blocks A, B, and C of Slice 4B.3.2 (UI foundation
for the Unified Import Window):

- 2476 passed.
- 2 skipped.
- 0 failed.
- 12 warnings.
- `ruff check .` clean.
- `ruff format --check` clean; 756 files already formatted.
- `mypy src` clean; 375 source files checked.

This is the current green full-suite baseline and supersedes the 2026-12-06
2412-pass baseline. The delta of +64 tests decomposes as: ~25 new tests for the
4B.3.2 UI components (Blocks A, B, C), and ~39 tests previously masked by
formatting/import-order drift that are now collected cleanly. The two skips
remain the known Block 5.5 toolbar tests. The twelve warnings are the
pre-existing VTK `GetData` deprecations in `stl.py:146`.

**Previous full-suite baseline (superseded)**
2026-12-06, after closing Slice 4B.3.1 (import contracts, definitions,
registry, and canonical `StoredObject`):

- 2412 passed, 2 skipped, 0 failed, 12 warnings.
- `ruff check`, `ruff format --check`, and `mypy src` clean.

## 5. Open Follow-Ups

| Item | State | Owner / reference |
|---|---|---|
| Slice 4B.3.2 (Unified Import Window) | **In Progress** | `ui/dialogs/system/import_objects_dialog.py` (pending Bloco D) |
| Full-suite test, formatting, and typing regressions | Resolved 2026-12-07 | Section 4 |
| Option B and dialog-path documentation reconciliation | Resolved 2026-12-06 | Section 2 |
| Shared progress surface and TaskManager binding | Resolved 2026-12-06 (4B.3.0) | Section 2 |
| Import contracts, definitions, registry, and `StoredObject` | Resolved 2026-12-06 (4B.3.1) | Section 2 |
| Domain→application dependency boundary enforced in test | Resolved 2026-12-06 (4B.3.1) | Section 2 |
| Duplicate Scene relationships are currently allowed | Deferred technical follow-up | `scene.md` section 14 |
| AddObjectToSceneHandler does not validate store membership | Deferred technical follow-up | `scene.md` section 7 |
| RemoveObjectFromProjectCommand and handler are absent | Deferred technical follow-up | ADR-0008 section 2.3 |
| Existing DICOM and debug-STL import paths bypass the unified workflow | Planned for 4B.3.3 and 4B.3.4 | `import_objects_slice.md` sections 2 and 4 |
| Object List import signal has no production receiver | Planned for 4B.3.3 | `ObjectListEditor` integration |
| Object payload and metadata persistence is incomplete | Deferred to Phase 8 | `implementation_plan.md` sections 8 and 12 |
| Views do not honor Scene transforms or per-object visibility | Deferred to 4B.3.4 / 4B.4 | `import_objects_slice.md` section 4 |
| SceneBridge/VTKSceneRenderer remains a placeholder path | Deferred architectural consolidation | `scene.md` section 51 |
| `test_scene_query_adapter.py` remains a stub | Deferred test follow-up | Infrastructure tests |
| Logs Monitor implementation | Deferred, unscheduled | `monitor_logs.md` |

Phase-level deferrals and their destinations are maintained only in
`implementation_plan.md`.

## 6. References

- `implementation_plan.md`
- `import_objects_slice.md`
- `docs/architecture/import_objets/import_objects.md`
- `docs/architecture/dialogs/dialogs.md`
- `docs/architecture/scene/scene.md`
- `docs/architecture/objects/objects.md`
- `docs/architecture/objects/datatypes.md`
- `docs/architecture/commands/commands.md`
- `docs/development/planning/editor_tab_bar_slice.md`
- Accepted ADRs