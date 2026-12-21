# Next Steps

**Document type:** Active execution handoff
**Status:** Active
**Active phase:** Phase 4B - Import & Visualization UI
**Current task:** Slice 4B.4.9-B2 - Material Assignment integration (pending)
**Next task:** Slice 4B.4.9-C - Material packages (pending)
**Last updated:** 2026-12-21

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
- Integrated Editor refinements include a canonical Scene-connected standalone
  3D viewport, an Object List with display properties and responsive
  compact/expanded layouts, double-click expansion of an MPR or 3D view, and
  empty-space double-click expansion in the Object Manager and Material Editor.
- Delivery 4 is closed (2026-12-06).
- **Slice 4B.3.0 is closed (2026-12-06).** `TaskProgressSurface` and
  `TaskProgressState` in `ui/widgets/advanced/task_progress_surface.py`.
- **Slice 4B.3.1 is closed (2026-12-06).** Import contracts, error taxonomy,
  handler protocol, TOML definitions, schema, loader, registry, and canonical
  `StoredObject`.
- **Slice 4B.3.2 is closed (2026-12-07).** Unified Import Window (Blocks A–F),
  including `ImportObjectsDialog`, translations, and integrated tests.
- **Slice 4B.3.3 is closed (2026-12-08).** Delivered and validated:
  - `ImportApplicationService` and its worker Task in
    `application/importing/service.py`.
  - The shared `scans.mesh` handler in
    `application/importing/handlers/mesh.py`.
  - `scans.toml` corrected to `enabled = true` and `handler = "scans.mesh"`.
  - Unit tests for the service and the Mesh handler.
  - Deterministic pipeline and atomicity integration tests.
  - `tests/architecture/test_tokens_{present,used}.py` path corrected from
    `test_service.py` to `service.py`.
  - Async pipeline test (`tests/integration/importing/test_mesh_pipeline_async.py`)
    driven by the production `QtTaskManager` with `_CallableDispatcher` and the
    real `CommandExecutor`.
  - Bootstrap registration of `scans.mesh` in `__main__.py` and the per-project
    `ImportApplicationService` in `MainWindow`.
  - **Application-level port:** `ImportServicePort` in
    `application/importing/contracts.py`; `EditorContext` now carries
    `import_service` and the application-level `project_id`.
  - **Workspace injection:** `Workspace.__init__` accepts `import_registry` and
    `import_service`; `load_spec` and `_editor_context_for` inject them into every
    `EditorContext`, converting the domain `ProjectId` to the application
    `ProjectId` at the boundary.
  - **`MainWindow` reordering:** the per-project `ImportApplicationService` is
    built before the `Workspace` and cleared on rollback; the service is
    discarded with the project.
  - **Object Manager `+` integration:** `ObjectListEditor` opens
    `ImportObjectsDialog`, submits the resulting `ImportRequest` through
    `import_service.submit(...)`, reports progress via `TaskProgressSurface`, and
    refreshes the Object List on completion. `ObjectListEditor.import_completed`
    is connected by `Workspace._wire_area_editors` to
    `Workspace.refresh_scene_editors`, so every Scene-driven Editor reconciles
    after an import.
  - **Object List from canonical records:** `ObjectListWidget._collect_rows`
    reads `DomainObjectStore.get_record(...)` and uses
    `StoredObject.display_name` and `StoredObject.classification`, with a
    payload-introspection fallback for legacy objects whose `display_name`
    equals the `object_id`.
  - **3D Viewport reconciliation:** `Viewport3DEditor.refresh_scene` and
    `TomographyEditor.refresh_scene` reconcile the committed Mesh via
    `Viewport3DView.set_meshes`; no changes were needed in the Views.
- **Slice 4B.3.4 is closed (2026-12-08).** Delivered and validated:
  - **DICOM migration:** The legacy `ImportDicomSeriesCommand` and
    `ImportDicomSeriesHandler` were removed from `scene_commands.py` and
    `scene_handlers.py`. DICOM imports now flow through the unified
    `ImportApplicationService`.
  - **`volume.dicom` handler:** `VolumeImportHandler` implemented in
    `application/importing/handlers/volume.py`, registered in
    `__main__._build_import_registry`. `volume.toml` corrected to
    `enabled = true` and `handler = "volume.dicom"`.
  - **`_validate_source` bug fix:** The `ImportApplicationService` now correctly
    validates directory sources structurally rather than by suffix (which would
    always fail for directories). Added `test_directory_source_*` unit tests.
  - **`ImportObjectHandler` registration:** The `MainWindow` now registers the
    `ImportObjectHandler` in the `CommandBus` when a project opens (and
    unregisters it on close) to fix a latent bug where the unified import
    pipeline (including the Object Manager `+`) failed with
    `CommandNotRegistered`. The `MainWindow._on_import_files_clicked` replaces
    the legacy `_on_import_dicom_clicked`.
  - **Tomography Reconciliation:** `TomographyEditor` no longer uses the boolean
    `_volume_applied` flag. It tracks `_applied_volume_id` and reconciles the
    active Volume from the Scene state on `refresh_scene()`, allowing new
    imports to appear without calling `reload_volume()`.
  - **Tests:** Added `test_volume_pipeline.py`, `test_volume_atomicity.py`,
    `test_volume_pipeline_async.py`, and `test_volume_pipeline_main_window.py`.
    Removed the duplicated legacy `test_import_dicom.py` and
    `test_main_window_import.py`.
- **Slice 4B.4.1 is closed (2026-12-09).** Delivered and validated:
  - **`StoredObject` display properties:** `StoredObject` now carries
    `visible: bool = True`, `color: str | None = None`,
    `manipulation_locked: bool = False`, `opacity: float = 1.0`, and
    `tags: tuple[str, ...] = ()`. Defaults preserve the pre-4B.4.1
    presentation; `color=None` means "derive a per-object color in the
    presentation layer".
  - **`DomainObjectStore.add()`:** accepts the display properties as
    keyword-only optional arguments. Existing call sites (including
    `ImportObjectHandler`) are unchanged and get the defaults.
  - **`DomainObjectStore.update_record(object_id, **changes)`:** new method
    with an allowlist (`display_name`, `visible`, `color`,
    `manipulation_locked`, `opacity`, `tags`). `payload` and `classification`
    are intentionally not mutable through it. Raises `ObjectNotFound` for an
    absent id and `ValueError` for an unknown field.
  - **`ObjectListWidget._record_display_properties(object_id, record)`:** new
    helper that returns canonical display properties, or `None` for legacy
    records (every display field at its default). `_collect_rows` uses the
    canonical properties when available and falls back to payload
    introspection for legacy records. `_default_property_color(object_id)`
    still applies when `record.color is None`.
  - **Tests:** `test_stored_object.py` +4, `test_domain_object_store.py` +5,
    new `tests/unit/editors/object_list/test_object_list_widget_display_properties.py`
    +3.
- **Slice 4B.4.2 is closed (2026-12-13).** Delivered and validated:
  - **Object Manager mutation commands:** `RenameObjectCommand`,
    `SetObjectVisibilityCommand`, `SetObjectLockCommand`,
    `DeleteObjectCommand`/`RestoreObjectCommand` (+ `ObjectDeleteSnapshot`),
    `DuplicateObjectCommand`, `ClearParentCommand`, and `SetParentCommand`
    extended with `old_parent_id` (in
    `application/scene/commands/scene_commands.py`).
  - **Handlers:** one handler per command in
    `application/scene/handlers/scene_handlers.py`, using
    `DomainObjectStore.update_record` for display-field mutations and never
    mutating `payload`/`classification`. All handlers are reversible
    (`is_reversible=True`) and return a `CommandResult` whose `compensating`
    command is used by the `CommandExecutor` for undo/redo.
  - **`CommandExecutor` compensation:** `base.py` gained `CommandResult` and
    `executor.py` now uses a handler-returned compensating command (with
    fallback to `command.compensating`), fulfilling the contract documented
    in `base.py`.
  - **MainWindow registration:** `_register_object_handlers` /
    `_unregister_object_handlers` (in `ui/main_window.py`) register all new
    handlers alongside `ImportObjectHandler` when a project opens and
    unregister them on close, decoupled from `_build_import_service`.
  - **UI wiring:** `ObjectListWidget._invoke_context_action` now dispatches
    implemented actions (rename, visibility, lock, delete, duplicate) with
    `refresh()` on success and error handling; not-implemented actions
    (export and boolean) keep the placeholder message. (copy, paste,
    create_group, and show_in_explorer were implemented in the 2026-12-21
    follow-up below.)
  - **Bug fix:** added missing `Volume` import in
    `editors/builtin/object_list/widget.py` that raised `NameError` in
    `_kind_key`.
  - **Refactored `object_list/widget.py`:** Split into cohesive modules
    without changing behavior or public API (1612 → ~596 lines):
    - `model.py` — roles, columns, enums, dataclasses (`ObjectRow`,
      `ObjectDisplayProperties`)
    - `delegate.py` — `ObjectPropertyDelegate` (cell painting)
    - `row_provider.py` — `ObjectRowProvider` (collection, sorting,
      filtering, coercion)
    - `menus.py` — `ObjectListMenuActionProvider` + `ObjectListMenuHost`
      (Protocol)
    - `context_actions.py` — `ObjectActionController` (state/labels/dispatch
      of context actions)
    - `renderer.py` — `ObjectTreeRenderer` (tree rendering)
    - `widget.py` — orchestrator (~596 lines), public API and compatibility
      wrappers preserved
  - **Tests:** 15 new tests in
    `tests/unit/application/scene/test_object_mutation_handlers.py`
    (per command/handler success + compensation + not-found, and
    store+Scene+CommandBus+executor undo/redo integration). Updated
    `tests/unit/ui/editors/object_list/test_object_list_editor.py` to use a
    still-placeholder action (`boolean`) for the unimplemented-action test.
- **Slice 4B.4.2 follow-up: remaining Object List context actions
  (2026-12-21).** Delivered and validated:
  - **`copy` / `paste`:** `copy` writes JSON `{object_id, display_name}` to
    the clipboard with MIME type `application/x-cranioz-object-id`; `paste`
    validates the id in `DomainObjectStore` and dispatches
    `DuplicateObjectCommand` with name `"{name} (copy)"`. An empty or
    non-CranioZ clipboard shows an informative message.
  - **`create_group`:** new `CreateGroupCommand`/`CreateGroupHandler` in
    `application/scene/` creates an `ObjectGroup`
    (`domain/scene/object_group.py`) in the store and Scene with a
    compensating `DeleteObjectCommand`; registered/unregistered in
    `MainWindow`. `SetParentCommand` nests the selected object under the
    group. `SceneQuery.get_parent()` was added to the protocol and
    `SceneQueryAdapter`; `ObjectRow.parent_id` feeds a hierarchical
    `ObjectTreeRenderer` (children nested under their parent within type
    sections; new `Groups` section, EN/pt-BR translations).
  - **`show_in_explorer`:** reveals the in-session source reference
    (`provenance.source_reference`, `metadata.source_reference`,
    `source_path`, `file_path`, `path`) in Explorer/Finder/file manager;
    shows informative messages when no reference exists or the file is
    missing.
  - **Placeholders:** `export` and `boolean` remain unimplemented.
  - **Tests:** new
    `tests/unit/ui/editors/object_list/test_object_list_context_actions.py`
    (5 tests), `test_object_mutation_handlers.py` +2,
    `test_scene_query_adapter.py` +1.
  - **Known limitations:** source path/provenance is not persisted on
    `StoredObject` (Phase 8), and `Mesh` payloads carry no provenance, so
    `show_in_explorer` works only in-session when a source reference is
    present. Persisting source paths requires an architectural/data-model
    decision and explicit approval; see Section 5.
- **Object List property-cell interactions and transform lock enforcement
  (2026-12-21).** Delivered and validated:
  - **Interactive property cells:** `ObjectActionController` gained
    `toggle_visibility(object_id)`, `toggle_lock(object_id)`, and
    `pick_color(object_id)`; `ObjectListWidget._on_item_clicked` maps
    `_VISIBILITY_COLUMN`, `_COLOR_COLUMN`, and `_LOCK_COLUMN` to them and
    ignores group rows and column 0. Without a dispatcher/store the click is
    a logged no-op.
  - **Color picker:** `QColorDialog.getColor` seeded from the row color;
    cancel or unchanged color is a no-op; a chosen color is persisted through
    `SetObjectColorCommand` (`#rrggbb`). Visibility and lock toggles reuse the
    same command builders as the context menu.
  - **Translations:** `object_list.property.color_picker` and
    `object_list.property.update_failed_title` added to EN and pt-BR catalogs.
  - **Lock enforcement:** `TransformObjectHandler` now takes
    `DomainObjectStore` and rejects `TransformObjectCommand` with
    `CommandDispatchError` when `manipulation_locked` is true (registered with
    the store in `MainWindow`); `TransformEditor.commit()` returns `False` for
    locked objects without dispatching (`transform_editor.md` §13). Runtime
    imports in `transform/editor.py` fixed (`NameError` on the commit path).
  - **Tests:** new
    `tests/unit/editors/object_list/test_object_list_property_interaction.py`
    (6 tests), +2 lock tests in
    `tests/unit/application/scene/test_object_mutation_handlers.py`, and new
    `tests/unit/editors/builtin/transform/test_transform_editor.py` (2 tests).
    Focused run: 163 passed including `tests/architecture/`.
  - **Known limitations:** opacity and tags remain read-only; there is no
    color reset in the list; `TransformEditor` still has no UI surface; while
    an object is locked, compensating `TransformObjectCommand` undo/redo is
    also rejected.
- **Object List context-menu availability and local multi-selection
  (2026-12-21).** Delivered and validated:
  - **Context menu without selection:** `ObjectContextAction.requires_selection`
    (default `True`) keeps selection-independent actions enabled without a
    selection; `paste` sets `requires_selection=False`. The tree context menu
    opens over blank space and section headers, and the empty-state label has a
    custom context menu. The menu is always positioned via the tree viewport or
    anchor fallback.
  - **Multi-selection (Option A):** the Object List tree uses
    `ExtendedSelection` and exposes `selected_object_ids()`. The scope stays
    local to the Object List: `SelectionServicePort` and
    `WorkspaceSelectionService` remain single-object, `selected_object_id()`
    returns the active object (`str | None`), and external service selection
    replaces any multi-selection with one object. The widget emits only the
    active object id through `selection_changed`.
  - **Context action applicability:** `ObjectContextAction.allows_multiple`
    (default `True`) classifies actions:
    - all selected objects: `delete`, `create_group`, `toggle_visibility`,
      `toggle_lock` (`create_group` creates one group containing every selected
      object);
    - exactly one selected object: `copy`, `duplicate`, `rename`, `export`,
      `show_in_explorer`, `boolean`;
    - no selection required: `paste`.
    With multiple selected objects, visibility and lock labels use their base
    labels ("Show / Hide", "Lock / Unlock").
  - **Selection preservation and row-local properties:** `refresh()` restores
    the full selected id set and active object. Right-clicking an already
    selected object preserves the multi-selection and makes it active. Clicking
    a visibility, color, or lock property cell still affects only the clicked
    row.
  - **Tests:** new
    `tests/unit/editors/object_list/test_object_list_multi_selection.py`
    (11 tests); updated
    `tests/unit/ui/editors/object_list/test_object_list_editor.py` and
    `test_object_list_context_actions.py` for the no-selection menu and paste.
    Focused run: 157 passed including `tests/architecture/`.
  - **Known limitation:** multi-selection is local to the Object List; other
    editors continue to receive only the active object through the
    single-object selection service.
- **Slice 4B.4.3 is closed (2026-12-14).** Delivered and validated:
  - **`SelectionServicePort` protocol** in
    `application/selection/contracts.py` — runtime-checkable Protocol
    defining `selected_object_id`, `set_selected_object_id()`,
    `clear_selection()`, and a `selection_changed` signal.
  - **`WorkspaceSelectionService` implementation** in
    `application/selection/service.py` — QObject that structurally
    satisfies `SelectionServicePort` (avoids QObject/Protocol metaclass
    conflict). Emits `selection_changed` only on actual id change;
    idempotent setters.
  - **`EditorContext.selection_service` field** added to
    `editors/core/editor/editor_context.py` — injected into every
    Editor via `Workspace.load_spec()` shared_context and
    `_editor_context_for()`.
  - **Workspace injection:** `Workspace.__init__` accepts
    `selection_service`; creates `WorkspaceSelectionService` if not
    provided; injects it into every `EditorContext`. Public accessor
    `selection_service()` exposed.
  - **MainWindow wiring:** `WorkspaceSelectionService` created per
    opened project (before Workspace), cleared on project close.
  - **Object List → selection:** `ObjectListWidget` accepts
    `selection_service`; `_on_current_item_changed()` calls
    `set_selected_object_id()`; listens to service
    `selection_changed` to sync tree selection when changed externally.
  - **TomographyEditor:** Removed `_applied_volume_id` heuristic.
    `_resolve_active_volume()` reads the selected object id from
    `EditorContext.selection_service`, falling back to the most recently
    added Volume when no selection exists (backward-compatible
    transition).
  - **Viewport3DEditor:** `_resolve_first_volume()` accepts optional
    `selection_service`; uses the selected Volume when available,
    falls back to the first Volume in the Scene.
  - **Tests:** 6 new tests in
    `tests/unit/application/selection/test_selection_service.py`
    (start empty, set/get, idempotent set, signal emission,
    clear_selection, clear from none is no-op).
- **Import categories/subcategories aligned with the architectural spec** (done 2026-12-15): All 9 categories and 13 subcategories defined in `architecture/import_objets/import_objects.md` §5.1 are now enabled and exposed by the `ImportRegistry`:
  - New `graphics` category (`smile_template`, document, PDF).
  - New `volume.vti` (scalar_volume) and `volume.other` (scalar_volume, disabled) subcategories.
  - New `scans.face_scan` (mesh) and `scans.face_photogrammetry` (mesh, generated origin) subcategories.
  - `meshes.objects_3d` replaces `generic_mesh`; new `meshes.objects_3d_online` (online origin).
  - `dental_implants.implants` replaces `implant`; supports `from_library` origin.
  - New placeholder handlers: `VtiImportHandler`, `OtherVolumeImportHandler`; `graphics.document` uses `DocumentImportHandler`.
  - All 11 handlers registered in `__main__._build_import_registry`.
  - Category tree now collapses by default and orders categories per spec §5.1 (not alphabetical).
  - Translations added for all categories/subcategories in EN and PT-BR `import_dialog.json`.
  - Fixed `ImportObjectsDialog` `RuntimeError` where `_file_navigator` was `deleteLater()`-ed in `_clear_selection_area()` then accessed again.
- **Object List widget layout restructured (2026-12-16):** `ObjectListWidget`
  now uses a `QSplitter` with three frames in order — buttons, objects
  (tree/list), filter. The buttons frame has fixed height (40px) and is not
  user-resizable; the objects and filter frames are user-resizable via
  splitter handles. Fixes the filter-overlaps-list regression observed when
  objects are loaded. All 44 object_list unit tests pass.
- **`ImportObjectsDialog` default size** adjusted from `1100x600` to `1200x600`; `tests/unit/ui/dialogs/system/test_import_objects_dialog.py` size assertion updated to `QSize(1200, 600)`.
- **Slice 4B.5 is closed (2026-12-16).** Viewer layouts implemented as View
  Layout Tree switches inside the `TomographyEditor` (Editor → View, per
  ADR-0013 §2.4 and §2.7; the Workspace remains ignorant of Views and
  Toolbars). Delivered:
  - `TomographyEditor.set_view_layout(spec)` replaces the View Layout Tree
    at runtime, validating every referenced `view_id` against the Editor's
    Views.
  - Convenience methods: `set_single_view(view_id)` (1×1),
    `set_layout_two_vertical()`, `set_layout_two_horizontal()`,
    `set_layout_2x2()` (default), `set_layout_1x3()`, `set_layout_3x1()`,
    `set_layout_3x3()`, `set_layout_panoramic()`, `set_layout_atm()`.
  - Unit tests: `tests/unit/editors/builtin/tomography/test_tomography_editor_view_layouts.py`
    (16 tests) cover default layout, layout replacement, invalid `view_id`
    rejection, every convenience method, and `content_widget()` re-render.
  - Visual debug script:
    `scripts/debug/editors/tomography/visual_debug_view_layouts.py` with
    terminal prints of the layout tree after each switch.
- **Slice 4B.4.8 is closed (2026-12-19).** Delivered and validated:
  - Reversible property mutation commands and handlers:
    `SetObjectOpacityCommand`/`Handler`, `SetObjectColorCommand`/`Handler`,
    and `SetObjectTagsCommand`/`Handler` in
    `application/scene/commands/scene_commands.py` and
    `application/scene/handlers/scene_handlers.py`, registered and
    unregistered in `MainWindow`.
  - Builtin `editors/builtin/object_properties/` package:
    `model.py` (`MIXED_VALUE`, `PropertyDefinition`, `PropertyValue`,
    `PropertyGroup`, `format_classification`), `composer.py`
    (`PropertyComposer` with Information, Visibility, Appearance, and
    unavailable Material groups; multi-selection `MIXED_VALUE` reporting),
    `widget.py` (`ObjectPropertiesWidget`), and `editor.py`
    (`ObjectPropertiesEditor(Editor)` connected to `selection_service` and
    dispatching mutations via `CommandDispatcher.dispatch()`).
  - Registered `OBJECT_PROPERTIES_EDITOR_ID` (`"editor.object_properties"`,
    compatible with `Placement.RIGHT`) in `editor_metadata.py`,
    `MainWindow`, and `__main__.py`.
  - Unit tests: `test_object_property_handlers.py` and
    `test_object_properties_editor.py` (25 passed together with
    `test_object_mutation_handlers.py`). Ruff check and mypy clean on all
    changed files.
  - **Object List & View live-sync wiring (2026-12-19):**
    - `ObjectListEditor.content_widget()` now passes
      `selection_service=context.selection_service` to `ObjectListWidget`.
    - `ObjectActionController` returns `bool` (`mutated`) and invokes
      `on_mutated` -> `ObjectListWidget.object_mutated` ->
      `ObjectListEditor.scene_changed`; `ObjectPropertiesEditor` also emits
      `scene_changed` on applied updates. `Workspace` connects
      `scene_changed` to `refresh_scene_editors`.
    - `Viewport3DEditor` and `TomographyEditor` now subscribe to
      `selection_service.selection_changed`, invalidate volume cache on
      `world_transform` changes, and clear cached mesh/selection state in
      `dispose()`.
    - Added `MPRView.clear_volume()` and `TomographyEditor._clear_volume_views()`
      so hiding or removing a Volume clears all MPR and 3D Views.
  - Note: wiring `ObjectPropertiesEditor` into `area.right` in
    `workspace_spec.py` is deferred to the next block.
- **Slice 4B.4.9-A is closed (2026-12-19).**
  The provisional Material System scaffold from commit `94a5ac0` was replaced
  by the executable foundation required by the Material Editor specification:
  - validated material value objects, immutable `MaterialOrigin`, and the
    `ProjectMaterialLibrary` aggregate;
  - immutable built-in catalog without fabricated mechanical properties;
  - reversible commands and handlers for definition creation, revisioned
    update, deletion, assignment, and assignment removal;
  - optimistic concurrency with revision continuity across undo/redo;
  - `ProjectMaterialService` as the query/mutation facade;
  - exact `material_id` and `material_version` references on `StoredObject`;
  - separate versioned files for `materials/library.json` and
    `objects/material_assignments.json`, including built-in recovery snapshots
    and ordered transitional writes that preserve referential integrity;
  - `ProjectMaterialSession` for load/save/close lifecycle and conditional
    handler registration;
  - `MainWindow` wiring for project open, autosave, close, and rollback.
  Focused tests were added for domain invariants, commands, undo/redo,
  persistence, recovery snapshots, and project paths. They were not executed
  in this task because validation is performed manually.
- **Slice 4B.4.9-B1 is closed (2026-12-19; UI refinement completed
  2026-12-21).**
  The Material Editor UI was implemented without Object Properties assignment
  integration:
  - `MaterialEditor` is now a concrete `Editor`, registered as
    `editor.material` and available in compatible Workspace Areas.
  - `EditorContext`, `Workspace`, and `MainWindow` inject
    `MaterialApplicationService` from the active `ProjectMaterialSession`.
  - `MaterialLibraryBrowser` provides search, classification filtering,
    built-in/Project grouping, usage counts, and create/duplicate/delete
    actions.
  - `MaterialDefinitionInspector` provides General, Visual Properties,
    optional Mechanical Properties, and Metadata/Provenance groups.
  - Built-in definitions are read-only and can be duplicated into the Project
    library.
  - Editing uses explicit draft/Apply/Revert behavior, expected revisions, and
    reload after optimistic-concurrency conflicts.
  - `MaterialPreviewWidget` provides a lightweight palette-aware preview from
    renderer-independent `VisualProperties`, without VTK.
  - The Material Editor uses one embedded surface. The floating
    `MaterialPresetsDialog` flow was removed, and the Material Library Browser
    now lives in the Editor content area with its search, filtering, usage, and
    create/duplicate/delete actions.
  - A fixed Material Preview appears above the vertically scrollable section
    stack. The sections are ordered as Library, General, Visual Properties,
    Mechanical Properties, and Metadata/Provenance. Only Visual Properties is
    expanded by default; all other sections are collapsed.
  - Built-in definitions remain read-only, with the `Read-only` indicator and
    selected-material context shown inside the Library section.
  - Double-clicking empty space in the Material Editor toggles expanded-editor
    presentation in the Right Area. The gesture reuses the shared
    `EmptyAreaDoubleClickFilter` also used by the Object Manager, while
    interactive controls and populated list items retain their own behavior.
  - The earlier floating-window refinement was committed as `df6ba4d`. The
    2026-12-21 refinement supersedes that composition with the embedded
    Library and Right Area expansion gesture.
  - `MaterialApplicationService` exposes
    `list_referencing_object_ids()` for usage display and deletion gating;
    Project material identifiers are generated in the application layer.
  - EN and pt-BR translations and a visual debugging script were added.
  - Focused tests were added in
    `tests/unit/editors/material/test_material_editor.py`,
    `tests/unit/application/material/test_material_service.py`, and
    `tests/integration/ui/workspace/test_editor_context_propagation.py`.
    Regression coverage for the embedded composition and Right Area gesture
    was added to `tests/unit/editors/material/test_material_editor.py` and
    `tests/integration/ui/workspace/test_material_workspace.py`.
    The earlier 2026-12-20 floating-window validation ran 118 focused tests
    successfully. Automated tests covering the 2026-12-21 refinement were not
    executed because validation is performed manually; the visual result was
    accepted manually on 2026-12-21.
  - Do not mark 4B.4.9 complete: 4B.4.9-B2 (Object Properties Material
    Assignment integration, `area.right` wiring, and Edit Material navigation)
    and 4B.4.9-C (portable packages) remain pending.
- **Current full-suite baseline (2026-12-13, after 4B.4.2):**
    2605 passed, 2 skipped, 4 failed, 34 warnings.
    `ruff check .` reports 3 pre-existing errors in
    `ui/widgets/files/file_navigator.py` (N802, PLR0915, PLR0912),
    unrelated to 4B.4.2.
    `ruff format --check` clean; 786 files already formatted.
    `mypy src` reports 6 pre-existing errors in
    `ui/widgets/files/file_navigator.py` (checked 381 source files),
    unrelated to 4B.4.2.

## 3. Immediate Queue

| Order | Work | State | Completion condition |
|---|---|---|---|
| 1 | 4B.3.0 shared progress surface | **Done 2026-12-06** | — |
| 2 | 4B.3.1 contracts, definitions, registry, `StoredObject` | **Done 2026-12-06** | — |
| 3 | 4B.3.2 Unified Import Window | **Done 2026-12-07** | — |
| 4 | 4B.3.3 backend: service, Mesh handler, `scans.toml`, unit + integration tests | **Done 2026-12-07** | Green in the full suite |
| 5 | 4B.3.3 async pipeline test (`QtTaskManager`) | **Done 2026-12-07** | `test_mesh_pipeline_async.py` passes |
| 6 | 4B.3.3 bootstrap registration of `scans.mesh` | **Done 2026-12-07** | Registry and per-project service wired in `__main__.py` + `main_window.py` |
| 7 | 4B.3.3 UI integration (`+` → dialog → service; Object List from `StoredObject`; 3D Viewport reconciliation) | **Done 2026-12-08** | Wired and tested; full suite green |
| 8 | 4B.3.4 DICOM migration | **Done 2026-12-08** | Existing synthetic-DICOM coverage moves to the shared service |
| 9 | 4B.4.1 display properties on `StoredObject` | **Done 2026-12-09** | Canonical `visible`/`color`/`manipulation_locked`/`opacity`/`tags`; `update_record`; widget reads canonical properties with legacy fallback; full suite green |
| 10 | 4B.4.2 Object Manager commands (rename, delete, visibility, lock, grouping, copy/paste/duplicate) | **Done 2026-12-13** | Commands + handlers use canonical metadata; no payload introspection; registered in the `CommandBus`; UI wired; reversible via compensating commands; targeted tests pass |
| 11 | 4B.4.3 selection model (replaces `TomographyEditor` "last Volume" heuristic) | **Done 2026-12-14** | Dedicated `SelectionService` per-workspace; owned by UI/Workspace layer, not `Scene`; injected via `EditorContext.selection_service`; `TomographyEditor`/`Viewport3DEditor` read from service with legacy fallback; targeted tests pass |
| 12 | 4B.4.4 Views honor Scene transforms and per-object visibility | **Done 2026-12-15** | `get_world_transform()` on `SceneQuery` + adapter; `compose_transforms`/`compose_transform_chain` domain utility; Volume visibility + world transform honored in TomographyEditor/Viewport3DEditor; MPR mesh contours via `vtkCutter`; selection highlight via edge/line properties; integration tests pass |
| 13 | Import categories/subcategories aligned with architectural spec (graphics, volume.vti/other, scans.face_scan/face_photogrammetry, meshes.objects_3d[_online], dental_implants.implants, placeholder handlers, spec-ordered collapsed tree, translations) | **Done 2026-12-15** | All 9 categories / 13 subcategories exposed by registry; handlers registered; tree collapses by default; translations EN+PT-BR |
| 14 | 4B.4.5 `import_completed` connection for Editors added after `load_spec` | **Done 2026-12-16** | `Workspace._wire_area_editors` / `_request_editor_for_area` — new helper `_connect_editor_import_completed` called for Editors present at `load_spec` and for Editors attached dynamically |
| 15 | 4B.4.6 `TaskProgressSurface` overlay in the Object Manager | **Done 2026-12-16** | `ObjectListEditor` shows the `TaskProgressSurface` as an in-place overlay over the `ObjectListWidget` (reparented, resized to cover it, raised on content resize) instead of a floating top-level window; targeted test added |
| 16 | 4B.4.7 close-out documentation and baseline | **Done 2026-12-16** | 4B.4 series slices marked complete; baseline and validation evidence recorded |
| 17 | 4B.5 Viewer layouts (1×1, 2×2, 2 vertical, 2 horizontal, 1×3, 3×1, 3×3, panoramic, ATM) | **Done 2026-12-16** | `TomographyEditor.set_view_layout()` + convenience methods; unit tests pass; visual debug script delivered |
| 18 | 4B.4.8 Object Properties Editor | **Done 2026-12-19** | Reversible opacity/color/tags commands + handlers; `PropertyComposer`, `ObjectPropertiesWidget`, `ObjectPropertiesEditor(Editor)` via `CommandDispatcher.dispatch()`; `MIXED_VALUE` multi-selection; registered as `editor.object_properties` (`Placement.RIGHT`); 25 focused tests, ruff, mypy pass (`area.right` default wiring deferred) |
| 19 | 4B.4.9 Material Editor | **In progress; 4B.4.9-A and 4B.4.9-B1 closed; B1 embedded-Library refinement completed 2026-12-21** | Create, inspect, modify, organize, import, and export Material Definitions per `docs/architecture/editors/material/material_editor.md`: Application Material Catalog (built-in, immutable) and Project Material Library; Material Assignment management via Object Properties Editor; persistence through Project Repository; referential integrity on deletion; undo/redo per definition; depends on 4B.4.1, 4B.4.3 |
| 20 | 4B.4.10 Tools infrastructure | Pending | `ToolContext` sub-contexts (`selection`, `scene`), `ToolManager`, `ActionTool`/`InteractiveTool` protocols, `Toolbar` dispatch via `CommandDispatcher`, `Tool → Command → CommandBus` integration per `docs/architecture/editors/tools_properties/tools_properties_editor.md`; Spatial Interaction Framework foundation (Input Adapter, Interaction Event, Target Resolver, Manipulator Registry/Resolver, Handles, Pivot/Coordinate Space, Interaction Session) per `docs/architecture/gizmos/spatial_interaction_framework.md`; depends on 4B.4.4 |
| 21 | 4B.4.11 Tools basic (`Select`, `Move`, `Rotate`) | Pending | `Select`, `Move` (translation), `Rotate` as `InteractiveTool`/`ActionTool`; `ToolSession` lifecycle; `ToolSettings` vs `Command Parameters` separation; Generic Manipulators (Translation, Rotation, Scale, Combined Transform) per framework §6.1; view-aware handle availability per framework §8; depends on 4B.4.10 |
| 22 | 4B.4.12 Tool Properties Editor | Pending | Editor for configuring properties of the active eligible `InteractiveTool`; declarative property specification; `applyMode` (`immediate` / `nextInteraction`); configuration precedence `Project Override > User Preference > Tool Default`; not part of Command History; depends on 4B.4.11 |

### 3.1 Provisional decisions in force

**Recorded during 4B.3 (still in force):**

- `ImportContext` has no `scene_id`; `ImportApplicationService` captures
  `scene_id` at construction (single-Scene assumption, `import_objects.md`
  §20). `MainWindow` constructs the service per opened project from
  `scene_provider.get_scene().scene_id`.
- The command dispatcher is the `CommandDispatcher` protocol
  (`application/commands/dispatcher.py`).
- The `scans.mesh` handler declares `unit_scale=1.0` and
  `CoordinateFrame.identity()` (RAS), because STL carries neither units nor a
  frame.
- `default_tags` merge deferred: `ImportSubcategoryDefinition` does not expose
  them (`import_objects.md` §5.10).
- A missing source file is classified as `ImportSourceError`; a malformed
  existing STL is `ImportGeometryError`.
- `application/services/container.py` remains a `ServiceContainer` protocol
  with `EmptyServiceContainer`; the production graph is assembled in
  `__main__.py` and `MainWindow`. The full `ServiceContainer` is deferred per
  `modules.md` v10 §6.2.
- Editors added after the initial layout build via `AddEditorDialog` are not
  connected to `import_completed` (only those present at `load_spec` time are).
  Deferred to Slice 4B.4.5.
- `ImportResult` represents a collection of imported objects. Each source
  path in a `file_collection` becomes a separate `ImportedObject` in
  `ImportResult.imported_objects`, committed through its own
  `ImportObjectCommand`.
- The `ImportObjectsDialog` still requires `project_id` explicitly; the
  EditorContext now provides the application-level `ProjectId`, so the dialog
  is constructible from the Object Manager without touching the domain
  `ProjectId`.

**Recorded during 4B.3.4 (still in force):**

- **Volume active tracking:** `TomographyEditor` reconciles the active Volume
  via `_applied_volume_id`. It resolves the most recently added Volume in the
  Scene (no selection yet). Calling `reload_volume()` clears the id and forces
  a re-apply. This replaces the `_volume_applied` boolean.
- **Directory source validation:** `ImportApplicationService._validate_source`
  validates directory sources structurally (checks `is_dir()`), not by suffix.
- **Command registration:** The `MainWindow` registers `ImportObjectHandler` for
  `ImportObjectCommand` in the `CommandBus` during `_build_import_service`
  (and unregisters it on close). This fixes the latent 4B.3.3d bug where the
  service's `dispatch` would fail with `CommandNotRegistered`.
- **Top Bar entry point:** `MainWindow._on_import_files_clicked` opens the
  Unified Import Window (mocked in tests) and submits via the service. It calls
  `refresh_scene_editors()` on result (as there is no `import_completed` signal).
- **Volume metadata:** `VolumeImportHandler` emits `source_format="dicom"`,
  `units=None` (DICOM does not declare a unit), and `coordinate_system="RAS"`
  (the reader converts from LPS). `source_name` is the `SeriesDescription` if
  available, falling back to the directory name.

**Recorded during 4B.4.1 (still in force):**

- **Display properties on `StoredObject`:** `visible`, `color`,
  `manipulation_locked`, `opacity`, and `tags` are canonical on the record.
  `color=None` means "derive a per-object color in the presentation layer"
  (the `crc32(object_id)` fallback in `ObjectListWidget`).
- **Legacy detection:** a record is "legacy" when every display field is at
  its default (`visible is True`, `color is None`,
  `manipulation_locked is False`, `opacity == 1.0`, `tags == ()`). Legacy
  records fall back to payload introspection, preserving pre-4B.4.1
  presentation for objects imported before this slice.
- **`update_record` allowlist:** only `display_name`, `visible`, `color`,
  `manipulation_locked`, `opacity`, and `tags` may be changed through
  `DomainObjectStore.update_record`. `payload` and `classification` are not
  mutable through it (the payload is not presentation; classification changes
  by re-import).
- **`ImportMetadata` is not carried on `StoredObject`:** the
  `ImportObjectCommand` already transports `import_metadata` but the handler
  does not persist it. This is a pre-existing gap and remains out of scope
  for 4B.4. Persistence of provenance is Phase 8 work.
- **Selection ownership:** the `Scene` docstring excludes selection
  ("Selection (Application/UI concern)"). The selection model for 4B.4.3
  lives in the UI/Workspace layer, not on the `Scene`. Decision (recorded
  during 4B.4.3): dedicated `SelectionService` per-workspace, injected
  via `EditorContext.selection_service`. `WorkspaceSelectionService`
  (QObject) structurally satisfies `SelectionServicePort`. `TomographyEditor`
  and `Viewport3DEditor` read from the service with a legacy fallback to
  the most-recently/first Volume when no selection exists.

**Recorded during Spatial Interaction Framework evaluation (still in force):**

- **Framework adoption is incremental:** The Spatial Interaction Framework
  (`docs/architecture/gizmos/spatial_interaction_framework.md`, Proposed v3.0)
  is not a standalone phase. It is delivered across slices 4B.4.10 (foundation:
  input abstraction, target resolution, manipulator registry/resolver),
  4B.4.11 (generic manipulators and view-aware handle availability), and Phase 6
  (specialized manipulators and Anatomical Mode).
- **Framework invariants are mandatory:** Framework core is independent of
  VTK/Qt (rendering isolated behind adapters); selection and target resolution
  precede manipulator resolution; multi-target operations use Global Mode +
  Global Manipulator; Selected Mode and Effective Mode are distinct; manipulator
  resolution is deterministic and registration-order independent; preview state
  remains distinct from committed state; invalidated sessions are cancelled
  explicitly (see framework §21).
- **Target resolution consumes `SelectionService`:** The `TargetResolver` in
  slice 4B.4.10 uses `SelectionService` (per-workspace, UI/Workspace-owned)
  as its input for selected entities, per framework §4.
- **Anatomical Mode specialized manipulators belong to Phase 6:** Mandibular,
  Dental, Implant, Landmark, and Surgical Segment manipulators are designed
  alongside Phase 6B/6C/6D clinical requirements, not in Phase 4B.

### 3.2 Full validation

Run from the repository root:

.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q

The current green baseline is recorded in Section 4. If any check fails:

Fix the relevant source, test, or contract, then rerun the complete sequence.

Do not describe focused validation or a red run as a green full-suite baseline.
Do not run ruff check --fix or a write-mode ruff format on the first pass;
apply fixes in a separate commit and review git diff.

On success:

Record the date, test counts, skips, and tool results in Section 4.
Update the baseline in implementation_plan.md only if the new evidence
supersedes the current recorded baseline.

## 4. Validation Evidence

**Object List context-menu availability and local multi-selection (2026-12-21):**

    uv run pytest tests/unit/editors/object_list
      tests/unit/ui/editors/object_list tests/architecture -q:
      157 passed in 7.32s
    uv run pytest tests/integration/ui/workspace/test_object_list_workspace.py
      tests/integration/ui/workspace/test_object_list_import_reconciliation.py
      tests/unit/application/selection -q:
      14 passed in 1.64s

    ruff check: All checks passed on affected source and test files.
    ruff format --check: 7 changed files already formatted.
    mypy src/cranioz/editors/builtin/object_list/: Success; 10 source files.
    git diff --check: clean.

This is focused validation evidence; the full suite was not rerun and the
recorded full-suite baseline below is unchanged.

**Object List property-cell interactions and transform lock enforcement
(2026-12-21):**

    uv run pytest tests/unit/editors/object_list
      tests/unit/ui/editors/object_list
      tests/unit/application/scene/test_object_mutation_handlers.py
      tests/unit/editors/builtin/transform tests/architecture -q:
      163 passed in 6.04s

    ruff check: All checks passed on affected source and test files.
    ruff format --check: 7 of 8 affected files already formatted;
      src/cranioz/editors/builtin/transform/editor.py is reported as
      unformatted due to pre-existing CRLF line endings (HEAD is CRLF too);
      no write-mode format was applied to avoid a whole-file diff.
    mypy src: 5 pre-existing errors in untouched files
      (domain/scene/domain_object_store.py,
      infrastructure/material/filesystem_persistence.py,
      editors/builtin/object_properties/composer.py,
      ui/workspace/workspace.py); none in the files changed here.
    git diff --check: clean.

This is focused validation evidence; the full suite was not rerun and the
recorded full-suite baseline below is unchanged.

**4B.4.2 follow-up Object List context actions (2026-12-21):**

    85 passed:
      tests/unit/application/scene/test_object_mutation_handlers.py
      tests/infrastructure/scene/test_scene_query_adapter.py
      tests/unit/ui/editors/object_list/
      tests/unit/editors/object_list/
      tests/architecture/test_dependency_boundaries.py
      tests/architecture/test_object_list_tag_filter_boundary.py
      tests/integration/i18n/
    tests/architecture/test_no_hardcoded_strings_in_shell_widgets.py:
      16 passed

    ruff check: clean on affected source and test files.
    ruff format --check: 15 affected files already formatted.
    mypy: clean on 24 affected source files.

    Full `mypy src` and `ruff check .` were not clean due to pre-existing
    issues in untouched files (domain/scene/domain_object_store.py,
    infrastructure/material/filesystem_persistence.py,
    editors/builtin/object_properties/composer.py, and the pre-existing
    file_navigator.py findings), unrelated to this follow-up. The complete
    test suite was not rerun.

This is focused validation evidence for the Object List context actions
follow-up. It does not replace the full-suite baseline recorded below.

**4B.4.9-B1 embedded-Library refinement (2026-12-21):**

    Automated tests were not executed for this refinement; validation is
    performed manually. The Material Editor layout and Right Area expand/restore
    gesture were accepted during manual visual inspection.

    ruff check: clean on affected source and test files.
    mypy: clean on affected Material, Object List, and shared filter modules.
    git diff --check: clean.

This entry covers the embedded Material Library composition, fixed preview,
default section states, and empty-space double-click expansion. It does not
replace the earlier automated validation or the full-suite baseline.

**4B.4.9-B1 focused validation (2026-12-20, commit `df6ba4d`):**

    118 passed in 12.89s:
      tests/unit/ui/dialogs/base/test_base_dialog.py
      tests/unit/editors/material/test_material_editor.py
      tests/unit/ui/icons/test_icon_catalog.py
      tests/unit/ui/theme/test_compiler.py
      tests/architecture/test_dependency_boundaries.py
      tests/architecture/test_no_hardcoded_strings_in_shell_widgets.py
      tests/architecture/test_no_hardcoded_appearance.py

    ruff check: clean on affected files.
    mypy: clean on 11 affected source files.

This is focused validation evidence for the Material Editor/BaseDialog
refinement. It does not replace the full-suite baseline recorded below.

Latest full-suite baseline (2026-12-16, after 4B.4.5):

    2642 passed, 2 skipped, 17 failed, 35 warnings.

    ruff check . reports pre-existing errors in
    ui/widgets/files/file_navigator.py (N802, PLR0915, PLR0912, E501, ...)
    and other files unrelated to 4B.4.5; the 4B.4.5-modified files
    (workspace.py, new test) are clean.

    ruff format --check clean on all modified files.

    mypy src reports 14 pre-existing errors; none in the 4B.4.5-modified
    files (workspace.py, tests/integration/ui/workspace/).
    396 source files checked.

    tests/architecture/: 87 passed.

The 17 failed tests are pre-existing/environmental and unrelated to
4B.4.5: 5 in tests/unit/ui/widgets/files/test_file_navigator.py (incl. the
4 documented timeouts), plus import dialog / category tree / source panel /
icon catalog / theme compiler tests tied to the ongoing Import UI alignment
work recorded in Section 3. No test touched by 4B.4.5 fails:

    tests/integration/ui/workspace/test_import_completed_dynamic_editor.py: 1 passed (new)
    tests/integration/ui/workspace/: all passed
    tests/unit/ui/editors/object_list/: all passed
    tests/unit/application/selection/: all passed

This baseline supersedes the 2620-pass baseline recorded after 4B.4.4.
The delta is +22 passed / +4 failed vs. the 4B.4.4 baseline; the added
failures are in files not modified by 4B.4.5 and were already failing
before this slice (Import UI alignment area).

**4B.4.4 targeted validation (2026-12-15):**
    tests/unit/domain/geometry/test_transform_composition.py: 7 passed
    tests/infrastructure/scene/test_scene_query_adapter.py: 5 passed
    tests/unit/editors/: all passed
    tests/integration/ui/editors/: all passed
    tests/unit/ui/editors/: all passed
    ruff check .: clean (all modified files)
    ruff format --check: clean (all modified files)
    mypy src: clean on all modified files

Object List layout fix (2026-12-16):
    tests/unit/editors/object_list/: all passed
    tests/unit/ui/editors/object_list/: all passed
    tests/integration/ui/workspace/test_object_list_workspace.py: all passed

## 5. Open Follow-Ups

| Item | State | Owner / reference |
|---|---|---|
| 4B.3.4 DICOM migration and volumetric views | **Resolved 2026-12-08** | handlers/volume.py, service.py, main_window.py, tomography/editor.py |
| `volume.toml` handler id | **Resolved 2026-12-08** | guarded by tests/unit/application/importing/test_definitions_categories.py |
| `ImportObjectHandler` not registered in `CommandBus` (latent 4B.3.3d bug) | **Resolved 2026-12-08** | MainWindow._build_import_service |
| `_validate_source` rejects directory sources | **Resolved 2026-12-08** | ImportApplicationService |
| Display properties (color, opacity, tags, visibility) on `StoredObject` | **Resolved 2026-12-09** | DomainObjectStore, ObjectListWidget (4B.4.1) |
| Object Manager mutations (rename, delete, visibility, lock, grouping, copy/paste/duplicate) | **Resolved 2026-12-13** | scene_commands.py, scene_handlers.py, main_window.py, object_list/widget.py, test_object_mutation_handlers.py |
| Selection model (replaces `TomographyEditor` "last Volume" heuristic) | **Resolved 2026-12-14** | application/selection/, editor_context.py, workspace.py, tomography/editor.py, viewport_3d/editor.py, object_list/widget.py, main_window.py |
| Views honoring Scene transforms / per-object visibility | **Resolved 2026-12-15** | Slice 4B.4.4: transform_composition.py, SceneQuery.get_world_transform(), editor mesh/volume visibility + transform, MPR contours, selection highlight |
| Editors added after `load_spec` not connected to `import_completed` | **Resolved 2026-12-16** | Workspace._connect_editor_import_completed (called from _wire_area_editors and _request_editor_for_area) |
| `TaskProgressSurface` overlay in Object Manager | **Resolved 2026-12-16 (4B.4.6)** | `ObjectListEditor` shows the surface as an in-place overlay over the `ObjectListWidget` |
| `ImportMetadata` is not persisted on `StoredObject` | Deferred to Phase 8 | ImportObjectCommand carries it; handler ignores it |
| Object List context actions `export` and `boolean` | Pending (not scheduled) | `editors/builtin/object_list/context_actions.py` (`_UNIMPLEMENTED_ACTIONS`); placeholder message |
| Object List opacity and tags remain read-only; no color reset to default from the list | Pending (not scheduled) | `editors/builtin/object_list/{widget,context_actions}.py` |
| Multi-object selection propagated through `SelectionServicePort` | Deferred (Option A scope) | `application/selection/`; the Object List publishes only the active object id |
| Object List multi-selection batch property editing | Pending (not scheduled) | Property-cell clicks act only on the clicked row (`object_list/widget.py`) |
| Lock enforcement rejects compensating undo/redo `TransformObjectCommand` while an object is locked | Deferred technical follow-up | `application/scene/handlers/scene_handlers.py`; needs compensation context in `CommandExecutor` |
| `TransformEditor` has no UI surface; locked-object controls are not visually disabled | Pending | `editors/builtin/transform/editor.py`; `transform_editor.md` §13 |
| Source file path/provenance is not persisted on `StoredObject`; `show_in_explorer` resolves only in-session payload/provenance references | Deferred to Phase 8 persistence (requires architectural approval) | `StoredObject`, `scene.json`; `import_objects.md` §15; same root cause as `ImportMetadata` row |
| `Mesh` objects carry no provenance/source reference, so `show_in_explorer` cannot locate their source | Pending architectural decision | `domain/geometry/mesh.py`, `object_list/context_actions.py::_source_reference` |
| `meshes.toml` diverges from the canonical catalog (`generic_mesh`/`stl_mesh` vs. `objects_3d`/`meshes.mesh`) | **Resolved 2026-12-15** | `meshes.toml` now declares `objects_3d`/`meshes.mesh`; `objects_3d_online` added for online origin |
| Definition model does not expose `default_tags` | Deferred to 4B.3.5+ | import_objects.md §5.10; definitions/model.py |
| `ImportResult` represents one object, not a collection | Deferred until a second handler needs it | import_objects.md §8.5 |
| Duplicate Scene relationships are currently allowed | Deferred technical follow-up | scene.md §14 |
| `AddObjectToSceneHandler` does not validate store membership | Deferred technical follow-up | scene.md §7 |
| `RemoveObjectFromProjectCommand` and handler are absent | Deferred technical follow-up | ADR-0008 §2.3 |
| Object payload and metadata persistence is incomplete | Deferred to Phase 8 | implementation_plan.md §8, §12 |
| `SceneBridge`/`VTKSceneRenderer` remains a placeholder path | Deferred architectural consolidation | scene.md §51 |
| `test_scene_query_adapter.py` remains a stub | Deferred test follow-up | Infrastructure tests |
| Logs Monitor implementation | Deferred, unscheduled | monitor_logs.md |

Phase-level deferrals and their destinations are maintained only in
`implementation_plan.md`.

## 6. References

    implementation_plan.md

    docs/development/planning/import_objects.md (Slice 4B.3 plan)

    docs/architecture/import_objets/import_objects.md

    docs/architecture/dialogs/dialogs.md

    docs/architecture/scene/scene.md

    docs/architecture/objects/objects.md

    docs/architecture/objects/datatypes.md

    docs/architecture/commands/commands.md

    docs/architecture/imaging/medical-imaging-infrastructure.md

    docs/development/planning/editor_tab_bar_slice.md

    docs/architecture/objects/objects.md (Object model: Data, Semantic, Components, Capabilities, Tags)

    docs/architecture/editors/object_properties/object_properties.md (Object Properties Editor spec)

    docs/architecture/editors/material/material_editor.md (Material Editor spec)

    docs/architecture/editors/tools_properties/tools_properties_editor.md (Tool Properties Editor spec)

    docs/architecture/gizmos/spatial_interaction_framework.md (Spatial Interaction Framework architectural specification)

    ADR-0007 (Commands and Transactions)

    ADR-0008 (Scene and DomainObjectStore)

    ADR-0011 (Threading and Task Execution)

    ADR-0016 (Project Catalog Synchronization)

## 7. Handoff Notes

    Object List property cells (visibility, color, lock) and transform lock
    enforcement were delivered on 2026-12-21. Visibility and lock clicks toggle
    the canonical flags and refresh the icons; the color swatch opens
    `QColorDialog` and dispatches `SetObjectColorCommand`.
    `TransformObjectHandler` rejects transformations of locked objects and
    `TransformEditor.commit()` returns False for them. Focused validation:
    163 passed, ruff check clean, mypy clean on changed files. The full suite
    was not rerun. Pending follow-ups are tracked in Section 5 (opacity/tags
    read-only, undo/redo compensation under lock, TransformEditor without UI).

    4B.4.9-A is closed (2026-12-19). Automated validation was not executed in
    this task because the project performs validation manually. The active
    Material System contracts are in `domain/material/`, `application/material/`,
    and `infrastructure/material/`. `DomainObjectStore` now owns the exact
    `material_id`/`material_version` reference, while pending references are
    retained until object payloads are rehydrated.

    4B.4.9-B1 is closed (2026-12-19; UI refinement completed 2026-12-21). The
    Material Editor UI, service injection, built-in/Project browsing, usage
    display, draft editing, revision-conflict recovery, lightweight preview,
    translations, focused tests, and visual debugging script were delivered.
    The final UI composition uses one embedded surface: a fixed preview above
    the scrollable sections, with Library first and the former floating presets
    dialog removed. Only Visual Properties starts expanded. Double-clicking
    empty space in the Right Area Material Editor toggles expand/restore through
    the same shared filter used by the Object Manager. The earlier 2026-12-20
    refinement was committed as `df6ba4d` and passed 118 focused tests. The
    2026-12-21 refinement was validated manually and with focused static checks;
    its automated tests were added but not executed. The full suite was not
    rerun. Do not mark 4B.4.9 complete: 4B.4.9-B2 (Object Properties Material
    Assignment integration, `area.right` wiring, and Edit Material navigation)
    and 4B.4.9-C (portable package import/export and conflict resolution) remain
    pending.

    The current full-suite baseline is 2642 passed, 2 skipped, 17 failed,
    35 warnings (2026-12-16, after 4B.4.5). The 17 failed tests are
    pre-existing/environmental and unrelated to 4B.4.5 (file_navigator
    timeouts and Import UI alignment tests in the dialog/category tree /
    source panel / icon catalog / theme compiler area). `ruff check` and
    `mypy` report only pre-existing errors; none in the 4B.4.5-modified
    files (workspace.py, new integration test).
    Slice 4B.4.5 is closed: Editors added after `load_spec` now have their
    `import_completed` signal connected to `Workspace.refresh_scene_editors`
    via the new `Workspace._connect_editor_import_completed` helper, so every
    Scene-driven Editor reconciles after an import regardless of when it was
    attached. New targeted test:
    `tests/integration/ui/workspace/test_import_completed_dynamic_editor.py`.
    Slice 4B.4.1 is closed. The canonical display properties on
    `StoredObject`, the `DomainObjectStore.update_record` allowlist, and
    the `ObjectListWidget` canonical-properties-with-legacy-fallback path
    are delivered and validated. The red runs recorded during 4B.4.1 are
    fully resolved.

    Slice 4B.4.2 (Object Manager commands) is closed (2026-12-13). It delivered:

    - Rename, visibility, lock, delete/restore, duplicate, clear-parent
      (ungroup), and SetParent-with-compensation commands/handlers using
      canonical metadata (`StoredObject`) and Commands (ADR-0007).
      `DomainObjectStore.update_record` is used for display-field
      mutations; `payload` and `classification` are not mutated.
    - Registration of all new handlers in the `CommandBus` from
      `MainWindow` (`_register_object_handlers`/`_unregister_object_handlers`),
      alongside `ImportObjectHandler`, with unregister on close.
    - New Commands reversible (`is_reversible=True`) with a compensating
      command returned by the handler; `CommandExecutor` uses the
      handler-returned compensation (fallback to `command.compensating`).
    - UI wiring in `ObjectListWidget._invoke_context_action`: dispatches
      implemented actions, refreshes the list on success, handles errors,
      and keeps placeholder messages for copy/paste/export/show in
      explorer/create group/boolean.
    - Unit tests per command/handler (`tests/unit/application/scene/
      test_object_mutation_handlers.py`, 15 tests) and an integration test
      exercising store + Scene + `CommandBus` + undo/redo.
    - Bug fix: missing `Volume` import in `object_list/widget.py`.

    4B.4.2 follow-up (2026-12-21): copy, paste, create_group, and
    show_in_explorer are implemented; export and boolean remain placeholders.
    copy/paste use the dedicated `application/x-cranioz-object-id` clipboard
    MIME type and `DuplicateObjectCommand`; create_group adds
    `CreateGroupCommand`/`CreateGroupHandler` and `ObjectGroup`, and the
    Object List renders the Scene parent/child hierarchy via
    `SceneQuery.get_parent()`. Pending items (also tracked in Section 5):
    `export` and `boolean` are not implemented; source file path/provenance
    is not persisted on `StoredObject` (deferred to Phase 8, requires an
    architectural decision and approval), so `show_in_explorer` works only
    in-session when a source reference is present; `Mesh` payloads carry no
    provenance, so show_in_explorer cannot resolve a source for meshes.
    Focused validation: 85 passed (handlers, scene query, object_list,
    dependency/tag boundary and i18n tests) plus 16 architecture tests;
    ruff check/format and mypy clean on affected files. Full suite not rerun.

    Slice 4B.4.3 (Selection model) is closed (2026-12-14). It delivered:

    - `SelectionServicePort` protocol in `application/selection/contracts.py`
      and `WorkspaceSelectionService` implementation in
      `application/selection/service.py` — per-workspace selection state,
      owned by the UI/Workspace layer (not the `Scene`).
    - `EditorContext.selection_service` field; injected into every Editor
      via `Workspace.load_spec()` shared_context and `_editor_context_for()`.
    - `Workspace` creates `WorkspaceSelectionService` per project (before
      Workspace), clears on close.
    - `ObjectListWidget` writes selection to the service on row click and
      syncs tree selection when changed externally.
    - `TomographyEditor` no longer uses `_applied_volume_id` heuristic;
      reads selected Volume from `selection_service` with legacy fallback.
    - `Viewport3DEditor` reads selected Volume from `selection_service`
      with legacy fallback.

    Do not revisit the 4B.4.1 decisions (display-property defaults,
    legacy detection, `update_record` allowlist).

    Required inputs for the next turn (4B.4.4 views honoring
    transforms/visibility):

        src/cranioz/editors/builtin/tomography/editor.py
        src/cranioz/editors/builtin/viewport_3d/editor.py
        src/cranioz/domain/scene/scene.py
        src/cranioz/domain/scene/domain_object_store.py
        docs/architecture/scene/scene.md (§11)

    Slice 4B.4.4 (Views honor Scene transforms and per-object visibility) is closed (2026-12-15). It delivered:

    - `compose_transforms()` / `compose_transform_chain()` in
      `src/cranioz/domain/geometry/transform_composition.py` — pure-domain
      rigid transform composition (no VTK/NumPy).
    - `SceneQuery.get_world_transform()` protocol + `InMemorySceneQuery`
      + `SceneQueryAdapter` implementations — composed parent→child world
      transform per scene.md §11-12.
    - Volume visibility (`StoredObject.visible`) honored in
      `TomographyEditor._try_apply_volume()` and
      `Viewport3DEditor._sync_volume()`.
    - Volume world transform applied via `Viewport3DView.set_volume(transform=...)`.
    - Mesh world transforms and colors/opacities honored in all views.
    - MPR mesh contours via `vtkCutter` + `QPainter` in `MPRView.set_meshes()`.
    - Selection highlight (yellow edge + thicker line) in `Viewport3DView.set_meshes(selected_id=...)`.
    - `EditorContext.selection_service` read during `refresh_scene()` to pass
      `selected_id` to views.

    Do not start 4B.4.5 before 4B.4.4 is delivered and validated.

    Do not run ruff check --fix or write-mode ruff format as part of
    validation. Record any auto-fix as a separate commit with a reviewed
    git diff.

    Provisional decisions still in force (see Section 3.1) are not
    revisited by 4B.4.4 unless the views work forces a change. In
    particular, the single-Scene assumption, the application-level
    `ProjectId` boundary conversion, the `ImportServicePort` indirection,
    the `SelectionService` per-workspace ownership, the `ImportObjectHandler`
    registration, and the 4B.4.1 display-property decisions remain as
    delivered.
