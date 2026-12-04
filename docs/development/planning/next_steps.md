Next Steps
Document type: Development action plan and handoff
Status: Active
Current phase: Phase 4B — Workspace/Editor slice (Delivery 3 complete; Delivery 4 in progress — Fase 4 complete; Fase 5 pending)
Last closed phase: Phase 4A — Imaging Core & Rendering Validation (closed 2026-11-30)
Last updated: 2026-12-03

Current dialog slice: BaseDialog, ItemSelectionDialog, AddEditorDialog,
EditorCatalog, the default Editor metadata, and EditorCatalog wiring are
complete. The Area `+` action now opens AddEditorDialog, revalidates stale
selections, and attaches the selected Editor through AreaEditorController.
Full validation and baseline recording are the next concrete steps. The dialog
architecture in dialogs.md is authoritative.

1. Purpose and Planning Hierarchy
This document defines the immediate development priorities, execution sequence, current status, and handoff information for CranioZ.

implementation_plan.md is the authoritative roadmap. It defines phase scope, dependencies, and completion criteria. This document must not redefine those decisions.

Document	Responsibility
implementation_plan.md	Authoritative implementation roadmap
next_steps.md	Immediate priorities and development handoff
architectural_consolidation_plan.md	Architectural inconsistencies and consolidation
refactoring_plan.md	Editor and Module architecture refactoring
widget_catalog.md	Authoritative inventory and contracts for reusable system widgets
professional.md	Professional profile domain and persistence
monitor_logs.md	Logs Monitor specification
ADRs	Accepted architectural decisions and constraints
editor_tab_bar_slice.md	Current Phase 4B slice plan and implementation record
dialogs.md	Dialog architecture, package ownership, contracts, and implementation order
The widget catalog must be consulted before creating or modifying reusable system widgets. Widget classification follows ADR-0003.

2. Current Project Status
Phases 0, 1, 2, 3, and 4A are closed.

The Editor Architecture Refactoring (ADR-0015) and Sprints I, J, and K are complete.

Phase 3 closed on 2026-11-27. Sprint L delivered the Professional profile and navigation workflow. The developer determined that the remaining Professional screens neither block nor unlock any phase, so Telas 3–7 and the remaining Professional capabilities are deferred.

Phase 4A closed on 2026-11-30. Phase 4B is active. The Editor Tab Bar slice has completed Deliveries 1, 2, and 3, including the workspace-level maximized-Editor correction and the follow-up Workspace refinements and duplicate splits. See §2.7 and §10.4.

2.1 Completed Deliverables
Deliverable	Status
Foundation & Boot (Phase 0)	Complete
Contracts, Core Domain & i18n (Phase 1)	Complete
Workspace Engine & Icons (Phase 2)	Complete
Editor Architecture Refactoring (ADR-0015)	Complete
Sprint I — ProjectIndex (ADR-0016)	Complete
Sprint J — Coordinated project deletion	Complete
Sprint K — Asynchronous flow loading	Complete
Sprint L.0 — System form widgets	Complete
Sprint L.0.2 Delivery A — Qt-native widgets	Complete
Sprint L.0.2 Delivery B — Sections and lists	Complete
SVG provider, central asset catalog, and UI icon migration	Complete
Main Window display states: maximize, full screen, and restore	Complete
Home Page top bar: SVG wordmark and logs/help/settings actions	Complete
Home Page visual refinement: StartButton, action variants, and table rows	Complete
Home Page project management: selection, removal, and catalog refresh	Complete
Home Page project management: frameless window drag on its Top Bar	Complete 2026-12-03
Seed project names: patient name without the Caso prefix	Complete
Phase 3 closure with remaining Professional screens deferred	Complete
Phase 4A.1 orientation and 3D-bounds test scaffolding	Complete 2026-11-28
Phase 4A.1 axial MPR migration to vtkImageReslice	Complete 2026-11-29
Phase 4A.1 coronal MPR migration to vtkImageReslice	Complete 2026-11-29
Phase 4A.1 sagittal MPR migration to vtkImageReslice	Complete 2026-11-29
Phase 4A.1 final MPR display orientation and standard-DICOM correction	Complete 2026-11-30
Phase 4A.2 ProjectPathResolver.scene_file	Complete 2026-11-30
Phase 4A.2 scene.json read/write (scene_persistence.py)	Complete 2026-11-30
Phase 4A.2 FilesystemSceneProvider (read-only)	Complete 2026-11-30
Phase 4A.2 Scene.revision counter	Complete 2026-11-30
Phase 4A.2 Scene.mark_clean() and scene_from_dict baseline	Complete 2026-11-30
Phase 4A.2 ScenePersistence Protocol	Complete 2026-11-30
Phase 4A.2 FilesystemSceneProvider.save(scene)	Complete 2026-11-30
Phase 4A.2 Scene autosave (5 s timer, dirty tracking)	Complete 2026-11-30
Phase 4A.2 MainWindow autosave integration	Complete 2026-11-30
Phase 4A.2 bootstrap wiring in __main__.py	Complete 2026-11-30
Phase 4A.3 RenderingAdapter role materialized in SceneBridge	Complete 2026-11-30
Phase 4A.3 VTKSceneRenderer.scene read-only accessor	Complete 2026-11-30
Phase 4A.3 SceneBridge.sync_if_dirty() dirty tracking via Scene.revision	Complete 2026-11-30
Phase 4A.3 tests/unit/infrastructure/rendering/test_scene_bridge.py	Complete 2026-11-30
Phase 4A.1 vtkImageReslice benchmark on 400×400×248 synthetic clinical-scale volume	Complete 2026-11-30
Phase 4A.4 rendering acceptance criteria (items 1–9)	Complete 2026-11-30
Phase 4A.4 visual acceptance on clinical CBCT 400×400×248	Complete 2026-11-30
Phase 4A closure	Complete 2026-11-30
Phase 4B slice — Editor attach/detach in existing Areas	Complete 2026-11-30
Phase 4B slice — Editor Tab Bar Delivery 1	Complete 2026-12-01
Phase 4B slice — Editor Tab Bar Delivery 2	Complete 2026-12-01
Phase 4B slice — Editor Tab Bar Delivery 3 (functional contract)	Complete 2026-12-02
Phase 4B slice — Editor Tab Bar Delivery 3 visual correction	Complete 2026-12-02
Phase 4B slice — Workspace layout and Top Bar refinements	Complete 2026-12-02
Phase 4B slice — Editor duplicate split	Complete 2026-12-02
Dialog architecture contract (dialogs.md)	Complete 2026-12-02
Dialog package skeleton and BaseDialog	Complete 2026-12-02
Phase 4B slice — Delivery 4 Fase 0 (EditorCatalog and metadata)	Complete 2026-12-03
Phase 4B slice — Delivery 4 Fase 1 (EditorCatalog wiring)	Complete 2026-12-03
Phase 4B slice — Delivery 4 Fase 2 (ItemSelectionDialog)	Complete 2026-12-03
Phase 4B slice — Delivery 4 Fase 3 (AddEditorDialog)	Complete 2026-12-03
Phase 4B slice — Delivery 4 Fase 4 (Workspace + wiring)	Complete 2026-12-03
Phase 4B slice — Shared card-selection dialog and collapsed search	Complete 2026-12-03
2.2 Current Validation Baseline
Last full-suite baseline before the dialog foundation, 2026-12-02:

2123 passed.

0 failed.

0 errors.

2 skipped.

0 xfailed.

ruff check clean.

ruff format --check clean (674 files).

mypy src clean (333 source files).

Dialog foundation focused validation, 2026-12-02:

18 passed, combining BaseDialog tests and architecture dependency tests.

ruff check and ruff format --check clean for the new dialog source and
tests.

mypy src/cranioz/ui/dialogs clean.

git diff --check clean for the dialog documentation and source.

Focused UI validation, 2026-12-03, after the project management Top Bar drag
correction:

37 passed in tests/integration/ui/test_main_window.py.

88 passed in tests/unit/ui/home.

ruff check and ruff format --check clean for the modified source and
tests.

mypy src/cranioz/ui/main_window.py clean.

git diff --check clean.

The complete suite was attempted but interrupted after stalling at 10% in a
test outside this change, so no new full-suite baseline is recorded.

A new full-suite baseline must be recorded after the EditorCatalog wiring
and the first concrete dialog are integrated into the Workspace.

Focused Phase 4B Delivery 4 Fase 0 validation, 2026-12-03:

11 passed in tests/unit/editors/core/editor/test_editor_catalog.py.

16 passed when combined with tests/architecture/test_dependency_boundaries.py.

138 passed in tests/unit/ui/editors and
tests/unit/ui/workspace/areas/test_area_editor_controller.py.

ruff check and ruff format --check clean for the new source and tests.

mypy src/cranioz/editors/core/editor clean.

The architecture boundary permits only
cranioz.ui.workspace.areas.placement from editors.core; Area and all other
Workspace contracts remain forbidden.

Focused Phase 4B Delivery 4 Fase 1 validation, 2026-12-03:

1896 passed in tests/unit and tests/integration/ui/workspace.

210 passed and 2 skipped in tests/integration/ui.

16 passed when combining the architecture dependency tests with the
EditorCatalog tests.

ruff check and ruff format --check clean for src and tests.

mypy src clean (341 source files).

Production smoke test resolved the default catalog in registry order:
editor.professional, then editor.tomography.

Focused Phase 4B Delivery 4 Fase 2 validation, 2026-12-03:

24 passed in the ItemSelectionDialog, SearchField, and architecture
dependency tests.

108 passed in tests/unit/ui/dialogs and tests/unit/ui/widgets.

ruff check and ruff format --check clean for the new and modified source and
tests.

mypy src clean (342 source files).

The dialogs.base architecture guard verifies that the generic dialog layer
does not import Domain, Editors, Modules, or Workspace contracts.

Focused Phase 4B Delivery 4 Fase 3 validation, 2026-12-03:

14 passed in tests/unit/ui/dialogs/workspace/test_add_editor_dialog.py.

45 passed when combining tests/unit/ui/dialogs with the architecture
dependency tests.

ruff check and ruff format --check clean for the new and modified source and
tests.

mypy src/cranioz/ui/dialogs/workspace clean.

The dialogs.workspace architecture guard verifies that the package does not
depend on concrete Editors, Modules, or MainWindow.

The English and pt-BR workspace translation catalogs parse successfully.

Focused Phase 4B Delivery 4 Fase 4 validation, 2026-12-03:

37 passed in tests/integration/ui/workspace/areas/
test_area_widget_add_editor_dialog.py and
tests/integration/ui/workspace/workspace/test_workspace.py.

316 passed in tests/unit/ui/workspace, tests/unit/ui/dialogs, and the
architecture dependency tests.

167 passed in tests/integration/ui/workspace and
tests/integration/ui/test_main_window.py.

ruff check . clean.

ruff format --check clean for the modified and new source and tests.

mypy src clean (343 source files).

The Workspace injects EditorContext into Editors created by
AreaEditorController.attach_by_id(). Stale selections are rejected,
reported through a translated message, and the dialog is reopened with
refreshed candidates and the inline notice.

Selection-dialog visual refinement, 2026-12-03:

89 passed in tests/unit/ui/dialogs,
tests/unit/ui/widgets/advanced/test_search_field.py,
tests/integration/ui/workspace/workspace/test_workspace.py, and
tests/integration/ui/workspace/areas/test_area_widget_add_editor_dialog.py.

397 passed across dialog, widget, theme, Workspace, MainWindow, and
architecture regression coverage.

ruff check . clean.

ruff format --check clean for the modified and new source and tests.

mypy src clean (344 source files).

SelectionDialogBase is shared by ItemSelectionDialog and AddEditorDialog.
It provides a compact two-column card grid, card selection, category metadata,
keyboard activation, and an initially collapsed search field. The search icon
reveals the field, focuses it, and clears the active query when the field is
hidden again.

2026-12-02, after split-icon correction:
2123 passed, 2 skipped, 674 files formatted, 333 source files
type-checked.

The previous baselines, in order:

2026-12-02, after Editor duplicate split:
2122 passed, 2 skipped, 674 files formatted, 333 source files
type-checked.

2026-12-02, after Editor Tab Bar Workspace refinements:
2115 passed, 2 skipped, 674 files formatted, 333 source files
type-checked.

2026-12-02, after Editor Tab Bar Delivery 3 visual correction:
2111 passed, 2 skipped, 674 files formatted, 333 source files
type-checked.

2026-12-02, after Editor Tab Bar Delivery 3 (functional contract):
2102 passed, 2 skipped, 674 files formatted, 333 source files
type-checked.

2026-12-01, after Editor Tab Bar Delivery 2: 2086 passed, 2 skipped,
674 files formatted, 333 source files type-checked.

2026-12-01, initial Delivery 2 implementation before visual review:
2082 passed, 2 skipped.

2026-12-01, after Editor Tab Bar Delivery 1: 2071 passed, 2 skipped.

2026-11-30, after the attach/detach slice: 2070 passed, 2 skipped,
673 files formatted.

2026-11-28, after the orientation and 3D-bounds test scaffolding:
1958 passed, 2 skipped, 1 xfailed, 656 files formatted.

2026-11-29, after the axial migration: 1959 passed, 2 skipped,
0 xfailed, 658 files formatted. The single xfail was promoted to a
strict assertion as part of the axial migration.

2026-11-29, after the coronal migration: 1960 passed.

2026-11-29, after the sagittal migration: 1961 passed.

2026-11-30, after ProjectPathResolver.scene_file: 1962 passed.

2026-11-30, after scene_persistence.py: 1978 passed.

2026-11-30, after FilesystemSceneProvider (read-only): 1992 passed.

2026-11-30, after Scene.revision and Scene.mark_clean(): 2013 passed.

2026-11-30, after Scene autosave: 2032 passed.

2026-11-30, after final MPR display orientation: 2035 passed.

2026-11-30, after the RenderingAdapter role and the benchmark
(fast suite only, -m "not slow"): 2043 passed, 2 skipped,
3 deselected.

2026-11-30, benchmark (-m slow --benchmark-only): 3 passed.
See §2.2.1 for the recorded timings.

Update the baseline after each subsequent completed delivery.

2.2.1 Recorded benchmark — vtkImageReslice on 400×400×248
Synthetic clinical-scale volume equivalent to the reference dataset
described in vtk_image_reslice_investigation.md §4:

dimensions (400, 400, 248), spacing (0.2, 0.2, 0.2) mm,
int16, range (−6114, 16383), identity direction.

Recorded on Windows, Python 3.12.16, pytest-benchmark 4.0.0, VTK from
the project lockfile. No threshold is asserted; these numbers are
reviewed, not claimed as a performance guarantee (testing.md §10,
implementation_plan.md §7.2).

Plane	Min (ms)	Median (ms)	Mean (ms)	StdDev (ms)	OPS
Sagittal	78.59	81.09	81.18	1.42	12.32
Axial	78.62	81.53	81.04	1.53	12.34
Coronal	79.40	80.77	81.14	1.50	12.32
Interpretation: the three planes are equivalent (~81 ms/slice,
~12 slices/s). The reslice cost is dominated by the volume data,
not by the plane orientation, which is consistent with the
adapter↔reslicer contract in vtk_image_reslice_investigation.md
§3.1. The oblique-direction case is Phase 7 work (§10.2 item 2).

2.3 Latest UI Delivery
The Main Window, Home Page, Workspace shell, and Professional navigation now
use the centralized SVG asset catalog. The implemented interface includes:

SVG wordmark and logs/help/settings actions on the Home Page top bar.

logs_requested forwarding through HomePage to a temporary MainWindow
placeholder; the Logs Dialog itself remains deferred.

Distinct maximize, full-screen, and restore icons synchronized across both
top bars.

Theme-aware currentColor rendering and aspect-ratio preservation for
non-square SVG sources.

StartButton refined to an 80 px control with a 32 px icon and reduced outer margin.

SVG icons on the project and flow management actions.

Collapsible project search opened and closed through the search icon.

Project management page with multi-selection, removal confirmation, error handling,
and Home Page catalog refresh.

Project management Top Bar supports frameless window dragging from both its
background and logo, using the same Main Window drag filter as the Home Page.

Dedicated visual variants for Home Page top-bar actions and Community
Sidebar items.

Alternating project-table row colors.

Seed data stores the patient name directly, without the Caso prefix, and
normalizes projects created by previous seed runs.

2.4 Latest Phase 4A Delivery
The Imaging Reference Phantom v1 is now available at
tests/fixtures/imaging/reference_phantom.py. It provides a deterministic,
patient-independent CT volume with:

Dimensions (14, 12, 10) and spacing (0.6, 0.7, 1.5) mm.

Explicit RAS origin and a non-identity, orthonormal direction matrix.

Four asymmetric HU markers with known voxel-index and physical positions.

Fixed provenance and metadata identifying the synthetic reference source.

tests/integration/imaging/test_reference_phantom.py verifies deterministic
generation, physical sampling, and NumPy-to-VTK preservation of geometry and
intensity values.

The MPR orientation work on 2026-11-28 and 2026-11-29 produced:

tests/integration/imaging/test_reference_phantom_orientation.py — 5
deterministic geometry tests plus three strict per-plane assertions:
axial (promoted from xfail on 2026-11-29, proven at k=2 and k=5),
coronal (added strict, proven at j=2 and j=8), and sagittal
(added strict, proven at i=2 and i=11).

tests/integration/imaging/test_reference_phantom_3d_bounds.py — 2
deterministic 3D physical bounds tests against VtkImageAdapter via
TransformIndexToPhysicalPoint. No render window.

tests/integration/imaging/test_reference_phantom_standard_dicom_orientation.py
tests the standard axial DICOM direction (diag(-1, -1, 1) after
LPS-to-RAS conversion) for axial, coronal, and sagittal planes.

The phantom direction matrix is a −90° rotation about RAS Z. The corrected
reading is recorded in mpr_contract_decision_input.md §2.4. All three
MPR planes (axial, coronal, sagittal) are migrated to
vtkImageReslice with strict final-display tests and documented helpers
in MPRView (_axial_slice_via_reslice,
_coronal_slice_via_reslice, _sagittal_slice_via_reslice). The
per-plane phantom evidence is recorded in
vtk_image_reslice_investigation.md
§3.1, §3.1.1, and §3.1.2; the standard-DICOM correction is recorded in
§3.7. Production requests the final physical screen basis with
SetOutputDirection, including an explicit origin, spacing, and
single-slice extent. No plane-specific transpose or flip is applied
after reslicing. Pixel-level regression tests cover the original phantom
and the standard DICOM direction.

Antecipação 2026-11-30 — Scene-level autosave. Scene-level autosave
(5 s timer, dirty tracking via Scene.revision) was implemented as
part of Phase 4A.2. It persists scene.json only. Phase 8 remains
responsible for project-wide autosave (DomainObjectStore,
layout.json, workflow.json, backup rotation, journal, crash recovery)
and configurable intervals. See §7 and §10.3 for the full scope.

Antecipação 2026-11-30 — RenderingAdapter role and benchmark.
The RenderingAdapter role of ADR-0008 §2.4/§5 was materialized on
2026-11-30 in SceneBridge, not in a new class. SceneBridge now
compares Scene.revision and exposes sync_if_dirty(); the
VTKSceneRenderer gained a read-only scene accessor and kept its
public API unchanged. The role was placed in the existing bridge to
avoid duplicating responsibilities, consistent with §2.4/§2.6 of
agents.md and the non-recommendation in
vtk_image_reslice_investigation.md §6. The vtkImageReslice
benchmark on the 400×400×248 synthetic clinical-scale volume was also
recorded on 2026-11-30; see §2.2.1.

Phase 4A closure (2026-11-30). Phase 4A is closed. The rendering
acceptance criteria §4A.4 items 1–9 were verified. Criteria 1, 3, 7
are covered by automated tests; criteria 2, 4, 5, 6 were confirmed
visually on the clinical CBCT dataset (400×400×248); criterion 8 by
the Scene persistence tests; criterion 9 by the complete suite
(2049 passed, 2 skipped) and its benchmark results. Final MPR
orientation was confirmed visually on the clinical CBCT after the
standard-DICOM correction. The oblique-direction phantom remains
deferred to Phase 7 and does not block closure.

2.5 Early Phase 5 Delivery — Workspace Module Coupling
On 2026-11-28, a small Phase 5 slice was advanced to improve individual
Workspace element debugging:

The selected Flow now supplies the ordered, deduplicated module IDs shown in
the Top Bar instead of the previous hardcoded module tuple.

WorkspaceModuleController resolves each module to an injected
ModuleUISpec and materializes it through Workspace.load_spec().

Modules without a UI composition are visible but disabled, so stubs are not
presented as working features.

The active module remains selected while it exists; selecting another
available module replaces the Workspace composition atomically.

The controller disconnects and releases its Workspace reference when the
project closes.

This does not implement Flow creation/editing, persistent add/remove of modules,
WorkflowEngine, PanelRegistry, or layout persistence. Those remain Phase 5
work. Attach/detach of Editors within existing Areas is delivered as a separate
Phase 4B slice (see §2.6).

2.6 Phase 4B slice — Editor attach/detach
AreaEditorController (UI-only) orchestrates attaching, detaching, and
moving Editors between Areas that already exist. The Area's
EditorLayoutSpec is reconciled, not regenerated: existing SPLIT
direction and STACK orientation are preserved; a LEAF becomes a
HORIZONTAL SPLIT on the second attach; a SPLIT/STACK collapses to a
LEAF when one remains. That slice initially exposed an optional plus
overlay; it was superseded by the floating Tab Bar in §2.7. AreaWidget
injects attach_handler/detach_handler;
AreaLayoutRenderer adds a per-Editor close button only when
close_handler is injected. Detach never disposes the Editor —
disposal belongs to Workspace.clear(). This slice does not implement
Flow mutation, WorkflowEngine, PanelRegistry, or layout persistence.

2.7 Phase 4B slice — Editor Tab Bar Deliveries 1, 2, and 3
Deliveries 1 and 2 completed on 2026-12-01. AreaEditorController now
reconciles a LEAF with two or more Editors into a bottom-oriented
HORIZONTAL STACK instead of a SPLIT. EditorStack now accepts a single
Editor and emits add_requested, expand_toggled, and
close_requested.

Delivery 2 materializes the EditorStack and its Tab Bar capability for
every Editor leaf. The Tab Bar is currently visible only in the Central
Area; LEFT, RIGHT, and BOTTOM hide the switcher temporarily while
retaining the capability for later use. The active tab exposes
expand/minimize and close actions; inactive tabs do not. The Tab Bar
floats over the lower edge of the Editor content. The controls to the
right of the tabs are, in left-to-right order, Split Horizontal, Split
Vertical, and Add. Grid View was removed. The floating + overlay and
the duplicate per-Editor close header were removed. Existing
add/detach callbacks remain reachable through the Tab Bar.

When the last Editor is removed, the Area retains an empty Editor Stack
shell with its placeholder page and all Tab Bar controls. The Area model
remains empty; no synthetic Editor instance is inserted. A removed Editor
is retained by the controller, so + can restore that instance from the
empty shell. Selecting other Editors from the catalog still depends on the
planned AddEditorDialog built on the new dialog foundation.
Split Horizontal and Split Vertical now duplicate the active Editor
into a new independent instance inside the same Area. Each operation
creates a unique instance ID, initializes a fresh EditorContext, and
preserves any existing Stack as one side of the new split.

Delivery 3 completed the functional contract on 2026-12-02.
Area.maximized_editor_id stores the maximized state in the model
(Option B, §4.3 resolved). AreaLayoutRenderer connects
stack.active_editor_changed → Area.set_active_editor(...) and
stack.expand_toggled → Area.set_maximized_editor(...), and forwards
the latter to an injected expand_handler that Workspace uses to
refresh the Area and isolate its rendered Stack. When an Editor is
maximized, AreaLayoutRenderer.render() produces a single-tab
EditorStack; the Workspace reparents it to a surface covering the
entire Workspace, hides the normal composition and Workspace Top Bar,
and keeps only the selected Editor and its Tab Bar visible (minimize +
close + + + splits). Minimize, close, clear(), and load_spec()
restore the normal composition.

The Area width/height lock was also corrected on 2026-12-02.
AreaWidget.minimumSizeHint() now allows the Workspace splitter ratios
to prevail instead of preserving the Editors' intrinsic 404×404
minimum. Double-clicking a non-button region of the Workspace Top Bar
toggles the MainWindow between maximized and normal.

The confirmed model permits the same Editor type to be opened in
multiple Area regions. Each opening is an independent Editor instance
with its own Views, Active View, presentation state, and lifecycle;
instances do not know about one another. Duplicate splits create two
independent panes with separate presentation state and Tab Bars.

Visual correction complete (2026-12-02). The isolated Stack covers
the whole Workspace while preserving the Editor's internal grid of
Views (ADR-0013 §2.3). The normal multi-Area layout is restored on
Minimize. Verification with the TomographyEditor confirmed a 1000×700
Stack for a 1000×700 Workspace, resize tracking, close cleanup, and
the original two-Area composition after restoration. Details are in
editor_tab_bar_slice.md §8.

Validation after the duplicate-split implementation is recorded in
§2.2 (2123 passed, 2 skipped).

Before Delivery 4, resolve the category mapping for the Editor List
Dialog (§4.2 of editor_tab_bar_slice.md) and connect
available_editors() to a real catalog source; it currently defaults
to an empty tuple.

Historical plan (superseded by §2.8):

Next sequence — Delivery 4:

Resolve §4.2 with Option A by default: keep the Editor ABC unchanged
and use a local editor_id -> category map in the Workspace dialog.

Populate AreaEditorController.available_editors() from the real
Editor catalog, excluding instances already hosted where required.

Implement EditorListDialog in ui/workspace/areas/, grouped by
category, with localized Cancel and Add actions.

Connect the Central Tab Bar + action to the dialog and attach only
the Editor confirmed by the user.

Add dialog, attach, cancellation, empty-catalog, and i18n tests.

Run full validation, record the new baseline, and close Delivery 4.

2.8 Delivery 4 — adopted plan: EditorCatalog (Option B)
The historical plan in §2.7 is superseded. The developer adopted
Option B: create a concrete EditorCatalog as the long-term contract,
instead of a local editor_id -> category map inside the dialog. This
decision supersedes editor_tab_bar_slice.md §4.2, which had proposed
Option A. The Editor ABC remains unchanged; category and
area-compatibility metadata live in the catalog and are injected by the
composition root.

The following foundation is already complete:

src/cranioz/ui/dialogs/ with base, system, workspace, and modules
packages;

BaseDialog with immutable request handling, WindowModal default,
cancellation rules, keyboard behavior, accessibility feedback, runtime
translation, native window icon support, and no local stylesheet;

focused tests and the architecture ownership contract documented in
dialogs.md.

The existing building blocks the next sequence must reuse:

EditorRegistry — types only; register, resolve, create,
identifiers, contains. It does not filter by context; that is the
catalog's responsibility (editors.md §6).

Area — add_editor, remove_editor, editors, get_editor,
contains, editor_count, is_empty, active_editor_id,
maximized_editor_id, editor_layout_spec, placement, visible.

AreaManager — register, get, require, areas,
count_by_placement, has_central, clear.

Placement — CENTRAL, RIGHT, LEFT, BOTTOM.

LayoutBuilder(editor_registry, editor_catalog) — constructs the
AreaEditorController and injects the catalog.

Workspace.__init__ — receives editor_registry and the required
editor_catalog; it raises WorkspaceError when the catalog is None.

AreaEditorController(area_manager, editor_registry=None,
editor_catalog=None) — exposes candidates_for(area_id).
available_editors() / set_available() remain available for backward
compatibility and for the current attach behavior.

AreaWidget — editor_add_requested = Signal(str); the + reaches the
attach_handler (a Callable[[str], None]).

Workspace._wire_area_editors — where the attach_handler is built; the
AddEditorDialog is opened here.

tr(key, source_text, **params) from
cranioz.infrastructure.i18n — source_text is mandatory; the fallback
is the source text when the key is unknown.

EditorContext — frozen dataclass with translation_service,
icon_provider, theme_service, etc.

Editor ABC — editor_id, title, content_widget, views,
initialize/activate/deactivate/dispose,
persistent_state/restore_state. It has no icon_name in the
ABC; EditorStack reads it defensively via getattr.

EditorCatalog is implemented as a concrete class (Option B) in
cranioz.editors.core.editor.editor_catalog. Default metadata lives in
cranioz.editors.core.editor.editor_metadata.

The EditorCatalog contract:

python
@dataclass(frozen=True)
class EditorDescriptor:
    editor_id: str
    title: str
    category: str
    description: str = ""
    tags: tuple[str, ...] = ()
    enabled: bool = True
    reason: str = ""


class EditorCatalog:
    def __init__(
        self,
        registry: EditorRegistry,
        *,
        compatibility: Mapping[str, frozenset[Placement]] | None = None,
        categories: Mapping[str, str] | None = None,
        titles: Mapping[str, str] | None = None,
        descriptions: Mapping[str, str] | None = None,
        tags: Mapping[str, tuple[str, ...]] | None = None,
    ) -> None: ...

    @classmethod
    def empty(cls, registry: EditorRegistry) -> "EditorCatalog": ...

    def descriptors(self) -> tuple[EditorDescriptor, ...]: ...
    def editors_for_area(self, area: Area) -> tuple[EditorDescriptor, ...]: ...
    def descriptor(self, editor_id: str) -> EditorDescriptor: ...
    def is_compatible(self, editor_id: str, area: Area) -> bool: ...
Rules fixed by the developer:

Source of truth for types: EditorRegistry.identifiers(), in
registration order.

Compatibility: compatibility.get(editor_id) absent → compatible with
every Placement; present → area.placement in frozenset.

Exclusion: editors_for_area excludes editor_ids already hosted in
the target Area (move between Areas stays allowed, consistent with
Area.add_editor and the current attach behavior).

Default category: "General".

No Qt dependency; only Editor (for typing) and Placement.

EditorDescriptor lives in cranioz.editors.core.editor.editor_catalog
(next to EditorRegistry and Editor).

EditorSelectionRequest(area_id: str, editor_id: str) lives in
cranioz.ui.dialogs.workspace.add_editor_dialog.

EditorCatalog is injected into Workspace as a required parameter,
alongside editor_registry. Workspace raises WorkspaceError if it is
None, mirroring the existing project_context guard.

Decision status:

D1 — Confirmed editor identity and catalog visibility (2026-12-03).

editor.tomography → "Visualization", compatible with {CENTRAL}

editor.professional → "Information", compatible with {CENTRAL}

Tomography is the Editor. Axial, Coronal, Sagittal, and 3D are Views
owned by editor.tomography. Do not create editor.mpr or editor.3d
merely to host those Views.

editor.placeholder.no_flow and editor.mesh_debug remain internal
registrations but are excluded from the user-facing EditorCatalog and
AddEditorDialog. mesh_debug is registered only when
CRANIOZ_DEBUG_MESH=1. Placeholder remains available to the current
default Workspace composition until Areas can be declared empty without
a synthetic Editor instance.

D2 — Confirmed 2026-12-03: location of default metadata.
cranioz.editors.core.editor.editor_metadata contains
EDITOR_CATEGORIES, EDITOR_COMPATIBILITY, EDITOR_TITLES,
EDITOR_DESCRIPTIONS, and EDITOR_TAGS. The composition root imports and
passes them to EditorCatalog.

D3 — AddEditorDialog UI. Superseded 2026-12-03 after visual review:
SelectionDialogBase renders a compact card grid with the category as card
metadata. SearchField starts collapsed and is toggled by the search icon.
The minimal layout hides the context line by default.

D4 — Confirmed 2026-12-03: EditorDescriptor location.
cranioz.editors.core.editor.editor_catalog.

D5 — EditorSelectionRequest location. Confirmed 2026-12-03:
cranioz.ui.dialogs.workspace.add_editor_dialog.

D6 — Confirmed 2026-12-03: only exclude editor_ids already hosted in
the target Area (moves between Areas stay allowed). Internal Editor
registrations use an empty compatibility set and are therefore invisible
to every Area.

D7 — Supersession record. editor_tab_bar_slice.md §4.2 must be
updated to record that the decision changed from Option A to Option B
(concrete EditorCatalog).

Next sequence:

[Completed 2026-12-03] Fase 0 — EditorCatalog.

Create
src/cranioz/editors/core/editor/editor_catalog.py with
EditorDescriptor and EditorCatalog per the contract above.

Create
src/cranioz/editors/core/editor/editor_metadata.py with the confirmed
default metadata maps (D1/D2).

Tests in
tests/unit/editors/core/editor/test_editor_catalog.py:

stable order by registry.identifiers();

compatibility per Placement (None = all);

exclusion of editor_ids already in the target Area;

move between Areas is not excluded;

default category "General";

descriptor() / is_compatible() / KeyError for unknown ids;

EditorCatalog.empty(registry) behavior.

Run focused validation (unit tests, ruff, mypy on the new module).

[Completed 2026-12-03] Fase 1 — Wiring of the catalog.

The catalog is constructed once in __main__.py through
_build_editor_catalog(editor_registry), then passed through MainWindow,
Workspace, and LayoutBuilder to AreaEditorController.

LayoutBuilder and Workspace require the catalog. Workspace raises
WorkspaceError when it is None. AreaEditorController.candidates_for()
delegates filtering to the catalog, returns () when no catalog is
present, and raises AreaEditorControllerError for an unknown Area.

available_editors() / set_available() remain intact, so the current +
behavior is unchanged until Fase 4.

Tests, fixtures, and debug scripts that construct Workspace or
MainWindow were updated.

Focused validation completed with 1896 tests in tests/unit and
tests/integration/ui/workspace, plus 210 tests and 2 skips in
tests/integration/ui. Ruff, formatting, and mypy src are clean.

[Completed 2026-12-03] Fase 2 — ItemSelectionDialog (independent).

Implement in src/cranioz/ui/dialogs/base/item_selection_dialog.py:
ItemDescriptor, ItemSelectionRequest, and
ItemSelectionDialog(BaseDialog[ItemSelectionRequest]) with search,
single/multiple selection, deterministic order, empty state, and
retranslate_ui().

Export from ui/dialogs/base/__init__.py.

Tests in
tests/unit/ui/dialogs/base/test_item_selection_dialog.py.

Delivered with ItemDescriptor, ItemSelectionRequest, live search over title,
description, and tags, single/multiple selection, disabled items, empty and
no-match states, deterministic request order, and runtime retranslation.
SearchField gained public placeholder getter/setter support.

This phase does not depend on EditorCatalog, Area, Placement,
or Workspace.

[Completed 2026-12-03] Fase 3 — AddEditorDialog.

Delivered in
src/cranioz/ui/dialogs/workspace/add_editor_dialog.py:
EditorSelectionRequest, and
AddEditorDialog(SelectionDialogBase[EditorSelectionRequest]) parameterized by
target_area: Area, items: tuple[EditorDescriptor, ...], title, and
optional context text. Category metadata is shown on each card (D3).

_build_request() returns EditorSelectionRequest or None;
retranslate_ui() updates title, context, search placeholder, empty
text, category labels, search toggle, and primary action.

Tests in
tests/unit/ui/dialogs/workspace/test_add_editor_dialog.py:
grouping, search, acceptance, cancellation, empty catalog,
stale-selection handling, keyboard behavior, and i18n.

The dialog also provides an inline notice slot for the controller to explain
a stale selection when the dialog is reopened with refreshed candidates.

Fase 4 — Wiring of the + in Workspace._wire_area_editors.

Replace make_attach_handler so it:

resolves candidates via ctrl.candidates_for(area.area_id);
opens AddEditorDialog with parent=widget;
on Accepted, re-validates the request against current state
(stale selection);
applies via ctrl.attach_by_id(request.editor_id, area.area_id);
calls self._sync_area_editor_layout(area, widget).
On a stale selection, do not apply silently (dialogs.md §9.2):
show a translated QMessageBox.information and reopen the dialog with
fresh candidates.

Add integration tests in
tests/integration/ui/workspace/areas/test_area_widget_add_editor_dialog.py.

Fase 5 — Full validation and baseline.

ruff check --fix, ruff format, mypy src, pytest -q.

Record the new baseline in §2.2.

Update editor_tab_bar_slice.md §4.2 to record the Option B decision
(D7).

Close Delivery 4.

i18n keys. Use the workspace.add_editor.* namespace, with source_text
as the English fallback (tr returns the source text when the key is
unknown). Suggested keys: workspace.add_editor.title,
workspace.add_editor.context, workspace.add_editor.search,
workspace.add_editor.empty, workspace.add_editor.primary,
workspace.add_editor.category.<id>. Adding catalogs is optional; the
fallback path is already exercised by CatalogTranslationService.

Explicit non-goals for this delivery:

Do not add category to the Editor ABC.

Do not implement AddModuleDialog, ImportObjectsDialog, or the shared
progress surface (they belong to later dialog-delivery steps in
dialogs.md §15).

Do not implement Flow mutation, WorkflowEngine, PanelRegistry, or
layout persistence (Phase 5).

Do not touch Views (Axial/Coronal/Sagittal/3D grid) — internal to the
Editor (ADR-0013 §2.3).

Do not introduce a second icon-management system; reuse the existing
catalog in src/cranioz/ui/icons/catalog.py.

Do not create per-Area AddEditorDialog subclasses; one parameterized
dialog serves all Areas (dialogs.md §9.2).

3. Immediate Priorities
The DICOM visualization bug is considered resolved and must not be reopened
as an active task. Phase 4A closed on 2026-11-30.

[Completed 2026-11-30] Phase 4A — Imaging Core & Rendering Validation.

Phase 4B — Import & Visualization UI.

Unified Import Dialog and category-specific importers.

Resource preview and management.

ViewerLayoutManager and dynamic layouts.

2D and 3D tools.

Clinical transfer functions.

Viewer status indicators.

VTK lifecycle and UI integration tests.

Phase 4B must reuse the Phase 4A reference dataset and its acceptance
tests. The phantom is retained for Phase 7.

Professional Telas 3–7, L.0.2 Deliveries C/D, and the remaining
Professional capabilities are future backlog work. They do not block
Phase 4B.

The active parallel Workspace slice is the Editor Tab Bar plan.
Deliveries 1, 2, and 3, the Workspace refinements, and duplicate Area
splits are complete. The dialog foundation, EditorCatalog wiring,
ItemSelectionDialog, AddEditorDialog, and the + wiring are complete. The
next sequence is full validation and baseline recording (Fase 5). This work
must not expand into Flow mutation or general module management.

4. Sprint L — Closed Professional Module Scope
Sprint L is closed for the accepted Phase 3 scope.

Stage	Scope	Status
L.0	System form widgets	Complete
L.0.2 A/B	Extended widget suite	Complete
L.0.2 C/D	TimelineSlider, ColorPicker, Histogram, final harness and HiDPI closure	Deferred
L.1	Professional Editor and profile integration	Complete; visually approved 2026-11-26
L.2	Navigation, sections, ordering, and persistence for the profile workflow	Complete for Phase 3 scope; remaining screens deferred
4.1 L.1 — Remaining Actions
The implementation includes:

Professional domain and SQLite profile persistence.

Repository and service layer.

Command/query flow.

ProfessionalEditor.

Tela 2 profile interface.

Central-Area composition.

professional.* settings integration.

Visual debug harness and focused tests.

Remaining actions:

☑ Decide the ownership and exposure contract for ModuleUISpec, respecting the package dependency rules established by ADR-0015.
☑ Align professional.md and related architecture documentation with the approved decision.
☑ Validate the Editor registration and Workspace materialization path.
☑ Decide whether application-level selection of PROFESSIONAL_UI_SPEC belongs to Sprint L or to the future module activation flow.
☑ Perform manual visual review of Tela 2.
☑ Record approval or required corrections.
Visual review on 2026-11-26 identified that the Tela 2 title was hidden
under the Workspace Top Bar. Header clearance was corrected and the
corrected Tela 2 was approved by the developer on 2026-11-26.

Approved decision (2026-11-26): PROFESSIONAL_UI_SPEC remains owned by the UI Workspace composition layer and is selected and registered by the composition root. Built-in Modules must not import Workspace components or concrete Editors.

4.2 L.2 — Professional Navigation
Goal: Complete the Professional Editor's internal navigation and configuration interactions for the delivered profile workflow.

Scope:

☑ Integrate CollapsibleSection into the Tela 2 profile groups.
☑ Integrate DragList for ordering the Tela 2 profile groups.
☑ Persist and restore the Tela 2 section order through professional.ui.navigation_order.
☑ Persist and restore Tela 2 section expansion state through professional.ui.collapsed_sections.
☑ Integrate IconSidebar with the six Professional tabs.
☑ Implement SvgIconProvider with Unicode fallback and migrate the six Professional navigation icons.
☑ Implement navigation between the six Professional tabs; unimplemented tabs show localized placeholders.
☑ Support section expansion/collapse and drag ordering in Tela 2.
☑ Persist and restore Tela 2 navigation order.
☑ Validate theme changes, including SVG icon recoloring and refresh.
The following items belong to the future Professional backlog and do not block any phase:

Integrate EyeToggleButton and VisibilityToggle in the Tela 7 top-level tab configuration.

Implement prototype screens Tela 3–7.

Implement and persist Tela 7 top-level tab visibility and ordering.

Complete pending translations and language-change validation.

Migrate remaining appearance and icon usage in Professional widgets.

Validate keyboard and accessibility behavior across the complete Professional module.

Tela 2 section visibility is not required by the approved prototype.
Visibility and ordering controls belong to the Tela 7 top-level tab
reorganization dialog.

Professional-specific compositions must remain inside the Professional Editor unless a demonstrated reuse case justifies extracting them into system widgets.

The clinical RulerOverlay is not part of the generic widget catalog. Its implementation must follow ADR-0003 and the requirements of its first consuming Editor.

4.3 L.0.2 Deferred Deliveries
These deliveries remain outside the immediate execution sequence.

Delivery C

TimelineSlider

ColorPicker

Histogram

Delivery D

Consolidate the visual debug harness.

Reproduce the required prototype screens.

Validate Dark and Light themes.

Validate HiDPI at scale factors 1.5 and 2.

Close the widget catalog entries.

Run complete validation.

Do not start C/D merely to complete the original widget list. Reassess their necessity when a concrete consumer requires them.

4.4 Sprint L Closure
☑ Developer approved Sprint L closure for the accepted Phase 3 scope on 2026-11-27.
☑ Validate the Professional Editor through the actual Workspace and Editor lifecycle.
☑ Validate ModuleUISpec registration and materialization.
☑ Validate navigation and presentation-state persistence.
☑ Validate theme changes.
☑ Run the complete test suite and static analysis.
☑ Record remaining profiles, screens, translations, accessibility, and widget-catalog work as future Professional backlog.
Phase 3 and Sprint L are closed as of 2026-11-27. Future Professional work must be scheduled separately and must not reopen Phase 3.

5. Phase 3 Closure and Deferred Work
5.1 Project Management UI
The project deletion API and its Phase 3 user-facing interface are implemented.

☑ Implement project search.
☑ Implement project sorting.
☑ Validate project sorting visually through the Home Page debug harness.
☑ Implement project selection and multi-selection behavior.
☑ Implement project removal UI.
☑ Connect removal to the existing ProjectManager.delete_project API.
☑ Validate confirmation, error handling, and catalog refresh.
☑ Validate frameless window dragging from the project management Top Bar.
☑ Ensure External Reference source data is never deleted with the project.
Visual validation on 2026-11-26 confirmed ascending order and sort indicators for project name, ID, and creation date.

The project import/export interface is not part of Phase 3; it belongs to Phase 8.

5.2 Phase 3 Closure
Phase 3 was formally closed on 2026-11-27:

☑ Complete Sprint L for the accepted Phase 3 scope.
☑ Resolve ModuleUISpec ownership.
☑ Approve Tela 2 visually (2026-11-26).
☑ Complete project search, sorting, selection, and removal UI.
☑ Run complete validation.
☑ Update implementation_plan.md with verified completion status.
☑ Update documentation and record remaining technical debt.
☑ Defer Professional Telas 3–7 and remaining module capabilities to future work.
The deferral was approved by the developer because the remaining Professional pages neither block nor unlock any phase. Phase 4A is closed; Phase 4B is next.

6. Current Phase — Phase 4
Phase 4 was divided into two milestones. Phase 4A is closed.

6.1 Phase 4A — Imaging Core & Rendering Validation
Primary objective: Validate the complete DICOM → Volume → Scene → VTK → MPR/3D path.

Status: Complete 2026-11-30.

Delivered increment: Imaging Reference Phantom v1 and its deterministic
geometry/intensity tests. All three MPR planes migrated to
vtkImageReslice with strict final-display orientation tests,
including the standard axial DICOM direction. The
RenderingAdapter role is materialized in SceneBridge. The
vtkImageReslice benchmark on the 400×400×248 synthetic clinical-scale
volume is recorded.

Scene persistence is complete:

Read/write: read_scene_file, write_scene_file, and
FilesystemSceneProvider (get_scene, set_project, clear).

Revision tracking: Scene.revision with effective-mutation-only
increments, and Scene.mark_clean() called by scene_from_dict so a
Scene loaded from disk starts at revision 0.

Scene-level autosave is complete. It persists only scene.json; the
project-wide persistence responsibilities remain in Phase 8. See §10.3.

The historical vtkImageReslice investigation is complete; see
vtk_image_reslice_investigation.md. The developer's caveat was honored
by documenting the historical problems before any production change.

Closure record (2026-11-30): Phase 4A closed after the rendering
acceptance criteria §4A.4 items 1–9 were verified. Criteria 1, 3, 7 are
covered by automated tests; criteria 2, 4, 5, 6 were confirmed visually
on the clinical CBCT dataset (400×400×248); criterion 8 by the Scene
persistence tests; criterion 9 by the complete suite (2049 passed,
2 skipped) and its benchmark results. Final MPR orientation was also
confirmed visually after the standard-DICOM correction. The
oblique-direction phantom remains deferred to Phase 7 and does not block
closure.

The reference dataset and its tests remain available for reuse in Phase 7.

Do not expand the visualization UI before the rendering acceptance criteria are satisfied.
(Phase 4A is closed; Phase 4B may now expand the visualization UI.)

6.2 Phase 4B — Import & Visualization UI
After Phase 4A validation:

Unified Import Dialog and category-specific importers.

Resource preview and management.

ViewerLayoutManager and dynamic layouts.

2D and 3D tools.

Clinical transfer functions.

Viewer status indicators.

VTK lifecycle and UI integration tests.

6.3 Module Registration Boundary
Phase 4 completes module discovery and registration for Editors, Tools, Services, and Flow definitions.

It does not implement workflow execution. WorkflowEngine and Flow execution belong to Phase 5.

7. Deferred Work and Known Issues
Item	Status	Reference / Destination
Professional Telas 3–7	Deferred	Future Professional backlog
Remaining Professional module capabilities	Deferred	Future Professional backlog
L.0.2 Deliveries C/D	Deferred	Future Professional backlog
Logs Monitor	Deferred; unscheduled	monitor_logs.md
SQLite ProjectIndex and Recent Projects	Planned	Phase 8 / ADR-0016
Project import/export	Planned	Phase 8
Remaining SVG migration outside Main Window, Home Page, Workspace, and Professional	Planned	Phase 8
General AI and Node System	Planned	Phase 10
GeometryRevision, asset deduplication, and advanced geometry operations	Deferred	Geometry roadmap
Startup optimization and lazy imports	Backlog	Future maintenance
VTK GetData() deprecation	Deferred	VTK compatibility work
Test stub documentation	Maintenance	Infrastructure tests
Remaining hardcoded appearance literals	Tracked debt	Appearance architecture
Explicit Save button for Scene	Deferred	UX backlog; autosave covers the main use case
Autosave project-wide (Phase 8)	Planned	Phase 8
DomainObjectStore persistence	Planned	Phase 8
Transaction journal	Planned	Phase 8
Backup rotation	Planned	Phase 8
Crash recovery	Planned	Phase 8
Configurable autosave interval via UI	Planned	Phase 8
Delivery 3 visual correction — maximized Editor covers the Workspace	Complete 2026-12-02	§2.7, §10.4, editor_tab_bar_slice.md §8
Area split (horizontal/vertical) duplicate wiring	Complete 2026-12-02	editor_tab_bar_slice.md §8.8
Dialog package and BaseDialog foundation	Complete 2026-12-02	§2.8, dialogs.md
EditorCatalog concrete class (Option B adopted)	Complete 2026-12-03 — Fase 0	§2.8
EditorCatalog wiring through Workspace and MainWindow	Complete 2026-12-03 — Fase 1	§2.8
editor_tab_bar_slice.md §4.2 supersession (Option A → Option B)	Pending edit	§2.8 D7
ItemSelectionDialog	Complete 2026-12-03 — Fase 2	§2.8
AddEditorDialog	Complete 2026-12-03 — Fase 3	§2.8
Workspace + wiring to AddEditorDialog	Complete 2026-12-03 — Fase 4	§2.8
AddModuleDialog, ImportObjectsDialog, shared import progress surface	Planned	dialogs.md §15
Reconcile editor_tab_bar_slice.md §6 "EditorListDialog in ui/workspace/areas" with dialogs.md §4.3 ("ui/dialogs/workspace/")	Pending decision	§2.8, dialogs.md
7.1 Logs Monitor
The Logs Monitor is a developer-facing diagnostic subsystem specified in
monitor_logs.md. The Home Page button and logs_requested wiring are
implemented; LogsDialog, QtLogHandler, and diagnostic routing remain
deferred.

It is distinct from the clinical Console, History, and Telemetry. Its implementation belongs to a dedicated sprint and does not block Phase 4B.

7.2 Icon Infrastructure
The production composition root installs SvgIconProvider with
UnicodeIconProvider as the fallback. Theme-aware recoloring, cache
invalidation, HiDPI rendering, aspect-ratio preservation, and centralized
logical-name-to-path resolution are implemented. The Main Window, Home Page,
Workspace shell, and Professional navigation assets are migrated. Icons
without a migrated SVG continue to use Unicode without changing their
consumers. Progressive migration of the remaining assets is planned for Phase

Do not create a second icon-management system.

New SVG assets are added to src/cranioz/assets/icons/.

Rules for manual asset addition:

Register each logical name and relative asset path in
src/cranioz/ui/icons/catalog.py.

Use lowercase snake_case; there are no dark/ or light/ subdirectories.

Use currentColor for monochrome paint so theme and state colors are applied.

Prefer a viewBox="0 0 24 24" source with a transparent background.

Do not embed raster images, fonts, scripts, or external references.

Reuse the same SVG by requesting the same logical name from multiple widgets.

A fully new logical name also requires catalog and Unicode fallback updates.

8. Architectural Constraints
The following constraints apply to all upcoming work:

Follow accepted ADRs and package dependency boundaries.

Consult widget_catalog.md before creating or modifying reusable system widgets.

Generic reusable widgets belong in src/cranioz/ui/widgets/.

Dialog windows belong in src/cranioz/ui/dialogs/, not ui/widgets/.

Dialogs present immutable requests; controllers validate and apply them.

Area compatibility is filtered before an Editor-selection dialog is
populated.

Editor-specific overlays belong in src/cranioz/ui/editors/overlays/.

Icon-based actions belong in src/cranioz/ui/tools/builtin/.

Editor-specific compositions remain inside their Editor unless broader reuse is demonstrated.

Modules must not instantiate concrete Editors.

Domain data must not depend on Qt or VTK.

Scene and domain objects remain the canonical source of clinical data.

Long-running operations use TaskManager and support cancellation.

VTK render-window operations remain on the GUI thread.

User-facing strings use TranslationService.

Shared visual properties use ThemeService and design tokens.

Logs and telemetry must not expose PHI.

9. Validation Procedure
Run the complete validation suite after each delivery and before closing a phase or milestone.

powershell
.venv\Scripts\python.exe -m ruff check . --fix
.venv\Scripts\python.exe -m ruff format
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
9.1 Validation Rules
Do not accept new test failures.

Do not introduce new Ruff violations.

Do not introduce new mypy errors.

Investigate regressions against the last recorded baseline.

Do not reduce test coverage merely to obtain a passing suite.

Record the execution date and actual results after each completed delivery.

10. Next Handoff
10.1 Completed — MPR migrations and orientation (2026-11-29; corrected 2026-11-30)
[Completed 2026-11-29] Axial plane migrated to vtkImageReslice.
Contract: arr == np.flipud(volume.data[k].T), shape (nx, ny),
proven at k=2 and k=5. Strict test in place.

[Completed 2026-11-29] Coronal plane migrated to vtkImageReslice.
Display contract: arr == np.flipud(volume.data[:, j, :]), shape (nz, nx),
proven at j=2 and j=8 (j=5 is a phantom symmetry). Strict test in place.

[Completed 2026-11-29] Sagittal plane migrated to vtkImageReslice.
Display contract: arr == np.flipud(volume.data[:, :, i]), shape (nz, ny),
proven at i=2 and i=11 (i=7 is a phantom symmetry). Strict test in place.

10.2 MPR closure and deferred items
[Completed 2026-11-30] QImage.flipped(Vertical) no
_render_slice — o VTK agora recebe a direção física final da imagem
por SetOutputDirection e entrega o array já orientado para o QImage.
test_reference_phantom_display_orientation.py protege linhas e
colunas físicas dos marcadores no phantom original, e
test_reference_phantom_standard_dicom_orientation.py cobre a direção
DICOM axial padrão.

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
de renderização da Fase 4A estarem satisfeitos. (Satisfeitos; Fase 4A fechada.)

10.3 Scene Autosave — Completed 2026-11-30
Scene-level autosave was implemented in Phase 4A as a subset of the
Phase 8 project-wide autosave.

10.3.1 Scope (approved by the developer on 2026-11-30)
In scope:

ScenePersistence Protocol (set_project(project_id), save(scene), clear()).

FilesystemSceneProvider implements both SceneProvider and ScenePersistence.

FilesystemSceneProvider.save(scene: Scene) method.

MainWindow autosave timer (5 s), synchronous write on the GUI thread,
no TaskManager, no lock.

Dirty tracking: MainWindow compares scene.revision to
_last_saved_revision at each tick.

Final save on project close, with the same error handling as the
periodic tick.

Project switch: close and persist the previous project before
configuring the provider for the new one.

Tests: deterministic, with a monkeypatched or reduced timer interval;
no 5.5 s waits in the fast suite.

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
Persistence approach: Option (b) — FilesystemSceneProvider implements
both ports; a single object in runtime; one projects_root, one
ProjectPathResolver, one cache.

Write signature: ScenePersistence.save(scene: Scene) -> None. The
Scene is passed explicitly; no implicit cache dependency.

ScenePersistence Protocol: set_project(project_id), save(scene),
clear(). InMemorySceneProvider does not implement ScenePersistence.

MainWindow injection: receives scene_provider: SceneProvider | None
and scene_persistence: ScenePersistence | None, both optional. In
production, both point to the same FilesystemSceneProvider.

Scene.revision semantics: increment only on effective mutation. See
§10.3.3.

add_relationship: keeps current behavior (duplicates allowed, always
increments). Registered as an A-Parte-1 pendência referencing
scene.md §14.

save is synchronous: no TaskManager, no thread, no lock. GUI thread
serializes read and write.

Close behavior: final save respects the same error handling as the
autosave tick; failure is logged and the close proceeds (no
user-facing dialog in this version). Project switch completes the
previous project's close and persistence before configuring the new
one.

_last_saved_revision and _scene_dirty: reset on project open.
_scene_dirty is derived from scene.revision != _last_saved_revision
(no explicit flag needed).

Timer creation: only when scene_persistence is not None.

Tests: deterministic; timer interval reduced or monkeypatched; no
5.5 s waits in the fast suite. Optional real-interval integration test
may exist separately.

No lock, no TaskManager, no additional concurrency abstractions. The
GUI thread serializes reads and writes; the JSON payload is KBs, not
MBs.

scene_from_dict baseline: a Scene loaded from disk is, by definition,
already persisted. scene_from_dict calls Scene.mark_clean() before
returning, so the loaded Scene starts at revision == 0 and does not
trigger autosave immediately after opening a clean project.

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

src/cranioz/main.py — production wiring uses one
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
None. Phase 4A closed on 2026-11-30.

The oblique-direction phantom remains deferred to Phase 7
(next_steps.md §10.2 item 2) and is not a Phase 4A acceptance item.

10.4 Phase 4B Editor Tab Bar — visual correction complete
[Completed 2026-12-02] Delivery 3 now covers the whole Workspace when
an Editor is maximized. The Workspace reparents the refreshed
single-Editor Stack to an isolated surface, hides the normal
composition, and restores it on Minimize. Closing the isolated Editor
and clearing/reloading the Workspace also release the surface.

The Editor's internal grid of Views remains intact. The 2×2 grid now
uses stretch factors instead of fixed splitter sizes. Verification is
recorded in editor_tab_bar_slice.md §8; the new baseline is 2123
passed and 2 skipped. Delivery 4 is no longer blocked by this item.
The follow-up refinements also hide Tab Bars in LEFT, RIGHT, and BOTTOM,
apply the Workspace width/height ratios, and support Top Bar double-click
maximize/restore. Split Horizontal/Vertical duplicate the active Editor
in an independent pane.

10.5 Delivery 4 handoff — EditorCatalog (Option B) and dialogs
The developer adopted Option B on 2026-12-03. The historical plan in
§2.7 (Option A, local category map inside the dialog) is superseded by
§2.8. The active handoff is:

[Completed 2026-12-03] Fase 0 — Create EditorCatalog.

src/cranioz/editors/core/editor/editor_catalog.py with
EditorDescriptor and EditorCatalog per §2.8.

src/cranioz/editors/core/editor/editor_metadata.py with the confirmed
default metadata maps (D1/D2).

Unit tests per §2.8 Fase 0.

[Completed 2026-12-03] Fase 1 — Wire the catalog.

LayoutBuilder, AreaEditorController, Workspace, MainWindow,
__main__.py, tests/conftest.py, and the debug scripts listed in §2.8.

Focused validation of tests/unit and
tests/integration/ui/workspace.

[Completed 2026-12-03] Fase 2 — ItemSelectionDialog.

src/cranioz/ui/dialogs/base/item_selection_dialog.py and tests.

Independent of EditorCatalog.

[Completed 2026-12-03] Fase 3 — AddEditorDialog.

src/cranioz/ui/dialogs/workspace/add_editor_dialog.py and tests.

[Completed 2026-12-03] Fase 4 — Wire the + in Workspace._wire_area_editors.

Use ctrl.candidates_for(area.area_id), AddEditorDialog,
stale-selection re-validation, and ctrl.attach_by_id(...).

Integration tests under
tests/integration/ui/workspace/areas/.

Focused validation completed with 37 tests in the Workspace dialog
integration files, 316 tests across unit Workspace/dialog/architecture
coverage, and 167 integration tests. Ruff and mypy are clean.

Fase 5 — Full validation and baseline (next).

ruff, mypy, pytest -q.

New baseline in §2.2.

Update editor_tab_bar_slice.md §4.2 to record the Option B
supersession (D7).

Decision status (see §2.8):

D1 — Confirmed: default metadata map and catalog visibility are
recorded in §2.8.

D2 — Confirmed: default metadata lives in editor_metadata.

D3 — Superseded after visual review: AddEditorDialog uses the shared
SelectionDialogBase card grid. SearchField starts collapsed and the search
icon toggles it.

D4 — Confirmed: EditorDescriptor lives in
cranioz.editors.core.editor.editor_catalog.

D5 — Confirmed: EditorSelectionRequest lives in
cranioz.ui.dialogs.workspace.add_editor_dialog.

D6 — Confirmed: only editors already hosted by the target Area are
excluded; moves between Areas remain allowed.

D7 — Update editor_tab_bar_slice.md §4.2 to record the Option B
decision, and reconcile editor_tab_bar_slice.md §6
("EditorListDialog in ui/workspace/areas/") with dialogs.md §4.3
("ui/dialogs/workspace/").

10.6 Deferred Work Explicitly Outside This Scope
Do not implement as part of the Delivery 4 dialog work:

Explicit Save button for Scene (UI, i18n, icon, visual dirty state).

Project-wide autosave of Phase 8 (DomainObjectStore, layout.json,
workflow.json).

Backup rotation.

Transaction journal.

Crash recovery / session restoration.

Configurable autosave interval via UI.

Multiple Scenes per Project.

AddModuleDialog, ImportObjectsDialog, shared import progress surface.

Flow mutation, WorkflowEngine, PanelRegistry, layout persistence.

Changes to Views (Axial/Coronal/Sagittal/3D grid).

10.7 Pendências registradas para A-Parte-1
These are not part of the current scope and must not be addressed here:

add_relationship allows duplicate relationships; scene.md §14 says
"Duplicate relationships should not be silently created." The current
behavior is kept; alignment is deferred to A-Parte-1.

AddObjectToSceneHandler does not validate membership against
DomainObjectStore (scene.md §7).

RemoveObjectFromProjectCommand and its handler do not exist
(ADR-0008 §2.3).

test_scene_query_adapter.py is empty (a stub).

11. Reference Documents
implementation_plan.md — authoritative roadmap and completion criteria.

docs/architecture/widgets/widget_catalog.md — widget inventory and contracts.

docs/architecture/modules/professional/professional.md — Professional domain and persistence.

docs/architecture/appearance/ — theme and design-token architecture.

docs/architecture/dialogs/dialogs.md — dialog architecture, package ownership, contracts, and implementation order.

ADR-0003 — widget, overlay, and tool classification.

ADR-0015 — Editor and Module package boundaries.

ADR-0016 — ProjectIndex synchronization.

ADR-0018 — Professional module SQLite persistence.

monitor_logs.md — deferred Logs Monitor specification.

docs/development/planning/editor_tab_bar_slice.md — current Phase 4B slice, including §8 (completed visual correction to Delivery 3). §4.2 must be updated to record the Option B supersession (D7).

docs/architecture/editors/editors.md — Editor, EditorRegistry, and EditorCatalog contracts (§5, §6).

docs/architecture/editors/List_of_editors.md — reference for the default category map (D1).

docs/architecture/workspace/workspace.md — Area, Editor, and Layout contracts referenced by the catalog and the dialog wiring.

Authority: implementation_plan.md defines phase scope and completion criteria. ADRs define accepted architectural constraints. widget_catalog.md defines reusable widget contracts. dialogs.md defines dialog architecture and contracts. This document defines immediate execution priorities and handoff.
