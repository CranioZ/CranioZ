# Next Steps

**Document type:** Active execution handoff
**Status:** Active
**Active phase:** Phase 4B - Import & Visualization UI
**Current task:** Slice 4B.3 - Unified Import Dialog (preparation)
**Next task:** Slice 4B.3 - Delivery 4B.3.0 (shared progress surface and TaskManager binding)
**Last updated:** 2026-12-06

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
- The current green full-suite baseline is 2301 passed, 2 skipped, 0 failed,
  with clean `ruff check`, `ruff format --check`, and `mypy src` results.
  Details are recorded in Section 4. Functional product blockers are not
  recorded.
- Professional screens 3-7 and extended Professional widgets remain deferred
  and do not block Phase 4B.

## 3. Immediate Queue

| Order | Work | State | Completion condition |
|---|---|---|---|
| 1 | Start Slice 4B.3, Unified Import Dialog | Next | Its slice plan and contracts are ready for implementation |

### 3.1 Slice 4B.3 preparation

The next roadmap item is the Unified Import Dialog, as defined in
`implementation_plan.md` §8.1. The slice plan must be converted from that scope
and must cover:

- Import categories and sources.
- Dialog request/result contracts.
- Per-category importer boundaries.
- Scene and DomainObjectStore integration.
- `TaskManager` progress, cancellation, and error handling.
- Unit, UI, integration, and regression tests.

The slice must start with the shared progress surface and the `TaskManager`
binding required by import discovery. `ImportObjectsDialog` must not be
implemented before that infrastructure exists (see the dialog architecture
specification §10 and §15).

The slice must preserve all Phase 4A imaging checks. Flow mutation,
WorkflowEngine, PanelRegistry, and layout persistence remain Phase 5 work.

### 3.2 Full validation

Run from the repository root:

```powershell
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
```

The current green baseline is recorded in Section 4. If any check fails:

Fix the relevant source, test, or contract, then rerun the complete
sequence.

Do not describe focused validation or a red run as a green full-suite
baseline.

Record the failure detail and the corrective action in this handoff before
closing the slice or delivery that depends on it.

On success:

Record the date, test counts, skips, and tool results in Section 4.

Update the baseline in implementation_plan.md only if the new evidence
supersedes the current recorded baseline.

4. Validation Evidence
Latest full-suite baseline
2026-12-06, after restoring the validation baseline and closing the
remaining Delivery 4 documentation regressions:

2301 passed.

2 skipped.

0 failed.

12 warnings.

ruff check . clean.

ruff format --check clean; 716 files already formatted.

mypy src clean; 355 source files checked.

This is the current green full-suite baseline and supersedes the
2026-12-02 baseline. The two skips are the known Block 5.5 toolbar
tests in test_tomography_editor_active_view.py. The twelve warnings
are the pre-existing VTK GetData deprecations in
src/cranioz/infrastructure/geometry/io/stl.py.

Previous full-suite attempt (superseded)
2026-12-05, including the Editor visualization refinements, was red:

2298 passed.

3 failed.

2 skipped.

12 warnings.

ruff check . clean.

ruff format --check not clean; 46 files would be reformatted.

mypy src not clean; 1 error.

This run is retained for history only; it is not a baseline. The three
pytest failures (SVG currentColor, top-bar opacity, top-bar opacity
spot check), the 46 formatting deltas, and the __main__.py mypy
error were resolved on 2026-12-06.

Previous green full-suite baseline (superseded)
2026-12-02, before the dialog foundation:

2123 passed.

2 skipped.

0 failed.

ruff check and ruff format --check clean.

mypy src clean.

Latest focused evidence
2026-12-03:

397 tests passed across dialog, widget, theme, Workspace, MainWindow, and
architecture regression coverage.

45 targeted MainWindow and Scene persistence tests passed.

208 integration UI tests passed; 2 were skipped.

Ruff and formatting checks passed for the affected source and tests.

mypy src passed for the affected scope.

These focused results remain evidence for the dialog/editor
implementation, but they are now subsumed by the 2026-12-06 green
full-suite baseline.

5. Open Follow-Ups
Item	State	Owner / reference
Full-suite test, formatting, and typing regressions	Resolved 2026-12-06	Section 4; SVG catalog, theme tokens, src/cranioz/__main__.py
Option B and dialog-path documentation reconciliation	Resolved 2026-12-06	Section 2; editor_tab_bar_slice.md; dialogs.md
Duplicate Scene relationships are currently allowed	Deferred technical follow-up	scene.md section 14
AddObjectToSceneHandler does not validate DomainObjectStore membership	Deferred technical follow-up	scene.md section 7
RemoveObjectFromProjectCommand and handler are absent	Deferred technical follow-up	ADR-0008 section 2.3
test_scene_query_adapter.py remains a stub	Deferred test follow-up	Infrastructure tests
Logs Monitor implementation	Deferred, unscheduled	monitor_logs.md
Phase-level deferrals and their destinations are maintained only in
implementation_plan.md.

6. References
Implementation roadmap

Closed Phase 4B slice — Editor Tab Bar

Dialog architecture

Editor contracts

Workspace contracts

Widget catalog

Testing standard

Appearance architecture

Logs Monitor specification

Accepted ADRs