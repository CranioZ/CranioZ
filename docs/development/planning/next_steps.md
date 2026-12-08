# Next Steps

**Document type:** Active execution handoff
**Status:** Active
**Active phase:** Phase 4B - Import & Visualization UI
**Current task:** Slice 4B.3.3 - Import application service and Mesh vertical slice (closed)
**Next task:** Slice 4B.3.4 - DICOM migration to the shared import service
**Last updated:** 2026-12-08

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
- **Slice 4B.3.3 is closed (2026-12-08).** Delivered and validated:
  - `ImportApplicationService` and its worker Task in
    `application/importing/service.py`.
  - The shared `scans.mesh` handler in
    `application/importing/handlers/mesh.py`.
  - `scans.toml` corrected to `enabled = true` and `handler = "scans.mesh"`.
  - Unit tests for the service and the Mesh handler.
  - Deterministic pipeline and atomicity integration tests.
  - `tests/architecture/test_tokens_{present,used}.py` path corrected from
    `test_service.py` to `service.py`.
  - Async pipeline test (`tests/integration/importing/test_mesh_pipeline_async.py`)
    driven by the production `QtTaskManager` with `_CallableDispatcher` and the
    real `CommandExecutor`.
  - Bootstrap registration of `scans.mesh` in `__main__.py` and the per-project
    `ImportApplicationService` in `MainWindow`.
  - **Application-level port:** `ImportServicePort` in
    `application/importing/contracts.py`; `EditorContext` now carries
    `import_service` and the application-level `project_id`.
  - **Workspace injection:** `Workspace.__init__` accepts `import_registry` and
    `import_service`; `load_spec` and `_editor_context_for` inject them into every
    `EditorContext`, converting the domain `ProjectId` to the application
    `ProjectId` at the boundary.
  - **`MainWindow` reordering:** the per-project `ImportApplicationService` is
    built before the `Workspace` and cleared on rollback; the service is
    discarded with the project.
  - **Object Manager `+` integration:** `ObjectListEditor` opens
    `ImportObjectsDialog`, submits the resulting `ImportRequest` through
    `import_service.submit(...)`, reports progress via `TaskProgressSurface`, and
    refreshes the Object List on completion. `ObjectListEditor.import_completed`
    is connected by `Workspace._wire_area_editors` to
    `Workspace.refresh_scene_editors`, so every Scene-driven Editor reconciles
    after an import.
  - **Object List from canonical records:** `ObjectListWidget._collect_rows`
    reads `DomainObjectStore.get_record(...)` and uses
    `StoredObject.display_name` and `StoredObject.classification`, with a
    payload-introspection fallback for legacy objects whose `display_name`
    equals the `object_id`.
  - **3D Viewport reconciliation:** `Viewport3DEditor.refresh_scene` and
    `TomographyEditor.refresh_scene` reconcile the committed Mesh via
    `Viewport3DView.set_meshes`; no changes were needed in the Views.
- **Current green full-suite baseline: 2519 passed, 2 skipped, 0 failed,
  17 warnings.** `ruff check` clean, `ruff format --check` clean, `mypy src`
  clean (378 source files). Details in Section 4.

## 3. Immediate Queue

| Order | Work | State | Completion condition |
|---|---|---|---|
| 1 | 4B.3.0 shared progress surface | **Done 2026-12-06** | — |
| 2 | 4B.3.1 contracts, definitions, registry, `StoredObject` | **Done 2026-12-06** | — |
| 3 | 4B.3.2 Unified Import Window | **Done 2026-12-07** | — |
| 4 | 4B.3.3 backend: service, Mesh handler, `scans.toml`, unit + integration tests | **Done 2026-12-07** | Green in the full suite |
| 5 | 4B.3.3 async pipeline test (`QtTaskManager`) | **Done 2026-12-07** | `test_mesh_pipeline_async.py` passes |
| 6 | 4B.3.3 bootstrap registration of `scans.mesh` | **Done 2026-12-07** | Registry and per-project service wired in `__main__.py` + `main_window.py` |
| 7 | 4B.3.3 UI integration (`+` → dialog → service; Object List from `StoredObject`; 3D Viewport reconciliation) | **Done 2026-12-08** | Wired and tested; full suite green |
| 8 | 4B.3.4 DICOM migration | **Next** | Existing synthetic-DICOM coverage moves to the shared service |
| 9 | Begin 4B.4 Object Manager operations | Blocked by 4B.3.4 | Rename, delete, visibility, lock, grouping, copy/paste/duplicate use canonical metadata and Commands |

### 3.1 Slice 4B.3 execution constraints

- Shared progress surface before the import dialog. **(Delivered 4B.3.0.)**
- Contracts, definitions, Registry, canonical object records. **(Delivered 4B.3.1.)**
- Unified dialog before production wiring. **(Delivered 4B.3.2.)**
- STL/Mesh end-to-end before DICOM migration. **(Delivered 4B.3.3.)**
- DICOM migration before additional categories.

**Provisional decisions recorded during 4B.3.3 (still in force):**

- `ImportContext` has no `scene_id`; `ImportApplicationService` captures
  `scene_id` at construction (single-Scene assumption, `import_objects.md`
  §20). `MainWindow` constructs the service per opened project from
  `scene_provider.get_scene().scene_id`.
- The command dispatcher is the `CommandDispatcher` protocol
  (`application/commands/dispatcher.py`).
- The `scans.mesh` handler declares `unit_scale=1.0` and
  `CoordinateFrame.identity()` (RAS), because STL carries neither units nor a
  frame.
- `default_tags` merge deferred: `ImportSubcategoryDefinition` does not expose
  them (`import_objects.md` §5.10).
- A missing source file is classified as `ImportSourceError`; a malformed
  existing STL is `ImportGeometryError`.
- `application/services/container.py` remains a `ServiceContainer` protocol
  with `EmptyServiceContainer`; the production graph is assembled in
  `__main__.py` and `MainWindow`. The full `ServiceContainer` is deferred per
  `modules.md` v10 §6.2.
- Editors added after the initial layout build via `AddEditorDialog` are not
  connected to `import_completed` (only those present at `load_spec` time are).
  Deferred to Slice 4B.4.
- `ImportResult` represents one imported object, not a collection. The
  multi-object contract from `import_objects.md` §8.5 is deferred until a
  second handler needs it.
- The `ImportObjectsDialog` still requires `project_id` explicitly; the
  EditorContext now provides the application-level `ProjectId`, so the dialog
  is constructible from the Object Manager without touching the domain
  `ProjectId`.

### 3.2 Full validation

Run from the repository root:

.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q

The current green baseline is recorded in Section 4. If any check fails:

Fix the relevant source, test, or contract, then rerun the complete sequence.

Do not describe focused validation or a red run as a green full-suite baseline.
Do not run ruff check --fix or a write-mode ruff format on the first pass;
apply fixes in a separate commit and review git diff.

On success:

Record the date, test counts, skips, and tool results in Section 4.
Update the baseline in implementation_plan.md only if the new evidence
supersedes the current recorded baseline.

## 4. Validation Evidence

Latest full-suite baseline (2026-12-08, after 4B.3.3 UI integration):

    2519 passed, 2 skipped, 0 failed, 17 warnings.

    ruff check . clean.

    ruff format --check clean.

    mypy src clean; 378 source files checked.

    tests/architecture/: 87 passed.

The 17 warnings are the pre-existing VTK GetData deprecations in
stl.py:146. No new categories of warnings were introduced.

This baseline supersedes the 2504-pass baseline recorded after the
4B.3.3 bootstrap. The delta of +15 is:

    +6 ObjectListEditor import-flow unit tests
       (tests/unit/editors/object_list/test_object_list_editor_import.py)
    +3 ObjectListWidget canonical-row unit tests
       (tests/unit/editors/object_list/test_object_list_widget_rows.py)
    +1 Object Manager + 3D Viewport reconciliation integration test
       (tests/integration/ui/workspace/test_object_list_import_reconciliation.py)
    +5 additional tests captured in the 4B.3.3b coverage sweep (the full
       run reports 2519; the exact split between new tests and existing
       parametrizations is recorded by the suite, not by this document).

Superseded baselines:

    2026-12-07 (after 4B.3.3 bootstrap): 2504 passed, 2 skipped, 0 failed,
        17 warnings.

    2026-12-07 (after 4B.3.3 backend): 2494 passed, 2 skipped, 0 failed,
        15 warnings.

    2026-12-07 (after 4B.3.2): 2484 passed, 2 skipped, 0 failed, 12 warnings.

    2026-12-06 (after 4B.3.1): 2412 passed, 2 skipped, 0 failed, 12 warnings.

Red runs recorded during 4B.3.3 (all resolved):

- 2 mypy errors in service.py (untyped parameters) → annotated.
- 5 errors: test_service.py in the wrong directory → moved to
  tests/unit/application/importing/ with a local conftest.py.
- 1 failure: test_mesh_handler_rejects_missing_source expected
  ImportSourceError, got ImportGeometryError → handler now checks
  is_file() before read_stl.
- 1 failure: test_mesh_pipeline.py expected a committed result → the service
  now calls CommandDispatcher.dispatch(...); test injects a
  _CallableDispatcher.
- 8 failures: test_tokens_present.py / test_tokens_used.py read
  src/cranioz/ui/theme/test_service.py, which never existed → path corrected
  to src/cranioz/ui/theme/service.py.

## 5. Open Follow-Ups

| Item | State | Owner / reference |
|---|---|---|
| 4B.3.3 UI integration (`+` → dialog → service; Object List from `StoredObject`; 3D Viewport reconciliation) | **Resolved 2026-12-08** | editors/builtin/object_list/editor.py, widget.py, editors/builtin/viewport_3d/editor.py, ui/widgets/advanced/task_progress_surface.py |
| 4B.3.3 async pipeline test (`QtTaskManager`) | **Resolved 2026-12-07** | tests/integration/importing/test_mesh_pipeline_async.py |
| Register `scans.mesh` in the import bootstrap | **Resolved 2026-12-07** | __main__.py + MainWindow |
| `scans.toml` enabled/handler mismatch | **Resolved 2026-12-07** | guarded by tests/unit/application/importing/test_definitions_categories.py |
| `volume.toml` handler id is `dicom_volume`, not `volume.dicom` | Deferred to 4B.3.4 | src/cranioz/application/importing/definitions/categories/volume.toml |
| `meshes.toml` diverges from the canonical catalog (`generic_mesh`/`stl_mesh` vs. `objects_3d`/`meshes.mesh`) | Deferred to 4B.3.5+ | import_objects.md Appendix A.1 |
| Definition model does not expose `default_tags` | Deferred to 4B.3.5+ | import_objects.md §5.10; definitions/model.py |
| `ImportResult` represents one object, not a collection | Deferred until a second handler needs it | import_objects.md §8.5 |
| Editors added after `load_spec` are not connected to `import_completed` | Deferred to 4B.4 | Workspace._wire_area_editors, _request_editor_for_area |
| `TaskProgressSurface` is a top-level widget; the Object Manager shows it as a floating surface | Deferred to 4B.4 (overlay integration) | ui/widgets/advanced/task_progress_surface.py |
| Display properties (color, opacity, tags, visibility) still come from payload introspection | Deferred to 4B.4 | ObjectListWidget._display_properties |
| Duplicate Scene relationships are currently allowed | Deferred technical follow-up | scene.md §14 |
| `AddObjectToSceneHandler` does not validate store membership | Deferred technical follow-up | scene.md §7 |
| `RemoveObjectFromProjectCommand` and handler are absent | Deferred technical follow-up | ADR-0008 §2.3 |
| Existing DICOM and debug-STL import paths bypass the unified workflow | Planned 4B.3.4 | import_objects.md §18 |
| Object payload and metadata persistence is incomplete | Deferred to Phase 8 | implementation_plan.md §8, §12 |
| Views do not honor Scene transforms or per-object visibility | Deferred to 4B.3.4 / 4B.4 | import_objects.md §11 |
| `SceneBridge`/`VTKSceneRenderer` remains a placeholder path | Deferred architectural consolidation | scene.md §51 |
| `test_scene_query_adapter.py` remains a stub | Deferred test follow-up | Infrastructure tests |
| Logs Monitor implementation | Deferred, unscheduled | monitor_logs.md |
| `dialogs.md` §15 lists `ImportObjectsDialog` as "Planned" | Resolved 2026-12-07 | docs/architecture/dialogs/dialogs.md |
| Handoff reference to `import_objects_slice.md` | Resolved 2026-12-07 (now docs/development/planning/import_objects.md) | Section 6 |
| Option B and dialog-path documentation reconciliation | Resolved 2026-12-06 | Section 2 |
| Shared progress surface and TaskManager binding | Resolved 2026-12-06 (4B.3.0) | Section 2 |
| Import contracts, definitions, registry, `StoredObject` | Resolved 2026-12-06 (4B.3.1) | Section 2 |
| Unified Import Window | Resolved 2026-12-07 (4B.3.2) | Section 2 |
| `test_tokens_present.py` / `test_tokens_used.py` hardcoded path | Resolved 2026-12-07 | tests/architecture/ |

Phase-level deferrals and their destinations are maintained only in
`implementation_plan.md`.

## 6. References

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

## 7. Handoff Notes

    The baseline is green (2519 passed, 2 skipped, 0 failed, 17 warnings).
    Slice 4B.3.3 is closed. The backend, async pipeline, bootstrap, and UI
    integration are delivered and validated. The red runs recorded during
    4B.3.3 are fully resolved.

    Slice 4B.3.4 (DICOM migration) is the next task. It must:
    - Migrate the existing Volume → DICOM path to the shared
      ImportApplicationService and ImportRequest contracts.
    - Correct `volume.toml` (`handler = "volume.dicom"`, `enabled = true`).
    - Remove the legacy `ImportDicomSeriesCommand` path from `MainWindow`.
    - Rewrite `tests/integration/scene/test_import_dicom.py` against the
      shared service.
    - Add MPR and 3D reconciliation coverage for Volume imports (the
      TomographyEditor `_volume_applied` flag currently prevents a second
      volume from being applied; reload_volume resets it, and the 4B.3.4
      path must either reuse that hook or replace it).

    Required inputs for the next turn (4B.3.4):

        src/cranioz/application/scene/commands/scene_commands.py
        src/cranioz/application/scene/handlers/scene_handlers.py
        src/cranioz/application/importing/definitions/categories/volume.toml
        src/cranioz/infrastructure/imaging/dicom/dicom_series_reader.py
        src/cranioz/infrastructure/imaging/dicom/dicom_calibrator.py
        src/cranioz/ui/main_window.py (DICOM registration path)
        tests/integration/scene/test_import_dicom.py

    Do not start 4B.4 (Object Manager operations) until 4B.3.4 is green.

    Do not run ruff check --fix or write-mode ruff format as part of
    validation. The earlier incident that appeared to delete
    src/cranioz/ui/theme/test_service.py was traced to a wrong hardcoded
    path in the architecture tests; the file never existed. Record any
    future auto-fix as a separate commit with a reviewed git diff.

    Provisional decisions still in force (see Section 3.1) are not
    revisited by 4B.3.4 unless DICOM forces a change. In particular, the
    single-Scene assumption, the application-level `ProjectId` boundary
    conversion, and the `ImportServicePort` indirection remain as
    delivered.