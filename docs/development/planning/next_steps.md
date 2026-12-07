# Next Steps

**Document type:** Active execution handoff
**Status:** Active
**Active phase:** Phase 4B - Import & Visualization UI
**Current task:** Slice 4B.3.3 - Import application service and Mesh vertical slice (backend complete; UI integration pending)
**Next task:** Slice 4B.3.4 - DICOM migration and volumetric views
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
- Integrated Editor refinements include a canonical Scene-connected standalone
  3D viewport, an Object List with display properties and responsive
  compact/expanded layouts, and double-click expansion of an MPR or 3D view.
- Delivery 4 is closed (2026-12-06).
- **Slice 4B.3.0 is closed (2026-12-06).** `TaskProgressSurface` and
  `TaskProgressState` in `ui/widgets/advanced/task_progress_surface.py`.
- **Slice 4B.3.1 is closed (2026-12-06).** Import contracts, error taxonomy,
  handler protocol, TOML definitions, schema, loader, registry, and canonical
  `StoredObject`.
- **Slice 4B.3.2 is closed (2026-12-07).** Unified Import Window (Blocks A–F),
  including `ImportObjectsDialog`, translations, and integrated tests.
- **Slice 4B.3.3 backend is complete and green (2026-12-07).** Delivered and
  validated:
  - `ImportApplicationService` and its worker Task in
    `application/importing/service.py`.
  - The shared `scans.mesh` handler in
    `application/importing/handlers/mesh.py`.
  - `scans.toml` corrected to `enabled = true` and `handler = "scans.mesh"`
    (previously `enabled = false` and `handler = "stl_mesh"`).
  - Unit tests for the service and the Mesh handler.
  - Deterministic pipeline and atomicity integration tests.
  - `tests/architecture/test_tokens_{present,used}.py` path corrected from
    `test_service.py` to `service.py`.
- **Slice 4B.3.3 UI integration is NOT delivered.** Still pending within the
  slice:
  - `+` in `ObjectListEditor` → opens `ImportObjectsDialog` → submits to
    `ImportApplicationService` → reports progress via `TaskProgressSurface`.
  - Object List presentation from canonical `StoredObject` records.
  - 3D Viewport reconciliation after Mesh import.
  - Async pipeline test with `QtTaskManager`.
  - `scans.mesh` registration in the import bootstrap
    (`application/services/container.py`).
- **Current green full-suite baseline: 2494 passed, 2 skipped, 0 failed,
  15 warnings.** `ruff check` clean, `ruff format --check` clean, `mypy src`
  clean (378 source files). Details in Section 4.

## 3. Immediate Queue

| Order | Work | State | Completion condition |
|---|---|---|---|
| 1 | 4B.3.0 shared progress surface | **Done 2026-12-06** | — |
| 2 | 4B.3.1 contracts, definitions, registry, `StoredObject` | **Done 2026-12-06** | — |
| 3 | 4B.3.2 Unified Import Window | **Done 2026-12-07** | — |
| 4 | 4B.3.3 backend: service, Mesh handler, `scans.toml`, unit + integration tests | **Done 2026-12-07** | Green in the full suite |
| 5 | 4B.3.3 UI integration (`+` → dialog → service; Object List from `StoredObject`; 3D Viewport reconciliation) | **In Progress** | Wired and tested; full suite green |
| 6 | 4B.3.3 async pipeline test (`QtTaskManager`) | **In Progress** | Test passes |
| 7 | 4B.3.3 bootstrap registration of `scans.mesh` | **In Progress** | Handler registered; production path resolves |
| 8 | 4B.3.4 DICOM migration | Queued | Existing synthetic-DICOM coverage moves to the shared service |
| 9 | Begin 4B.4 Object Manager operations | Blocked by 4B.3 | Rename, delete, visibility, lock, grouping, copy/paste/duplicate use canonical metadata and Commands |

### 3.1 Slice 4B.3 execution constraints

- Shared progress surface before the import dialog. **(Delivered 4B.3.0.)**
- Contracts, definitions, Registry, canonical object records. **(Delivered 4B.3.1.)**
- Unified dialog before production wiring. **(Delivered 4B.3.2.)**
- STL/Mesh end-to-end before DICOM migration. **(Backend delivered in 4B.3.3;
  UI integration in progress.)**
- DICOM migration before additional categories.

**Provisional decisions recorded during 4B.3.3:**

- `ImportContext` has no `scene_id`; `ImportApplicationService` captures
  `scene_id` at construction (single-Scene assumption, `import_objects.md`
  §20).
- The command dispatcher is the `CommandDispatcher` protocol
  (`application/commands/dispatcher.py`). Unit tests inject a recording
  dispatcher; integration tests inject a `_CallableDispatcher` that wraps
  `ImportObjectHandler.handle`. Migrating to the real `CommandExecutor` is
  queued once the `CommandBus`/`CommandStack`/`EventBus`/`TransactionManager`
  construction signatures are confirmed.
- The `scans.mesh` handler declares `unit_scale=1.0` and
  `CoordinateFrame.identity()` (RAS), because STL carries neither units nor a
  frame (`import_objects.md` §10; `stl.py` docstring).
- `default_tags` merge deferred: `ImportSubcategoryDefinition` does not expose
  them (`import_objects.md` §5.10).
- A missing source file is classified as `ImportSourceError`; a malformed
  existing STL is `ImportGeometryError` (`import_objects.md` §12.4).

### 3.2 Full validation

Run from the repository root:

```powershell
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
```

The current green baseline is recorded in Section 4. If any check fails:

Fix the relevant source, test, or contract, then rerun the complete sequence.

Do not describe focused validation or a red run as a green full-suite baseline.
Do not run ruff check --fix or a write-mode ruff format on the first pass;
apply fixes in a separate commit and review git diff.

On success:

Record the date, test counts, skips, and tool results in Section 4.
Update the baseline in implementation_plan.md only if the new evidence
supersedes the current recorded baseline.
4. Validation Evidence

Latest full-suite baseline (2026-12-07, after 4B.3.3 backend):

    2494 passed, 2 skipped, 0 failed, 15 warnings.

    ruff check . clean.

    ruff format --check clean.

    mypy src clean; 378 source files checked.

    tests/architecture/: 87 passed.

The 15 warnings are the pre-existing VTK GetData deprecations in
stl.py:146 and their occurrences in the STL-related tests. No new warnings
were introduced by 4B.3.3.

This baseline supersedes the 2026-12-07 2484-pass baseline recorded after
4B.3.2. The delta of +10 tests is: 5 unit tests for
ImportApplicationService, 3 unit tests for MeshImportHandler, 1
deterministic pipeline integration test, 1 atomicity integration test, plus
the 8 previously failing test_tokens_* tests now passing. (Net delta of +10
= +18 new passing tests − 8 previously failing; the 5 fixture errors in
test_service.py were resolved by moving the file to
tests/unit/application/importing/ and supplying the local conftest.py.)

Superseded baselines:

    2026-12-07 (after 4B.3.2): 2484 passed, 2 skipped, 0 failed, 12 warnings.

    2026-12-06 (after 4B.3.1): 2412 passed, 2 skipped, 0 failed, 12 warnings.

Red run recorded (2026-12-07, during 4B.3.3, before fixes):
9 failed, 2480–2486 passed, 2 skipped, 5 errors. Causes and corrections:

    2 mypy errors in service.py (untyped parameters) → annotated
    progress, cancel_token, definition.

    5 errors: test_service.py in the wrong directory, so fake_registry and
    noop_task_manager were not visible → moved to
    tests/unit/application/importing/ and supplied the local conftest.py.

    1 failure: test_mesh_handler_rejects_missing_source expected
    ImportSourceError, got ImportGeometryError → handler now checks
    is_file() before read_stl.

    1 failure: test_mesh_pipeline.py expected a committed result → the service
    now calls CommandDispatcher.dispatch(...); test injects a
    _CallableDispatcher.

    8 failures: test_tokens_present.py / test_tokens_used.py read
    src/cranioz/ui/theme/test_service.py, which never existed → path corrected
    to src/cranioz/ui/theme/service.py.

5. Open Follow-Ups
Item	State	Owner / reference
4B.3.3 UI integration (+ → dialog → service; Object List from StoredObject; 3D Viewport reconciliation)	In Progress	editors/builtin/object_list/editor.py, widget.py, editors/builtin/viewport_3d/editor.py, ui/widgets/advanced/task_progress_surface.py
4B.3.3 async pipeline test (QtTaskManager)	In Progress	tests/integration/importing/test_mesh_pipeline_async.py
Register scans.mesh in the import bootstrap	In Progress	application/services/container.py
Integration tests use _CallableDispatcher instead of the real CommandExecutor	Queued	tests/integration/importing/
Definition model does not expose default_tags	Deferred to 4B.3.5+	import_objects.md §5.10; definitions/model.py
Duplicate Scene relationships are currently allowed	Deferred technical follow-up	scene.md §14
AddObjectToSceneHandler does not validate store membership	Deferred technical follow-up	scene.md §7
RemoveObjectFromProjectCommand and handler are absent	Deferred technical follow-up	ADR-0008 §2.3
Existing DICOM and debug-STL import paths bypass the unified workflow	Planned 4B.3.4	import_objects.md §18
Object payload and metadata persistence is incomplete	Deferred to Phase 8	implementation_plan.md §8, §12
Views do not honor Scene transforms or per-object visibility	Deferred to 4B.3.4 / 4B.4	import_objects.md §11
SceneBridge/VTKSceneRenderer remains a placeholder path	Deferred architectural consolidation	scene.md §51
test_scene_query_adapter.py remains a stub	Deferred test follow-up	Infrastructure tests
Logs Monitor implementation	Deferred, unscheduled	monitor_logs.md
dialogs.md §15 lists ImportObjectsDialog as "Planned"	Resolved 2026-12-07	docs/architecture/dialogs/dialogs.md
Handoff reference to import_objects_slice.md	Resolved 2026-12-07 (now docs/development/planning/import_objects.md)	Section 6
Option B and dialog-path documentation reconciliation	Resolved 2026-12-06	Section 2
Shared progress surface and TaskManager binding	Resolved 2026-12-06 (4B.3.0)	Section 2
Import contracts, definitions, registry, StoredObject	Resolved 2026-12-06 (4B.3.1)	Section 2
Unified Import Window	Resolved 2026-12-07 (4B.3.2)	Section 2
test_tokens_present.py / test_tokens_used.py hardcoded path	Resolved 2026-12-07	tests/architecture/

Phase-level deferrals and their destinations are maintained only in
implementation_plan.md.
6. References

    implementation_plan.md

    docs/development/planning/import_objects.md (Slice 4B.3 plan)

    docs/architecture/import_objets/import_objects.md

    docs/architecture/dialogs/dialogs.md

    docs/architecture/scene/scene.md

    docs/architecture/objects/objects.md

    docs/architecture/objects/datatypes.md

    docs/architecture/commands/commands.md

    docs/architecture/imaging/medical-imaging-infrastructure.md

    docs/development/planning/editor_tab_bar_slice.md

    ADR-0007 (Commands and Transactions)

    ADR-0008 (Scene and DomainObjectStore)

    ADR-0011 (Threading and Task Execution)

    ADR-0016 (Project Catalog Synchronization)

7. Handoff Notes

    The baseline is green (2494 passed, 2 skipped, 0 failed, 15 warnings).
    The red run from earlier on 2026-12-07 is fully resolved; its causes and
    corrections are recorded in Section 4.

    4B.3.3 cannot be marked closed until the UI integration and the async
    pipeline test are delivered. The backend is complete and validated; the
    remaining work is the production wiring and its tests.

    Required inputs for the next turn:

        src/cranioz/editors/builtin/object_list/editor.py

        src/cranioz/editors/builtin/object_list/widget.py

        src/cranioz/editors/builtin/viewport_3d/editor.py

        src/cranioz/ui/widgets/advanced/task_progress_surface.py

        src/cranioz/infrastructure/tasks/qt_task_manager.py

        src/cranioz/application/services/container.py

        src/cranioz/application/commands/dispatcher.py

    scans.toml must stay enabled = true and handler = "scans.mesh"; this
    is a prerequisite for the registry to expose scans.arches.

    Do not start 4B.3.4 (DICOM migration) until 4B.3.3 is fully green,
    including the async pipeline test and the UI integration.

    Do not run ruff check --fix or write-mode ruff format as part of
    validation. The earlier incident that deleted
    src/cranioz/ui/theme/test_service.py from the reading path is now
    understood: the file never existed; the architecture tests had a wrong
    hardcoded path. Record any future auto-fix as a separate commit with a
    reviewed git diff.