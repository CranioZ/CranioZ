# Next Steps

**Document type:** Development action plan and handoff
**Status:** Active
**Current phase:** Phase 4A — Imaging Core & Rendering Validation
**Last updated:** 2026-11-30

---

## 1. Purpose and Planning Hierarchy

This document defines the immediate development priorities, execution sequence, current status, and handoff information for CranioZ.

`implementation_plan.md` is the authoritative roadmap. It defines phase scope, dependencies, and completion criteria. This document must not redefine those decisions.

| Document | Responsibility |
|---|---|
| `implementation_plan.md` | Authoritative implementation roadmap |
| `next_steps.md` | Immediate priorities and development handoff |
| `architectural_consolidation_plan.md` | Architectural inconsistencies and consolidation |
| `refactoring_plan.md` | Editor and Module architecture refactoring |
| `widget_catalog.md` | Authoritative inventory and contracts for reusable system widgets |
| `professional.md` | Professional profile domain and persistence |
| `monitor_logs.md` | Logs Monitor specification |
| ADRs | Accepted architectural decisions and constraints |

The widget catalog must be consulted before creating or modifying reusable system widgets. Widget classification follows ADR-0003.

## 2. Current Project Status

Phases 0, 1, 2, and 3 are closed.

The Editor Architecture Refactoring (ADR-0015) and Sprints I, J, and K are complete.

Phase 3 closed on 2026-11-27. Sprint L delivered the Professional profile and navigation workflow. The developer determined that the remaining Professional screens neither block nor unlock any phase, so Telas 3–7 and the remaining Professional capabilities are deferred.

**Phase 4A is now active.**

### 2.1 Completed Deliverables

| Deliverable | Status |
|---|---|
| Foundation & Boot (Phase 0) | Complete |
| Contracts, Core Domain & i18n (Phase 1) | Complete |
| Workspace Engine & Icons (Phase 2) | Complete |
| Editor Architecture Refactoring (ADR-0015) | Complete |
| Sprint I — ProjectIndex (ADR-0016) | Complete |
| Sprint J — Coordinated project deletion | Complete |
| Sprint K — Asynchronous flow loading | Complete |
| Sprint L.0 — System form widgets | Complete |
| Sprint L.0.2 Delivery A — Qt-native widgets | Complete |
| Sprint L.0.2 Delivery B — Sections and lists | Complete |
| SVG provider, central asset catalog, and UI icon migration | Complete |
| Main Window display states: maximize, full screen, and restore | Complete |
| Home Page top bar: SVG wordmark and logs/help/settings actions | Complete |
| Home Page visual refinement: StartButton, action variants, and table rows | Complete |
| Home Page project management: selection, removal, and catalog refresh | Complete |
| Seed project names: patient name without the `Caso ` prefix | Complete |
| Phase 3 closure with remaining Professional screens deferred | Complete |
| Phase 4A.1 orientation and 3D-bounds test scaffolding | Complete 2026-11-28 |
| Phase 4A.1 axial MPR migration to `vtkImageReslice` | Complete 2026-11-29 |
| Phase 4A.1 coronal MPR migration to `vtkImageReslice` | Complete 2026-11-29 |
| Phase 4A.1 sagittal MPR migration to `vtkImageReslice` | Complete 2026-11-29 |
| Phase 4A.1 final MPR display orientation and vertical-flip review | Complete 2026-11-30 |
| Phase 4A.2 `ProjectPathResolver.scene_file` | Complete 2026-11-30 |
| Phase 4A.2 `scene.json` read/write (`scene_persistence.py`) | Complete 2026-11-30 |
| Phase 4A.2 `FilesystemSceneProvider` (read-only) | Complete 2026-11-30 |
| Phase 4A.2 `Scene.revision` counter | Complete 2026-11-30 |
| Phase 4A.2 `Scene.mark_clean()` and `scene_from_dict` baseline | Complete 2026-11-30 |
| Phase 4A.2 `ScenePersistence` Protocol | Complete 2026-11-30 |
| Phase 4A.2 `FilesystemSceneProvider.save(scene)` | Complete 2026-11-30 |
| Phase 4A.2 Scene autosave (5 s timer, dirty tracking) | Complete 2026-11-30 |
| Phase 4A.2 `MainWindow` autosave integration | Complete 2026-11-30 |
| Phase 4A.2 bootstrap wiring in `__main__.py` | Complete 2026-11-30 |
<!-- ATUALIZADO 2026-11-30: novas entregas -->
| Phase 4A.3 `RenderingAdapter` role materialized in `SceneBridge` | Complete 2026-11-30 |
| Phase 4A.3 `VTKSceneRenderer.scene` read-only accessor | Complete 2026-11-30 |
| Phase 4A.3 `SceneBridge.sync_if_dirty()` dirty tracking via `Scene.revision` | Complete 2026-11-30 |
| Phase 4A.3 `tests/unit/infrastructure/rendering/test_scene_bridge.py` | Complete 2026-11-30 |
| Phase 4A.1 `vtkImageReslice` benchmark on 400×400×248 synthetic clinical-scale volume | Complete 2026-11-30 |
<!-- /ATUALIZADO -->

### 2.2 Current Validation Baseline

Last recorded baseline after the RenderingAdapter and benchmark deliveries,
2026-11-30:

- 2043 passed.
- 0 failed.
- 0 errors.
- 2 skipped.
- 0 xfailed.
- `ruff check` clean.
- `ruff format --check` clean (669 files after the two reformatted files).
- `mypy src` clean (332 source files).

The previous baselines, in order:

- 2026-11-28, after the orientation and 3D-bounds test scaffolding:
  1958 passed, 2 skipped, 1 xfailed, 656 files formatted.
- 2026-11-29, after the axial migration: 1959 passed, 2 skipped,
  0 xfailed, 658 files formatted. The single `xfail` was promoted to a
  strict assertion as part of the axial migration.
- 2026-11-29, after the coronal migration: 1960 passed.
- 2026-11-29, after the sagittal migration: 1961 passed.
- 2026-11-30, after `ProjectPathResolver.scene_file`: 1962 passed.
- 2026-11-30, after `scene_persistence.py`: 1978 passed.
- 2026-11-30, after `FilesystemSceneProvider` (read-only): 1992 passed.
- 2026-11-30, after `Scene.revision` and `Scene.mark_clean()`: 2013 passed.
- 2026-11-30, after Scene autosave: 2032 passed.
- 2026-11-30, after final MPR display orientation: 2035 passed.
- 2026-11-30, after the RenderingAdapter role and the benchmark
  (fast suite only, `-m "not slow"`): 2043 passed, 2 skipped,
  3 deselected.
- 2026-11-30, benchmark (`-m slow --benchmark-only`): 3 passed.
  See §2.2.1 for the recorded timings.

Update the baseline after each subsequent completed delivery.

#### 2.2.1 Recorded benchmark — `vtkImageReslice` on 400×400×248
<!-- ATUALIZADO 2026-11-30 -->

Synthetic clinical-scale volume equivalent to the reference dataset
described in `vtk_image_reslice_investigation.md` §4:

- dimensions `(400, 400, 248)`, spacing `(0.2, 0.2, 0.2)` mm,
  `int16`, range `(−6114, 16383)`, identity direction.

Recorded on Windows, Python 3.12.16, pytest-benchmark 4.0.0, VTK from
the project lockfile. No threshold is asserted; these numbers are
reviewed, not claimed as a performance guarantee (`testing.md` §10,
`implementation_plan.md` §7.2).

| Plane | Min (ms) | Median (ms) | Mean (ms) | StdDev (ms) | OPS |
|---|---|---|---|---|---|
| Sagittal | 78.59 | 81.09 | 81.18 | 1.42 | 12.32 |
| Axial | 78.62 | 81.53 | 81.04 | 1.53 | 12.34 |
| Coronal | 79.40 | 80.77 | 81.14 | 1.50 | 12.32 |

Interpretation: the three planes are equivalent (~81 ms/slice,
~12 slices/s). The reslice cost is dominated by the volume data,
not by the plane orientation, which is consistent with the
adapter↔reslicer contract in `vtk_image_reslice_investigation.md`
§3.1. The oblique-direction case is Phase 7 work (§10.2 item 2).

### 2.3 Latest UI Delivery

The Main Window, Home Page, Workspace shell, and Professional navigation now
use the centralized SVG asset catalog. The implemented interface includes:

- SVG wordmark and logs/help/settings actions on the Home Page top bar.
- `logs_requested` forwarding through `HomePage` to a temporary MainWindow
  placeholder; the Logs Dialog itself remains deferred.
- Distinct maximize, full-screen, and restore icons synchronized across both
  top bars.
- Theme-aware `currentColor` rendering and aspect-ratio preservation for
  non-square SVG sources.
- `StartButton` refined to an 80 px control with a 32 px icon and reduced outer margin.
- SVG icons on the project and flow management actions.
- Collapsible project search opened and closed through the search icon.
- Project management page with multi-selection, removal confirmation, error handling,
  and Home Page catalog refresh.
- Dedicated visual variants for Home Page top-bar actions and Community
  Sidebar items.
- Alternating project-table row colors.
- Seed data stores the patient name directly, without the `Caso ` prefix, and
  normalizes projects created by previous seed runs.

### 2.4 Latest Phase 4A Delivery

The **Imaging Reference Phantom v1** is now available at
`tests/fixtures/imaging/reference_phantom.py`. It provides a deterministic,
patient-independent CT volume with:

- Dimensions `(14, 12, 10)` and spacing `(0.6, 0.7, 1.5)` mm.
- Explicit RAS origin and a non-identity, orthonormal direction matrix.
- Four asymmetric HU markers with known voxel-index and physical positions.
- Fixed provenance and metadata identifying the synthetic reference source.

`tests/integration/imaging/test_reference_phantom.py` verifies deterministic
generation, physical sampling, and NumPy-to-VTK preservation of geometry and
intensity values.

The MPR orientation work on 2026-11-28 and 2026-11-29 produced:

- `tests/integration/imaging/test_reference_phantom_orientation.py` — 5
  deterministic geometry tests plus three strict per-plane assertions:
  axial (promoted from `xfail` on 2026-11-29, proven at `k=2` and `k=5`),
  coronal (added strict, proven at `j=2` and `j=8`), and sagittal
  (added strict, proven at `i=2` and `i=11`).
- `tests/integration/imaging/test_reference_phantom_3d_bounds.py` — 2
  deterministic 3D physical bounds tests against `VtkImageAdapter` via
  `TransformIndexToPhysicalPoint`. No render window.

The phantom direction matrix is a −90° rotation about RAS Z. The corrected
reading is recorded in `mpr_contract_decision_input.md` §2.4. All three
MPR planes (axial, coronal, sagittal) are now migrated to
`vtkImageReslice` with proven RAS contracts, strict tests, and documented
helpers in `MPRView` (`_axial_slice_via_reslice`,
`_coronal_slice_via_reslice`, `_sagittal_slice_via_reslice`). The
per-plane contracts are recorded in `vtk_image_reslice_investigation.md`
§3.1, §3.1.1, and §3.1.2. The final display-orientation review replaced
the shared post-conversion flip with a plane-specific layout: axial is
converted directly, while coronal and sagittal are transposed and
reoriented for `QImage`. Pixel-level phantom regression tests cover all
three planes. Phase 4A.1 remains open only for the oblique phantom item
listed in §10.2.

**Antecipação 2026-11-30 — Scene-level autosave.** Scene-level autosave
(5 s timer, dirty tracking via `Scene.revision`) is being implemented as
part of Phase 4A.2. It persists `scene.json` only. Phase 8 remains
responsible for project-wide autosave (`DomainObjectStore`,
`layout.json`, `workflow.json`, backup rotation, journal, crash recovery)
and configurable intervals. See §7 and §10.3 for the full scope.

<!-- ATUALIZADO 2026-11-30: RenderingAdapter e benchmark -->
**Antecipação 2026-11-30 — RenderingAdapter role and benchmark.**
The `RenderingAdapter` role of ADR-0008 §2.4/§5 was materialized on
2026-11-30 in `SceneBridge`, not in a new class. `SceneBridge` now
compares `Scene.revision` and exposes `sync_if_dirty()`; the
`VTKSceneRenderer` gained a read-only `scene` accessor and kept its
public API unchanged. The role was placed in the existing bridge to
avoid duplicating responsibilities, consistent with §2.4/§2.6 of
`agents.md` and the non-recommendation in
`vtk_image_reslice_investigation.md` §6 ("do not reintroduce
`RenderingAdapter`" as a parallel abstraction). The `vtkImageReslice`
benchmark on the 400×400×248 synthetic clinical-scale volume was also
recorded on 2026-11-30; see §2.2.1.
<!-- /ATUALIZADO -->

### 2.5 Early Phase 5 Delivery — Workspace Module Coupling

On 2026-11-28, a small Phase 5 slice was advanced to improve individual
Workspace element debugging:

- The selected Flow now supplies the ordered, deduplicated module IDs shown in
  the Top Bar instead of the previous hardcoded module tuple.
- `WorkspaceModuleController` resolves each module to an injected
  `ModuleUISpec` and materializes it through `Workspace.load_spec()`.
- Modules without a UI composition are visible but disabled, so stubs are not
  presented as working features.
- The active module remains selected while it exists; selecting another
  available module replaces the Workspace composition atomically.
- The controller disconnects and releases its Workspace reference when the
  project closes.

This does not implement Flow creation/editing, persistent add/remove of modules,
`WorkflowEngine`, `PanelRegistry`, or layout persistence. Those remain Phase 5
work.

## 3. Immediate Priorities

The DICOM visualization bug is considered resolved and must not be reopened as an active task. The current execution sequence is:

1. [Completed 2026-11-27] Establish the synthetic asymmetric phantom and its geometry/intensity reference tests.
2. Establish objective MPR orientation and 3D rendering results against the phantom.
   - [Completed 2026-11-28] The decision input for the MPR mechanism is recorded in `mpr_contract_decision_input.md`. `vtkImageReslice` was approved with a caveat.
   - [Completed 2026-11-28] The investigation is recorded in `vtk_image_reslice_investigation.md`. Orientation and 3D-bounds test scaffolding in place.
   - [Completed 2026-11-29] Axial plane migrated. Contract proven at `k=2` and `k=5`.
   - [Completed 2026-11-29] Coronal plane migrated. Contract proven at `j=2` and `j=8`.
   - [Completed 2026-11-29] Sagittal plane migrated. Contract proven at `i=2` and `i=11`.
   - [Completed 2026-11-30] Final `QImage` display orientation validated for all three planes; plane-specific display layout implemented.
   - [Completed 2026-11-30] `vtkImageReslice` benchmark on the 400×400×248 synthetic clinical-scale volume recorded. See §2.2.1.
3. Validate Scene integration and persistence.
   - [Completed 2026-11-30] `ProjectPathResolver.scene_file`
   - [Completed 2026-11-30] `scene_persistence.py` — `read_scene_file`/`write_scene_file`
   - [Completed 2026-11-30] `FilesystemSceneProvider` — `get_scene`, `set_project`, `clear`
   - [Completed 2026-11-30] `Scene.revision` counter
   - [Completed 2026-11-30] `Scene.mark_clean()` and `scene_from_dict` baseline
   - [Completed 2026-11-30] `ScenePersistence` Protocol (`set_project`, `save(scene)`, `clear`)
   - [Completed 2026-11-30] `FilesystemSceneProvider.save(scene)`
   - [Completed 2026-11-30] Autosave de Scene por timer de 5 s no `MainWindow`
   - [Completed 2026-11-30] Integração `MainWindow`
   - [Completed 2026-11-30] Wiring no `__main__.py`
4. [Completed 2026-11-30] Re-evaluate the minimal `RenderingAdapter`. <!-- ATUALIZADO 2026-11-30 --> The role was materialized in `SceneBridge`, not in a new class. See §2.4 and §10.3.6.
5. Run the Phase 4A acceptance suite on Windows. <!-- ATUALIZADO 2026-11-30 --> Fast suite and benchmark have passed on Windows (§2.2, §2.2.1). The visual acceptance checklist from `implementation_plan.md` §4A.4 items 2–6 remains pending human verification on Windows.
6. Close Phase 4A before beginning Phase 4B.

The oblique-phantom item listed in §10.2 remains open but does not block
item 3. It is required for Phase 4A acceptance and must be resolved or
explicitly deferred before the phase is closed.

Professional Telas 3–7, L.0.2 Deliveries C/D, and the remaining Professional capabilities are future backlog work. They do not block Phase 4A.

The next parallel Workspace slice, approved by the developer for the next conversation, is attaching and removing Editors inside existing Areas. It must not expand into Flow mutation or general module management.

## 4. Sprint L — Closed Professional Module Scope

Sprint L is closed for the accepted Phase 3 scope.

| Stage | Scope | Status |
|---|---|---|
| L.0 | System form widgets | Complete |
| L.0.2 A/B | Extended widget suite | Complete |
| L.0.2 C/D | TimelineSlider, ColorPicker, Histogram, final harness and HiDPI closure | Deferred |
| L.1 | Professional Editor and profile integration | Complete; visually approved 2026-11-26 |
| L.2 | Navigation, sections, ordering, and persistence for the profile workflow | Complete for Phase 3 scope; remaining screens deferred |

### 4.1 L.1 — Remaining Actions

The implementation includes:

- Professional domain and SQLite profile persistence.
- Repository and service layer.
- Command/query flow.
- `ProfessionalEditor`.
- Tela 2 profile interface.
- Central-Area composition.
- `professional.*` settings integration.
- Visual debug harness and focused tests.

Remaining actions:

- [x] Decide the ownership and exposure contract for `ModuleUISpec`, respecting the package dependency rules established by ADR-0015.
- [x] Align `professional.md` and related architecture documentation with the approved decision.
- [x] Validate the Editor registration and Workspace materialization path.
- [x] Decide whether application-level selection of `PROFESSIONAL_UI_SPEC` belongs to Sprint L or to the future module activation flow.
- [x] Perform manual visual review of Tela 2.
- [x] Record approval or required corrections.

Visual review on 2026-11-26 identified that the Tela 2 title was hidden
under the Workspace Top Bar. Header clearance was corrected and the
corrected Tela 2 was approved by the developer on 2026-11-26.

**Approved decision (2026-11-26):** `PROFESSIONAL_UI_SPEC` remains owned by the UI Workspace composition layer and is selected and registered by the composition root. Built-in Modules must not import Workspace components or concrete Editors.

### 4.2 L.2 — Professional Navigation

**Goal:** Complete the Professional Editor's internal navigation and configuration interactions for the delivered profile workflow.

Scope:

- [x] Integrate `CollapsibleSection` into the Tela 2 profile groups.
- [x] Integrate `DragList` for ordering the Tela 2 profile groups.
- [x] Persist and restore the Tela 2 section order through `professional.ui.navigation_order`.
- [x] Persist and restore Tela 2 section expansion state through `professional.ui.collapsed_sections`.
- [x] Integrate `IconSidebar` with the six Professional tabs.
- [x] Implement `SvgIconProvider` with Unicode fallback and migrate the six Professional navigation icons.
- [x] Implement navigation between the six Professional tabs; unimplemented tabs show localized placeholders.
- [x] Support section expansion/collapse and drag ordering in Tela 2.
- [x] Persist and restore Tela 2 navigation order.
- [x] Validate theme changes, including SVG icon recoloring and refresh.

The following items belong to the future Professional backlog and do not block any phase:

- Integrate `EyeToggleButton` and `VisibilityToggle` in the Tela 7 top-level tab configuration.
- Implement prototype screens Tela 3–7.
- Implement and persist Tela 7 top-level tab visibility and ordering.
- Complete pending translations and language-change validation.
- Migrate remaining appearance and icon usage in Professional widgets.
- Validate keyboard and accessibility behavior across the complete Professional module.

Tela 2 section visibility is not required by the approved prototype.
Visibility and ordering controls belong to the Tela 7 top-level tab
reorganization dialog.

Professional-specific compositions must remain inside the Professional Editor unless a demonstrated reuse case justifies extracting them into system widgets.

The clinical `RulerOverlay` is not part of the generic widget catalog. Its implementation must follow ADR-0003 and the requirements of its first consuming Editor.

### 4.3 L.0.2 Deferred Deliveries

These deliveries remain outside the immediate execution sequence.

**Delivery C**
- `TimelineSlider`
- `ColorPicker`
- `Histogram`

**Delivery D**
- Consolidate the visual debug harness.
- Reproduce the required prototype screens.
- Validate Dark and Light themes.
- Validate HiDPI at scale factors 1.5 and 2.
- Close the widget catalog entries.
- Run complete validation.

Do not start C/D merely to complete the original widget list. Reassess their necessity when a concrete consumer requires them.

### 4.4 Sprint L Closure

- [x] Developer approved Sprint L closure for the accepted Phase 3 scope on 2026-11-27.
- [x] Validate the Professional Editor through the actual Workspace and Editor lifecycle.
- [x] Validate ModuleUISpec registration and materialization.
- [x] Validate navigation and presentation-state persistence.
- [x] Validate theme changes.
- [x] Run the complete test suite and static analysis.
- [x] Record remaining profiles, screens, translations, accessibility, and widget-catalog work as future Professional backlog.

Phase 3 and Sprint L are closed as of 2026-11-27. Future Professional work must be scheduled separately and must not reopen Phase 3.

## 5. Phase 3 Closure and Deferred Work

### 5.1 Project Management UI

The project deletion API and its Phase 3 user-facing interface are implemented.

- [x] Implement project search.
- [x] Implement project sorting.
- [x] Validate project sorting visually through the Home Page debug harness.
- [x] Implement project selection and multi-selection behavior.
- [x] Implement project removal UI.
- [x] Connect removal to the existing `ProjectManager.delete_project` API.
- [x] Validate confirmation, error handling, and catalog refresh.
- [x] Ensure External Reference source data is never deleted with the project.

Visual validation on 2026-11-26 confirmed ascending order and sort indicators for project name, ID, and creation date.

The project import/export interface is not part of Phase 3; it belongs to Phase 8.

### 5.2 Phase 3 Closure

Phase 3 was formally closed on 2026-11-27:

- [x] Complete Sprint L for the accepted Phase 3 scope.
- [x] Resolve ModuleUISpec ownership.
- [x] Approve Tela 2 visually (2026-11-26).
- [x] Complete project search, sorting, selection, and removal UI.
- [x] Run complete validation.
- [x] Update `implementation_plan.md` with verified completion status.
- [x] Update documentation and record remaining technical debt.
- [x] Defer Professional Telas 3–7 and remaining module capabilities to future work.

The deferral was approved by the developer because the remaining Professional pages neither block nor unlock any phase. Phase 4A is active.

## 6. Current Phase — Phase 4

Phase 4 is divided into two milestones. This section is a handoff summary; `implementation_plan.md` contains the complete scope and acceptance criteria.

### 6.1 Phase 4A — Imaging Core & Rendering Validation

**Primary objective:** Validate the complete DICOM → Volume → Scene → VTK → MPR/3D path.

**Status:** In progress.

**Current increment:** Imaging Reference Phantom v1 and its deterministic
geometry/intensity tests are complete. All three MPR planes are migrated
to `vtkImageReslice` with proven RAS contracts and strict tests. The
`RenderingAdapter` role is materialized in `SceneBridge` and the
`vtkImageReslice` benchmark on the 400×400×248 synthetic clinical-scale
volume is recorded.

Scene persistence has two completed halves:

- **Read/write:** `read_scene_file`, `write_scene_file`, and
  `FilesystemSceneProvider` (`get_scene`, `set_project`, `clear`).
- **Revision tracking:** `Scene.revision` with effective-mutation-only
  increments, and `Scene.mark_clean()` called by `scene_from_dict` so a
  Scene loaded from disk starts at revision 0.

Scene-level autosave is complete. It persists only `scene.json`; the
project-wide persistence responsibilities remain in Phase 8. See §10.3.

The historical `vtkImageReslice` investigation is complete; see
`vtk_image_reslice_investigation.md`. The developer's caveat was honored
by documenting the historical problems before any production change.

Initial sequence:

1. [Completed] Define the Imaging Reference Dataset using a synthetic asymmetric phantom.
2. [Completed] Specify known dimensions, spacing, orientation, origin, slice positions, and intensity regions.
3. [Completed 2026-11-29] Establish objective reference results for MPR and 3D.
4. Complete Scene integration and persistence. (In progress; see §10.3.)
5. [Completed 2026-11-30] Re-evaluate the minimal `RenderingAdapter`. <!-- ATUALIZADO 2026-11-30 --> Materialized in `SceneBridge`.
6. Validate MPR and 3D against the reference dataset.
7. Validate geometry, orientation, intensity, crosshair, and resource lifecycle.
8. Run Windows rendering and integration tests. <!-- ATUALIZADO 2026-11-30 --> Automated fast suite and benchmark have passed on Windows. Visual acceptance checklist from `implementation_plan.md` §4A.4 items 2–6 remains pending human verification.

The reference dataset and its tests must remain available for reuse in Phase 7.

**Do not expand the visualization UI before the rendering acceptance criteria are satisfied.**

### 6.2 Phase 4B — Import & Visualization UI

After Phase 4A validation:

- Unified Import Dialog and category-specific importers.
- Resource preview and management.
- `ViewerLayoutManager` and dynamic layouts.
- 2D and 3D tools.
- Clinical transfer functions.
- Viewer status indicators.
- VTK lifecycle and UI integration tests.

### 6.3 Module Registration Boundary

Phase 4 completes module discovery and registration for Editors, Tools, Services, and Flow definitions.

It does not implement workflow execution. `WorkflowEngine` and Flow execution belong to Phase 5.

## 7. Deferred Work and Known Issues

| Item | Status | Reference / Destination |
|---|---|---|
| Professional Telas 3–7 | Deferred | Future Professional backlog |
| Remaining Professional module capabilities | Deferred | Future Professional backlog |
| L.0.2 Deliveries C/D | Deferred | Future Professional backlog |
| Logs Monitor | Deferred; unscheduled | `monitor_logs.md` |
| SQLite ProjectIndex and Recent Projects | Planned | Phase 8 / ADR-0016 |
| Project import/export | Planned | Phase 8 |
| Remaining SVG migration outside Main Window, Home Page, Workspace, and Professional | Planned | Phase 8 |
| General AI and Node System | Planned | Phase 10 |
| GeometryRevision, asset deduplication, and advanced geometry operations | Deferred | Geometry roadmap |
| Startup optimization and lazy imports | Backlog | Future maintenance |
| VTK `GetData()` deprecation | Deferred | VTK compatibility work |
| Test stub documentation | Maintenance | Infrastructure tests |
| Remaining hardcoded appearance literals | Tracked debt | Appearance architecture |
| Explicit Save button for Scene | Deferred | UX backlog; autosave covers the main use case |
| Autosave project-wide (Phase 8) | Planned | Phase 8 |
| `DomainObjectStore` persistence | Planned | Phase 8 |
| Transaction journal | Planned | Phase 8 |
| Backup rotation | Planned | Phase 8 |
| Crash recovery | Planned | Phase 8 |
| Configurable autosave interval via UI | Planned | Phase 8 |

### 7.1 Logs Monitor

The Logs Monitor is a developer-facing diagnostic subsystem specified in
`monitor_logs.md`. The Home Page button and `logs_requested` wiring are
implemented; `LogsDialog`, `QtLogHandler`, and diagnostic routing remain
deferred.

It is distinct from the clinical Console, History, and Telemetry. Its implementation belongs to a dedicated sprint and does not block Phase 4A.

### 7.2 Icon Infrastructure

The production composition root installs `SvgIconProvider` with
`UnicodeIconProvider` as the fallback. Theme-aware recoloring, cache
invalidation, HiDPI rendering, aspect-ratio preservation, and centralized
logical-name-to-path resolution are implemented. The Main Window, Home Page,
Workspace shell, and Professional navigation assets are migrated. Icons
without a migrated SVG continue to use Unicode without changing their
consumers. Progressive migration of the remaining assets is planned for Phase
8. Do not create a second icon-management system.

New SVG assets are added to `src/cranioz/assets/icons/`.

Rules for manual asset addition:

- Register each logical name and relative asset path in
  `src/cranioz/ui/icons/catalog.py`.
- Use lowercase `snake_case`; there are no `dark/` or `light/` subdirectories.
- Use `currentColor` for monochrome paint so theme and state colors are applied.
- Prefer a `viewBox="0 0 24 24"` source with a transparent background.
- Do not embed raster images, fonts, scripts, or external references.
- Reuse the same SVG by requesting the same logical name from multiple widgets.
- A fully new logical name also requires catalog and Unicode fallback updates.

## 8. Architectural Constraints

The following constraints apply to all upcoming work:

- Follow accepted ADRs and package dependency boundaries.
- Consult `widget_catalog.md` before creating or modifying reusable system widgets.
- Generic reusable widgets belong in `src/cranioz/ui/widgets/`.
- Editor-specific overlays belong in `src/cranioz/ui/editors/overlays/`.
- Icon-based actions belong in `src/cranioz/ui/tools/builtin/`.
- Editor-specific compositions remain inside their Editor unless broader reuse is demonstrated.
- Modules must not instantiate concrete Editors.
- Domain data must not depend on Qt or VTK.
- Scene and domain objects remain the canonical source of clinical data.
- Long-running operations use `TaskManager` and support cancellation.
- VTK render-window operations remain on the GUI thread.
- User-facing strings use `TranslationService`.
- Shared visual properties use `ThemeService` and design tokens.
- Logs and telemetry must not expose PHI.

## 9. Validation Procedure

Run the complete validation suite after each delivery and before closing a phase or milestone.

```powershell
.venv\Scripts\python.exe -m ruff check . --fix
.venv\Scripts\python.exe -m ruff format
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
```

9.1 Validation Rules
Do not accept new test failures.

Do not introduce new Ruff violations.

Do not introduce new mypy errors.

Investigate regressions against the last recorded baseline.

Do not reduce test coverage merely to obtain a passing suite.

Record the execution date and actual results after each completed delivery.

10. Next Handoff
10.1 Completed — MPR migrations (2026-11-29)
[Completed 2026-11-29] Axial plane migrated to vtkImageReslice.
Contract: arr == np.flipud(volume.data[k].T), shape (nx, ny),
proven at k=2 and k=5. Strict test in place.

[Completed 2026-11-29] Coronal plane migrated to vtkImageReslice.
Contract: arr == np.flipud(volume.data[:, j, :].T), shape (nx, nz),
proven at j=2 and j=8 (j=5 is a phantom symmetry). Strict test in place.

[Completed 2026-11-29] Sagittal plane migrated to vtkImageReslice.
Contract: arr == np.flipud(volume.data[:, :, i].T), shape (ny, nz),
proven at i=2 and i=11 (i=7 is a phantom symmetry). Strict test in place.

10.2 MPR pendências (não bloqueiam Scene persistence)
[Completed 2026-11-30] QImage.flipped(Vertical) no
_render_slice — a revisão do pixmap final substituiu o flip
compartilhado por uma conversão específica por plano. O axial usa o
array diretamente; coronal e sagittal são transpostos e reorientados.
test_reference_phantom_display_orientation.py protege linhas e
colunas físicas dos marcadores.

Phantom com direção oblíqua — Fase 7. Ver
mpr_contract_decision_input.md §3.1 item 2.

[Completed 2026-11-30] Benchmark de performance — executado
vtkImageReslice no volume sintético equivalente ao dataset clínico
de referência (400×400×248). Números registrados em §2.2.1. O
dataset clínico real não é commitado (testing.md §13.5); o volume
sintético exercita o mesmo código de reslice com as mesmas dimensões
e tipo escalar. Ver
mpr_contract_decision_input.md §3.1 item 3.

Não expandir a UI de visualização antes dos critérios de aceitação
de renderização da Fase 4A estarem satisfeitos.

10.3 Scene Autosave — Completed 2026-11-30
Scene-level autosave was implemented in Phase 4A as a subset of the
Phase 8 project-wide autosave.

10.3.1 Scope (approved by the developer on 2026-11-30)
In scope:

ScenePersistence Protocol (set_project(project_id), save(scene), clear()).

FilesystemSceneProvider implements both SceneProvider and ScenePersistence.

FilesystemSceneProvider.save(scene: Scene) method.

MainWindow autosave timer (5 s), synchronous write on the GUI thread, no TaskManager, no lock.

Dirty tracking: MainWindow compares scene.revision to _last_saved_revision at each tick.

Final save on project close, with the same error handling as the periodic tick.

Project switch: close and persist the previous project before configuring the provider for the new one.

Tests: deterministic, with a monkeypatched or reduced timer interval; no 5.5 s waits in the fast suite.

Out of scope (Phase 8):

DomainObjectStore persistence.

layout.json and workflow.json persistence.

Backup rotation.

Transaction journal.

Crash recovery (session recovery).

Configurable intervals via UI.

Explicit Save button.

Multiple Scenes per Project.

10.3.2 Decisions closed on 2026-11-30
Persistence approach: Opção (b) — FilesystemSceneProvider implements both ports; a single object in runtime; one projects_root, one ProjectPathResolver, one cache.

Write signature: ScenePersistence.save(scene: Scene) -> None. The Scene is passed explicitly; no implicit cache dependency.

ScenePersistence Protocol: set_project(project_id), save(scene), clear(). InMemorySceneProvider does not implement ScenePersistence.

MainWindow injection: receives scene_provider: SceneProvider | None and scene_persistence: ScenePersistence | None, both optional. In production, both point to the same FilesystemSceneProvider.

Scene.revision semantics: increment only on effective mutation. See §10.3.3.

add_relationship: keeps current behavior (duplicates allowed, always increments). Registered as an A-Parte-1 pendência referencing scene.md §14.

save is synchronous: no TaskManager, no thread, no lock. GUI thread serializes read and write.

Close behavior: final save respects the same error handling as the autosave tick; failure is logged and the close proceeds (no user-facing dialog in this version). Project switch completes the previous project's close and persistence before configuring the new one.

_last_saved_revision and _scene_dirty: reset on project open. _scene_dirty is derived from scene.revision != _last_saved_revision (no explicit flag needed).

Timer creation: only when scene_persistence is not None.

Tests: deterministic; timer interval reduced or monkeypatched; no 5.5 s waits in the fast suite. Optional real-interval integration test may exist separately.

No lock, no TaskManager, no additional concurrency abstractions. The GUI thread serializes reads and writes; the JSON payload is KBs, not MBs.

scene_from_dict baseline: a Scene loaded from disk is, by definition, already persisted. scene_from_dict calls Scene.mark_clean() before returning, so the loaded Scene starts at revision == 0 and does not trigger autosave immediately after opening a clean project.

10.3.3 Scene.revision table (approved, implemented 2026-11-30)
Método	Comportamento	Incrementa revision?
add_object	Inclusão bem-sucedida	Sim
add_object	Objeto duplicado (exception)	Não
remove_object	Remoção bem-sucedida	Sim
remove_object	Objeto inexistente (exception)	Não
set_parent	Pai diferente do atual	Sim
set_parent	Mesmo pai	Não
clear_parent	Remove pai existente	Sim
clear_parent	Objeto já é root	Não
set_transform	Transform diferente	Sim
set_transform	Transform idêntico	Não
add_relationship	Inclusão bem-sucedida	Sim
remove_relationship	Relação removida	Sim
remove_relationship	Relação inexistente	Não
mark_clean	Sempre	Reseta para 0 (não incrementa)
10.3.4 Delivered files
Created:

src/cranioz/application/scene/scene_persistence.py — ScenePersistence
Protocol.

tests/integration/ui/test_main_window_scene_persistence.py —
deterministic autosave, retry, project-switch, and close tests.

Modified:

src/cranioz/infrastructure/scene/filesystem_scene_provider.py —
implements SceneProvider, ScenePersistence, and save(scene).

src/cranioz/domain/scene/scene.py — completes effective-mutation-only
revision semantics.

src/cranioz/ui/main_window.py — 5 s autosave timer, dirty tracking,
final save, and project-switch ordering.

src/cranioz/__main__.py — production wiring uses one
FilesystemSceneProvider for both ports.

Scene, provider, and MainWindow tests were extended.

10.3.5 Validation
Protocol conformance and save behavior are covered.

No-op hierarchy and transform mutations do not increment revision.

Autosave skips clean Scenes, preserves dirty state on failure, retries,
isolates project state, saves on close, and allows close after a failed
final save.

Full validation: 2032 passed, 2 skipped, 0 failed; Ruff and formatting
clean; mypy clean.

10.3.6 Remaining Phase 4A work
Scene persistence no longer blocks Phase 4A. The remaining acceptance work is:

[Completed 2026-11-30] Re-evaluate the minimal RenderingAdapter.
The role was materialized in SceneBridge, not in a new class. The
bridge now tracks Scene.revision and exposes sync_if_dirty(); the
VTKSceneRenderer exposes a read-only scene accessor and keeps its
public API unchanged. See §2.4. <!-- ATUALIZADO 2026-11-30 -->

[Completed 2026-11-30] Benchmark vtkImageReslice on the
400×400×248 synthetic clinical-scale volume. Numbers recorded in
§2.2.1. No threshold is asserted. See
vtk_image_reslice_investigation.md §7 item 4. <!-- ATUALIZADO 2026-11-30 -->

[Partially completed 2026-11-30] Run the complete Phase 4A
rendering acceptance suite on Windows. The automated fast suite
(2043 passed, 2 skipped, 3 deselected) and the benchmark (3 passed)
have run on Windows. The visual acceptance checklist from
implementation_plan.md §4A.4 items 2–6 — crosshair, slice
navigation, W/L, 3D bounds, orientation inspection — remains
pending human verification on Windows before Phase 4A can close.

<!-- ATUALIZADO 2026-11-30 -->
Add the oblique-direction phantom. Deferred to Phase 7. See
next_steps.md §10.2 item 2. <!-- ATUALIZADO 2026-11-30: merged from the previous item 1, since it is the only remaining Phase 4A MPR item. -->

10.4 Deferred Work Explicitly Outside This Scope
Do not implement as part of Scene autosave:

Explicit Save button for Scene (UI, i18n, icon, visual dirty state).

Project-wide autosave of Phase 8 (DomainObjectStore, layout.json, workflow.json).

Backup rotation.

Transaction journal.

Crash recovery / session restoration.

Configurable autosave interval via UI.

Multiple Scenes per Project.

10.5 Pendências registradas para A-Parte-1
These are not part of the autosave scope and must not be addressed here:

add_relationship allows duplicate relationships; scene.md §14 says "Duplicate relationships should not be silently created." The current behavior is kept; alignment is deferred to A-Parte-1.

AddObjectToSceneHandler does not validate membership against DomainObjectStore (scene.md §7).

RemoveObjectFromProjectCommand and its handler do not exist (ADR-0008 §2.3).

test_scene_query_adapter.py is empty (a stub).

Reference Documents
implementation_plan.md — authoritative roadmap and completion criteria.

docs/architecture/widgets/widget_catalog.md — widget inventory and contracts.

docs/architecture/modules/professional/professional.md — Professional domain and persistence.

docs/architecture/appearance/ — theme and design-token architecture.

ADR-0003 — widget, overlay, and tool classification.

ADR-0015 — Editor and Module package boundaries.

ADR-0016 — ProjectIndex synchronization.

ADR-0018 — Professional module SQLite persistence.

monitor_logs.md — deferred Logs Monitor specification.

Authority: implementation_plan.md defines phase scope and completion criteria. ADRs define accepted architectural constraints. widget_catalog.md defines reusable widget contracts. This document defines immediate execution priorities and handoff.