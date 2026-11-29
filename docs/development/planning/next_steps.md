# Next Steps

**Document type:** Development action plan and handoff  
**Status:** Active  
**Current phase:** Phase 4A — Imaging Core & Rendering Validation
**Last updated:** 2026-11-29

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

### 2.2 Current Validation Baseline

Last recorded baseline after the Phase 4A.1 coronal MPR migration, 2026-11-29:

- 1960 passed.
- 0 failed.
- 0 errors.
- 2 skipped.
- 0 xfailed.
- `ruff check` clean.
- `ruff format --check` clean (658 files).
- `mypy src` clean (329 source files).

The previous baselines, in order:

- 2026-11-28, after the orientation and 3D-bounds test scaffolding:
  1958 passed, 2 skipped, 1 xfailed, 656 files formatted.
- 2026-11-29, after the axial migration: 1959 passed, 2 skipped,
  0 xfailed, 658 files formatted. The single `xfail` was promoted to a
  strict assertion as part of the axial migration.
- 2026-11-29, after the coronal migration: 1960 passed (the strict
  coronal orientation test added).

Update the baseline after each subsequent completed delivery.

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
  deterministic orientation tests (direction-matrix reading, marker physical
  placement, physical bounds), the strict axial assertion
  (`test_axial_slice_preserves_in_plane_orientation`), and the strict
  coronal assertion
  (`test_coronal_slice_preserves_in_plane_orientation`). The axial test
  was promoted from `xfail` on 2026-11-29; the coronal test was added
  strict on 2026-11-29. No production MPR code is imported by the
  geometry-only tests; the two strict assertions exercise the production
  reslice helpers directly.
- `tests/integration/imaging/test_reference_phantom_3d_bounds.py` — 2
  deterministic 3D physical bounds tests against `VtkImageAdapter` via
  `TransformIndexToPhysicalPoint`. No render window.

The phantom direction matrix is a −90° rotation about RAS Z. The corrected
reading is recorded in `mpr_contract_decision_input.md` §2.4. The axial
and coronal MPR contracts are proven and strict-tested; the sagittal
plane remains on the NumPy index frame and is the next migration target.
Phase 4A.1 is not yet complete until the sagittal plane is migrated and
the acceptance results are recorded.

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
   - [Completed 2026-11-28] The decision input for the MPR mechanism is recorded in `mpr_contract_decision_input.md`. `vtkImageReslice` was approved with a caveat: the team previously experienced problems with this library, and the migration must begin with a documented investigation of those problems before any production change.
   - [Completed 2026-11-28] The investigation is recorded in `vtk_image_reslice_investigation.md`. The orientation and 3D-bounds test scaffolding is in place (`test_reference_phantom_orientation.py`, `test_reference_phantom_3d_bounds.py`). 3D bounds assertions pass strictly.
   - [Completed 2026-11-29] Axial plane migrated to `vtkImageReslice`. Contract `arr == np.flipud(volume.data[k].T)`, shape `(nx, ny)`, proven at `k=2` and `k=5`; strict test in place.
   - [Completed 2026-11-29] Coronal plane migrated to `vtkImageReslice`. Contract `arr == np.flipud(volume.data[:, j, :].T)`, shape `(nx, nz)`, proven at `j=2` and `j=8`; strict test in place. See `vtk_image_reslice_investigation.md` §3.1.1.
   - [Next] Sagittal plane. Same contract, `arr == np.flipud(volume.data[:, :, i].T)`, shape `(ny, nz)`; the investigation script already validated it at `i=2` and `i=11`. Document, add the helper, add the strict test, and migrate.
3. Validate Scene integration and persistence.
4. Complete the minimal `RenderingAdapter` — re-evaluate whether it is needed at all; it was deleted in `2ca96f0` because it was never implemented nor consumed.
5. Run the Phase 4A acceptance suite on Windows.
6. Close Phase 4A before beginning Phase 4B.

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
- [x] Decide whether application-level selection of `PROFESSIONAL_UI_SPEC` belongs to Sprint L or to the future module activation flow. The decision assigns selection to the UI Workspace composition root; the harness and integration test prove spec materialization.
- [x] Perform manual visual review of Tela 2.
- [x] Record approval or required corrections.

Visual review on 2026-11-26 identified that the Tela 2 title was hidden
under the Workspace Top Bar. Header clearance was corrected and the
corrected Tela 2 was approved by the developer on 2026-11-26.

**Approved decision (2026-11-26):** `PROFESSIONAL_UI_SPEC` remains owned by the UI Workspace composition layer and is selected and registered by the composition root. Built-in Modules must not import Workspace components or concrete Editors. This preserves the dependency boundaries established by ADR-0015 and the existing architecture guard.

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

Visual validation on 2026-11-26 confirmed the Tela 2 section layout,
expansion/collapse behavior, drag handles, ordering, and preview rendering.
The developer approved the resulting interface.

Tela 2 section visibility is not required by the approved prototype.
Visibility and ordering controls belong to the Tela 7 top-level tab
reorganization dialog.

Tela 2 section order and expansion state are now restored and persisted
independently through `professional.ui.navigation_order` and
`professional.ui.collapsed_sections`.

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
geometry/intensity tests are complete. Axial and coronal MPR paths are
migrated to `vtkImageReslice` with proven RAS contracts and strict tests.
The sagittal plane remains on the NumPy index frame and is the next
migration target; it will use the same contract
(`arr == np.flipud(volume.data[:, :, i].T)`, shape `(ny, nz)`), already
validated by the investigation script at `i=2` and `i=11`.

The historical `vtkImageReslice` investigation is complete; see
`vtk_image_reslice_investigation.md`. The developer's caveat was honored
by documenting the historical problems before any production change.
See `mpr_contract_decision_input.md` §3 and §5.

Note: `docs/known_issues/dicom_visualization_bug.md` no longer exists.
The resolved DICOM visualization bug is treated as a precondition per §3
and is not reopened.

Initial sequence:

1. [Completed] Define the Imaging Reference Dataset using a synthetic asymmetric phantom.
2. [Completed] Specify known dimensions, spacing, orientation, origin, slice positions, and intensity regions.
3. [In progress 2026-11-29] Establish objective reference results for MPR and 3D.
   - The orientation and 3D-bounds test scaffolding is in place.
   - The decision input and the historical investigation are recorded.
   - Axial contract proven and strict-tested (`k=2`, `k=5`).
   - Coronal contract proven and strict-tested (`j=2`, `j=8`).
   - [Next] Sagittal contract. Same shape and expression as axial/coronal, different axes; already validated by the investigation script.
4. Complete Scene integration and persistence.
5. Re-evaluate the minimal `RenderingAdapter` — it was deleted in `2ca96f0` because it was never implemented nor consumed.
6. Validate MPR and 3D against the reference dataset.
7. Validate geometry, orientation, intensity, crosshair, and resource lifecycle.
8. Run Windows rendering and integration tests.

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

New SVG assets are added to:

`src/cranioz/assets/icons/`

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

    .venv\Scripts\python.exe -m ruff check . --fix
    .venv\Scripts\python.exe -m ruff format
    .venv\Scripts\python.exe -m mypy src
    .venv\Scripts\python.exe -m pytest -q

### 9.1 Validation Rules
Do not accept new test failures.

Do not introduce new Ruff violations.

Do not introduce new mypy errors.

Investigate regressions against the last recorded baseline.

Do not reduce test coverage merely to obtain a passing suite.

Record the execution date and actual results after each completed delivery.

## 10. Next Handoff

[Completed 2026-11-29] Axial plane migrated to `vtkImageReslice`.

The axial MPR path now uses `vtkImageReslice` with direction cosines
derived from `VolumeGeometry.direction` and a slice origin advanced
along the physical normal. The output is **RAS-aligned**:
`arr == np.flipud(volume.data[k].T)` exactly, shape `(nx, ny)`.

This contract was proven empirically against the Phase 4A reference
phantom for `k=2` and `k=5`, and is enforced by
`test_axial_slice_preserves_in_plane_orientation` (strict, no xfail).
See `mpr_contract_decision_input.md` §5 for the decision record.

[Completed 2026-11-29] Coronal plane migrated to `vtkImageReslice`.

The coronal MPR path uses the same adapter↔reslicer rule:
`x_axis = direction[:, 0]`, `y_axis = direction[:, 2]`,
`normal = direction[:, 1]`, slice origin advanced along the normal by
`j * spacing[1]`. The output is RAS-aligned:
`arr == np.flipud(volume.data[:, j, :].T)` exactly, shape `(nx, nz)`.

Proven empirically against the phantom for `j=2` and `j=8` (`j=5` is a
phantom symmetry and is not discriminating). Enforced by
`test_coronal_slice_preserves_in_plane_orientation` (strict, no xfail).
See `vtk_image_reslice_investigation.md` §3.1.1 for the contract record.

**Pendências registradas para as próximas conversas:**

1. **Sagittal plane** — próxima conversa. Migrar para
   `vtkImageReslice` seguindo o mesmo contrato RAS
   (`arr == np.flipud(volume.data[:, :, i].T)`, shape `(ny, nz)`,
   `x_axis = direction[:, 1]`, `y_axis = direction[:, 2]`,
   `normal = direction[:, 0]`, slice origin advanced along the normal
   by `i * spacing[0]`). O script de investigação já validou o
   contrato em `i=2` e `i=11`; falta documentar, adicionar o helper,
   ativar o teste estrito e migrar. Evitar `i=7` como caso único
   (simetria do phantom).
2. **`QImage.flipped(Vertical)` no `_render_slice`** — revisar para
   axial **e** coronal RAS. O axial RAS já tem o topo em +Y (anterior);
   o coronal RAS tem o topo em +Z (superior). O flip vertical
   compartilhado pode estar correto para um plano e errado para o
   outro (ou errado para ambos). O sagital ainda usa index-frame e
   compartilha o mesmo flip. Validar os três planos com o phantom ou
   volume real, com teste de UI. Fora do escopo das conversas de
   migração de planos.
3. **Phantom com direção oblíqua** — Fase 7. O phantom atual tem
   `normal = [0,0,1]`; um phantom oblíquo cobre o cálculo geral da
   normal (`origin + k * spacing[2] * normal`).

**Não expandir a UI de visualização antes dos critérios de aceitação
de renderização da Fase 4A estarem satisfeitos.**

[Completed 2026-11-28] Use the phantom's non-identity direction matrix to
define expected axial, coronal, and sagittal slice content and anatomical
orientation. The phantom direction matrix is a −90° rotation about RAS Z;
see mpr_contract_decision_input.md §2.4 for the corrected reading.

[Completed 2026-11-28] Record the MPR contract decision. vtkImageReslice
was approved by the developer with an explicit caveat that the team
previously experienced problems with this library. See
mpr_contract_decision_input.md §3 and §6.

[Completed 2026-11-28] Add focused orientation and slice-selection
regression tests. Axial and coronal are now strict (the axial `xfail`
was promoted on 2026-11-29; the coronal test was added strict on
2026-11-29). Sagittal remains geometry-only until migrated.

[Completed 2026-11-28] Establish 3D bounds reference results. Rendering
and resource-lifecycle reference results remain part of item 7.

Validate Scene integration and persistence.

Implement and validate the minimal RenderingAdapter — **re-evaluate
after MPR validation whether it is needed at all; it was deleted in
`2ca96f0` because it was never implemented nor consumed**.

Run the Phase 4A acceptance suite before beginning Phase 4B.

## Parallel Phase 5 Handoff — Editor Coupling and Removal in Areas
The next Workspace debug increment is limited to individual Editor attachment
and removal within existing Areas.

Define the public Area operation for attaching one Editor and removing one
Editor without rebuilding unrelated Areas.

Preserve the Area's Editor Layout Tree, active Editor selection, and
visibility state across those operations.

Dispose removed Editor instances and release their activation-scoped
resources exactly once.

Add focused unit and integration tests for attach, remove, last-Editor
behavior, layout refresh, and failure rollback.

Do not include persistent Flow editing, module catalog creation, or generic
drag-and-drop.

Professional Telas 3–7 remain deferred. They may resume in a future,
separately scoped Professional module cycle.

## Reference Documents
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