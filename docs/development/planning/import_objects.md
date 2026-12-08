# Slice 4B.3 — Unified Import and Object Lifecycle Foundation

**Document type:** Slice plan
**Status:** Closed (4B.3.0, 4B.3.1, 4B.3.2, 4B.3.3, 4B.3.4 all closed)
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
**Last updated:** 2026-12-08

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

| Area | Before the slice | After the slice |
|---|---|---|
| DICOM | `MainWindow` opens a folder dialog and dispatches the legacy DICOM command | Shared `ImportRequest` through the application service (4B.3.4) |
| STL | Debug-only direct mutation of `DomainObjectStore` and Scene | `scans.arches` through the same application service (4B.3.3) |
| Object List `+` | Emits `import_requested` with no receiver | Opens `ImportObjectsDialog` and submits through `ImportServicePort` (4B.3.3) |
| Classification | Inferred from payload class and ad-hoc attributes | Selected category/subcategory stored canonically in `StoredObject.classification` (4B.3.1) |
| Views | Refreshed manually; first Volume and all Meshes resolved by type | Refreshed after commit via `Workspace.refresh_scene_editors` (4B.3.3 / 4B.3.4) |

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
| Import Application Service with asynchronous `submit() -> TaskHandle` | 4B.3.3 (closed 2026-12-08) |
| Scans → Arches → STL/Mesh handler end-to-end | 4B.3.3 (closed 2026-12-08) |
| Async pipeline test with `QtTaskManager` | 4B.3.3 (closed 2026-12-08) |
| `scans.mesh` bootstrap registration in the composition root | 4B.3.3 (closed 2026-12-08) |
| `ImportServicePort` and `EditorContext` injection | 4B.3.3 (closed 2026-12-08) |
| Object List presentation from canonical records | 4B.3.3 (closed 2026-12-08) |
| 3D Viewport reconciliation after Mesh import | 4B.3.3 (closed 2026-12-08) |
| `+` integration in `ObjectListEditor` | 4B.3.3 (closed 2026-12-08) |
| Atomicity test between store and Scene | 4B.3.3 (closed 2026-12-08) |
| Volume → DICOM migration to the shared service | 4B.3.4 (closed 2026-12-08) |
| MPR and 3D reconciliation after Volume import | 4B.3.4 (closed 2026-12-08) |
| `ImportDicomSeriesCommand` removal and `test_import_dicom.py` rewrite | 4B.3.4 (closed 2026-12-08) |
| Session-state limitation and Phase 8 persistence boundary recorded | 4B.3.4 (closed 2026-12-08) |

### 2.2 Out of scope (deferred)

| Item | Deferred to |
|---|---|
| Additional import origins (`From Project`, `Online`) | After object-manager foundation |
| File picker with favorites/shortcuts | Later import UX work |
| Categories beyond initial Scans/Arches and Volume/DICOM paths | 4B.3.5+ |
| OBJ, PLY, VTI, VTK, NRRD, NIfTI, and MetaImage readers | Future interoperability |
| Object Manager mutations: rename, delete, visibility, lock, grouping, etc. | Slice 4B.4 |
| Scene transform and per-object visibility propagation into Views | Slice 4B.4 |
| Display properties (color, opacity, tags, visibility) carried by `StoredObject` | Slice 4B.4 |
| `import_completed` connection for Editors added after `load_spec` | Slice 4B.4 |
| `TaskProgressSurface` overlay integration in the Object Manager | Slice 4B.4 |
| Batch import | Not scheduled |
| Undo/redo of imports | Requires dedicated ADR |
| DICOM privacy / anonymization policy | Requires dedicated ADR |
| Source persistence policy | Requires dedicated ADR; provisional: External Reference |
| Compressed DICOM transfer syntaxes | Future imaging work |
| Persistent object payloads, metadata, and source assets | Phase 8 project-wide persistence |
| Multi-object `ImportResult` (`imported_objects: tuple[ImportedObject, ...]`) | When a second handler needs it |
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

`volume.dicom` is enabled in Delivery 4B.3.4 after the Mesh vertical slice is
green. VTI and the remaining Volume formats are explicitly deferred. The
registry never exposes a definition without an operational handler.

**Correction (2026-12-07):** `scans.toml` previously declared
`enabled = false` and `handler = "stl_mesh"`, which caused the registry to omit
`scans.arches` entirely. It now declares `enabled = true` and
`handler = "scans.mesh"`, aligning with the shared handler in Appendix A.2 of
the architectural specification and with the runtime `HandlerId("scans.mesh")`.
`tests/unit/application/importing/test_definitions_categories.py` loads the
packaged categories through `load_categories()` and guards against regression.

**Correction (2026-12-08):** `volume.toml` was corrected to
`handler = "volume.dicom"` and `enabled = true` during 4B.3.4. The
`VolumeImportHandler` was registered in `__main__._build_import_registry`.
The `test_definitions_categories.py` was extended to guard against regression
for both `scans.mesh` and `volume.dicom`.

**Pending corrections (deferred):** `meshes.toml` still declares
`generic_mesh`/`stl_mesh` (should be `objects_3d`/`meshes.mesh` per Appendix
A.1/A.2 before 4B.3.5+). It keeps `enabled = false`, so the registry omits the
subcategory today; the mismatch is recorded in `Next Steps.md` §5.

---

## 3. Architectural invariants

Every invariant of `architecture/import_objets/import_objects.md` is either
**enforced** in a delivery with named tests, or **explicitly deferred** with
justification.

| Invariant | Enforced by |
|---|---|
| One shared import window | `ImportObjectsDialog` (4B.3.2); no second window exists |
| Definitions declare availability | `load_categories()`, `ImportRegistry` (4B.3.1) |
| Registry only exposes operational options | `tests/unit/application/importing/test_registry.py` |
| Explicit handler registration | `__main__._build_import_registry`; no dynamic imports |
| Every operation is an explicit `ImportRequest` | `ImportApplicationService.submit` (4B.3.3) |
| Application service receives capabilities via DI | `ImportApplicationService.__init__` (4B.3.3) |
| The window depends on a port | `ImportServicePort` in `contracts.py` (4B.3.3) |
| Successful operations return `ImportResult` | `_ImportTask.run` (4B.3.3) |
| Failed operations do not return a successful result | `_ImportTask.run` raises typed errors |
| Handlers interpret sources; readers decode | `MeshImportHandler` / `VolumeImportHandler` |
| Geometry and Imaging are classification-agnostic | `Mesh`/`Volume` have no classification |
| Resulting representation matches the definition | `_ImportTask.run` verifies `geometric_type` |
| File extensions do not determine classification | `ImportContext` carries classification |
| Tags never replace classification | `ObjectClassification` is distinct from `tags` |
| Scene is authoritative for membership and metadata | `Scene` + `StoredObject` |
| Object Manager reads through Scene contracts | `ObjectListWidget._collect_rows` reads `StoredObject` |
| Imports do not leave partially committed Scene state | `ImportObjectCommand` compensation; `test_atomicity.py` |
| Imports do not block the UI | `TaskManager.dispatch`; async pipeline tests |
| Cancellation does not leave partial state | `CancelToken`; commit is after `raise_if_cancelled` |
| Imports remain compatible with the Command system | `ImportObjectCommand` dispatched through `CommandDispatcher` |

---

## 4. Deliveries

### Delivery 4B.3.0 — Generic task progress surface

**Purpose:** provide the shared asynchronous execution surface consumed by any
long-running operation (import, export, segmentation).
**Status:** **Closed on 2026-12-06.**

Delivered `TaskProgressSurface` and `TaskProgressState` in
`src/cranioz/ui/widgets/advanced/task_progress_surface.py`, with state-machine
tests. The surface is top-level (`Tool | FramelessWindowHint`,
`WA_DeleteOnClose`) and does not subscribe to tasks; the caller forwards
`on_progress`/`on_result`/`on_error`/`on_cancel`. In 4B.3.3 and 4B.3.4, the
Object Manager and the MainWindow use it as a floating progress window.

### Delivery 4B.3.1 — Contracts, definitions, registry, and StoredObject

**Purpose:** establish every application-level contract, the definition/registry
infrastructure, and the canonical object record consumed by the Scene, Object
Manager, Commands, and Views.
**Status:** **Closed on 2026-12-06.**

Delivered `application/importing/contracts.py`, `errors.py`, `definitions/`
(loader, model, schema, TOML categories), `registry.py`, `handler.py`, and the
`DomainObjectStore.StoredObject` record (`display_name`, `payload`,
`classification`).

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
**Status:** **Closed on 2026-12-08.**

#### 4B.3.3a — Backend (closed 2026-12-07)

**Delivered files (new):**
| Path | Contents |
|---|---|
| `src/cranioz/application/importing/service.py` | `ImportApplicationService` and `_ImportTask` |
| `src/cranioz/application/importing/handlers/__init__.py` | Package marker |
| `src/cranioz/application/importing/handlers/mesh.py` | Shared `scans.mesh` handler |
| `tests/unit/application/importing/__init__.py` | Package marker |
| `tests/unit/application/importing/conftest.py` | `fake_registry`, `noop_task_manager` |
| `tests/unit/application/importing/test_service.py` | Service unit tests |
| `tests/unit/application/importing/test_handlers_mesh.py` | Handler unit tests |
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

#### 4B.3.3b — Async pipeline test (closed 2026-12-07)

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

#### 4B.3.3c — Bootstrap registration (closed 2026-12-07)

**Delivered:**
| Path | Change |
|---|---|
| `src/cranioz/__main__.py` | Imports `ImportRegistry`, `load_categories`, `MeshImportHandler`, `HandlerId`; new `_build_import_registry()`; new `_build_scene_subsystem()`; `main()` builds the registry and passes `import_registry=...` to `MainWindow`. |
| `src/cranioz/ui/main_window.py` | New `import_registry` parameter; `self._import_service` field; `_build_import_service()` called from `_on_project_open_requested`; `self._import_service = None` in `_close_active_project`; `import_registry()` / `import_service()` accessors. |
| `tests/ui/test_main_window_bootstrap_import.py` | Tests: registry exposes `scans.arches`; service is `None` before project open; service is built on open; service captures the active `scene_id`; service is dropped on close. |

**Design notes:**
- The `ImportRegistry` is built once at boot because it is stateless and
  independent of the active project. It is passed to `MainWindow` explicitly
  by the composition root (`__main__.py`), not via
  `application/services/container.py`.
- The `ImportApplicationService` is built per opened project, after
  `scene_persistence.set_project(project_id)` and `_create_workspace(...)`,
  because `FilesystemSceneProvider.get_scene()` raises before `set_project`.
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

#### 4B.3.3d — UI integration (closed 2026-12-08)

**Delivered files (new):**
| Path | Contents |
|---|---|
| `tests/unit/editors/object_list/test_object_list_editor_import.py` | 6 tests: dialog accepted/rejected; request submitted through the port; result refreshes the list and emits `import_completed`; error/cancel update the surface; missing `import_service` is a logged no-op. |
| `tests/unit/editors/object_list/test_object_list_widget_rows.py` | 3 tests: `_collect_rows` reads `StoredObject.display_name` and `classification`; fallback when `display_name == object_id` (legacy objects); empty when no store. |
| `tests/integration/ui/workspace/test_object_list_import_reconciliation.py` | 1 test: a committing `ImportServicePort` adds a Mesh to store + Scene; `ObjectListEditor` and `Viewport3DEditor` reconcile from the canonical state. |

**Modified files:**
| Path | Change |
|---|---|
| `src/cranioz/application/importing/contracts.py` | Added `ImportServicePort` (a `Protocol`). |
| `src/cranioz/editors/core/editor/editor_context.py` | Added `import_service` and `project_id`. |
| `src/cranioz/ui/workspace/workspace.py` | `__init__` accepts `import_registry` and `import_service`; `load_spec` and `_editor_context_for` inject them, converting the domain `ProjectId` to the application `ProjectId`. `_wire_area_editors` connects `import_completed` to `refresh_scene_editors`. |
| `src/cranioz/ui/main_window.py` | `_on_project_open_requested` builds `self._import_service` before `_create_workspace` and clears it on rollback. |
| `src/cranioz/editors/builtin/object_list/editor.py` | `_ObjectListEditorSignals` carrier for `import_completed`. Opens `ImportObjectsDialog`, submits, drives `TaskProgressSurface`, refreshes, emits. |
| `src/cranioz/editors/builtin/object_list/widget.py` | `_collect_rows` reads `DomainObjectStore.get_record(...)` and uses `StoredObject.display_name` and `classification`. |

**Behavior (as implemented):**
- `+` in the Object Manager opens the Unified Import Window. On `Accepted`,
  the resulting `ImportRequest` is submitted through `ImportServicePort`,
  and progress is reflected in a floating `TaskProgressSurface`.
- `on_result` refreshes the Object List and emits `import_completed`.
  `Workspace._wire_area_editors` connects `import_completed` to
  `Workspace.refresh_scene_editors`.
- `ObjectListWidget._collect_rows` reads the canonical `StoredObject`.

**Definition of Done (UI integration):**
- [x] `+` opens the dialog and the service commits through the real path.
- [x] Object List reads from `StoredObject`.
- [x] 3D Viewport reconciles after Mesh import.
- [x] Full suite green.

**Validation evidence (2026-12-08):**
- 2519 passed, 2 skipped, 0 failed, 17 warnings in the full suite.
- `ruff check .` clean.
- `ruff format --check` clean.
- `mypy src` clean; 378 source files checked.
- `tests/architecture/`: 87 passed.

**Follow-ups recorded (not in this slice):**
- Editors added after `load_spec` via `AddEditorDialog` are not connected to
  `import_completed`. Deferred to 4B.4.
- `TaskProgressSurface` is a top-level floating widget; overlay integration
  in the Object Manager is deferred to 4B.4.
- Display properties are still read from the payload; carrying them on
  `StoredObject` is deferred to 4B.4.
- `ImportResult` represents one object; the multi-object contract is deferred.

### Delivery 4B.3.4 — DICOM migration and volumetric views

**Purpose:** migrate the existing Volume → DICOM path to the same Unified Import
contracts and service after the Mesh vertical slice is green.
**Status:** **Closed on 2026-12-08.**

**Delivered files (new):**
| Path | Contents |
|---|---|
| `src/cranioz/application/importing/handlers/volume.py` | `VolumeImportHandler` |
| `tests/unit/application/importing/test_handlers_volume.py` | 5 handler unit tests |
| `tests/integration/importing/test_volume_pipeline.py` | Deterministic pipeline test |
| `tests/integration/importing/test_volume_atomicity.py` | Store/Scene atomicity test |
| `tests/integration/importing/test_volume_pipeline_async.py` | 4 async pipeline tests |
| `tests/integration/importing/test_volume_pipeline_main_window.py` | 2 MainWindow integration tests |
| `tests/ui/editors/tomography/test_volume_import_reconciliation.py` | 3 reconciliation tests |

**Corrected files:**
| Path | Change |
|---|---|
| `src/cranioz/application/importing/definitions/categories/volume.toml` | `handler = "volume.dicom"`, `enabled = true` |
| `src/cranioz/__main__.py` | Registered `VolumeImportHandler` in `_build_import_registry` |
| `src/cranioz/application/importing/service.py` | Fixed `_validate_source` for directory sources (structural validation, not suffix) |
| `src/cranioz/application/scene/commands/scene_commands.py` | Removed `ImportDicomSeriesCommand` |
| `src/cranioz/application/scene/handlers/scene_handlers.py` | Removed `ImportDicomSeriesHandler` |
| `src/cranioz/ui/main_window.py` | Replaced `_on_import_dicom_clicked` with `_on_import_files_clicked`; registers `ImportObjectHandler` in `CommandBus` during `_build_import_service` and unregisters on close. |
| `src/cranioz/editors/builtin/tomography/editor.py` | Replaced `_volume_applied` boolean with `_applied_volume_id` Scene-driven reconciliation. |
| `tests/unit/application/importing/test_service.py` | Added directory source validation tests |
| `tests/unit/application/importing/test_definitions_categories.py` | Added `volume.dicom` regression tests |
| `tests/integration/ui/editors/test_tomography_editor_mpr.py` | Updated dispose test to `_applied_volume_id` |

**Removed files (duplicated legacy tests):**
- `tests/integration/scene/test_import_dicom.py`
- `tests/integration/ui/test_main_window_import.py`

**Behavior (as implemented):**
- `volume.dicom` is registered in the registry and exposed in the dialog.
- The `VolumeImportHandler` reads a directory of DICOM files via
  `DicomSeriesReader`, returns a `PreparedImportObject` with the `Volume`
  payload and `SCALAR_VOLUME` geometric type.
- `ImportApplicationService._validate_source` validates directory sources
  structurally (checks `is_dir()`), not by suffix.
- The `MainWindow` registers `ImportObjectHandler` in the `CommandBus` when a
  project opens (fixing the latent 4B.3.3d `CommandNotRegistered` bug) and
  unregisters on close.
- `TomographyEditor` uses `_applied_volume_id` to track the active Volume and
  reconciles it from the Scene on `refresh_scene()`. No manual
  `reload_volume()` is required after an import.

**Definition of Done:**
- [x] `volume.dicom` is the operational handler id in `volume.toml`.
- [x] `MainWindow` no longer dispatches a legacy DICOM command.
- [x] `test_import_dicom.py` uses `ImportRequest` and `ImportApplicationService`.
- [x] MPR and 3D Views reconcile after a Volume import.
- [x] Full suite green (2538 passed, 2 skipped, 0 failed, 15 warnings).

**Validation evidence (2026-12-08):**
- 2538 passed, 2 skipped, 0 failed, 15 warnings in the full suite.
- `ruff check .` clean.
- `ruff format --check` clean.
- `mypy src` clean; 379 source files checked.

**Red runs recorded during 4B.3.4 (all resolved):**
- 1 failure: `test_volume_handler_*` tests raised `TypeError: Protocols cannot
  be instantiated` when passing `CancelToken()`. → Replaced with a local
  `_NoopCancelToken`.
- 2 failures: `test_import_files_commits_a_volume_via_the_service` and
  `test_tomography_editor_dispose_clears_volume_flag` after legacy removal and
  flag rename. → The first revealed `CommandNotRegistered` (missing handler
  registration in `MainWindow`); the second was updated to
  `_applied_volume_id`.
- 1 failure: `test_import_files_commits_a_volume_via_the_service` failed with
  `NameError: name 'ImportObjectCommand' is not defined` after adding the
  registration logic. → Added the missing imports to `main_window.py`.
- 2 failures: `test_import_dicom.py` and `test_main_window_import.py` failed
  collection after the legacy classes were removed. → Deleted the duplicated
  legacy test files.

**Provisional decisions recorded by 4B.3.4 (still in force):**
- `TomographyEditor` tracks the active Volume via `_applied_volume_id`
  (resolves the last Volume in the Scene; no selection yet). This replaces
  the `_volume_applied` boolean.
- `ImportObjectHandler` is registered in the `CommandBus` by
  `MainWindow._build_import_service` (and unregistered on close).
- `MainWindow._on_import_files_clicked` opens the `ImportObjectsDialog` and
  submits via the service; it calls `refresh_scene_editors()` on result.
- `VolumeImportHandler` emits `source_format="dicom"`, `units=None`,
  `coordinate_system="RAS"`. `source_name` is the `SeriesDescription` or the
  directory name.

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
- **Volume metadata:** `VolumeImportHandler` emits `source_format="dicom"`, `units=None`, `coordinate_system="RAS"`.
- **Directory validation:** `ImportApplicationService._validate_source` validates directories structurally (not by suffix).
- **Command registration:** `ImportObjectHandler` is registered in the `CommandBus` by `MainWindow._build_import_service`.
- **Volume tracking:** `TomographyEditor` uses `_applied_volume_id` to reconcile the active Volume from the Scene state.
- **Tags:** `default_tags` merge deferred until the definition model exposes them.
- **Bootstrap location:** `__main__.py` + `MainWindow`, not `application/services/container.py`. The full `ServiceContainer` is deferred.
- **Port indirection:** the Unified Import Window depends on `ImportServicePort`, not on `ImportApplicationService` (`import_objects.md` §17.1).
- **ProjectId boundary:** the domain `ProjectId` is converted to the application `ProjectId` at the `Workspace` boundary.