# Slice 4B.3 — Unified Import and Object Lifecycle Foundation

**Document type:** Slice plan
**Status:** In Progress (4B.3.0, 4B.3.1, 4B.3.2 Closed; 4B.3.3 backend + async + bootstrap Closed; 4B.3.3 UI integration Queued; 4B.3.4 Queued)
**Phase:** 4B — Import & Visualization UI
**Slice:** 4B.3 — Unified Import and Object Lifecycle Foundation
**Depends on:** Phases 0–4A complete; Delivery 4 closed
**Authoritative sources:**
- `implementation_plan.md` §8.1 (phase scope)
- `architecture/dialogs.md` (dialog contracts)
- `architecture/import_objets/import_objects.md` (architectural specification)
- `architecture/objects/objects.md` and `architecture/objects/datatypes.md`
- `architecture/scene/scene.md`
- ADR-0007 (Commands and Transactions)
- ADR-0008 (Scene and DomainObjectStore)
- ADR-0011 (Threading and Task Execution)
- ADR-0016 (index synchronization pattern)
- `architecture/imaging/medical-imaging-infrastructure.md` §2.2, §10
**Last updated:** 2026-12-07

---

## 1. Objective

Deliver the **Unified Import Window** defined by
`architecture/import_objets/import_objects.md`, proving the complete
application pipeline with **Scans → Arches → STL → Mesh** first. The existing
DICOM path is then migrated to the same contracts and service.

The sequence intentionally follows the specification's incremental
implementation rule (§18): the first functional import validates a generic Mesh
through Geometry, Scene integration, Object Manager presentation, TaskManager,
and the 3D Viewport. DICOM follows only after that vertical slice is green.

The slice respects every invariant of the specification. It must not introduce
a second import window, must not infer clinical classification from file
extensions or payload classes, must not bypass the Command System for the
commit, and must not leave partially committed objects in the Scene.

Current starting state:

| Area | Current behavior | Slice target |
|---|---|---|
| DICOM | `MainWindow` opens a folder dialog and dispatches the legacy DICOM command | Shared `ImportRequest` through the application service |
| STL | Debug-only direct mutation of `DomainObjectStore` and Scene | `scans.arches` through the same application service |
| Object List `+` | Emits `import_requested` with no receiver | Opens `ImportObjectsDialog` |
| Classification | Inferred from payload class and ad-hoc attributes | Selected category/subcategory stored canonically |
| Views | Refreshed manually; first Volume and all Meshes resolved by type | Refreshed after commit through the same Scene/store state |

---

## 2. Scope

### 2.1 In scope

| Area | Delivered in |
|---|---|
| Generic task progress surface (shared, not import-specific) | 4B.3.0 (closed) |
| Application contracts: `ImportContext`, `ImportRequest`, `ImportSource`, `ImportOptions`, `ImportResult`, `ImportMetadata`, `ObjectClassification`, `ImportWarning` | 4B.3.1 (closed) |
| Error taxonomy rooted at `ImportOperationError` | 4B.3.1 (closed) |
| Import definitions (TOML), schema validation, loader, and format-honest availability | 4B.3.1 (closed) |
| Import registry and explicit handler registration | 4B.3.1 (closed) |
| `StoredObject` in `DomainObjectStore` | 4B.3.1 (closed) |
| Canonical Scene/Object Manager read record | 4B.3.1 (closed) |
| `ImportObjectCommand` (compensated commit across store and Scene) | 4B.3.1 (def) / 4B.3.3 (in use) |
| Unified Import Window + reusable selectors (Model B) | 4B.3.2 (closed 2026-12-07) |
| Import Application Service with asynchronous `submit() -> TaskHandle` | 4B.3.3 (backend closed 2026-12-07) |
| Scans → Arches → STL/Mesh handler end-to-end | 4B.3.3 (backend closed 2026-12-07) |
| Async pipeline test with `QtTaskManager` | 4B.3.3 (async closed 2026-12-07) |
| `scans.mesh` bootstrap registration in the composition root | 4B.3.3 (bootstrap closed 2026-12-07) |
| Object List presentation from canonical records | 4B.3.3b (queued) |
| 3D Viewport reconciliation after Mesh import | 4B.3.3b (queued) |
| `+` integration in `ObjectListEditor` | 4B.3.3b (queued) |
| Volume → DICOM migration to the shared service | 4B.3.4 |
| MPR and 3D reconciliation after Volume import | 4B.3.4 |
| `ImportDicomSeriesCommand` removal and `test_import_dicom.py` rewrite | 4B.3.4 |
| Atomicity test between store and Scene | 4B.3.3 (closed 2026-12-07) |
| Session-state limitation and Phase 8 persistence boundary recorded | 4B.3.4 |

### 2.2 Out of scope (deferred)

| Item | Deferred to |
|---|---|
| Additional import origins (`From Project`, `Online`) | After object-manager foundation |
| File picker with favorites/shortcuts | Later import UX work |
| Categories beyond initial Scans/Arches and Volume/DICOM paths | 4B.3.5+ |
| OBJ, PLY, VTI, VTK, NRRD, NIfTI, and MetaImage readers | Future interoperability |
| Object Manager mutations: rename, delete, visibility, lock, grouping, etc. | Slice 4B.4 |
| Scene transform and per-object visibility propagation into Views | Slice 4B.4 |
| Batch import | Not scheduled |
| Undo/redo of imports | Requires dedicated ADR |
| DICOM privacy / anonymization policy | Requires dedicated ADR |
| Source persistence policy | Requires dedicated ADR; provisional: External Reference |
| Compressed DICOM transfer syntaxes | Future imaging work |
| Persistent object payloads, metadata, and source assets | Phase 8 project-wide persistence |
| Rich preview and "Current Project Items" cards in the import dialog | 4B.3.3+ (requires readers / `SceneQuery`) |

### 2.3 Package naming

The application subpackage is **`application/importing/`**, not
`application/import/`. `import` is a Python reserved word and cannot appear in
an import path. Tests mirror the naming: `tests/unit/application/importing/`,
`tests/integration/importing/`.

### 2.4 Initial format boundary

The first operational definition is `scans.arches` with
`accepted_formats = ["stl"]`. The existing `read_stl` reader is the only
production Mesh reader. OBJ and PLY remain disabled until concrete readers,
validation, and tests exist.

`volume.dicom` is enabled only in Delivery 4B.3.4 after the Mesh vertical slice
is green. VTI and the remaining Volume formats are explicitly deferred. The
registry never exposes a definition without an operational handler.

**Correction (2026-12-07):** `scans.toml` previously declared
`enabled = false` and `handler = "stl_mesh"`, which caused the registry to omit
`scans.arches` entirely. It now declares `enabled = true` and
`handler = "scans.mesh"`, aligning with the shared handler in Appendix A.2 of
the architectural specification and with the runtime `HandlerId("scans.mesh")`.
`tests/unit/application/importing/test_definitions_categories.py` loads the
packaged categories through `load_categories()` and guards against regression.

**Pending corrections (deferred):** `volume.toml` still declares
`handler = "dicom_volume"` (should be `volume.dicom` before 4B.3.4), and
`meshes.toml` still declares `generic_mesh`/`stl_mesh` (should be
`objects_3d`/`meshes.mesh` per Appendix A.1/A.2 before 4B.3.5+). Both files
keep `enabled = false`, so the registry omits those subcategories today; the
mismatches are recorded in `Next Steps.md` §5.

---

## 3. Architectural invariants

Every invariant of `architecture/import_objets/import_objects.md` is either
**enforced** in a delivery with named tests, or **explicitly deferred** with
justification. (Summary from previous versions retained).

---

## 4. Deliveries

### Delivery 4B.3.0 — Generic task progress surface

**Purpose:** provide the shared asynchronous execution surface consumed by any
long-running operation (import, export, segmentation).
**Status:** **Closed on 2026-12-06.**

*(Details retained from previous version; not repeated here).*

### Delivery 4B.3.1 — Contracts, definitions, registry, and StoredObject

**Purpose:** establish every application-level contract, the definition/registry
infrastructure, and the canonical object record consumed by the Scene, Object
Manager, Commands, and Views.
**Status:** **Closed on 2026-12-06.**

*(Details retained from previous version; not repeated here).*

### Delivery 4B.3.2 — Unified Import Window (UI only)

**Purpose:** the dialog and its reusable components. It produces an
`ImportRequest` but is not connected to production until 4B.3.3.
**Status:** **Closed on 2026-12-07.**

**Design Divergence Note:**
Based on visual mockups provided on 2026-12-07, the UI design was adjusted
from the textual plan. Instead of separate category/subcategory lists on the
left and origin on the right, the left panel contains a hierarchical tree
(`ImportCategoryTree`), while the right panel handles the source selection
(`ImportSourcePanel`). The origin selector (`ImportOriginSelector`) is
delivered as a standalone component and is reserved for later layout
integration when its public signature is finalized. The rich preview and
"Current Items" cards shown in the mockups are deferred to 4B.3.3+ as they
require readers and `SceneQuery`.

**Files (new, status):**
| Path | Status | Contents |
|---|---|---|
| `src/cranioz/ui/dialogs/system/import_contracts.py` | **Done** | UI re-exports |
| `src/cranioz/ui/dialogs/system/import_category_tree.py` | **Done** | `ImportCategoryTree` |
| `src/cranioz/ui/dialogs/system/import_origin_selector.py` | **Done** | `ImportOriginSelector` |
| `src/cranioz/ui/dialogs/system/import_source_panel.py` | **Done** | `ImportSourcePanel` |
| `src/cranioz/ui/dialogs/system/import_objects_dialog.py` | **Done** | `ImportObjectsDialog(BaseDialog[ImportRequest])` |
| `tests/unit/ui/dialogs/system/test_import_objects_dialog.py` | **Done** | Integrated dialog tests |

**Files (modified, status):**
| Path | Status | Change |
|---|---|---|
| `src/cranioz/editors/core/editor/editor_context.py` | **Done** | Add optional `import_registry` |
| `src/translations/en/import_dialog.json` | **Done** | Add `source.*` and `validation.*` keys |
| `src/translations/pt-BR/import_dialog.json` | **Done** | Add `source.*` and `validation.*` keys |

**Definition of Done:**
- [x] EditorContext accepts `import_registry`.
- [x] Tree populates correctly and emits valid selections.
- [x] Origin selector filters origins and disables future ones.
- [x] Source panel handles file/directory/compound cases.
- [x] UI components use `TranslationService` via `tr(...)`.
- [x] Dialog produces an immutable `ImportRequest` on accept.
- [x] `retranslate_ui()` updates the dialog without losing state.
- [x] Tests pass across the UI components.

**Validation evidence (2026-12-07):**
- 2484 passed, 2 skipped, 0 failed, 12 warnings.
- `ruff check .` clean.
- `ruff format --check` clean.
- `mypy src` clean; 376 source files checked.

### Delivery 4B.3.3 — Import application service and Mesh vertical slice

**Purpose:** deliver the execution pipeline end-to-end with Scans → Arches →
STL → Mesh. Connect the `+` button to the dialog and the dialog to the service.

**Status:** **Backend + async pipeline + bootstrap closed on 2026-12-07; UI
integration queued.**

#### 4B.3.3a — Backend (closed 2026-12-07)

**Delivered files (new):**
| Path | Contents |
|---|---|
| `src/cranioz/application/importing/service.py` | `ImportApplicationService` and `_ImportTask` |
| `src/cranioz/application/importing/handlers/__init__.py` | Package marker |
| `src/cranioz/application/importing/handlers/mesh.py` | Shared `scans.mesh` handler |
| `tests/unit/application/importing/__init__.py` | Package marker |
| `tests/unit/application/importing/conftest.py` | `fake_registry`, `noop_task_manager` |
| `tests/unit/application/importing/test_service.py` | 5 service unit tests |
| `tests/unit/application/importing/test_handlers_mesh.py` | 3 handler unit tests |
| `tests/integration/importing/__init__.py` | Package marker |
| `tests/integration/importing/test_mesh_pipeline.py` | Deterministic pipeline test |
| `tests/integration/importing/test_atomicity.py` | Store/Scene atomicity test |

**Corrected files:**
| Path | Change |
|---|---|
| `src/cranioz/application/importing/definitions/categories/scans.toml` | `enabled = true`, `handler = "scans.mesh"` (was `enabled = false`, `handler = "stl_mesh"`) |
| `tests/architecture/test_tokens_present.py` | Path corrected from `test_service.py` to `service.py` |
| `tests/architecture/test_tokens_used.py` | Path corrected from `test_service.py` to `service.py` |

**Behavior (as implemented):**
- `ImportApplicationService.submit(request, *, on_progress, on_result,
  on_error, on_cancel) -> TaskHandle` validates the request, resolves the
  handler from `ImportRegistry`, dispatches a worker `Task` via the injected
  `TaskManager`, and translates errors to the `ImportOperationError`
  taxonomy.
- The worker task validates the source (`origin`, `structure`, `paths`,
  format against `accepted_formats`, and file existence), calls
  `handler.process(request, progress, cancel_token)`, verifies the produced
  `geometric_type` against the definition, generates the `ObjectId`, builds
  the `ObjectClassification` from the `ImportContext`, and dispatches an
  `ImportObjectCommand` through the injected `CommandDispatcher`.
- `MeshImportHandler.process` reads a single STL through `read_stl`, raises
  `ImportSourceError` when the file is missing and `ImportGeometryError`
  when an existing file cannot be decoded, declares `unit_scale=1.0` and
  `CoordinateFrame.identity()` (RAS), and returns a `PreparedImportObject`
  carrying the `Mesh` and `ImportMetadata`.
- `ImportObjectHandler` (existing) commits store + Scene and compensates
  the store insert when the Scene incorporation raises.
- `scans.arches` is exposed by the registry in production, because
  `scans.toml` is enabled and `handler = "scans.mesh"` is registered.

**Provisional decisions (recorded for revisiting):**
- `ImportContext` has no `scene_id`; the service captures it at construction
  (single-Scene assumption, `import_objects.md` §20).
- The command dispatcher is the `CommandDispatcher` protocol
  (`application/commands/dispatcher.py`). Integration tests inject a
  `_CallableDispatcher` that wraps `ImportObjectHandler.handle`; the real
  `CommandExecutor` path is exercised in the async pipeline test.
- `default_tags` merge deferred: `ImportSubcategoryDefinition` does not
  expose them (`import_objects.md` §5.10).
- A missing source file is `ImportSourceError`; a malformed existing file
  is `ImportGeometryError` (`import_objects.md` §12.4).

**Definition of Done (backend):**
- [x] `ImportApplicationService` exists and is import-agnostic.
- [x] Shared `scans.mesh` handler exists.
- [x] `scans.arches` is exposed by the registry in production.
- [x] Unit tests for service and handler pass.
- [x] Deterministic pipeline test passes.
- [x] Store/Scene atomicity test passes.
- [x] `mypy src` clean.
- [x] `ruff check` and `ruff format --check` clean.
- [x] Full suite green (2494 passed, 2 skipped, 0 failed, 15 warnings).

**Validation evidence (2026-12-07):**
- 2494 passed, 2 skipped, 0 failed, 15 warnings.
- `ruff check .` clean.
- `ruff format --check` clean.
- `mypy src` clean; 378 source files checked.
- `tests/architecture/`: 87 passed.

**Red run recorded and resolved (2026-12-07, before the fixes):**
- 2 `mypy` errors in `service.py` (untyped parameters) → annotated.
- 5 errors: `test_service.py` in `tests/integration/importing/` could not
  see `fake_registry`/`noop_task_manager` → moved to
  `tests/unit/application/importing/` with a local `conftest.py`.
- 1 failure: `test_mesh_handler_rejects_missing_source` expected
  `ImportSourceError`, got `ImportGeometryError` → handler checks
  `is_file()` before `read_stl`.
- 1 failure: `test_mesh_pipeline.py` expected a committed result → service
  calls `CommandDispatcher.dispatch(...)`; test injects
  `_CallableDispatcher`.
- 8 failures: `test_tokens_present.py` / `test_tokens_used.py` read
  `src/cranioz/ui/theme/test_service.py`, which never existed → path
  corrected to `src/cranioz/ui/theme/service.py`.

#### 4B.3.3b — UI integration (queued)

**Remaining work:**
- `+` in `ObjectListEditor` opens `ImportObjectsDialog` and submits the
  resulting `ImportRequest` to `ImportApplicationService`; progress is
  reported through `TaskProgressSurface`.
- Object List presents from `StoredObject` (display name and classification),
  not from payload introspection.
- 3D Viewport reconciles after Mesh import (the imported object appears
  through the Scene/store state, not through a manual refresh).

**Definition of Done (UI integration):**
- [ ] `+` opens the dialog and the service commits through the real path.
- [ ] Object List reads from `StoredObject`.
- [ ] 3D Viewport reconciles after Mesh import.
- [ ] Full suite green.

#### 4B.3.3c — Async pipeline test (closed 2026-12-07)

**Delivered:**
| Path | Contents |
|---|---|
| `tests/integration/importing/test_mesh_pipeline_async.py` | 3 tests: async success via `_CallableDispatcher`; async `ImportSourceError` via `on_error`; async success through the real `CommandExecutor` + `InMemoryCommandBus` + `ImportObjectHandler`. |

**Behavior covered:**
- `ImportApplicationService.submit(...)` driven by the production
  `QtTaskManager` with a dedicated 2-thread pool and `shutdown(grace_seconds=2.0)`
  in the fixture teardown.
- Callbacks marshalled to the GUI thread and awaited with
  `qtbot.waitUntil(predicate, timeout=3000)` on `threading.Event` instances
  controlled by the test, following the pattern in
  `tests/unit/infrastructure/tasks/test_qt_task_manager.py`.
- Store + Scene commit, `geometric_type == MESH`, `classification ==
  ObjectClassification(category="scans", subcategory="arches")`,
  `record.display_name == "arch.stl"`.
- `ImportSourceError` surfaced through `on_error` with
  `handle.state is TaskState.FAILED` and no store commit.
- Real `CommandExecutor` path commits without entering the undo stack
  (`executor.can_undo() is False`, because `is_reversible=False`).

**Definition of Done (async):**
- [x] Test passes against the production `QtTaskManager`.
- [x] `on_progress`, `on_result`, `on_error` are observed on the GUI thread.
- [x] Real `CommandExecutor` path is covered.
- [x] Fixture shuts the manager down.

**Validation evidence (2026-12-07):**
- 3 passed in `test_mesh_pipeline_async.py`.
- 5 passed in `tests/integration/importing/` (3 new + deterministic pipeline
  + atomicity).

#### 4B.3.3d — Bootstrap registration (closed 2026-12-07)

**Delivered:**
| Path | Change |
|---|---|
| `src/cranioz/__main__.py` | Imports `ImportRegistry`, `load_categories`, `MeshImportHandler`, `HandlerId`; new `_build_import_registry()`; new `_build_scene_subsystem()`; `main()` builds the registry and passes `import_registry=...` to `MainWindow`. |
| `src/cranioz/ui/main_window.py` | New `import_registry` parameter; `self._import_service` field; `_build_import_service()` called from `_on_project_open_requested`; `self._import_service = None` in `_close_active_project`; `import_registry()` / `import_service()` accessors. |
| `tests/ui/test_main_window_bootstrap_import.py` | 5 tests: registry exposes `scans.arches`; service is `None` before project open; service is built on open; service captures the active `scene_id`; service is dropped on close. |

**Design notes:**
- The `ImportRegistry` is built once at boot because it is stateless and
  independent of the active project. It is passed to `MainWindow` explicitly
  by the composition root (`__main__.py`), not via
  `application/services/container.py`.
- The `ImportApplicationService` is built per opened project, after
  `scene_persistence.set_project(project_id)` and `_create_workspace(...)`,
  because `FilesystemSceneProvider.get_scene()` raises before `set_project`.
  This mirrors the existing `_register_dicom_import_handler` /
  `_unregister_dicom_import_handler` lifecycle.
- `application/services/container.py` remains a `ServiceContainer` protocol
  with `EmptyServiceContainer`. The full container (SESSION/PROJECT scopes,
  module ownership, disposal) is deferred per `modules.md` v10 §6.2.
- `_build_scene_subsystem` was extracted in `__main__.py` to keep `main()`
  within the `PLR0915` statement budget (51 → 48).

**Definition of Done (bootstrap):**
- [x] `scans.mesh` is registered in the production registry.
- [x] `MainWindow` receives the registry from the composition root.
- [x] The per-project `ImportApplicationService` is constructed and discarded
      with the correct lifecycle.
- [x] The registry exposes `scans.arches` in production.
- [x] `mypy src` clean.
- [x] `ruff check` and `ruff format --check` clean.
- [x] Full suite green (2504 passed, 2 skipped, 0 failed, 17 warnings).

**Validation evidence (2026-12-07):**
- 5 passed in `test_main_window_bootstrap_import.py`.
- 2504 passed, 2 skipped, 0 failed, 17 warnings in the full suite.
- `ruff check .` clean.
- `ruff format --check` clean.
- `mypy src` clean; 378 source files checked.

### Delivery 4B.3.4 — DICOM migration and volumetric views

**Purpose:** migrate the existing Volume → DICOM path to the same Unified Import
contracts and service after the Mesh vertical slice is green.
**Status:** **Queued.**

*(Details retained from previous version; not repeated here).*

---

## 5. Provisional policies recorded by this slice

- **Source persistence:** External Reference (provisional; requires dedicated ADR).
- **DICOM privacy:** deferred; requires dedicated ADR.
- **Classification ownership:** the `ImportContext` (category/subcategory) owns it; handlers do not classify.
- **Atomicity:** commit is atomic through `ImportObjectCommand`; reversibility is not assumed.
- **Session durability:** imports are session-only until Phase 8 persistence.
- **View synchronization:** views reconcile through Scene/store state, not manual refresh.
- **Scene identity:** single active Scene assumed; `ImportContext` does not carry `scene_id` yet. `MainWindow` constructs the service per project from `scene_provider.get_scene().scene_id`.
- **Command dispatcher:** `CommandDispatcher` protocol; production implementation is the `CommandExecutor`. Async pipeline tests exercise both `_CallableDispatcher` and the real executor.
- **Mesh units/frame:** STL carries neither; the handler declares `unit_scale=1.0` and `CoordinateFrame.identity()` (RAS).
- **Tags:** `default_tags` merge deferred until the definition model exposes them.
- **Bootstrap location:** `__main__.py` + `MainWindow`, not `application/services/container.py`. The full `ServiceContainer` is deferred.

---

## 6. Test strategy

| Layer | Tool | Purpose | Status |
|---|---|---|---|
| Contracts | pytest | Immutability, equality, defaults | Implemented |
| Definitions | pytest + tmp_path | Loader, schema validation, error messages | Implemented |
| Registry | pytest | Availability, missing handler, diagnostics | Implemented |
| Progress surface | pytest-qt + NoOpTaskManager | Six states, four callbacks | Implemented |
| Dialog UI components | pytest-qt + `fake_registry` fixture | Tree population, selection, source panel | Implemented |
| Dialog integration | pytest-qt + `fake_registry` fixture | Accept/Cancel flow, validation, `_build_request()` | Implemented |
| Service (unit) | pytest + NoOpTaskManager + `_RecordingDispatcher` | Validation, cancellation, error translation, commit command shape | Implemented |
| Handlers (unit) | pytest + synthetic fixtures | STL Mesh in 4B.3.3; DICOM in 4B.3.4 | Implemented for STL |
| Pipeline (deterministic) | pytest + NoOpTaskManager + `_CallableDispatcher` | End-to-end service → handler → store + Scene | Implemented |
| Pipeline (real async) | pytest + QtTaskManager | Worker → GUI → commit | **Implemented 2026-12-07** |
| Bootstrap | pytest-qt + MainWindow fixture | Registry and per-project service lifecycle | **Implemented 2026-12-07** |
| Atomicity | pytest + failing Scene | Store/Scene consistency | Implemented |
| Object Manager | pytest-qt | Display name, classification, metadata | Pending 4B.3.3b |
| Mesh View | pytest-qt + Viewport3DView | Imported STL appears after commit | Pending 4B.3.3b |
| Volume Views | pytest-qt + MPR/3D | Imported DICOM Volume appears after commit | Pending 4B.3.4 |
| Privacy | caplog | No PHI in logs | Implemented |

**Status of the table above:** the only remaining rows are the UI
integration rows (`Object Manager`, `Mesh View`) in 4B.3.3b and the DICOM
rows in 4B.3.4.

---

## 7. Validation sequence

After every delivery, run from the repository root:

.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q

Do not run ruff check --fix or a write-mode ruff format as part of
validation. Apply fixes in a separate commit and review git diff. The earlier
incident where src/cranioz/ui/theme/test_service.py appeared to disappear was
traced to an incorrect hardcoded path in the architecture tests; the file never
existed. The path has been corrected to src/cranioz/ui/theme/service.py.

The current green full-suite baseline is recorded in the active handoff
(Next Steps.md, Section 4): 2504 passed, 2 skipped, 0 failed, 17 warnings,
mypy src clean (378 source files), ruff check and ruff format --check
clean, tests/architecture/ 87 passed.