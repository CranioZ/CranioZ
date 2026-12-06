# Slice 4B.3 — Unified Import Window

**Document type:** Slice plan
**Status:** Ready for implementation
**Phase:** 4B — Import & Visualization UI
**Slice:** 4B.3 — Unified Import Window
**Depends on:** Phases 0–4A complete; Delivery 4 closed (baseline 2301 passed, 2 skipped)
**Authoritative sources:**
- `implementation_plan.md` §8.1 (phase scope)
- `architecture/dialogs.md` (dialog contracts)
- `architecture/Unified Import Window.md` (architectural specification)
- ADR-0007 (Commands and Transactions)
- ADR-0008 (Scene and DomainObjectStore)
- ADR-0011 (Threading and Task Execution)
- ADR-0016 (index synchronization pattern)
- `architecture/imaging/medical-imaging-infrastructure.md` §2.2, §10 (VTI scope boundary)
**Last updated:** 2026-12-06

---

## 1. Objective

Deliver the **Unified Import Window** defined by `Unified Import Window.md`, proving the pipeline end-to-end with Volume → DICOM before opening to other categories.

The slice respects every invariant of the specification. It must not introduce a second import window, must not infer clinical classification from file extensions, and must not leave partially committed objects in the Scene.

---

## 2. Scope

### 2.1 In scope

| Area | Delivered in |
|---|---|
| Generic task progress surface (shared, not import-specific) | 4B.3.0 |
| Application contracts: `ImportContext`, `ImportRequest`, `ImportSource`, `ImportOptions`, `ImportResult`, `ImportMetadata`, `ObjectClassification`, `ImportWarning` | 4B.3.1 |
| Error taxonomy rooted at `ImportOperationError` | 4B.3.1 |
| Import definitions (TOML), schema validation, loader | 4B.3.1 |
| Import registry and explicit handler registration | 4B.3.1 |
| `StoredObject` in `DomainObjectStore` (payload + classification + metadata) | 4B.3.1 |
| `ImportObjectCommand` (transactional commit across store and Scene) | 4B.3.1 (definition) / 4B.3.3 (use) |
| Unified Import Window + reusable selectors (Model B) | 4B.3.2 |
| Import Application Service with asynchronous `submit() -> TaskHandle` | 4B.3.3 |
| Volume → DICOM handler end-to-end | 4B.3.3 |
| Volume → VTI handler end-to-end | 4B.3.3 (after DICOM proves the pipeline) |
| `+` integration in `ObjectListEditor` | 4B.3.3 |
| `ImportDicomSeriesCommand` removal and `test_import_dicom.py` rewrite | 4B.3.3 |
| `medical-imaging-infrastructure.md` §2.2 and §10 amendment recording VTI introduction | 4B.3.3 |
| Atomicity test between store and Scene | 4B.3.3 |

### 2.2 Out of scope (deferred)

| Item | Deferred to |
|---|---|
| Additional import origins (`From Project`, `Online`) | Slice 4B.4 |
| File picker with favorites/shortcuts | Slice 4B.4 |
| Categories beyond Volume: Radiographs, Scans, Photographs, Graphs, Meshes, Teeth, Dental Implants, Facial Implants | Slice 4B.4 and later |
| Batch import (multiple `ImportRequest` in one operation) | Not scheduled |
| Undo/redo of imports | Requires dedicated ADR |
| DICOM privacy / anonymization policy | Requires dedicated ADR |
| Source persistence policy (External Reference vs Managed Copy) | Requires dedicated ADR; provisional behavior is External Reference |
| NIfTI, NRRD, VTK, MetaImage readers | Future interoperability |
| Compressed DICOM transfer syntaxes | Future imaging work |
| Persistent per-object classification (stored in project file) | Future persistence work |

### 2.3 Package naming

The application subpackage is **`application/importing/`**, not `application/import/`. `import` is a Python reserved word and cannot appear in an import path. Tests mirror the naming: `tests/unit/application/importing/`, `tests/integration/importing/`.

### 2.4 VTI scope resolution

`medical-imaging-infrastructure.md` §2.2 and §10 state that VTI import is not part of the initial imaging scope. `Unified Import Window.md` shows VTI as `enabled=true`.

**Resolution:** the Unified Import Window specification governs the import capability for this slice. VTI is implemented as a Volume subcategory with its own handler, because:

1. VTI is VTK-native; the `Volume` model already round-trips through `vtkImageData`.
2. The VTI reader is a thin adapter (`vtkXMLImageDataReader`), not a new imaging foundation.
3. The DICOM series remains the canonical clinical source.

The `medical-imaging-infrastructure.md` amendment in Delivery 4B.3.3 records the introduction, the exact validation criteria, and the assumption policy (see Anexo D). Without that amendment, the slice does not close.

---

## 3. Architectural invariants

Every invariant of `Unified Import Window.md` is listed. Each is either **enforced** in a delivery with named tests, or **explicitly deferred** with justification.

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
| 22 | Handlers perform category/format-specific processing | Enforced 4B.3.3 — `DicomImportHandler`, `VtiImportHandler` |
| 23 | Geometry independent of clinical classification | Enforced 4B.3.3 — handlers return `PreparedImportObject` without classification; service assigns it |
| 24 | Result geometric type compatible with definition | Enforced 4B.3.3 — service validates before commit |
| 25 | Classification and provenance retained with object | Enforced 4B.3.1 (`StoredObject`) + 4B.3.3 (persistence) |
| 26 | Scene integration consistent (membership + classification + metadata) | Enforced 4B.3.3 — `ImportObjectHandler` |
| 27 | Object Manager reads through Scene read contracts | Enforced 4B.3.3 — `ObjectListWidget` via `get_record()` |
| 28 | Object Manager does not parse files or infer classification | Enforced 4B.3.3 — widget reads `StoredObject` only |
| 29 | No partially committed objects | Enforced 4B.3.3 — `ImportObjectHandler` compensation test |
| 30 | Execution does not block UI | Enforced 4B.3.0 + 4B.3.3 — `TaskManager` |
| 31 | Reuses existing `TaskManager` | Enforced 4B.3.0 — no new task infrastructure |
| 32 | Cancellation leaves no partial Scene state | Enforced 4B.3.3 — deterministic cancellation window (Anexo E) |
| 33 | Modules/Editors use shared contracts | Enforced 4B.3.2 — `ObjectListEditor` |
| 34 | Compatible with Command architecture | Enforced 4B.3.3 — `ImportObjectCommand` |
| 35 | Adding a category does not require a new window | Architectural property validated in 4B.3.4+; declared now and tested incrementally as each new TOML lands |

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

Purpose: establish every application-level contract and the definition/registry infrastructure. Prepare DomainObjectStore to carry classification and metadata alongside the payload. No handlers, no UI, no service.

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
src/cranioz/application/importing/definitions/categories/scans.toml	declarations, disabled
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

Contracts: Anexo A (request/result), Anexo C (errors), plus:
python

@dataclass(frozen=True, kw_only=True)
class StoredObject:
    payload: Any
    classification: ObjectClassification | None = None
    metadata: ImportMetadata | None = None

class DomainObjectStore:
    def add(
        self,
        object_id: str,
        payload: Any,
        *,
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

    StoredObject is immutable; get() returns the payload; get_record() returns the record.

    DomainObjectStore.add with classification/metadata stores the record; remove removes the record.

    ImportObjectCommand and ImportObjectHandler exist but are not registered in the CommandBus yet.

    Full validation sequence green.

Estimated tests: ~45.
Delivery 4B.3.2 — Unified Import Window (UI only)

Purpose: the dialog and its five reusable components. It produces an ImportRequest but is not connected to production until 4B.3.3.

Files (new):
Path	Contents
src/cranioz/ui/dialogs/workspace/import_contracts.py	UI re-exports
src/cranioz/ui/dialogs/workspace/import_category_selector.py	ImportCategorySelector
src/cranioz/ui/dialogs/workspace/import_subcategory_selector.py	ImportSubcategorySelector
src/cranioz/ui/dialogs/workspace/import_origin_selector.py	ImportOriginSelector
src/cranioz/ui/dialogs/workspace/import_source_panel.py	ImportSourcePanel
src/cranioz/ui/dialogs/workspace/import_action_panel.py	ImportActionPanel
src/cranioz/ui/dialogs/workspace/import_objects_dialog.py	ImportObjectsDialog(BaseDialog[ImportRequest])
tests/unit/ui/dialogs/workspace/...	selector and dialog tests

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
Delivery 4B.3.3 — Import application service and Volume category

Purpose: the execution pipeline end-to-end, proven by Volume → DICOM first, then Volume → VTI. Connect the + button to the dialog and the dialog to the service.

Internal sequencing (must not be reordered):

    DICOM pipeline with NoOpTaskManager (contract tests).

    DICOM pipeline with QtTaskManager (real asynchronous flow).

    Atomicity between DomainObjectStore and Scene demonstrated.

    VTI handler and end-to-end test.

Files (new):
Path	Contents
src/cranioz/application/importing/service.py	ImportApplicationService
src/cranioz/application/importing/handlers/__init__.py	handler registration entry point
src/cranioz/application/importing/handlers/dicom.py	DicomImportHandler
src/cranioz/application/importing/handlers/vti.py	VtiImportHandler
tests/unit/application/importing/test_service.py	service contract tests
tests/unit/application/importing/test_dicom_handler.py	handler unit tests
tests/unit/application/importing/test_vti_handler.py	handler unit tests
tests/integration/importing/test_import_volume_dicom.py	end-to-end
tests/integration/importing/test_import_volume_vti.py	end-to-end
tests/integration/importing/test_import_atomicity.py	store/scene atomicity
tests/integration/importing/test_import_qt_task_manager.py	real QtTaskManager flow

Files (modified):
Path	Change
src/cranioz/application/importing/definitions/categories/volume.toml	dicom and vti → enabled=true
src/cranioz/editors/builtin/object_list/editor.py	connect import_requested → _open_import_dialog()
src/cranioz/editors/builtin/object_list/widget.py	surface classification via get_record()
src/cranioz/application/services/container.py	register ImportApplicationService
src/cranioz/application/scene/commands/scene_commands.py	remove ImportDicomSeriesCommand
src/cranioz/application/scene/handlers/scene_handlers.py	remove ImportDicomSeriesHandler; register ImportObjectHandler
tests/integration/scene/test_import_dicom.py	rewrite for the new pipeline (same file name)
docs/architecture/imaging/medical-imaging-infrastructure.md	amend §2.2 and §10 (Anexo D)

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
                      classification=..., metadata=...)
            scene.add(object_id)
            on failure of scene.add: store.remove(object_id) and raise
        |
        v
on_result(ImportResult) -> TaskProgressSurface + ObjectListWidget.refresh()

Cancellation window (deterministic):

    Task.run returns; TaskManager invokes on_result on the GUI thread.

    Before dispatching ImportObjectCommand, the service checks the TaskHandle.state. If CANCELLED, it raises ImportCancelled and does not commit.

    Once ImportObjectCommand is dispatched, cancellation has no effect: the Command is transactional and terminates or rolls back.

A dedicated test exercises "cancel at the instant of completion": the task returns, and handle.cancel() is called between run returning and on_result. The service must not commit.

Atomicity (compensation):

ImportObjectHandler.handle performs store.add then scene.add. If scene.add raises, the handler calls store.remove(object_id) and re-raises. The ImportObjectCommand fails, the transaction rolls back via CommandBus, and the store ends in its prior state. A dedicated test injects a scene.add that raises and asserts that store.contains(object_id) is False and no object appears in the Scene.

The choice of explicit compensation (not Transaction-level rollback) is recorded because the current Transaction contract does not expose cross-aggregate compensation. If ADR-0007 is amended to provide it, ImportObjectHandler can migrate without changing the external contract.

Who assigns classification: the service, from request.context. Handlers return PreparedImportObject without classification. The ImportObjectHandler passes command.classification into store.add. This satisfies invariants 12, 23, and 25.

Who generates object_id: the service, immediately before building ImportObjectCommand, as f"{category}.{subcategory}.{uuid4().hex[:12]}". The handler never generates IDs.

Definition of Done:

    ImportApplicationService requires task_manager; raises ValueError if None.

    DICOM end-to-end with NoOpTaskManager: _write_synthetic_dcm → submit() → on_result → store.contains and scene.contains.

    DICOM end-to-end with QtTaskManager: same outcome, real worker thread, on_progress reaching the GUI thread.

    Atomicity test: scene.add raises → store.contains == False and scene.contains == False.

    Cancellation test: cancel at the instant of completion → no commit.

    ImportCancelled raised on pre-commit cancellation; no object persisted.

    Handler errors translated to ImportOperationError subclasses; no infrastructure exception leaks.

    geometric_type mismatch → ImportCompatibilityError; no commit.

    VTI end-to-end with the validation criteria of Anexo D.

    ObjectListWidget shows classification via get_record().

    + opens the dialog in production; dialog produces ImportRequest; service executes; list refreshes.

    ImportDicomSeriesCommand and ImportDicomSeriesHandler removed.

    test_import_dicom.py rewritten against the new pipeline (same file name).

    medical-imaging-infrastructure.md §2.2 and §10 amended (Anexo D content).

    Privacy test: caplog scan confirms no PatientName or PatientID in import logs.

    Full validation sequence green; baseline recorded in next_steps.md §4.

Estimated tests: ~35 + one rewritten file.
Delivery 4B.3.4+ — Additional categories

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
DICOM privacy	No PatientName/PatientID in logs, warnings, or ImportMetadata; verified by test	Test in 4B.3.3
VTI units	Assume mm	ImportWarning(code="unit_assumed_mm")
VTI orientation	Assume RAS	ImportWarning(code="orientation_assumed_ras"); direction_non_trivial when applicable
Classification ownership	StoredObject in DomainObjectStore	4B.3.1 contract
Classification assignment	Service, from request.context	4B.3.3
Atomicity	Explicit compensation in ImportObjectHandler	4B.3.3 test
6. Test strategy
Layer	Tool	Purpose
Contracts	pytest	Immutability, equality, defaults
Definitions	pytest + tmp_path	Loader, schema validation, error messages
Registry	pytest	Availability, missing handler, diagnostics
Progress surface	pytest-qt + NoOpTaskManager	Six states, four callbacks
Dialog	pytest-qt + injected fake registry	Enable/disable, panel transitions, initial_context
Handlers	pytest + synthetic fixtures	DICOM (_write_synthetic_dcm), VTI (generated)
Service	pytest + NoOpTaskManager	Validation, cancellation, error translation
Pipeline (deterministic)	pytest + NoOpTaskManager	End-to-end contract
Pipeline (real async)	pytest + QtTaskManager	Worker → GUI → commit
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
4B.3.3	~35 + 1 rewritten	~2421
4B.3.4+	incremental	—

The baseline in next_steps.md §4 is updated only after 4B.3.3 closes the slice.
9. Risks and mitigations
Risk	Mitigation
DomainObjectStore evolution breaks existing callers	get() unchanged; get_record() additive; add() new kwargs optional; full test suite validates
QtTaskManager integration test requires QApplication + QThreadPool	Fixture in tests/integration/importing/conftest.py; marked @pytest.mark.integration
EditorContext extension affects LayoutBuilder and Workspace	Add optional field; forward through shared_context; test builder with extras
QFileDialog blocks headless CI	Unit tests mock QFileDialog; integration tests use fixtures
Cancellation after on_result	Documented; surface disables Cancel in terminal states; test asserts no commit
TOML loading in tests	loader.load_categories(base_path=...) injection; production uses importlib.resources
VTI scope conflict	Amendment in 4B.3.3 with validation criteria and assumption policy
Deprecated command removal	Removal is part of 4B.3.3; no coexistence period
10. Definition of Done — Slice 4B.3

The slice closes when all of the following are true:

    Every invariant in §3 is either enforced with named tests or explicitly deferred with recorded justification.

    A user imports a DICOM series through the + button in the Object List; the object appears in the list with its classification.

    A user imports a VTI file through the same flow.

    The Import Application Service rejects invalid requests with typed errors; no partial Scene state is observable.

    Atomicity between DomainObjectStore and Scene is demonstrated by a test that forces scene.add to fail.

    The dialog contains no category-specific logic; adding a category is a TOML + handler addition.

    medical-imaging-infrastructure.md §2.2 and §10 are amended to record VTI introduction and validation criteria.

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
            classification=command.classification,
            metadata=command.metadata,
        )
        try:
            self._scene.add(command.object_id)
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
Anexo C — VTI validation criteria (amendment content)

The medical-imaging-infrastructure.md amendment records:

    Presence: the file yields a vtkImageData with a scalar array. Absence → ImportSourceError.

    Dimensions: all > 0. Otherwise → ImportSourceError.

    Spacing: all > 0. Otherwise → ImportSourceError.

    Origin: all components finite. Otherwise → ImportSourceError.

    Direction: determinant ≠ 0. Otherwise → ImportSourceError.

    Scalar type: int16, uint16, float32, or float64. Otherwise → UnsupportedImportFormat.

    Data–geometry association: the scalar array is the active array; no multi-component ambiguity.

    Units: VTI does not carry units. Assume millimetres; emit ImportWarning(code="unit_assumed_mm").

    Orientation: VTI does not carry LPS/RAS. Assume the direction matrix is already in RAS (CranioZ internal convention); emit ImportWarning(code="orientation_assumed_ras"). If the direction is not approximately identity or a pure rotation, also emit ImportWarning(code="direction_non_trivial").

    Volume compatibility: dimensions, spacing, origin, and direction map to VolumeGeometry without ambiguity.

The amendment states that DICOM series remain the canonical clinical source, and that VTI is an interoperability entry point introduced by Slice 4B.3.
Anexo D — Provisional policy register

These policies are adopted by this slice and must be recorded in next_steps.md §5 as follow-ups requiring dedicated ADRs:
Topic	Provisional decision	Open ADR
Source persistence	External Reference; source_reference stores name only, never absolute path	Storage policy ADR
DICOM privacy	No PHI in logs, warnings, or metadata	Privacy ADR
VTI units	Assumed mm, warned	Imaging interoperability ADR
VTI orientation	Assumed RAS, warned	Imaging interoperability ADR
Atomicity strategy	Explicit compensation in ImportObjectHandler	Command transaction ADR (only if cross-aggregate compensation is formalized)
Classification persistence	StoredObject in DomainObjectStore	Persistence format ADR (when project serialization is touched)