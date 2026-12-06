# Next Steps

**Document type:** Active execution handoff
**Status:** Active
**Active phase:** Phase 4B - Import & Visualization UI
**Current task:** Slice 4B.3.1 - Import contracts, definitions, registry, and StoredObject
**Next task:** Slice 4B.3.2 - Unified Import Window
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
- **Slice 4B.3.0 is closed (2026-12-06).** The shared, import-agnostic
  `TaskProgressSurface` and `TaskProgressState` are implemented in
  `src/cranioz/ui/widgets/advanced/task_progress_surface.py`, re-exported
  from `src/cranioz/ui/widgets/advanced/__init__.py`, and covered by
  `tests/unit/ui/widgets/advanced/test_task_progress_surface.py` (24 tests).
  The surface is a non-modal top-level `QWidget` with `WA_DeleteOnClose`,
  owns no colors or opacities (appearance comes from the theme), routes
  every user-facing string through `self.tr(...)`, and reuses the existing
  `ProgressBar` internally. `bind(handle)` only stores the handle so that
  a user click on *Cancel* can call `handle.cancel()`; the `on_progress`,
  `on_result`, `on_error`, and `on_cancel` methods are the public entry
  points through which the caller forwards `TaskManager` callbacks. The
  widget deliberately does not dispatch tasks and is not import-specific.
- Slice 4B.3 scope has been revised after reconciling the Unified Import
  Window specification with the current implementation. The first operational
  import is `scans.arches` using STL/Mesh, followed by migration of the
  existing DICOM path to `volume.dicom`. VTI and additional categories are
  deferred.
- The current import paths remain transitional: DICOM is handled directly by
  `MainWindow`, STL is a debug command outside the Command System, and the
  Object List import button emits a signal with no production receiver.
- The current green full-suite baseline is **2344 passed, 2 skipped, 0 failed,
  12 warnings**, with clean `ruff check`, `ruff format --check` (721 files
  already formatted), and `mypy src` (357 source files) results. Details are
  recorded in Section 4. Functional product blockers are not recorded.
- Running `ruff format` across the repository during Slice 4B.3.0 also
  reformatted Python code examples inside
  `docs/architecture/import_objets/import_objects.md` and
  `docs/development/planning/import_objects_slice.md` (indentation of
  ` ```python ` blocks only; semantics unchanged). The formatting drift
  that had accumulated since the 2026-12-06 2301-pass baseline
  (`main_window.py` E501, `menus/presentation.py`,
  `object_list/widget.py`, `test_object_list_editor.py`) was cleared by
  the same pass.
- Professional screens 3-7 and extended Professional widgets remain deferred
  and do not block Phase 4B.

## 3. Immediate Queue

| Order | Work | State | Completion condition |
|---|---|---|---|
| 1 | 4B.3.0 shared progress surface and TaskManager binding | **Done 2026-12-06** | Non-modal progress surface covers running, cancelling, completed, failed, and cancelled states |
| 2 | 4B.3.1 import contracts, definitions, registry, and StoredObject | **Next** | Contracts and TOML registry tests pass; StoredObject carries display name, classification, and provenance without changing `get()` |
| 3 | 4B.3.2 Unified Import Window | Queued | Dialog produces an immutable `ImportRequest` and contains no category-specific processing |
| 4 | 4B.3.3 STL Mesh vertical slice | Queued | `scans.arches` imports through the shared service into store + Scene; Object List and 3D Viewport show the object; store/Scene atomicity and cancellation are tested |
| 5 | 4B.3.4 DICOM migration | Queued | Existing synthetic-DICOM coverage moves to the shared service; MPR and 3D views show the imported Volume |
| 6 | Begin 4B.4 Object Manager operations | Blocked by 4B.3 | Rename, delete, visibility, lock, grouping, copy/paste/duplicate use canonical metadata and Commands |

### 3.1 Slice 4B.3 execution constraints

The next roadmap item is the import contracts, definitions, registry, and
canonical `StoredObject` record defined in Slice 4B.3.1 of
`import_objects_slice.md`. Execution must preserve this sequence:

- Shared progress surface before the import dialog. **(Delivered in 4B.3.0.)**
- Contracts, definitions, Registry, and canonical object records before any
  handler.
- Unified dialog before production wiring.
- STL/Mesh end-to-end before DICOM migration.
- DICOM migration before additional categories.

`ImportObjectsDialog` must not be implemented before the shared progress
surface exists. That precondition is now satisfied. The dialog returns an
immutable request; the Import Application Service performs validation,
preparation through `TaskManager`, and a short GUI-thread commit through
the Command System.

The first operational definition must advertise only implemented formats. The
initial Mesh path may advertise STL only; OBJ and PLY remain unavailable until
readers and tests exist. VTI is not part of Slice 4B.3.

Object classification must come from the selected category/subcategory, not
from file extension or `isinstance(payload, Mesh|Volume)`. The Object List must
consume a canonical read record rather than inspect arbitrary payload
attributes.

The commit must cover DomainObjectStore and Scene as one logical operation.
Preparation failures and pre-commit cancellation leave both unchanged; a
failed Scene addition must compensate the store insertion. Imported objects
must trigger deterministic Editor, Object Manager, and View refresh after
commit.

Project-wide serialization of object payloads, classification, provenance,
and source assets is not delivered by 4B.3. The slice must document that
imports survive only for the active session until Phase 8 persistence work is
implemented.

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
2026-12-06, after closing Slice 4B.3.0 (shared progress surface and
TaskManager binding):

2344 passed.

2 skipped.

0 failed.

12 warnings.

ruff check . clean.

ruff format --check clean; 721 files already formatted.

mypy src clean; 357 source files checked.

This is the current green full-suite baseline and supersedes the
2026-12-06 2301-pass baseline. The delta of +43 tests includes the
24 new tests in test_task_progress_surface.py (fixture calls
widget.show() so visibility assertions are meaningful, which
unlocked additional interaction coverage) plus additional tests
previously masked by import-order and formatting drift. The two skips
remain the known Block 5.5 toolbar tests in
tests/integration/ui/editors/test_tomography_editor_active_view.py.
The twelve warnings are the pre-existing VTK GetData deprecations in
src/cranioz/infrastructure/geometry/io/stl.py.

The same ruff format pass also reformatted Python code examples
inside docs/architecture/import_objets/import_objects.md and
docs/development/planning/import_objects_slice.md (indentation of
```python blocks only; semantics unchanged) and cleared the
pre-existing formatting/E501 drift in main_window.py,
menus/presentation.py, object_list/widget.py, and
test_object_list_editor.py.

Previous full-suite baseline (superseded)
2026-12-06, after restoring the validation baseline and closing the
remaining Delivery 4 documentation regressions:

2301 passed.

2 skipped.

0 failed.

12 warnings.

ruff check . clean.

ruff format --check clean; 716 files already formatted.

mypy src clean; 355 source files checked.

This run is retained for history only; it is not the current baseline.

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
Shared progress surface and TaskManager binding	Resolved 2026-12-06 (Slice 4B.3.0)	Section 2; task_progress_surface.py; test_task_progress_surface.py
Duplicate Scene relationships are currently allowed	Deferred technical follow-up	scene.md section 14
AddObjectToSceneHandler does not validate DomainObjectStore membership	Deferred technical follow-up	scene.md section 7
RemoveObjectFromProjectCommand and handler are absent	Deferred technical follow-up	ADR-0008 section 2.3
Existing DICOM and debug-STL import paths bypass the unified workflow	Planned for 4B.3.3 and 4B.3.4	import_objects_slice.md sections 2 and 4
Object List import signal has no production receiver	Planned for 4B.3.3	ObjectListEditor integration
Object classification, display name, and provenance are not canonical	Planned for 4B.3.1	StoredObject contract
Object payload and metadata persistence is incomplete	Deferred to Phase 8	implementation_plan.md sections 8 and 12
Views do not honor Scene transforms or per-object visibility	Deferred to 4B.3.4 / 4B.4	import_objects_slice.md section 4
SceneBridge/VTKSceneRenderer remains a placeholder path	Deferred architectural consolidation	scene.md section 51; import_objects_slice.md
test_scene_query_adapter.py remains a stub	Deferred test follow-up	Infrastructure tests
Logs Monitor implementation	Deferred, unscheduled	monitor_logs.md
Phase-level deferrals and their destinations are maintained only in
implementation_plan.md.

6. References
implementation_plan.md

import_objects_slice.md

docs/architecture/import_objets/import_objects.md

docs/architecture/dialogs/dialogs.md

docs/architecture/scene/scene.md

docs/architecture/objects/objects.md

docs/architecture/objects/datatypes.md

docs/architecture/commands/commands.md

docs/development/planning/editor_tab_bar_slice.md

Accepted ADRs