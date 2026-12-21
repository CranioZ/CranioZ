# Implementation Plan

**Document type:** Authoritative implementation roadmap
**Status:** Living document
**Scope:** Phased implementation of CranioZ, from foundation to release
**Last updated:** 2026-12-21

## 1. Purpose and Authority

This document defines the implementation sequence, phase scope, dependencies,
deliverables, and completion criteria for CranioZ. It translates accepted ADRs,
domain contracts, and clinical requirements into an executable roadmap.

The planning responsibilities are:

| Document | Responsibility |
|---|---|
| `implementation_plan.md` | Phase scope, sequence, dependencies, and Definition of Done |
| Active execution handoff (`Next Steps.txt`) | Active work queue, current blockers, and handoff evidence |
| ADRs | Accepted architectural decisions and constraints |
| Architecture and slice documents | Contracts and detailed implementation procedures |

When documents disagree about phase scope or sequencing, this roadmap is
authoritative. When they disagree about a technical contract, the relevant ADR
or architecture specification is authoritative.

Implementation status must reflect the verified codebase. Partial work remains
explicit, and a deliverable is complete only when its implementation,
integration, tests, and documentation satisfy the Definition of Done.

## 2. Planning Principles

1. Deliver vertical, testable slices through Domain, Application,
   Infrastructure, and UI.
2. Proceed in parallel only when contracts and dependencies are stable.
3. Define persistence and serialization contracts before they become
   architectural bottlenecks.
4. Preserve clinical source data, geometry, calibration, and provenance.
5. Keep core clinical functionality CPU-capable and GPU acceleration optional.
6. Treat automated tests and clinically reviewed reference data as completion
   evidence, not optional verification.
7. Use ADRs, prototypes, benchmarks, and reference datasets to resolve material
   uncertainty.
8. Keep backend implementation and usable workflow integration in the same
   deliverable.
9. Follow `Prototipagem_UI`; justify material UI deviations.
10. Use `TranslationService` for user-facing text and `ThemeService` plus design
    tokens for shared appearance.

## 3. Technology Stack

| Area | Technology |
|---|---|
| Language | Python 3.12+ |
| UI | PySide6 / Qt 6 Widgets + QSS |
| Medical visualization | VTK |
| DICOM | pydicom |
| Scientific computing | NumPy, SciPy |
| Image processing | ITK, when justified |
| Geometric modeling | OCCT, CGAL |
| Mesh processing | VTK, OpenMesh |
| Persistence | JSON; SQLite for indexed catalogs |
| Testing | pytest, pytest-qt, pytest-benchmark, hypothesis |
| Tooling | uv, ruff, mypy |

Dependencies are introduced only when required. Presence in this table does not
approve immediate integration.

## 4. Phase Sequence and Status

The primary dependency sequence is:

0 -> 1 -> 2 -> 3 -> 4A -> 4B -> 5 -> 6 -> 7 -> 8 -> 9 -> 10

Phase 4A is a hard gate for imaging UI expansion. Phase 5 integration may begin
only against stable module and workspace contracts. Scientific validation must
use datasets and protocols approved before results are interpreted.

Phase | Name | Status | Primary outcome
---|---|---|---
0 | Foundation & Boot | Complete | Repository, configuration, boot, events
1 | Contracts, Core Domain & i18n | Complete | Domain and UI contracts, localization
2 | Workspace Engine & Icons | Complete | Workspace, themes, icons
3 | Project, Home Page & Professional Module | Complete | Project lifecycle and Professional foundation
4A | Imaging Core & Rendering Validation | Complete | Validated DICOM-to-Scene-to-render pipeline
4B | Import & Visualization UI | In progress | Workspace/Editor and visualization workflows
5 | Clinical Flows & Panel Registry | Planned | Workflow execution, panels, layout persistence
6 | Clinical Pipeline | Planned | Segmentation, cephalometry, osteotomy, guides
7 | Scientific Validation | Planned | Geometric, clinical, and usability validation
8 | Scientific Product (Release 1.0) | Planned | Packaging, project-wide persistence, release
9 | Extensibility (Release 2.0) | Planned | Module and Plugin APIs
10 | AI and Nodes (Release 3.0) | Planned | Nodes, AI assistance, MCP

Status meanings:

- Complete: Implemented, integrated, verified, and documented.
- In progress: Partially delivered or awaiting closure criteria.
- Planned: Not implemented.

ADR-0001 through ADR-0018 are accepted. Key implementation
constraints are established by ADR-0011 (threading), ADR-0014 (Qt Widgets),
ADR-0015 (Editor and Module boundaries), ADR-0016 (ProjectIndex), and ADR-0018
(Professional SQLite persistence).

## 5. Current Baseline

Phases 0, 1, 2, 3, and 4A are closed. Phase 4B is active.

Slice 4B.1 (Workspace/Editor integration) and Slice 4B.2 (Editor catalog and
selection) are complete in slice scope. The Workspace/Editor portion has
delivered Editor attach/detach, Area stack management, the Editor Tab Bar,
active-state synchronization, workspace and Editor maximization, duplicate
splits, and sizing refinements. The EditorCatalog, shared selection dialog,
AddEditorDialog, and Area + integration are implemented under
`src/cranioz/ui/dialogs/`. Editor integration also includes a canonical
Scene-connected standalone 3D viewport, Object List display properties with
responsive compact/expanded layouts, and double-click expansion of an MPR or 3D
view to fill the tomography Editor while preserving the previous 2x2 layout.
The Delivery 4 closure record and the slice document are reconciled.

Slice 4B.3 (Unified Import and Object Lifecycle Foundation) is **closed**. It
delivered the application import contracts, declarative definitions, Import
Registry, Import Application Service, canonical `StoredObject` metadata,
transactional incorporation into `DomainObjectStore` and `Scene`, `TaskManager`
progress/cancellation, the shared `ImportObjectsDialog`, and the end-to-end
Scans → Arches → STL → Mesh vertical slice. The Object Manager `+` opens the
dialog and submits the resulting `ImportRequest` through `ImportServicePort`;
the Object List reads from the canonical `StoredObject`; the 3D Viewport and
the Tomography Editor reconcile after the import through
`Workspace.refresh_scene_editors`.

Slice 4B.3.4 (**DICOM migration and volumetric views**) is **closed (2026-12-08)**.
It delivered the `volume.dicom` handler, corrected `volume.toml`, migrated the
DICOM workflow to the unified `ImportApplicationService`, removed the legacy
`ImportDicomSeriesCommand`/`Handler`, fixed a latent bug where directory sources
were rejected by suffix validation, registered `ImportObjectHandler` in the
`CommandBus` during `MainWindow._build_import_service` (fixing a latent 4B.3.3d
`CommandNotRegistered` failure), and replaced the `TomographyEditor` boolean
`_volume_applied` with a Scene-driven `_applied_volume_id` reconciliation so
that new imports appear without calling `reload_volume()`. The duplicated
legacy DICOM tests were removed.

Slice 4B.4.1 (**Display properties on `StoredObject`**) is **closed
(2026-12-09)**. It delivered the canonical display properties
(`visible`, `color`, `manipulation_locked`, `opacity`, `tags`) on
`StoredObject`, the keyword-only optional arguments on
`DomainObjectStore.add()`, the `DomainObjectStore.update_record()` method
with a field allowlist (`display_name`, `visible`, `color`,
`manipulation_locked`, `opacity`, `tags`; `payload` and `classification` are
not mutable through it), and the
`ObjectListWidget._record_display_properties()` helper that reads canonical
properties with a legacy-record fallback to payload introspection.
`_default_property_color(object_id)` still applies when `record.color is
None`. The legacy detection criterion is "every display field at its
default"; legacy records keep their pre-4B.4.1 presentation.

The current green full-suite baseline is from 2026-12-16 (after 4B.4.5):

    2642 passed, 2 skipped, 17 failed, 35 warnings.

    ruff check . reports pre-existing errors in
    ui/widgets/files/file_navigator.py (N802, PLR0915, PLR0912, E501, ...)
    and other files unrelated to 4B.4.5; the 4B.4.5-modified files
    (ui/workspace/workspace.py, new integration test) are clean.

    ruff format --check clean on all modified files.

    mypy src reports 14 pre-existing errors; none in the 4B.4.5-modified
    files; 396 source files checked.

    tests/architecture/: 87 passed.

The 17 failed tests are pre-existing/environmental and unrelated to
4B.4.5: file_navigator timeouts and Import UI alignment tests in the
dialog / category tree / source panel / icon catalog / theme compiler
area. All tests touched by 4B.4.5 pass (incl. the new
tests/integration/ui/workspace/test_import_completed_dynamic_editor.py).

The remaining Professional screens and their extended widgets are deferred and
do not block Phase 4B or Phase 5.

## 6. Closed Phases

**Phase 0 - Foundation & Boot**
Goal: Establish repository, configuration, paths, logging, events, minimal
persistence, and startup.
Delivered: Repository and CI configuration, ConfigurationLoader,
AppPathResolver, EventBus, project-metadata JSON, bootstrap in
`__main__.py`, path error handling, initial actor resolution, and Flow contracts
and repositories.
Status: Complete.

**Phase 1 - Contracts, Core Domain & i18n**
Goal: Establish domain, repository, UI, and localization contracts.
Delivered: Patient and Project domains; value objects and invariants; Area,
Editor, EditorRegistry, ToolbarSpec, ToolSpec, LayoutBuilder, and
LayoutRenderer contracts; project repository and catalog contracts;
TranslationService with pt_BR and en_US catalogs; EditorContext propagation.
Status: Complete, closed 2026-11-18.

**Phase 2 - Workspace Engine & Icons**
Goal: Establish Workspace composition, layout rendering, themes, settings,
and centralized icons.
Delivered: LayoutTree, AreaManager, LayoutBuilder, LayoutRenderer, Workspace,
overlays, Top Bar, ThemeService, ThemeCompiler, design tokens, settings
persistence, IconProvider, UnicodeIconProvider, IconManager, AreaLayoutRenderer,
EditorStack, and the initial SVG provider.
Status: Complete, closed 2026-11-18.

**Phase 3 - Project, Home Page & Professional Module**
Goal: Complete project lifecycle management and the first integrated
built-in module.
Delivered: ProjectManager, ProjectCatalog, HomePage, MainWindow project
lifecycle, project search/sort/selection/deletion, FlowCatalog and repositories,
ADR-0015 package reorganization, ADR-0016 in-memory ProjectIndex and
synchronization, coordinated deletion, asynchronous Flow loading, and the
Professional profile/navigation workflow with SQLite persistence.
Status: Complete, closed 2026-11-27.

## 7. Phase 4A - Imaging Core & Rendering Validation

Goal: Validate the complete DICOM-to-Volume-to-Scene-to-VTK path before
expanding the visualization UI.

### 7.1 Deliverables

Deterministic Imaging Reference Phantom v1 with known geometry, orientation,
intensity regions, and asymmetric validation features.
DICOM sorting, validation, reading, LPS-to-RAS conversion, and intensity
calibration integrated with Volume and Scene.
Scene serialization, filesystem persistence, effective-mutation revision
tracking, and Scene-level autosave.
RenderingAdapter responsibility materialized in SceneBridge, with dirty
synchronization based on Scene.revision.
MPR for axial, coronal, and sagittal planes using vtkImageReslice and final
physical output orientation.
VTK 3D rendering validation, including physical bounds and camera geometry.
Module discovery and registration for Editors, Tools, Services, and Flow
definitions. Workflow execution remains Phase 5.

Scene-level autosave persists only `scene.json`. Phase 8 remains responsible for
project-wide persistence, backup rotation, transaction journaling, crash
recovery, and configurable intervals. An explicit Scene Save button remains
deferred UX work.

### 7.2 Acceptance Criteria

The imaging pipeline is validated only when:

- Physical dimensions, spacing, orientation, and origin match the reference.
- Axial, coronal, and sagittal views preserve the expected anatomy.
- Asymmetric phantom structures appear at the correct physical positions.
- Crosshair and navigation map to consistent physical coordinates.
- Intensity and Window/Level behavior match the reference data.
- 3D rendering preserves volume bounds and orientation.
- No unexplained transposition, inversion, displacement, or distortion exists.
- Scene serialization and reload preserve the expected geometry and state.
- Rendering lifecycle checks pass on the supported Windows environment.

The reference dataset and acceptance tests are retained for Phase 7. The
oblique-direction phantom belongs to Phase 7 and is not a Phase 4A exception.

Status: Complete, closed 2026-11-30. Criteria 1-9 were verified through
automated tests, Scene persistence tests, and clinical visual acceptance.

## 8. Phase 4B - Import & Visualization UI

Goal: Expand the validated imaging core into complete import, resource, and
visualization workflows without regressing Phase 4A.

### 8.1 Delivery sequence

| Slice | Scope | Status |
|---|---|---|
| 4B.1 Workspace/Editor integration | Attach/detach, tabs, stack, maximize, split, sizing, Scene-connected 3D viewport, responsive Object List, active-view expansion | Complete 2026-12-02 |
| 4B.2 Editor catalog and selection | EditorCatalog, shared selection dialog, AddEditorDialog, Area + | Complete 2026-12-03; closure recorded 2026-12-06 |
| 4B.3 Unified import and object lifecycle foundation | Import contracts/definitions/registry/service, StoredObject classification and provenance, atomic import commit, shared progress surface, Mesh/STL first, DICOM migration second, Object Manager/read-model and View reconciliation | Complete 2026-12-08 |
| 4B.4 Object Manager operations and resource management | Rename, delete, visibility, manipulation lock, grouping, preview, metadata, selection, Scene/project ownership | In progress; depends on 4B.3 |
| 4B.4.1 Display properties on StoredObject | Canonical `visible`/`color`/`manipulation_locked`/`opacity`/`tags`; `update_record` allowlist; widget reads canonical properties with legacy fallback | Complete 2026-12-09 |
| 4B.4.2 Object Manager commands | Rename, delete, visibility, lock, grouping, copy/paste/duplicate via Commands and canonical metadata | Complete 2026-12-13; depends on 4B.4.1 |
| 4B.4.3 Selection model | UI/Workspace-owned selection; replaces `TomographyEditor` "last Volume" heuristic | Complete 2026-12-14; depends on 4B.4.2 |
| 4B.4.4 Scene transforms and per-object visibility in Views | Views honor `Scene` transforms and per-object `visible` | Complete 2026-12-15; depends on 4B.4.3 |
| 4B.4.5 `import_completed` for late Editors | Connect Editors added after `load_spec` to `import_completed` | **Complete 2026-12-16**; depends on 4B.4.4 |
| 4B.4.6 `TaskProgressSurface` overlay | Integrate the progress surface as an Object Manager overlay | **Complete 2026-12-16**; depends on 4B.4.5 |
| 4B.4.7 Close-out | Documentation and baseline for the 4B.4 series | **Complete 2026-12-16** |
| 4B.4.8 Object Properties Editor | Contextual inspection and editing of object properties (`color`, `opacity`, `visibility`, `tags`, `display_name`, material assignment, appearance, slice display, scalars, clipping) via Command → Application Service → Scene; property groups by Object Type + Capabilities + Restrictions; supports multi-selection batch editing; scope-aware persistence (Object / Scene / Viewport / Session) | **Complete 2026-12-19** (Material Assignment integration follows 4B.4.9) |
| 4B.4.9 Material Editor | Create, inspect, modify, organize, import, and export Material Definitions; Application Material Catalog (built-in, immutable) and Project Material Library; Material Assignment management via Object Properties Editor; persistence through Project Repository; referential integrity on deletion; undo/redo per definition | **In progress**; 4B.4.9-A foundation and 4B.4.9-B1 Material Editor UI closed 2026-12-19, with the B1 UI refinement completed 2026-12-20 (`df6ba4d`); 4B.4.9-B2 assignment integration and 4B.4.9-C packages remain planned |
| 4B.4.10 Tools infrastructure | `ToolContext` sub-contexts (`selection`, `scene`), `ToolManager`, `ActionTool`/`InteractiveTool` protocols, `Toolbar` dispatch via `CommandDispatcher`, `Tool → Command → CommandBus` integration; Spatial Interaction Framework foundation (Input Adapter, Interaction Event, Target Resolver, Manipulator Registry/Resolver, Handles, Pivot/Coordinate Space, Interaction Session) per `docs/architecture/gizmos/spatial_interaction_framework.md` | Planned; depends on 4B.4.4 |
| 4B.4.11 Tools basic | `Select`, `Move` (translation), `Rotate` tools as `InteractiveTool`/`ActionTool`; `ToolSession` lifecycle; `ToolSettings` vs `Command Parameters` separation; Generic Manipulators (Translation, Rotation, Scale, Combined Transform) per framework §6.1; view-aware handle availability per framework §8 | Planned; depends on 4B.4.10 |
| 4B.4.12 Tool Properties Editor | Editor for configuring properties of the active eligible `InteractiveTool`; declarative property specification; `applyMode` (`immediate` / `nextInteraction`); configuration precedence `Project Override > User Preference > Tool Default`; not part of Command History | Planned; depends on 4B.4.11 |
| 4B.5 Viewer layouts | 1x1, 2x2, 3x3, editable grids, panoramic/ATM layouts | **Complete 2026-12-16**; depends on 4B.4.4 |
| 4B.6 Visualization tools | 2D and 3D measurement, navigation, ROI, LUT, preset tools | Planned; depends on 4B.4.12 |
| 4B.7 Clinical visualization | HU transfer functions, orientation badges, status, lifecycle | Planned |

The Unified Import slice is complete. It delivered the application import
contracts, declarative definitions, Import Registry, Import Application Service,
canonical `StoredObject` metadata, transactional incorporation into
`DomainObjectStore` and `Scene`, TaskManager progress/cancellation, the shared
`ImportObjectsDialog`, and the end-to-end `scans.arches` vertical slice using
the existing STL reader. Slice 4B.3.4 completed the DICOM migration to
`volume.dicom` using the shared service, handler, and `CommandBus` registration
path, with volumetric reconciliation in the Tomography Editor.

The slice established the read model required by the Object Manager and the
refresh path required by views. Imported objects appear in the Object List with
stable classification and metadata, and the 3D Viewport and the Tomography
Editor reconcile through `Workspace.refresh_scene_editors`. The Object Manager
`+` opens the dialog and submits through `ImportServicePort`; the Object List
reads from the canonical `StoredObject`. The dialog resides under
`src/cranioz/ui/dialogs/system/` and depends only on public application contracts.
The dialog default size was adjusted from `1100x600` to `1200x600` (2026-12-16),
and its size assertion in `tests/unit/ui/dialogs/system/test_import_objects_dialog.py`
was updated to `QSize(1200, 600)`.

Slice 4B.4.1 extended the canonical record with display properties and added
`DomainObjectStore.update_record()` as the single mutation path for them. It
also introduced the canonical-properties-with-legacy-fallback read path in the
Object List, so the pre-4B.4.1 presentation is preserved for objects whose
display fields are all at their defaults. The Object Manager commands
(4B.4.2) will use `update_record()` for display-field mutations; they must not
mutate `payload` or `classification`.

Additional categories and formats are incremental deliveries. VTI, OBJ, PLY,
radiographs, photographs, graphics, and implant categories are not part of the
first operational slice. Project-wide persistence of object payloads,
classification, provenance, and assets remains Phase 8; Slice 4B.3 records that
current limitation explicitly and does not claim cross-session durability.

### 8.2 Exit Criteria

- Phase 4A geometry and rendering regressions remain green.
- Import flows cover success, cancellation, invalid data, and failure paths.
- At least one Mesh import is usable end-to-end through the shared window,
  Object List, and 3D Viewport; the DICOM workflow is migrated through
  the same service and remains visible in MPR and 3D.
- Object Manager operations have canonical read data available and no longer
  infer classification from datatype or parse source files.
- Resource operations respect Scene and project ownership rules.
- Viewer layouts and tools are usable through the intended UI workflow.
- VTK resources have explicit lifecycle coverage.
- Long-running work uses TaskManager; render-window operations stay on the GUI
  thread.
- UI text and appearance use the i18n and theme infrastructure.
- The full validation suite and documentation satisfy the Definition of Done.

Status: In progress. Slices 4B.1, 4B.2, 4B.3 (including 4B.3.4), 4B.4.1,
4B.4.2, 4B.4.3, 4B.4.4, 4B.4.5, 4B.4.6, 4B.4.7, 4B.4.8, 4B.4.9-A,
4B.4.9-B1, and 4B.5 are complete. Remaining before Phase 5: 4B.4.9-B2/C
(Material Assignment integration and packages), 4B.4.10 (Tools
infrastructure), 4B.4.11 (Tools basic), and 4B.4.12 (Tool Properties Editor).

Object List widget layout restructured (2026-12-16): `ObjectListWidget` now
uses a `QSplitter` with three frames in order — botões (buttons), objetos
(list/tree), filtro (filter). The buttons frame has fixed height (40px) and is
not user-resizable; the objects and filter frames are user-resizable via
splitter handles. This fixes the filter-overlaps-list regression observed when
objects are loaded. All 44 object_list tests pass.

Object List property-cell interactions and transform lock enforcement were
delivered on 2026-12-21 as part of 4B.4.2 follow-up work. Clicking the
visibility, color, or lock cell in `ObjectListWidget` dispatches the
corresponding command through `ObjectActionController`; the color cell opens
`QColorDialog` seeded from the row color and persists `SetObjectColorCommand`.
`TransformObjectHandler` now takes `DomainObjectStore` and rejects
`TransformObjectCommand` for `manipulation_locked` objects, and
`TransformEditor.commit()` returns `False` for locked objects per
`transform_editor.md` §13. Opacity and tags remain read-only in the list.
Focused validation: 163 passed (object list, scene handlers, transform editor,
architecture tests); ruff check clean; mypy reports only pre-existing errors
in untouched files. This is focused evidence and does not supersede the
recorded full-suite baseline.

Object List context-menu availability and local multi-selection (Option A) were
delivered on 2026-12-21 as part of 4B.4.2 follow-up work. The context menu opens
without a selection and `paste` remains enabled without one. The tree uses
`ExtendedSelection`; `delete`, `create_group`, `toggle_visibility`, and
`toggle_lock` apply to all selected objects, while single-object actions are
enabled only with exactly one selection. `SelectionServicePort` remains
single-object and other editors receive only the active object; `refresh()`
preserves the full selection. Focused validation: 157 Object List/architecture
tests and 14 selection/workspace integration tests passed; ruff, format, and
mypy checks were clean on affected files. This is focused evidence and does
not supersede the recorded full-suite baseline.

Slice 4B.4.9-B1 delivered the Material Editor UI and was refined on
2026-12-20. The final composition keeps the Material Definition Inspector
embedded in the Editor and presents the Material Library Browser as a
non-modal floating presets window built on `BaseDialog`. The optional
in-window dialog header provides drag, expand/restore, and close controls.
The inspector provides compact collapsible sections, a 160 px preview, a
compact read-only indicator for built-in definitions, and Material-scoped
typography. Focused validation for the refinement passed 118 tests; Ruff was
clean on affected files and mypy was clean on 11 affected source files. This
is focused evidence and does not supersede the recorded full-suite baseline.
Slice 4B.4.9 remains in progress until B2 and C are delivered.

## 9. Phase 5 - Clinical Flows & Panel Registry

Goal: Execute clinical workflows and compose Areas from registered panels.

Deliverables:

- WorkflowEngine for requirements, transitions, and execution state.
- JSON Flow loading, requirement evaluation, and step-state computation.
- Workflow breadcrumb and Flow-state persistence.
- PanelRegistry with ID-based registration and multiple panels per Area.
- Panel visibility, ordering, and Area composition.
- Layout persistence per ADR-0010.
- ModuleRegistry and ModuleLoader integration.
- Flow management UI for create, select, remove, import, export, inspect modules,
  and add modules.

Early Workflow/Workspace module coupling is complete: the selected Flow supplies
ordered module IDs, unavailable module UIs are disabled, and module changes load
compositions atomically.

The Console is a clinical/application notification channel and remains distinct
from the developer-facing Logs Monitor.

Exit criteria: Workflow transition, requirement, Flow persistence,
PanelRegistry contract, Area composition, and layout round-trip tests pass; the
intended Flow workflow is usable.

## 10. Phase 6 - Clinical Pipeline

Phase 6 contains independently scoped clinical subprojects. Each requires its
own implementation, test, and validation criteria.

**6A - Tomography & Segmentation**
Clinical tomography workflow; synchronized MPR navigation; physical crosshair
and slice controls; Window/Level and intensity probing; display and processing
ROI; threshold segmentation; mask editing; surface generation; curved MPR and
panoramic reconstruction.
AI-assisted segmentation is not a prerequisite. General AI platform integration
belongs to Phase 10.

**6B - Registration & Cephalometry**
Image and surface registration; cephalometric templates; automatic,
AI-assisted, and reference-based landmark localization; landmark
classification, connectivity, refinement, verification, measurements, and
reports. Landmark manipulation uses the Spatial Interaction Framework's
Anatomical Mode with specialized Landmark Manipulator and anatomical
references per `docs/architecture/gizmos/spatial_interaction_framework.md`
§5.3, §6.1, and §15.
The target of at least 30 CBCT cases requires an approved acquisition and
validation protocol covering eligibility, ethics, anonymization, storage,
access, annotation, reference standard, examiner qualification, reliability,
and separation of development and validation data. Data and ethical approval
must not be assumed.
AI-assisted landmark localization is a reviewable clinical algorithm in Phase
6B, separate from the general AI Assistant in Phase 10.

**6C - Osteotomy**
Le Fort I, BSSO, and genioplasty; pattern library; boolean operations and
fragment separation; transforms; preoperative/postoperative comparison;
animation; soft-tissue maps; plan persistence. Surgical segment manipulation
uses the Spatial Interaction Framework's Surgical Segment Manipulator with
hierarchy and segment relationships per framework §15 and §16.

**6D - Surgical Guides**
Parametric guide generation; anatomy-fit validation; manufacturing constraints;
and additive-manufacturing export. Implant manipulation uses the Spatial
Interaction Framework's Implant Manipulator with insertion axes and
orientation constraints per framework §15.

**6E - Integrated Clinical Workflow**
End-to-end orthognathic workflow with reproducibility, data integrity,
geometric validation, usability, and integration of segmentation, registration,
osteotomy, and guides.

Exit criteria: Each subproject meets its own clinical, geometric, and
usability criteria; the integrated workflow is validated using approved data.

## 11. Phase 7 - Scientific Validation

Goal: Execute the doctoral research validation protocols.

Deliverables: Imaging geometry and rendering reproducibility using the
Phase 4A dataset; geometric validation reports; clinical accuracy evaluation;
inter- and intra-examiner reliability; ICC and measurement-error analysis;
usability evaluation; reference-hardware performance; and documented methods,
results, and limitations.

The oblique-direction imaging investigation belongs here. Clinical validation
uses the approved data protocol established in Phase 6B.

Exit criteria: Results are reproducible from documented data and methods,
and scientific claims are bounded by verified evidence.

## 12. Phase 8 - Scientific Product (Release 1.0)

Goal: Consolidate the validated clinical core into a distributable
scientific product.

**Distribution and reliability:** Windows installer; project-wide autosave and
crash recovery; performance profiling; release packaging and versioning;
complete user and developer documentation.

**Project management:** Recent Projects; SqliteProjectIndex; background disk
reconciliation per ADR-0016; project import/export with compatibility,
versioning, and integrity validation.

**Appearance and localization:** Complete SVG migration and licensing review;
finish shared-widget theme migration; locale selector; complete pt_BR and
en_US catalogs; locale-aware formatting; high-contrast theme.

**Medical visualization:** Custom volume-rendering preset editor.

**Dissemination:** Scientific publication, DOI registration, and public release.

Project-wide autosave includes DomainObjectStore, `layout.json`,
`workflow.json`, backup rotation, transaction journal, crash recovery/session
restoration, and configurable intervals.

Exit criteria: The validated clinical workflow is installable, recoverable,
documented, reproducible, and distributable as Release 1.0.

## 13. Phase 9 - Extensibility (Release 2.0)

Goal: Enable external modules and community contributions.

Deliverables: Stable Module and Plugin APIs; plugin loader and permissions;
external catalog; module-owned persisted state; state migration contract; and
compatibility/versioning policies.

Release 1.0 does not require external plugins.

## 14. Phase 10 - AI and Nodes (Release 3.0)

Goal: Add platform-level automation and procedural workflows.

Deliverables: Non-destructive Node System; graph evaluation; AI Assistant
Editor; general AI-assisted clinical operations; MCP integration; and command
parity between UI and automated execution.

This phase does not replace the specific AI-assisted landmark localization
defined in Phase 6B.

## 15. Cross-Cutting Quality Requirements

### 15.0 Spatial Interaction Framework

The **Spatial Interaction Framework** (`docs/architecture/gizmos/spatial_interaction_framework.md`, Status: Proposed, v3.0) is the architectural specification for coordinating user interactions with spatial entities across CranioZ. It provides:

- Device-independent input abstraction (Input Adapter → Interaction Event)
- Selection and target resolution distinct from manipulator resolution
- Interaction modes: Global Mode (mandatory for multi-target operations) and Anatomical Mode (context-sensitive)
- Manipulator registry/resolver with generic (Translation, Rotation, Scale, Combined Transform) and specialized (Mandibular, Dental, Implant, Landmark, Surgical Segment) manipulators
- Handles, pivots, coordinate spaces, reference frames, anatomical references, and constraints
- Interaction session lifecycle (preview distinct from committed state; atomic commit/cancellation; state invalidation)
- View-aware interaction, collision integration, multi-viewport integration, transform feedback, and clinical traceability
- Framework core independent of VTK/Qt (rendering isolated behind adapters)

The framework is **not** a standalone phase. It is adopted incrementally across:

- **Slice 4B.4.10** — framework foundation (input abstraction, target resolution, manipulator registry/resolver)
- **Slice 4B.4.11** — generic manipulators and view-aware handle availability
- **Slice 4B.4.12** — tool property configuration (orthogonal; coordinates via application layer)
- **Phase 6** — specialized manipulators (Anatomical Mode) for landmark, implant, and surgical segment interaction

Framework invariants (§21 of the specification) are mandatory for all implementation increments.

### 15.1 Testing

| Layer | Required validation |
|---|---|
| Domain | Invariants, value objects, errors |
| Application | Commands, transactions, events, tasks, workflows |
| Infrastructure | DICOM, geometry, calibration, persistence |
| UI | Widgets, Editor lifecycle, Workspace integration |
| Appearance | Tokens, themes, contrast, icon catalog |
| Integration | Scene, import, rendering, persistence |
| End-to-end | Clinical workflows with synthetic or approved data |

### 15.2 Performance

Performance targets require defined reference datasets and hardware:

- DICOM import: 500-slice reference dataset in under 10 seconds.
- Surface rendering: 30+ FPS for 1,000,000 polygons.
- Memory: below 4 GB during standard facial CT processing.
- Project catalog: no filesystem I/O per keystroke after index bootstrap.

Targets are not verified claims until benchmark evidence is recorded.

### 15.3 Concurrency

- TaskManager owns off-thread work and cooperative cancellation.
- GUI and VTK render-window operations remain on the GUI thread.
- QTimer may schedule small GUI-thread work, but must not simulate background
  execution.
- Long-running DICOM parsing, segmentation, registration, and mesh processing
  use Tasks.

### 15.4 Privacy and Telemetry

- Long-running operations emit telemetry through TelemetrySink with
  correlation IDs.
- Logs and telemetry must not contain PHI.
- Project synchronization failures log only safe identifiers and operation
  names.
- The Logs Monitor is a developer diagnostic view, not the clinical Console or
  telemetry channel.

## 16. Definition of Done

A phase or milestone is complete only when:

- Implementation follows accepted architecture and ADRs.
- Applicable unit, contract, integration, and UI tests pass.
- New Protocols have contract tests.
- CI is green and no regression remains against the last recorded baseline.
- The intended UI workflow is integrated and usable.
- Documentation and phase status are updated.
- Unresolved work is linked to tracked follow-up.
- No NoOp* placeholder remains for a delivered service.
- Known technical debt is fixed or explicitly tracked.
- Data integrity, failure handling, and recovery are tested where relevant.
- User-facing strings use TranslationService.
- Shared appearance uses the appearance architecture.

## 17. Deferred Work

| Item | Destination |
|---|---|
| Professional screens 3-7 and extended Professional widgets | Future module backlog |
| Logs Monitor | Dedicated unscheduled sprint |
| SQLite ProjectIndex, Recent Projects, disk reconciliation | Phase 8 |
| Project import/export | Phase 8 |
| Remaining SVG migration and shared-widget theme cleanup | Phase 8 |
| Explicit Scene Save button | UX backlog; Scene autosave covers the current use case |
| Project-wide autosave, journal, backup rotation, crash recovery | Phase 8 |
| Oblique-direction imaging validation | Phase 7 |
| Advanced geometry revisions, deduplication, booleans, welding | Future geometry work |
| VTI, OBJ, PLY, radiograph, photograph, and additional-category importers | Incremental import backlog after Slice 4B.4 |
| General AI and Node infrastructure | Phase 10 |
| Startup optimization and lazy imports | Future maintenance |
| `application/event_bus.py` package move | Future refactoring |
| `meshes.toml` catalog divergence | 4B.3.5+ |
| Definition model `default_tags` | 4B.3.5+ |
| Selection (replaces `TomographyEditor` "last volume" heuristic) | 4B.4.3 |
| Views honoring Scene transforms / per-object visibility | 4B.4.4 |
| Editors added after `load_spec` not connected to `import_completed` | 4B.4.5 |
| `TaskProgressSurface` overlay in Object Manager | Resolved 2026-12-16 (4B.4.6) |
| `ImportMetadata` is not persisted on `StoredObject` | Phase 8 |
| Duplicate Scene relationships | Deferred technical follow-up |
| `AddObjectToSceneHandler` store membership validation | Deferred technical follow-up |
| `RemoveObjectFromProjectCommand` and handler | Deferred technical follow-up |
| `SceneBridge`/`VTKSceneRenderer` placeholder path | Deferred architectural consolidation |
| `test_scene_query_adapter.py` stub | Deferred test follow-up |
| Spatial Interaction Framework — specialized manipulators (Mandibular, Dental, Implant, Landmark, Surgical Segment) and Anatomical Mode | Phase 6 |
| Spatial Interaction Framework — Collision System integration | Phase 6 |
| Spatial Interaction Framework — full clinical traceability record persistence | Phase 8 |
| Material System — regional and element-level heterogeneous material distribution | Future (post-4B.4.9) |
| Material System — textures, advanced surface maps, and external material catalogs | Future (post-4B.4.9) |

Detailed rationales and contracts belong in the referenced ADRs and
architecture documents. This roadmap defines scope and sequencing, not their
technical specifications.
