# Slice 4B.3 — Unified Import and Object Lifecycle Foundation

**Document type:** Slice plan
**Status:** Ready for implementation
**Phase:** 4B — Import & Visualization UI
**Slice:** 4B.3 — Unified Import and Object Lifecycle Foundation
**Depends on:** Phases 0–4A complete; Delivery 4 closed (baseline 2301 passed, 2 skipped)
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
- `architecture/imaging/medical-imaging-infrastructure.md` §2.2, §10 (DICOM/Volume boundaries)
**Last updated:** 2026-12-06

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
| Generic task progress surface (shared, not import-specific) | 4B.3.0 |
| Application contracts: `ImportContext`, `ImportRequest`, `ImportSource`, `ImportOptions`, `ImportResult`, `ImportMetadata`, `ObjectClassification`, `ImportWarning` | 4B.3.1 |
| Error taxonomy rooted at `ImportOperationError` | 4B.3.1 |
| Import definitions (TOML), schema validation, loader, and format-honest availability | 4B.3.1 |
| Import registry and explicit handler registration | 4B.3.1 |
| `StoredObject` in `DomainObjectStore` (display name + payload + classification + provenance) | 4B.3.1 |
| Canonical Scene/Object Manager read record | 4B.3.1 |
| `ImportObjectCommand` (compensated commit across store and Scene) | 4B.3.1 (definition) / 4B.3.3 (use) |
| Unified Import Window + reusable selectors (Model B) | 4B.3.2 |
| Import Application Service with asynchronous `submit() -> TaskHandle` | 4B.3.3 |
| Scans → Arches → STL/Mesh handler end-to-end | 4B.3.3 |
| Object List presentation from canonical records | 4B.3.3 |
| 3D Viewport reconciliation after Mesh import | 4B.3.3 |
| `+` integration in `ObjectListEditor` | 4B.3.3 |
| Volume → DICOM migration to the shared service | 4B.3.4 |
| MPR and 3D reconciliation after Volume import | 4B.3.4 |
| `ImportDicomSeriesCommand` removal and `test_import_dicom.py` rewrite | 4B.3.4 |
| Atomicity test between store and Scene | 4B.3.3 |
| Session-state limitation and Phase 8 persistence boundary recorded | 4B.3.4 |

### 2.2 Out of scope (deferred)

| Item | Deferred to |
|---|---|
| Additional import origins (`From Project`, `Online`) | After object-manager foundation |
| File picker with favorites/shortcuts | Later import UX work |
| Categories beyond the initial Scans/Arches and Volume/DICOM paths: Radiographs, Photographs, Graphics, generic Meshes, Teeth, Dental Implants, Facial Implants | 4B.3.5+ |
| OBJ, PLY, VTI, VTK, NRRD, NIfTI, and MetaImage readers | Future interoperability |
| Object Manager mutations: rename, delete, visibility, lock, grouping, copy/paste/duplicate | Slice 4B.4 |
| Scene transform and per-object visibility propagation into Views | Slice 4B.4 after canonical read state is stable |
| Batch import (multiple `ImportRequest` in one operation) | Not scheduled |
| Undo/redo of imports | Requires dedicated ADR |
| DICOM privacy / anonymization policy | Requires dedicated ADR |
| Source persistence policy (External Reference vs Managed Copy) | Requires dedicated ADR; provisional behavior is External Reference |
| Compressed DICOM transfer syntaxes | Future imaging work |
| Persistent object payloads, classification, provenance, and source assets | Phase 8 project-wide persistence |

### 2.3 Package naming

The application subpackage is **`application/importing/`**, not `application/import/`. `import` is a Python reserved word and cannot appear in an import path. Tests mirror the naming: `tests/unit/application/importing/`, `tests/integration/importing/`.

### 2.4 Initial format boundary

The first operational definition is `scans.arches` with `accepted_formats =
["stl"]`. The existing `read_stl` reader is the only production Mesh reader.
OBJ and PLY remain disabled until concrete readers, validation, and tests
exist.

`volume.dicom` is enabled only in Delivery 4B.3.4 after the Mesh vertical slice
is green. VTI and the remaining Volume formats are explicitly deferred. This
keeps the registry honest: a definition may declare future options, but the
Unified Import Window must never expose a format without an operational
handler.

---

## 3. Architectural invariants

Every invariant of `architecture/import_objets/import_objects.md` is listed.
Each is either **enforced** in a delivery with named tests, or **explicitly
deferred** with justification.

| # | Invariant | Status |
|---|---|---|
| 1 | One shared Unified Import Window | Enforced 4B.3.2 — single `ImportObjectsDialog` class |
| 2 | Reusable components; no category-specific processing | Enforced 4B.3.2 — five selectors, no `if category ==` |
| 3 | Categories/subcategories declared independently | Enforced 4B.3.1 — TOML definitions |
| 4 | Stable identifiers independent of labels | Enforced 4B.3.1 — schema validation |
| 5 | Registry never exposes option without valid definition + resolvable handler | Enforced 4B.3.1 — `available_subcategories` filters |
| 6 | Missing handlers/invalid definitions → developer diagnostics | Enforced 4B.3.1 — logging |
| 7 | Definitions declare accepted formats, source structures, geometric type | Enforced 4B.3.1 — schema |
| 8 | Import functionality available incrementally | Enforced 4B.3.1 (disabled TOMLs) + 4B.3.4+ |
| 9 | Initial origin is From File | Enforced 4B.3.2 — `ImportOriginSelector` |
| 10 | Source selection supports compound sources | Enforced 4B.3.1 — `ImportSource` carries `SourceStructure` |
| 11 | Category + subcategory explicitly define classification | Enforced 4B.3.1 — `ImportContext` |
| 12 | File extensions do not determine classification | Enforced 4B.3.3 — handler receives context; service assigns classification |
| 13 | Project identity obtained through `ProjectContext` | Enforced 4B.3.2 — `ObjectListEditor` uses `context.project_context` |
| 14 | `ProjectContext` is not a service locator | Enforced 4B.3.2 — registry injected separately via `EditorContext` |
| 15 | Import system must not access Project Manager/Repository/Storage directly | Enforced by review + dependency-boundary test extension in 4B.3.3 |
| 16 | Physical project resources resolved through infrastructure contracts | Deferred — scope (From File, External Reference) does not persist sources; `ProjectPathResolver` enters with the storage ADR |
| 17 | Window depends on application contract; service does not own window | Enforced 4B.3.2 + 4B.3.3 |
| 18 | Service receives runtime capabilities by injection | Enforced 4B.3.3 — constructor injection |
| 19 | Every operation is an explicit `ImportRequest` | Enforced 4B.3.1 |
| 20 | Success returns `ImportResult` with object in Scene | Enforced 4B.3.3 — `on_result` |
| 21 | Failure never returns `ImportResult` | Enforced 4B.3.1 + 4B.3.3 — typed errors |
| 22 | Handlers perform category/format-specific processing | Enforced 4B.3.3 — `MeshImportHandler`; extended in 4B.3.4 with `DicomImportHandler` |
| 23 | Geometry independent of clinical classification | Enforced 4B.3.3 — handlers return `PreparedImportObject` without classification; service assigns it |
| 24 | Result geometric type compatible with definition | Enforced 4B.3.3 — service validates before commit |
| 25 | Classification and provenance retained with object | Enforced 4B.3.1 (`StoredObject`) and 4B.3.3 for active-session state; cross-session persistence remains Phase 8 |
| 26 | Scene integration consistent (membership + classification + metadata) | Enforced 4B.3.3 — `ImportObjectHandler` |
| 27 | Object Manager reads through Scene read contracts | Enforced 4B.3.3 — `ObjectListWidget` via `get_record()` |
| 28 | Object Manager does not parse files or infer classification | Enforced 4B.3.3 — widget reads `StoredObject` only |
| 29 | No partially committed objects | Enforced 4B.3.3 — `ImportObjectHandler` compensation test |
| 30 | Execution does not block UI | Enforced 4B.3.0 + 4B.3.3 — `TaskManager` |
| 31 | Reuses existing `TaskManager` | Enforced 4B.3.0 — no new task infrastructure |
| 32 | Cancellation leaves no partial Scene state | Enforced 4B.3.3 — deterministic cancellation window (Anexo E) |
| 33 | Modules/Editors use shared contracts | Enforced 4B.3.2 — `ObjectListEditor` |
| 34 | Compatible with Command architecture | Enforced 4B.3.3 — `ImportObjectCommand` |
| 35 | Adding a category does not require a new window | Architectural property validated incrementally as each new TOML + handler lands after 4B.3 |

---

## 4. Deliveries

### Delivery 4B.3.0 — Generic task progress surface

**Purpose:** provide the shared asynchronous execution surface consumed by any long-running operation (import, export, segmentation). Not import-specific.

**Files (new):**
| Path | Contents |
|---|---|
| `src/cranioz/ui/widgets/advanced/task_progress_surface.py` | `TaskProgressSurface`, `TaskProgressState` |
| `tests/unit/ui/widgets/advanced/test_task_progress_surface.py` | state machine + callbacks |

**Contracts:**

```python
class TaskProgressState(StrEnum):
    IDLE = "idle"
    RUNNING = "running"
    CANCELLING = "cancelling"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskProgressSurface(QWidget):
    cancel_requested = Signal()
    dismissed = Signal()

    def bind(self, handle: TaskHandle) -> None: ...
    def on_progress(self, value: float) -> None: ...
    def on_result(self, value: object) -> None: ...
    def on_error(self, exc: BaseException) -> None: ...
    def on_cancel(self) -> None: ...
    def reset(self) -> None: ...
```

Behavior:

    on_progress(v): v < 0 → indeterminate; v >= 0 → percentage.

    on_result: state → COMPLETED; dismissed enabled.

    on_error: state → FAILED; message rendered; dismissed enabled.

    on_cancel: state → CANCELLED; dismissed enabled.

    cancel_requested in RUNNING → handle.cancel(); state → CANCELLING.

Presentation: the surface is a non-modal top-level widget (WA_DeleteOnClose). The caller positions it. This keeps the widget decoupled from Workspace and from any specific editor. A future overlay adapter can host it in the OverlayManager without changing the widget.

Definition of Done:

    All six states reachable and observable.

    All four callbacks tested with NoOpTaskManager.

    cancel_requested invokes handle.cancel().

    The widget has no Import in its name or imports.

    ruff check, ruff format --check, mypy src, pytest -q pass.

Estimated tests: ~15.
Delivery 4B.3.1 — Contracts, definitions, registry, and StoredObject

Purpose: establish every application-level contract, the definition/registry
infrastructure, and the canonical object record consumed by the Scene, Object
Manager, Commands, and Views. No handlers, no UI, and no production service
wiring.

Files (new):
Path	Contents
src/cranioz/application/importing/__init__.py	public re-exports
src/cranioz/application/importing/contracts.py	request/result dataclasses (Anexo A)
src/cranioz/application/importing/errors.py	error taxonomy (Anexo C)
src/cranioz/application/importing/handler.py	ImportHandler Protocol, PreparedImportObject
src/cranioz/application/importing/definitions/__init__.py	—
src/cranioz/application/importing/definitions/model.py	ImportCategoryDefinition, ImportSubcategoryDefinition
src/cranioz/application/importing/definitions/schema.py	validation rules
src/cranioz/application/importing/definitions/loader.py	TOML → dataclasses
src/cranioz/application/importing/definitions/categories/volume.toml	Volume category
src/cranioz/application/importing/definitions/categories/radiographs.toml	declarations, disabled
src/cranioz/application/importing/definitions/categories/scans.toml	Arches declaration with STL only, disabled until 4B.3.3
src/cranioz/application/importing/definitions/categories/photographs.toml	declarations, disabled
src/cranioz/application/importing/definitions/categories/graphs.toml	declarations, disabled
src/cranioz/application/importing/definitions/categories/meshes.toml	declarations, disabled
src/cranioz/application/importing/definitions/categories/teeth.toml	declarations, disabled
src/cranioz/application/importing/definitions/categories/dental_implants.toml	declarations, disabled
src/cranioz/application/importing/definitions/categories/facial_implants.toml	declarations, disabled
src/cranioz/application/importing/registry.py	ImportRegistry
tests/unit/application/importing/...	unit tests
tests/unit/domain/scene/test_stored_object.py	StoredObject contract tests

Files (modified):
Path	Change
src/cranioz/domain/scene/domain_object_store.py	add StoredObject, get_record(), optional classification/metadata on add(); get() unchanged
src/cranioz/application/scene/commands/scene_commands.py	add ImportObjectCommand (definition only; not used until 4B.3.3)
src/cranioz/application/scene/handlers/scene_handlers.py	add ImportObjectHandler (definition only; not registered until 4B.3.3)
src/cranioz/application/scene/scene_query.py	add read-only object record access for Scene members

Contracts: Anexo A (request/result), Anexo C (errors), plus:
python

@dataclass(frozen=True, kw_only=True)
class StoredObject:
    display_name: str
    payload: Any
    classification: ObjectClassification | None = None
    metadata: ImportMetadata | None = None

class DomainObjectStore:
    def add(
        self,
        object_id: str,
        payload: Any,
        *,
        display_name: str,
        classification: ObjectClassification | None = None,
        metadata: ImportMetadata | None = None,
    ) -> None: ...
    def get(self, object_id: str) -> Any: ...           # unchanged: payload only
    def get_record(self, object_id: str) -> StoredObject: ...

Definition of Done:

    Loader reads all nine TOMLs; invalid TOML raises ImportDefinitionError with file path.

    Schema rejects: uppercase ids, missing handler, unknown source_types, unknown geometric_type, unknown source_structure.

    ImportRegistry.available_subcategories(category) returns only subcategories with enabled=true and a registered handler.

    ImportRegistry.categories() omits categories with no available subcategory.

    Unregistered handler for an enabled subcategory → developer warning logged; subcategory omitted.

    All contracts are immutable dataclasses.

    Error taxonomy under ImportOperationError complete.

    StoredObject is immutable; it carries display name, payload, classification, and provenance; get() returns the payload; get_record() returns the record.

    DomainObjectStore.add with display name/classification/metadata stores the record; remove removes the record.

    Object Manager and future Views have a read-only record contract that does not require inspecting arbitrary payload attributes.

    ImportObjectCommand and ImportObjectHandler exist but are not registered in the CommandBus yet.

    Full validation sequence green.

Estimated tests: ~45.
Delivery 4B.3.2 — Unified Import Window (UI only)

Purpose: the dialog and its five reusable components. It produces an ImportRequest but is not connected to production until 4B.3.3.

Files (new):
Path	Contents
src/cranioz/ui/dialogs/system/import_contracts.py	UI re-exports
src/cranioz/ui/dialogs/system/import_category_selector.py	ImportCategorySelector
src/cranioz/ui/dialogs/system/import_subcategory_selector.py	ImportSubcategorySelector
src/cranioz/ui/dialogs/system/import_origin_selector.py	ImportOriginSelector
src/cranioz/ui/dialogs/system/import_source_panel.py	ImportSourcePanel
src/cranioz/ui/dialogs/system/import_action_panel.py	ImportActionPanel
src/cranioz/ui/dialogs/system/import_objects_dialog.py	ImportObjectsDialog(BaseDialog[ImportRequest])
tests/unit/ui/dialogs/system/...	selector and dialog tests

Files (modified):
Path	Change
src/cranioz/editors/core/editor/editor_context.py	add optional import_registry: ImportRegistry | None

The + integration in ObjectListEditor is not added in this delivery. Production behavior is unchanged. The dialog is testable in isolation with an injected fake registry.

Layout (Model B):
text

ImportObjectsDialog (BaseDialog[ImportRequest])
├── content (QSplitter horizontal)
│   ├── left panel (~280 px)
│   │   └── ImportCategorySelector      (list of categories only)
│   └── right panel
│       ├── ImportSubcategorySelector   (cards; empty until category selected)
│       ├── ImportOriginSelector        (hidden until subcategory selected)
│       └── ImportSourcePanel           (QStackedWidget)
└── action bar (BaseDialog)
    ├── validation label
    ├── Cancel
    └── Import

Sequência: Categoria → Subcategoria → Origem → Fonte → Importar.

ImportCategorySelector shows categories only. Subcategories are selected in the right panel. The tree widget's expansion (as in the original mockups) can be used as a visual preview but the selection event fires from the right panel, not from the tree.

Behavior:

    Importar enabled only when category + subcategory + origin + source are valid; reason explains what is missing.

    ImportSourcePanel dispatches to QFileDialog.getOpenFileName / getOpenFileNames / getExistingDirectory according to SourceStructure derived from the definition.

    accepted_formats drives file filters.

    initial_context preselects category/subcategory visually; it does not restrict options. The registry remains the source of truth.

    _build_request() returns ImportRequest | None.

    No if category == "volume" anywhere in the dialog or its components.

Definition of Done:

    Dialog opens with an injected registry and displays categories.

    Selecting category updates subcategories; selecting subcategory updates origins and source panel.

    Changing category resets subcategory, origin, and source.

    Importar state matches the four conditions; reason shown when disabled.

    initial_context preselects category/subcategory.

    No category conditionals.

    request() is None on cancel; ImportRequest on accept.

    Full validation sequence green.

Estimated tests: ~25.
Delivery 4B.3.3 — Import application service and Mesh vertical slice

Purpose: deliver the execution pipeline end-to-end with Scans → Arches →
STL → Mesh. Connect the + button to the dialog and the dialog to the service.
The resulting object must be visible in the Object List and the 3D Viewport.

Internal sequencing (must not be reordered):

    Mesh pipeline with NoOpTaskManager (contract tests).

    Mesh pipeline with QtTaskManager (real asynchronous flow).

    Atomicity between DomainObjectStore and Scene demonstrated.

    Object List and Viewport 3D reconciliation demonstrated.

Files (new):
Path	Contents
src/cranioz/application/importing/service.py	ImportApplicationService
src/cranioz/application/importing/handlers/__init__.py	handler registration entry point
src/cranioz/application/importing/handlers/mesh.py	StlMeshImportHandler
tests/unit/application/importing/test_service.py	service contract tests
tests/unit/application/importing/test_mesh_handler.py	handler unit tests
tests/integration/importing/test_import_mesh_stl.py	end-to-end
tests/integration/importing/test_import_atomicity.py	store/scene atomicity
tests/integration/importing/test_import_qt_task_manager.py	real QtTaskManager flow

Files (modified):
Path	Change
src/cranioz/application/importing/definitions/categories/scans.toml	arches enabled=true with accepted_formats=["stl"]
src/cranioz/editors/builtin/object_list/editor.py	connect import_requested → _open_import_dialog()
src/cranioz/editors/builtin/object_list/widget.py	surface classification via get_record()
src/cranioz/application/services/container.py	register ImportApplicationService
src/cranioz/application/scene/handlers/scene_handlers.py	register ImportObjectHandler
src/cranioz/ui/main_window.py	keep the existing DICOM path temporarily; migrate it only in 4B.3.4
src/cranioz/ui/workspace/structure/home_segment.py	remove the debug STL entry when the production Scans path lands

Contracts:
python

class ImportApplicationService:
    def __init__(
        self,
        *,
        registry: ImportRegistry,
        task_manager: TaskManager,          # required; no None
        command_dispatcher: CommandDispatcher,
        project_context: ProjectContext,
        scene_query: SceneQuery,
    ) -> None: ...
        # raises ValueError if task_manager is None

    def submit(
        self,
        request: ImportRequest,
        *,
        on_progress: Callable[[float], None] | None = None,
        on_result: Callable[[ImportResult], None] | None = None,
        on_error: Callable[[ImportOperationError], None] | None = None,
        on_cancel: Callable[[], None] | None = None,
    ) -> TaskHandle: ...

submit() performs synchronous validation (definition, handler, source) before dispatching. Validation failures raise ImportDefinitionError, ImportHandlerUnavailable, or ImportSourceNotFound immediately. After validation succeeds, submit() returns a TaskHandle; the ImportResult is delivered only through on_result.

Pipeline (success):
text

ImportObjectsDialog.accept() -> ImportRequest
        |
        v
ObjectListEditor._open_import_dialog()
        |
        v
ImportApplicationService.submit(request) -> TaskHandle
        |
        +-- (worker) handler.process -> PreparedImportObject
        |
        +-- (GUI) validate geometric_type
        |
        +-- (GUI) check cancellation token before commit
        |
        +-- (GUI) build ImportObjectCommand with classification
        |
        +-- (GUI) dispatch ImportObjectCommand
                |
                v
        ImportObjectHandler:
            store.add(object_id, payload,
                      display_name=...,
                      classification=..., metadata=...)
            scene.add_object(object_id)
            on failure of scene.add_object: store.remove(object_id) and raise
        |
        v
on_result(ImportResult) -> TaskProgressSurface
                         + ObjectListWidget.refresh()
                         + Workspace.refresh_scene_editors()

Cancellation window (deterministic):

    Task.run returns; TaskManager invokes on_result on the GUI thread.

    Before dispatching ImportObjectCommand, the service checks the TaskHandle.state. If CANCELLED, it raises ImportCancelled and does not commit.

    Once ImportObjectCommand is dispatched, cancellation has no effect: the Command is transactional and terminates or rolls back.

A dedicated test exercises "cancel at the instant of completion": the task returns, and handle.cancel() is called between run returning and on_result. The service must not commit.

Atomicity (compensation):

ImportObjectHandler.handle performs `store.add` and then
`scene.add_object`. If Scene incorporation raises, the handler calls
`store.remove(object_id)` and re-raises. A dedicated test injects a failing
Scene insertion and asserts that `store.contains(object_id)` is False and no
object appears in the Scene.

The choice of explicit compensation (not Transaction-level rollback) is recorded because the current Transaction contract does not expose cross-aggregate compensation. If ADR-0007 is amended to provide it, ImportObjectHandler can migrate without changing the external contract.

Who assigns classification: the service, from request.context. Handlers return PreparedImportObject without classification. The ImportObjectHandler passes command.classification into store.add. This satisfies invariants 12, 23, and 25.

Who generates object_id: the service, immediately before building ImportObjectCommand, as f"{category}.{subcategory}.{uuid4().hex[:12]}". The handler never generates IDs.

Definition of Done:

    ImportApplicationService requires task_manager; raises ValueError if None.

    STL Mesh end-to-end with NoOpTaskManager: generated STL → submit() → on_result → store.contains and scene.contains.

    STL Mesh end-to-end with QtTaskManager: same outcome, real worker thread, on_progress reaching the GUI thread.

    Atomicity test: scene.add raises → store.contains == False and scene.contains == False.

    Cancellation test: cancel at the instant of completion → no commit.

    ImportCancelled raised on pre-commit cancellation; no object persisted.

    Handler errors translated to ImportOperationError subclasses; no infrastructure exception leaks.

    geometric_type mismatch → ImportCompatibilityError; no commit.

    ObjectListWidget shows display name and classification via get_record().

    The 3D Viewport renders the imported Mesh after commit.

    + opens the dialog in production; dialog produces ImportRequest; service executes; Object List and Workspace refresh exactly once.

    Full validation sequence green; baseline recorded in next_steps.md §4.

Estimated tests: ~30.
Delivery 4B.3.4 — DICOM migration and volumetric views

Purpose: migrate the existing Volume → DICOM path to the same Unified Import
contracts and service after the Mesh vertical slice is green.

Files (new):

| Path | Contents |
|---|---|
| `src/cranioz/application/importing/handlers/dicom.py` | `DicomImportHandler`, reusing the existing reader/validator/sorter/calibrator |
| `tests/unit/application/importing/test_dicom_handler.py` | DICOM handler and error translation |
| `tests/integration/importing/test_import_volume_dicom.py` | synthetic DICOM → service → commit → MPR/3D |

Files (modified):

| Path | Change |
|---|---|
| `src/cranioz/application/importing/definitions/categories/volume.toml` | DICOM enabled with `accepted_formats=["dcm"]`, `source_types=["file_collection","directory"]` |
| `src/cranioz/ui/main_window.py` | remove the DICOM-only `QFileDialog` workflow and handler registration |
| `src/cranioz/application/scene/commands/scene_commands.py` | remove `ImportDicomSeriesCommand` |
| `src/cranioz/application/scene/handlers/scene_handlers.py` | remove `ImportDicomSeriesHandler`; keep `ImportObjectHandler` as the commit path |
| `tests/integration/scene/test_import_dicom.py` | rewrite against the shared pipeline |
| `tests/integration/ui/test_main_window_import.py` | assert the shared dialog/service path |

Definition of Done:

- DICOM preparation runs through `TaskManager`; no DICOM parsing occurs on the GUI thread.
- Imported DICOM adds one `Volume` to `DomainObjectStore` and Scene through `ImportObjectCommand`.
- Classification is `volume/dicom`; provenance and warnings are retained in the active session.
- The Object List shows the imported Volume with canonical display metadata.
- MPR and 3D views show the imported Volume after commit.
- Invalid, cancelled, and partially failing imports leave store and Scene unchanged.
- No PatientName or PatientID appears in logs, warnings, or stored import metadata.
- The temporary `MainWindow` DICOM path is removed.
- Full validation sequence green; baseline recorded in next_steps.md §4.

Estimated tests: ~25 plus one rewritten DICOM integration test.

Delivery 4B.3.5+ — Additional categories

Each category is an incremental delivery following the same pattern: TOML enabled, handler, unit tests, end-to-end test. No change to the dialog or selectors. This is where invariant 35 is validated in practice.
Category	Notes
Radiographs	Panoramic, Cephalometric, Intraoral; reconstruction subcategories may be deferred
Scans	Face, Arches, Photogrammetry
Photographs	Face, Intraoral
Graphs	Smile template
Meshes	3D objects; online deferred
Teeth	Teeth
Dental Implants	Implants, Resources
Facial Implants	Mandibular angle, Zygomatic, Paranasal, Mento
5. Provisional policies recorded by this slice

The following behaviors are chosen now so that absence of a dedicated ADR does not silently become the policy:
Policy	Provisional decision	Recorded as
Source persistence	External Reference (no copy; ImportMetadata.source_reference stores the file/directory name, never the absolute path)	ImportWarning(code="source_external_reference") on every ImportResult
DICOM privacy	No PatientName/PatientID in logs, warnings, or ImportMetadata; verified by test	Test in 4B.3.4
Classification ownership	StoredObject in DomainObjectStore	4B.3.1 contract
Classification assignment	Service, from request.context	4B.3.3
Atomicity	Explicit compensation in ImportObjectHandler	4B.3.3 test
Session durability	Imported objects and metadata are available for the active session only	Phase 8 persistence work
View synchronization	Explicit refresh after commit until Scene events are implemented	4B.3.3/4B.3.4 tests
6. Test strategy
Layer	Tool	Purpose
Contracts	pytest	Immutability, equality, defaults
Definitions	pytest + tmp_path	Loader, schema validation, error messages
Registry	pytest	Availability, missing handler, diagnostics
Progress surface	pytest-qt + NoOpTaskManager	Six states, four callbacks
Dialog	pytest-qt + injected fake registry	Enable/disable, panel transitions, initial_context
Handlers	pytest + synthetic fixtures	STL Mesh in 4B.3.3; DICOM (_write_synthetic_dcm) in 4B.3.4
Service	pytest + NoOpTaskManager	Validation, cancellation, error translation
Pipeline (deterministic)	pytest + NoOpTaskManager	End-to-end contract
Pipeline (real async)	pytest + QtTaskManager	Worker → GUI → commit
Object Manager	pytest-qt	Display name, classification, metadata through the canonical read record
Mesh View	pytest-qt + Viewport3DView	Imported STL appears after commit; no direct file parsing by the View
Volume Views	pytest-qt + MPR/3D	Imported DICOM Volume appears after commit
Atomicity	pytest + failing Scene	Store/Scene consistency
Privacy	caplog	No PHI in logs
7. Validation sequence

After every delivery, run from the repository root:
powershell

.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q

Record date, test counts, skips, and tool results in next_steps.md §4 before closing the delivery.
8. Baseline projection
Delivery	Tests added	Cumulative (approx.)
Pre-4B.3	—	2301 passed, 2 skipped
4B.3.0	~15	~2316
4B.3.1	~45	~2361
4B.3.2	~25	~2386
4B.3.3	~30	~2416
4B.3.4	~25 + 1 rewritten	~2441
4B.3.5+	incremental	—

The baseline in next_steps.md §4 is updated only after 4B.3.4 closes the
initial Mesh + DICOM import slice.
9. Risks and mitigations
Risk	Mitigation
DomainObjectStore evolution breaks existing callers	get() unchanged; get_record() additive; add() new kwargs optional; full test suite validates
QtTaskManager integration test requires QApplication + QThreadPool	Fixture in tests/integration/importing/conftest.py; marked @pytest.mark.integration
EditorContext extension affects LayoutBuilder and Workspace	Add optional field; forward through shared_context; test builder with extras
QFileDialog blocks headless CI	Unit tests mock QFileDialog; integration tests use fixtures
Cancellation after on_result	Documented; surface disables Cancel in terminal states; test asserts no commit
TOML loading in tests	loader.load_categories(base_path=...) injection; production uses importlib.resources
Unsupported formats advertised	Enable only formats with readers and tests; STL-only initial Scans path
Temporary DICOM coexistence	Keep the existing DICOM path until 4B.3.4; remove it in the same delivery that lands unified DICOM coverage
10. Definition of Done — Slice 4B.3

The slice closes when all of the following are true:

    Every invariant in §3 is either enforced with named tests or explicitly deferred with recorded justification.

    A user imports an STL Mesh through the + button in the Object List; the object appears in the list with its classification and in the 3D Viewport.

    A user imports a DICOM series through the same flow; the object appears in the list and in MPR/3D views.

    The Import Application Service rejects invalid requests with typed errors; no partial Scene state is observable.

    Atomicity between DomainObjectStore and Scene is demonstrated by a test that forces scene.add to fail.

    The dialog contains no category-specific logic; adding a category is a TOML + handler addition.

    ImportDicomSeriesCommand and ImportDicomSeriesHandler are removed; test_import_dicom.py has been rewritten for the new pipeline.

    Provisional policies from §5 are recorded in next_steps.md §5 as open follow-ups requiring dedicated ADRs.

    Full validation sequence is green; baseline recorded in next_steps.md §4.

    next_steps.md §2 and §3 reflect the closed slice and the next queue entry.

    implementation_plan.md baseline is updated only if the new evidence supersedes the recorded baseline.

Anexo A — Application contracts
python

# application/importing/contracts.py

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, NewType

CategoryId = NewType("CategoryId", str)
SubcategoryId = NewType("SubcategoryId", str)
HandlerId = NewType("HandlerId", str)
ObjectId = NewType("ObjectId", str)
ProjectId = NewType("ProjectId", str)


class GeometricType(StrEnum):
    SCALAR_VOLUME = "scalar_volume"
    MESH = "mesh"
    MESH_COLLECTION = "mesh_collection"
    IMAGE_2D = "image_2d"
    DOCUMENT = "document"


class ImportOrigin(StrEnum):
    FROM_FILE = "from_file"


class SourceStructure(StrEnum):
    FILE = "file"
    FILES = "files"
    DIRECTORY = "directory"
    COMPOUND = "compound"


@dataclass(frozen=True, kw_only=True)
class ObjectClassification:
    category: CategoryId
    subcategory: SubcategoryId


@dataclass(frozen=True, kw_only=True)
class ImportContext:
    project_id: ProjectId
    category: CategoryId
    subcategory: SubcategoryId


@dataclass(frozen=True, kw_only=True)
class ImportSource:
    origin: ImportOrigin
    structure: SourceStructure
    paths: tuple[Path, ...] = ()


@dataclass(frozen=True, kw_only=True)
class ImportOptions:
    pass


@dataclass(frozen=True, kw_only=True)
class ImportWarning:
    code: str
    message: str


@dataclass(frozen=True, kw_only=True)
class ImportMetadata:
    source_name: str
    source_format: str
    source_reference: str
    imported_at: datetime
    source_hash: str | None = None
    units: str | None = None
    coordinate_system: str | None = None
    processing_notes: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class ImportRequest:
    context: ImportContext
    source: ImportSource
    options: ImportOptions


@dataclass(frozen=True, kw_only=True)
class ImportResult:
    object_id: ObjectId
    geometric_type: GeometricType
    classification: ObjectClassification
    metadata: ImportMetadata
    warnings: tuple[ImportWarning, ...] = ()

python

# application/importing/handler.py

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from cranioz.application.importing.contracts import (
    GeometricType,
    ImportMetadata,
    ImportRequest,
    ImportWarning,
)
from cranioz.application.tasks.base import CancelToken


@dataclass(frozen=True, kw_only=True)
class PreparedImportObject:
    payload: Any
    geometric_type: GeometricType
    metadata: ImportMetadata
    warnings: tuple[ImportWarning, ...] = ()


@runtime_checkable
class ImportHandler(Protocol):
    def process(
        self,
        request: ImportRequest,
        progress: Callable[[float], None],
        cancel_token: CancelToken,
    ) -> PreparedImportObject: ...

python

# domain/scene/domain_object_store.py (evolution)

from dataclasses import dataclass
from typing import Any

from cranioz.application.importing.contracts import (
    ImportMetadata,
    ObjectClassification,
)


@dataclass(frozen=True, kw_only=True)
class StoredObject:
    display_name: str
    payload: Any
    classification: ObjectClassification | None = None
    metadata: ImportMetadata | None = None


class DomainObjectStore:
    def __init__(self) -> None: ...

    def add(
        self,
        object_id: str,
        payload: Any,
        *,
        display_name: str,
        classification: ObjectClassification | None = None,
        metadata: ImportMetadata | None = None,
    ) -> None: ...

    def get(self, object_id: str) -> Any: ...
    def get_record(self, object_id: str) -> StoredObject: ...
    def contains(self, object_id: str) -> bool: ...
    def list_ids(self) -> tuple[str, ...]: ...
    def remove(self, object_id: str) -> None: ...

python

# application/scene/commands/scene_commands.py (addition)

@dataclass(frozen=True, kw_only=True)
class ImportObjectCommand(Command):
    scene_id: str
    object_id: ObjectId
    display_name: str
    payload: Any
    classification: ObjectClassification
    metadata: ImportMetadata

python

# application/scene/handlers/scene_handlers.py (addition)

class ImportObjectHandler:
    def __init__(self, scene: Scene, store: DomainObjectStore) -> None: ...

    def handle(self, command: ImportObjectCommand) -> None:
        self._store.add(
            command.object_id,
            command.payload,
            display_name=command.display_name,
            classification=command.classification,
            metadata=command.metadata,
        )
        try:
            self._scene.add_object(command.object_id)
        except Exception:
            self._store.remove(command.object_id)
            raise

Anexo B — Error taxonomy
python

# application/importing/errors.py

class ImportOperationError(Exception):
    """Base of all import-operation failures."""


class ImportDefinitionError(ImportOperationError): ...
class ImportHandlerUnavailable(ImportOperationError): ...
class ImportSourceNotFound(ImportOperationError): ...
class ImportSourceError(ImportOperationError): ...
class UnsupportedImportFormat(ImportOperationError): ...
class ImportGeometryError(ImportOperationError): ...
class ImportCompatibilityError(ImportOperationError): ...
class ImportClassificationError(ImportOperationError): ...
class ImportIntegrationError(ImportOperationError): ...
class ImportCancelled(ImportOperationError): ...
class ImportStorageError(ImportOperationError): ...

ImportOperationError is deliberately distinct from Python's built-in ImportError. No name collides with a builtin.
Anexo C — Initial STL Mesh validation criteria

The first operational Mesh handler reuses `read_stl` and records:

- Source exists, is readable, and produces at least one triangle.
- Result is a canonical `Mesh`.
- Vertex and face arrays satisfy existing `Mesh` invariants.
- STL carries no unit metadata. The requested/default scale and coordinate
  frame must be recorded as an explicit import warning when assumptions are
  made.
- Empty, malformed, or non-triangular sources translate to
  `ImportSourceError` or `ImportGeometryError`.
- Geometric type must equal `mesh` before commit.
- The committed object retains display name, classification
  `scans/arches`, import metadata, and warnings for the active session.
Anexo D — Provisional policy register

These policies are adopted by this slice and must be recorded in next_steps.md §5 as follow-ups requiring dedicated ADRs:
Topic	Provisional decision	Open ADR
Source persistence	External Reference; source_reference stores name only, never absolute path	Storage policy ADR
DICOM privacy	No PHI in logs, warnings, or metadata	Privacy ADR
Atomicity strategy	Explicit compensation in ImportObjectHandler	Command transaction ADR (only if cross-aggregate compensation is formalized)
Classification persistence	StoredObject in DomainObjectStore	Persistence format ADR (when project serialization is touched)
Object payload persistence	Active-session only in 4B.3	Project-wide persistence ADR / Phase 8
View synchronization	Explicit refresh after commit	Scene event and rendering-adapter ADR
