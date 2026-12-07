# Slice 4B.3 — Unified Import and Object Lifecycle Foundation

**Document type:** Slice plan
**Status:** In Progress (4B.3.0, 4B.3.1 Closed; 4B.3.2 In Progress)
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
| Generic task progress surface (shared, not import-specific) | 4B.3.0 |
| Application contracts: `ImportContext`, `ImportRequest`, `ImportSource`, `ImportOptions`, `ImportResult`, `ImportMetadata`, `ObjectClassification`, `ImportWarning` | 4B.3.1 |
| Error taxonomy rooted at `ImportOperationError` | 4B.3.1 |
| Import definitions (TOML), schema validation, loader, and format-honest availability | 4B.3.1 |
| Import registry and explicit handler registration | 4B.3.1 |
| `StoredObject` in `DomainObjectStore` | 4B.3.1 |
| Canonical Scene/Object Manager read record | 4B.3.1 |
| `ImportObjectCommand` (compensated commit across store and Scene) | 4B.3.1 (def) / 4B.3.3 (use) |
| Unified Import Window + reusable selectors (Model B) | 4B.3.2 (In Progress) |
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

The first operational definition is `scans.arches` with `accepted_formats =
["stl"]`. The existing `read_stl` reader is the only production Mesh reader.
OBJ and PLY remain disabled until concrete readers, validation, and tests
exist.

`volume.dicom` is enabled only in Delivery 4B.3.4 after the Mesh vertical slice
is green. VTI and the remaining Volume formats are explicitly deferred. The
registry never exposes a definition without an operational handler.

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
**Status:** **In Progress (UI components delivered; integration pending).**

**Design Divergence Note:** 
Based on visual mockups provided on 2026-12-07, the UI design was adjusted
from the textual plan. Instead of separate category/subcategory lists on the
left and origin on the right, the left panel contains a hierarchical tree
(`ImportCategoryTree`) and an origin selector (`ImportOriginSelector`), while
the right panel handles the source selection (`ImportSourcePanel`). The rich
preview and "Current Items" cards shown in the mockups are deferred to
4B.3.3+ as they require readers and `SceneQuery`.

**Files (new, status):**
| Path | Status | Contents |
|---|---|---|
| `src/cranioz/ui/dialogs/system/import_contracts.py` | **Done** | UI re-exports |
| `src/cranioz/ui/dialogs/system/import_category_tree.py` | **Done** | `ImportCategoryTree` |
| `src/cranioz/ui/dialogs/system/import_origin_selector.py` | **Done** | `ImportOriginSelector` |
| `src/cranioz/ui/dialogs/system/import_source_panel.py` | **Done** | `ImportSourcePanel` |
| `src/cranioz/ui/dialogs/system/import_objects_dialog.py` | *Pending* | `ImportObjectsDialog(BaseDialog[ImportRequest])` |
| `tests/unit/ui/dialogs/system/...` | *Partial* | Selector tests done; Dialog tests pending |

**Files (modified, status):**
| Path | Status | Change |
|---|---|---|
| `src/cranioz/editors/core/editor/editor_context.py` | **Done** | Add optional `import_registry` |

**Behavior (as implemented for UI components):**
- The `ImportCategoryTree` reads categories and available subcategories directly
  from the injected `ImportRegistry`. It fires `selection_changed` with the
  selected category/subcategory or `(None, None)`.
- The `ImportOriginSelector` dynamically populates from `ImportOrigin`. It
  enables `FROM_FILE` and disables `FROM_PROJECT` (with a tooltip indicating it
  is planned).
- The `ImportSourcePanel` reacts to the `source_structure` of the selected
  subcategory. It uses static `QFileDialog` methods (for testability),
  populates filters from `accepted_formats`, and emits `source_changed`.
- No `if category == ...` conditionals exist anywhere in these components.

**Definition of Done:**
- [x] EditorContext accepts `import_registry`.
- [x] Tree populates correctly and emits valid selections.
- [x] Origin selector filters origins and disables future ones.
- [x] Source panel handles file/directory/compound cases.
- [x] UI components use `TranslationService` via `tr(...)`.
- [ ] Dialog produces an immutable `ImportRequest` on accept.
- [ ] `retranslate_ui()` updates the dialog without losing state.
- [ ] Tests pass across the UI components. (Baseline: +25 tests passed).

### Delivery 4B.3.3 — Import application service and Mesh vertical slice

**Purpose:** deliver the execution pipeline end-to-end with Scans → Arches →
STL → Mesh. Connect the `+` button to the dialog and the dialog to the service.
**Status:** **Queued.**

*(Details retained from previous version; not repeated here).*

### Delivery 4B.3.4 — DICOM migration and volumetric views

**Purpose:** migrate the existing Volume → DICOM path to the same Unified Import
contracts and service after the Mesh vertical slice is green.
**Status:** **Queued.**

*(Details retained from previous version; not repeated here).*

---

## 5. Provisional policies recorded by this slice

*(Details retained from previous version, including Source persistence, DICOM privacy, Classification ownership, Atomicity, Session durability, View synchronization).*

---

## 6. Test strategy

| Layer | Tool | Purpose |
|---|---|---|
| Contracts | pytest | Immutability, equality, defaults |
| Definitions | pytest + tmp_path | Loader, schema validation, error messages |
| Registry | pytest | Availability, missing handler, diagnostics |
| Progress surface | pytest-qt + NoOpTaskManager | Six states, four callbacks |
| Dialog UI components | pytest-qt + `fake_registry` fixture | Tree population, selection, source panel |
| Dialog integration | pytest-qt + `fake_registry` fixture | Accept/Cancel flow, validation, `_build_request()` |
| Handlers | pytest + synthetic fixtures | STL Mesh in 4B.3.3; DICOM in 4B.3.4 |
| Service | pytest + NoOpTaskManager | Validation, cancellation, error translation |
| Pipeline (deterministic) | pytest + NoOpTaskManager | End-to-end contract |
| Pipeline (real async) | pytest + QtTaskManager | Worker → GUI → commit |
| Object Manager | pytest-qt | Display name, classification, metadata |
| Mesh View | pytest-qt + Viewport3DView | Imported STL appears after commit |
| Volume Views | pytest-qt + MPR/3D | Imported DICOM Volume appears after commit |
| Atomicity | pytest + failing Scene | Store/Scene consistency |
| Privacy | caplog | No PHI in logs |

---

## 7. Validation sequence

After every delivery, run from the repository root:
```powershell
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q