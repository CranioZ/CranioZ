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
- **Slice 4B.3.1 is closed (2026-12-06).** The import contracts, error
  taxonomy, handler protocol, TOML definitions, schema validation, loader,
  registry, and canonical `StoredObject` are implemented:
  - `src/cranioz/domain/scene/object_classification.py` — `ObjectClassification`
    value object (domain-owned; classification is a domain concept, not an
    application one).
  - `src/cranioz/application/importing/contracts.py` — `ImportContext`,
    `ImportRequest`, `ImportSource`, `ImportOptions`, `ImportResult`,
    `ImportMetadata`, `ImportWarning`, `GeometricType`, `ImportOrigin`,
    `SourceStructure`, and the `CategoryId`/`SubcategoryId`/`HandlerId`/
    `ObjectId`/`ProjectId` NewTypes. `ObjectClassification` is re-exported
    explicitly (`__all__`) from this module.
  - `src/cranioz/application/importing/errors.py` — `ImportOperationError`
    taxonomy (11 subclasses; none collides with a builtin, and the base is
    deliberately distinct from Python's built-in `ImportError`).
  - `src/cranioz/application/importing/handler.py` — `ImportHandler`
    Protocol and `PreparedImportObject`.
  - `src/cranioz/application/importing/definitions/` — `model.py`, `schema.py`,
    `loader.py`, and nine TOML categories (volume, scans, radiographs,
    photographs, graphs, meshes, teeth, dental_implants, facial_implants).
    `scans/arches` is declared with `enabled=false` and
    `accepted_formats=["stl"]`; `volume/dicom` is declared with
    `enabled=false` and `source_types=["file_collection","directory"]`.
    Both are enabled in 4B.3.3/4B.3.4 after their handlers exist. The
    schema's `_VALID_SOURCE_TYPES` accepts `file`, `files`, `file_collection`,
    `directory`, and `compound`; identifiers must be lowercase and match
    `^[a-z][a-z0-9_]*$`; duplicate subcategory ids are rejected.
  - `src/cranioz/application/importing/registry.py` — `ImportRegistry`
    filters by `enabled && handler registered`, logs missing handlers for
    enabled subcategories as developer warnings, omits the unavailable
    option, and omits categories with no available subcategory.
  - `src/cranioz/domain/scene/domain_object_store.py` — `StoredObject` record
    (`display_name`, `payload`, `classification`), `get_record()`, and
    keyword-only `display_name`/`classification` on `add()` with fallback to
    `object_id`. `get()` is unchanged (returns the payload only), so all
    existing callers continue to work.
  - `src/cranioz/application/scene/commands/scene_commands.py` —
    `ImportObjectCommand` (`import_metadata` field, `is_reversible=False`).
    Defined but **not** registered in the CommandBus until 4B.3.3.
  - `src/cranioz/application/scene/handlers/scene_handlers.py` —
    `ImportObjectHandler` with explicit store→Scene compensation
    (`store.add` then `scene.add_object`; on Scene failure, `store.remove`
    and re-raise). Defined but **not** registered in the CommandBus until
    4B.3.3.
  - `tests/architecture/test_dependency_boundaries.py` — `cranioz.application`
    added to the forbidden list for `domain`. No domain module imports
    `cranioz.application` today, so the rule passes.
- Slice 4B.3 scope has been revised after reconciling the Unified Import
  Window specification with the current implementation. The first operational
  import is `scans.arches` using STL/Mesh, followed by migration of the
  existing DICOM path to `volume.dicom`. VTI and additional categories are
  deferred.
- The current import paths remain transitional: DICOM is handled directly by
  `MainWindow`, STL is a debug command outside the Command System, and the
  Object List import button emits a signal with no production receiver.
- The current green full-suite baseline is **2412 passed, 2 skipped, 0 failed,
  12 warnings**, with clean `ruff check`, `ruff format --check` (742 files
  already formatted), and `mypy src` (367 source files) results. Details are
  recorded in Section 4. Functional product blockers are not recorded.
- The +68-test delta over the 4B.3.0 baseline decomposes as: ~55 new tests
  for the 4B.3.1 contracts, errors, definitions, registry, `StoredObject`,
  `ObjectClassification`, `DomainObjectStore` evolution, and
  `ImportObjectHandler` compensation; +1 `test_packaged_categories_load`;
  and ~12 tests that were previously masked by formatting/import-order
  drift and are now collected cleanly (same phenomenon as the +43 delta
  recorded for 4B.3.0).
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
| 2 | 4B.3.1 import contracts, definitions, registry, and StoredObject | **Done 2026-12-06** | Contracts and TOML registry tests pass; StoredObject carries display name, classification, and provenance without changing `get()` |
| 3 | 4B.3.2 Unified Import Window | **Next** | Dialog produces an immutable `ImportRequest` and contains no category-specific processing |
| 4 | 4B.3.3 STL Mesh vertical slice | Queued | `scans.arches` imports through the shared service into store + Scene; Object List and 3D Viewport show the object; store/Scene atomicity and cancellation are tested |
| 5 | 4B.3.4 DICOM migration | Queued | Existing synthetic-DICOM coverage moves to the shared service; MPR and 3D views show the imported Volume |
| 6 | Begin 4B.4 Object Manager operations | Blocked by 4B.3 | Rename, delete, visibility, lock, grouping, copy/paste/duplicate use canonical metadata and Commands |

### 3.1 Slice 4B.3 execution constraints

The next roadmap item is the import contracts, definitions, registry, and
canonical `StoredObject` record defined in Slice 4B.3.1 of
`import_objects_slice.md`. Execution must preserve this sequence:

- Shared progress surface before the import dialog. **(Delivered in 4B.3.0.)**
- Contracts, definitions, Registry, and canonical object records before any
  handler. **(Delivered in 4B.3.1.)**
- Unified dialog before production wiring.
- STL/Mesh end-to-end before DICOM migration.
- DICOM migration before additional categories.

`ImportObjectsDialog` must not be implemented before the shared progress
surface exists. That precondition is now satisfied (4B.3.0), and the
contracts/definitions/Registry/`StoredObject` foundation is in place
(4B.3.1). The next slice is the Unified Import Window (4B.3.2). 

The dialog returns an immutable request; the Import Application Service performs validation,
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

  
  powershell
  .venv\Scripts\python.exe -m ruff check .
  .venv\Scripts\python.exe -m ruff format --check
  .venv\Scripts\python.exe -m mypy src
  .venv\Scripts\python.exe -m pytest -q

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
2026-12-06, after closing Slice 4B.3.1 (import contracts,
definitions, registry, and canonical StoredObject):

2412 passed.

2 skipped.

0 failed.

12 warnings.

ruff check . clean.

ruff format --check clean; 742 files already formatted.

mypy src clean; 367 source files checked.

This is the current green full-suite baseline and supersedes the
2026-12-06 2344-pass baseline. The delta of +68 tests decomposes as:
~55 new tests for the 4B.3.1 contracts, error taxonomy, definitions
loader/schema/model, registry, ObjectClassification, StoredObject,
DomainObjectStore evolution, and ImportObjectHandler compensation;
+1 test_packaged_categories_load; and ~12 tests previously masked by
formatting/import-order drift that are now collected cleanly (same
phenomenon as the +43 delta recorded for 4B.3.0). The two skips
remain the known Block 5.5 toolbar tests in
tests/integration/ui/editors/test_tomography_editor_active_view.py.
The twelve warnings are the pre-existing VTK GetData deprecations in
src/cranioz/infrastructure/geometry/io/stl.py:146.

The same ruff format pass also reformatted Python code examples
inside docs/architecture/import_objets/import_objects.md and
docs/development/planning/import_objects_slice.md (indentation of
```python blocks only; semantics unchanged) and cleared the
pre-existing formatting/E501 drift in main_window.py,
menus/presentation.py, object_list/widget.py, and
test_object_list_editor.py.
```

Previous full-suite baseline (superseded)
2026-12-06, after closing Slice 4B.3.0 (shared progress surface and
TaskManager binding):

2344 passed.

2 skipped.

0 failed.

12 warnings.

ruff check . clean.

ruff format --check clean; 721 files already formatted.

mypy src clean; 357 source files checked.

This run is retained for history only; it is not the current baseline.
The +43-test delta over the 2301-pass baseline included the 24 new
tests in test_task_progress_surface.py (fixture calls widget.show()
so visibility assertions are meaningful, which unlocked additional
interaction coverage) plus additional tests previously masked by
import-order and formatting drift.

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
Import contracts, definitions, registry, and canonical StoredObject	Resolved 2026-12-06 (Slice 4B.3.1)	Section 2; application/importing/; domain/scene/object_classification.py; domain_object_store.StoredObject
Domain→application dependency boundary enforced in test	Resolved 2026-12-06 (Slice 4B.3.1)	Section 2; tests/architecture/test_dependency_boundaries.py
Duplicate Scene relationships are currently allowed	Deferred technical follow-up	scene.md section 14
AddObjectToSceneHandler does not validate DomainObjectStore membership	Deferred technical follow-up	scene.md section 7
RemoveObjectFromProjectCommand and handler are absent	Deferred technical follow-up	ADR-0008 section 2.3
Existing DICOM and debug-STL import paths bypass the unified workflow	Planned for 4B.3.3 and 4B.3.4	import_objects_slice.md sections 2 and 4
Object List import signal has no production receiver	Planned for 4B.3.3	ObjectListEditor integration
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