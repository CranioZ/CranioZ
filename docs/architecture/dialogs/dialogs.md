# Dialog Windows

**Document type:** Architecture specification

**Status:** Draft

**Date:** 2026-12-02

**Related:** ADR-0001, ADR-0003, editors.md, workspace.md, appearance.md,
widget_catalog.md

---

## 1. Purpose

This document defines how modal and non-modal dialog windows are organized,
owned, presented, and integrated in CranioZ.

A dialog is a temporary top-level interaction surface. It is distinct from a
reusable visual control, an Editor overlay, an Editor, and an Area.

Persistent monitoring or information surfaces are not dialogs merely because
they can appear in a separate window. The Log Monitor and similar long-lived
surfaces follow their own Editor or Workspace architecture.

Although `QDialog` inherits from `QWidget` in Qt, dialog windows are not placed
in `ui/widgets/`. Package location follows architectural responsibility, not
Qt inheritance. Reusable controls remain in `ui/widgets/`; dialog windows
belong to `ui/dialogs/`.

This document applies to:

- application-wide dialogs;
- Workspace composition dialogs;
- Module-specific configuration and selection dialogs;
- reusable dialog infrastructure and selection dialogs.

It does not define the content or business rules of every future dialog.

---

## 2. Terminology

| Term | Definition |
|---|---|
| **Dialog Window** | A `QDialog`-based interaction surface that collects input, presents choices, confirms an operation, or displays configuration. |
| **Dialog Shell** | The common header, content area, action area, modal behavior, and lifecycle shared by dialogs. |
| **Shared Dialog** | A complete, reusable dialog with no dependency on a specific Module or Editor. |
| **Application-Wide Dialog** | A dialog available across the application, such as importing objects. |
| **Workspace Dialog** | A dialog that changes or inspects Workspace composition, such as adding a Module or Editor. |
| **Module Dialog** | A dialog specific to one Module's functionality or configuration. |
| **Widget** | A reusable visual control that is embedded in another surface rather than acting as a standalone dialog window. |

---

## 3. Architectural Principles

1. **Role before inheritance.** Dialogs live under `ui/dialogs/`, even though
   Qt implements them as widgets.
2. **One shared shell.** Common appearance and behavior are implemented once
   in the dialog shell, not repeated in every concrete dialog.
3. **Composition over duplication.** Concrete dialogs compose shared widgets
   and provide only their specific content and input contract.
4. **The dialog presents; a controller acts.** A dialog must not directly
   mutate the Scene, Workspace, Areas, Modules, or Editor collections.
5. **Compatibility is resolved before presentation.** A dialog receives only
   the items compatible with the requested context. It may apply visual or
   search filters but must not own domain compatibility rules.
6. **Location does not define an Editor.** Area-specific availability belongs
   to the EditorCatalog or equivalent controller logic, not to the Editor
   implementation.
7. **No per-Area dialog duplication.** Central, Left, Right, and Bottom use the
   same Editor-selection dialog, parameterized by the requested Area.
8. **Appearance is system-wide.** Dialog styling comes from the active theme
   and shared design tokens. Individual dialogs must not install independent
   global stylesheets.
9. **All user-facing text is translatable.** Dialog titles, labels, actions,
   validation messages, accessibility names, and tooltips use translation
   keys.
10. **Cancellation has no side effects.** Closing or cancelling a dialog must
    leave application state unchanged.
11. **One result mechanism per dialog.** A modal dialog uses `exec()` plus its
    typed request accessor. A non-modal dialog reports completion through a
    signal. A dialog must not support both mechanisms.
12. **The shell is not a form framework.** Dialog-specific validation,
    metadata, previews, and editing behavior remain in the concrete dialog.
13. **Interaction patterns are not package categories.** Selection,
    configuration, confirmation, import/export, information, and progress are
    shared patterns, but they do not require one package or subclass each.
14. **Runtime changes preserve interaction state.** Theme and language
    changes update an existing dialog without recreating it or discarding
    user input.

---

## 4. Package Organization

Dialog windows belong to:

```text
src/cranioz/ui/dialogs/
```

The initial organization is:

```text
src/cranioz/ui/dialogs/
|-- __init__.py
|-- base/
|   |-- __init__.py
|   |-- base_dialog.py
|   `-- item_selection_dialog.py
|-- import_objects/
|   |-- __init__.py
|   `-- import_objects_dialog.py
|-- workspace/
|   |-- __init__.py
|   |-- add_module_dialog.py
|   `-- add_editor_dialog.py
`-- modules/
    |-- __init__.py
    |-- tomography/
    |   `-- mesh_settings_dialog.py
    `-- orthognathic/
        `-- plate_settings_dialog.py
```

Each package is created together with its first concrete member. Empty
directories are not created speculatively.

### 4.1 `base/`

Contains dialog infrastructure and reusable dialog compositions that are
independent of CranioZ domain concepts.

Examples:

- `BaseDialog`;
- `ItemSelectionDialog`.

`base/` must not import Workspace, Module, Editor, or clinical domain
packages.

### 4.2 `import_objects/`

Contains the application-wide dialog and components for importing objects.
The package is not owned by one Module or by the Workspace.

Examples:

- `ImportObjectsDialog`;
- `ImportCategoryTree`;
- `ImportOriginDisplay`;
- `ImportSourcePanel`.

The package name follows the workflow or feature it owns, rather than a
generic `system` category.

### 4.3 `workspace/`

Contains dialogs used to inspect or change Workspace composition.

Examples:

- `AddModuleDialog`;
- `AddEditorDialog`.

These dialogs may depend on public Workspace contracts. They must not import
concrete Editor implementations.

### 4.4 `modules/<module_id>/`

Contains dialogs specific to one Module. The directory name uses the stable,
path-safe `module_id`.

Examples:

- `modules/tomography/`;
- `modules/orthognathic/`.

Module dialogs live in the UI layer. Declarative Module packages under
`src/cranioz/modules/` must not import their UI dialogs.

---

## 5. Package Responsibilities and Dependencies

| Package | Responsibility | May depend on | Must not depend on |
|---|---|---|---|
| `dialogs.base` | Shared shell, standard actions, generic selection UI | Qt, theme, i18n, `ui.widgets` | Workspace internals, Modules, concrete Editors |
| `dialogs.import_objects` | Object import workflows | `dialogs.base`, Application public contracts, `ui.widgets` | MainWindow internals, Module private implementation, other concrete dialog packages |
| `dialogs.editors.material` | Material Editor library dialogs | `dialogs.base`, Material public Application contracts | MainWindow internals, Workspace internals, other concrete dialog packages |
| `dialogs.workspace` | Module and Editor selection for Areas | `dialogs.base`, Workspace public contracts, EditorCatalog | Concrete Editor classes, other concrete dialog packages |
| `dialogs.modules.<id>` | Module-specific configuration | `dialogs.base`, that Module's public Application contracts | MainWindow, Workspace internals, another Module's private code, other concrete dialog packages |

Dialogs receive services, models, and callbacks from their caller. They must
not use service-locator patterns or construct the application dependency
graph themselves. Concrete dialog packages may depend on `dialogs.base`;
"other concrete dialog packages" excludes that shared infrastructure.

---

## 6. Dialog Shell Contract

`BaseDialog` defines the common visual and behavioral shell:

```text
+--------------------------------------------------+
| Header: title, optional context, close action    |
+--------------------------------------------------+
|                                                  |
| Content area                                     |
|                                                  |
+--------------------------------------------------+
| Footer: cancel and primary actions               |
+--------------------------------------------------+
```

The shell is responsible for:

- owning the common layout;
- exposing a content slot;
- providing consistent cancel and primary actions;
- enabling the primary action only when the content is valid;
- keeping action order and spacing consistent;
- routing the close action to cancellation;
- preserving content and selection during theme changes;
- providing accessible names and keyboard behavior;
- translating title and standard action text;
- applying no dialog-specific global stylesheet.

Concrete dialogs are responsible for:

- their title and context;
- the content widget;
- input validation;
- the primary action label;
- the immutable result returned after acceptance;
- translating feature-specific text.

A representative API is:

```python
class BaseDialog(QDialog):
    def set_content(self, widget: QWidget) -> None: ...
    def set_primary_action(self, text: str, enabled: bool = True) -> None: ...
    def add_cancel_action(self) -> QPushButton: ...
```

The API may evolve with concrete needs. It must remain narrow and avoid
becoming a general-purpose form framework. `BaseDialog` must not acquire
arbitrary form-field factories, property bags, configurable column systems, or
domain-specific validation helpers. Input validation belongs to the concrete
dialog; persistent validation belongs to the Application or Domain layer.

### 6.1 Standard Actions

- `Cancel` closes the dialog without applying changes.
- The primary action, such as `Add`, `Import`, or `Create`, confirms the
  operation.
- The primary action appears to the right of the cancel action.
- The primary action is disabled when the dialog cannot produce a valid
  result.
- Pressing Escape performs cancellation when the operation is safely
  cancellable and has not already been committed.
- Pressing Enter invokes the primary action only when the action is enabled
  and the current focus is allowed to confirm.
- Enter in a single-selection list confirms when a valid item is selected.
- Enter in a multiple-selection list confirms when at least one valid item is
  selected.
- Enter on the primary button confirms.
- Enter in a search field, line edit, combo box, file picker, or multiline
  editor does not confirm the dialog. The search field uses live filtering;
  its `returnPressed` signal must not accept the dialog.
- Space toggles an item in a multiple-selection list.
- A dialog must configure default-button behavior so Enter cannot bypass the
  rules above through Qt's automatic default-button handling.

### 6.2 Window Chrome

Native `QDialog` window decoration remains the default. Dialogs that need a
compact in-window header may opt into the shared frameless mode implemented by
`BaseDialog`. This mode provides one draggable header with expand and close
controls and is disabled unless explicitly requested by the concrete dialog.

The header must remain implemented once by the shared dialog shell. Individual
dialogs must not introduce their own drag, expand, close, or decoration
behavior.

Concrete dialogs must not implement their own drag, close, or decoration
behavior.

Every dialog uses the packaged expand icon as its window icon by default. A
caller may provide a different `QIcon` through `BaseDialog`; it replaces the
default icon. The in-window header uses themed `dialog.expand` and
`dialog.close` icons when supplied by the opening controller, with packaged
fallbacks owned by the shell.

---

## 7. Ownership, Modality, and Lifecycle

### 7.1 Ownership

The caller owns each dialog instance:

- the MainWindow or an application controller opens application-wide dialogs;
- a Workspace controller opens Workspace dialogs;
- a Module or Editor controller opens Module dialogs.

Dialogs are parented to the widget or window that owns their interaction
context. Destroying the parent closes and releases its dialog children.

Short-lived modal dialogs may remain local variables in the opening method.
Non-modal dialogs require an explicit reference held by the opening controller
until they are finished or destroyed. Non-modal dialogs use
`WA_DeleteOnClose` and disconnect any service subscriptions when destroyed.

Dialogs are not global singletons and do not retain long-lived references to
their caller after closure. A controller must prevent duplicate instances of
the same operation from being opened accidentally.

### 7.2 Modality

Modality is an interaction decision, not a visual style:

- `Qt.WindowModality.WindowModal` is the default for selection and
  configuration dialogs;
- `Qt.WindowModality.ApplicationModal` is reserved for operations that must
  block all application windows;
- `Qt.WindowModality.NonModal` is used only when the dialog is independent of
  the interaction that opened it, such as progress or monitoring surfaces.

The selected modality must preserve access to the dialog's own controls and
must not rely on a backdrop effect for keyboard or focus behavior.

For non-modal dialogs, the controller owns the active instance and decides
what happens when its context becomes invalid. It may close the dialog or
update its content. It must not leave an orphaned dialog referring to a
destroyed Area, Editor, Workspace, or Project.

### 7.3 Results and Cancellation

Short-lived modal dialogs use Qt's standard `exec()` outcome and a typed,
immutable request accessor:

```python
if dialog.exec() == QDialog.DialogCode.Accepted:
    request = dialog.request()
    if request is not None:
        controller.apply(request)
```

The contract is:

- `Accepted` requires `request()` to return a non-`None` immutable request;
- `Rejected` returns `None` from `request()`;
- request objects use stable identifiers and never contain widgets, domain
  objects, services, or mutable UI state;
- dialogs do not override `QDialog.result()`;
- non-modal dialogs report the same request payload through a completion
  signal instead of using `exec()`;
- a dialog does not expose both `exec()`/`request()` and a completion signal
  for the same interaction.

The caller validates the request again and dispatches the corresponding
Command or Workspace operation.

The dialog must not:

- call `Area.add_editor()` directly;
- replace a `ModuleUISpec`;
- dispatch a clinical Command itself;
- modify a Scene object;
- perform a persistent import synchronously in the UI thread.

If cancellation occurs, no deferred operation may be scheduled or run later.

### 7.4 Long-Running Operations

Dialogs follow ADR-0011:

- they do not create threads, event loops, or process executors;
- long-running work is dispatched through the supplied `TaskManager`;
- progress and cancellation are presented through the shared task contracts;
- the dialog remains functional when progress updates are unavailable.

Configuration and selection dialogs normally close after confirmation. The
controller then dispatches the long-running Task through the `TaskManager`.
The dialog does not remain open as a task manager or progress dashboard.

When a workflow must inspect data before confirming an operation, the dialog
may request that inspection through a supplied TaskManager binding. Cancellation
of the inspection follows the same task contract. No Task may reference a
dialog after that dialog is destroyed.

---

## 8. Shared Selection Dialog

`ItemSelectionDialog` is the reusable composition for choosing one or more
items from a supplied collection.

It is appropriate for:

- adding a Module;
- adding an Editor to an Area;
- selecting objects to import;
- selecting a configuration preset.

Its public contract supplies:

- the dialog title;
- the primary action label;
- the available items;
- whether selection is single or multiple;
- an optional empty-state message;
- an optional search placeholder.

The visual composition is provided by `SelectionDialogBase`, shared by
`ItemSelectionDialog` and `AddEditorDialog`:

- a compact two-column card grid;
- optional category/group metadata on each card;
- single or multiple card selection with keyboard activation;
- an initially collapsed search field controlled by the search icon;
- cancel and one primary action in the shared footer.

When the search field is hidden, its query is cleared so a hidden filter can
never make items appear unexpectedly absent.

The dialog returns stable item identifiers, never UI widgets or domain
objects. The caller resolves those identifiers against the appropriate
catalog or service.

The dialog may filter items by display text or supplied tags. It must not
decide whether an Editor is compatible with an Area, whether a Module is
available, or whether a clinical object is importable.

### 8.1 Scope Boundary

The generic selection dialog is limited to:

- stable item identifiers;
- display title and optional description;
- optional group/category display metadata;
- enabled or disabled state;
- optional searchable tags;
- single or multiple selection;
- cancel and one primary action.

Create a dedicated dialog instead of extending `ItemSelectionDialog` when the
interaction requires:

- hierarchical navigation or arbitrary column configuration;
- domain-specific metadata presentation;
- previews or rich rendering;
- item editing or multi-step forms;
- domain-specific validation;
- asynchronous source discovery;
- several actions with different outcomes.

An extension to the generic dialog requires at least two concrete consumers
with the same need. The generic dialog must not become a configurable widget
factory or a general form framework.

---

## 9. Workspace Dialogs

Workspace dialogs are declared in:

```text
src/cranioz/ui/dialogs/workspace/
```

### 9.1 Add Module

`AddModuleDialog` selects one or more Modules available to the current
Workspace flow.

The Module catalog or Workspace controller resolves:

- which Modules exist;
- which Modules are already active;
- which Modules are available in the current context;
- whether adding a Module requires another Module dependency.

The dialog only presents the resulting items.

### 9.2 Add Editor

There is one `AddEditorDialog` implementation:

```text
src/cranioz/ui/dialogs/workspace/add_editor_dialog.py
```

There are no `add_editor_central_dialog.py`,
`add_editor_left_dialog.py`, `add_editor_right_dialog.py`, or
`add_editor_bottom_dialog.py` implementations while these dialogs share the
same behavior.

The dialog is parameterized by:

- target `area_id`;
- target `Placement`;
- compatible Editor descriptors;
- translated title and context text.

The integration flow is:

```text
AreaWidget.editor_add_requested(area_id)
    -> Workspace controller resolves the Area
    -> EditorCatalog filters editors compatible with that Area
    -> AddEditorDialog presents only compatible editors
    -> user confirms or cancels
    -> controller performs the Workspace operation
```

The editor compatibility rule belongs to the catalog or controller. It may
use an explicit area identifier, a Placement, capabilities, or a contextual
predicate. The Editor implementation itself remains spatially independent.

Cancellation must leave the Area unchanged. A successful result must not be
applied until the controller has validated it against the current Workspace
state, because the Workspace may change while the dialog is open.

When validation rejects a stale selection:

- the controller must not apply the request;
- the dialog remains open when synchronous validation can run before
  acceptance;
- the invalid selection is cleared and the candidate list is refreshed;
- the dialog displays a translated inline explanation that the Area changed;
- if the dialog has already closed, the controller may reopen it with fresh
  candidates and the same explanation;
- the controller must never fail silently or retry the stale request.

Area-specific subclasses or files may be introduced only if an Area has
materially different content or interaction requirements. The default is one
parameterized dialog.

Example request and controller flow:

```python
@dataclass(frozen=True)
class EditorSelectionRequest:
    area_id: str
    editor_id: str


def request_editor_for_area(
    area_id: str,
    *,
    parent: QWidget,
) -> None:
    area_manager = workspace.area_manager()
    if area_manager is None:
        return

    area = area_manager.require(area_id)
    items = editor_catalog.editors_for_area(area)
    dialog = AddEditorDialog(
        target_area=area,
        items=items,
        parent=parent,
    )

    if dialog.exec() != QDialog.DialogCode.Accepted:
        return

    request = dialog.request()
    if request is None:
        return

    workspace_controller.apply_editor_request(request)
```

`workspace_controller` performs the final compatibility check and mutation.
The dialog never calls `Area.add_editor()`.

---

## 10. Application-Wide Import Dialog

Application-wide feature dialogs reside in dedicated packages. The import
workflow resides in:

```text
src/cranioz/ui/dialogs/import_objects/
```

`ImportObjectsDialog` presents supported
object categories, sources, and selection state. Validation and import
execution remain outside the dialog:

- the dialog returns an import request;
- an application controller validates the request;
- the dialog closes after confirmation;
- the controller dispatches the appropriate import Command or Task;
- failures are reported without corrupting existing project state.

Application-wide import dialogs must depend on public application contracts rather than
importing concrete Module implementations.

Discovery that can exceed a few milliseconds uses the `TaskManager`.
`ImportObjectsDialog` must not be implemented before the shared task and
progress infrastructure needed by its discovery path is available.

---

## 11. Module-Specific Dialogs

Module-specific dialogs reside under:

```text
src/cranioz/ui/dialogs/modules/<module_id>/
```

Examples include mesh, plate, workflow, or visualization settings that only
apply to one Module.

Rules:

- the directory uses the stable `module_id`;
- the dialog uses that Module's public Application services and Commands;
- the dialog must not import another Module's private implementation;
- the dialog must not import `MainWindow`;
- the dialog must not create or own Editors;
- validation that changes persistent state remains in the Application or
  Domain layer;
- the dialog returns a request or result that a controller applies.

Module-specific dialogs may share generic editor components when their
content is genuinely reusable. They remain Module-owned windows.

---

## 12. Appearance and Theme Integration

Dialogs consume the application appearance system:

- use `ThemeService` and compiled design tokens;
- never call `QApplication.setStyleSheet()` from a dialog;
- never duplicate global colors, typography, borders, radii, or elevations
  inside a concrete dialog;
- use the solid dialog surface and the shared modal focus treatment where
  applicable;
- request icons through the shared icon provider;
- re-request thematic window icons through the shared icon provider after
  `theme_changed` when the provider produces theme-dependent images;
- re-request painter-based or cached icons after `theme_changed`;
- preserve input, selected items, scroll position, and focus when the theme
  changes;
- keep VTK or other rendered previews independent from Qt stylesheet rules.

Moving or adding a dialog must not require changing its styling code. The
shared shell and global theme provide the appearance automatically.

Component-specific layout values may remain local only when they are not
reusable design-system properties.

### 12.1 Runtime Theme and Language Changes

Theme changes update the existing dialog. They must not recreate the dialog or
its controls. Global QSS is reapplied by the theme system; components using
painter-based or cached icons re-request them after `theme_changed`.

Language changes update the same instance through
`QEvent.Type.LanguageChange`. Each concrete dialog exposes a
`retranslate_ui()` method that updates:

- the dialog title;
- labels and contextual descriptions;
- standard and primary action text;
- placeholder text;
- validation and empty-state messages;
- accessibility names, descriptions, and tooltips.

`retranslate_ui()` is called during construction and from `changeEvent()` when
Qt reports a language change. Text owned by a reusable widget uses that
widget's translation behavior. Text supplied by the dialog is updated through
its public setters.

### 12.2 Layout, Resizing, and Small Screens

Dialogs use Qt layouts and size policies rather than fixed screenshot
coordinates:

- a dialog defines a content-based minimum size without exceeding the
  available screen;
- long or localized content is scrollable;
- the action area remains visible and is not placed inside the scrolling
  content;
- lists and previews expand according to their content policies while action
  labels retain enough space;
- resizing preserves selection, scroll context, and focus;
- HiDPI scaling and translated labels are included in layout validation.

---

## 13. Internationalization and Accessibility

All dialogs must:

- use translation keys for visible text;
- accept translated text without truncating critical content;
- expose accessible names for icon-only controls;
- provide a logical keyboard focus order;
- visibly indicate focus;
- keep the primary action reachable by keyboard;
- use icons as supplements, not as the sole communication of critical state;
- preserve the current input when the language or theme changes;
- visibly explain why the primary action is disabled when the reason is not
  obvious from the content;
- expose that reason through the primary action's accessible description or
  an equivalent accessible status, not only through a tooltip.

Validation errors identify the affected control, move focus to it when
appropriate, and remain available to screen-reader users after the visual
state changes.

The dialog title must identify both the object and the action when ambiguity
is possible, for example "Add Editor to Central Area".

---

## 14. Testing Requirements

### 14.1 Shared Shell Tests

- The shell exposes title, content, cancel, and primary actions.
- The shell accepts, replaces, and clears an optional window icon.
- Cancel closes without emitting a successful result.
- The primary action is disabled when required input is missing.
- Escape and Enter follow the documented rule.
- Enter in a search field does not accept the dialog.
- Enter on a valid selection card accepts, or remains disabled when no valid
  item is selected.
- A disabled primary action exposes a visible and accessible explanation when
  the reason is not apparent.
- Theme changes preserve content and selection.
- A translation event updates all text without recreating the dialog.
- All visible text can be resolved.
- The dialog layout remains usable with translated text and on a small
  available screen.
- Objects and Qt resources are released after destruction.

### 14.2 Selection Dialog Tests

- Single-selection mode returns exactly one identifier.
- Multiple-selection mode preserves deterministic order.
- Search filters presentation without changing compatibility rules.
- Search starts collapsed, the icon reveals and focuses it, and hiding it
  clears the active query.
- Card selection is visible and single/multiple behavior is deterministic.
- Empty state is explicit and informative.
- Cancellation returns no result.
- Acceptance returns a non-`None` immutable request.
- The generic dialog does not expose arbitrary metadata or custom renderers.
- Theme changes do not clear the search or selection.

### 14.3 Workspace Integration Tests

- Each of the four Areas uses the same `AddEditorDialog`.
- The controller supplies only Editors compatible with the target Area.
- A successful result invokes the Workspace operation once.
- Cancellation leaves the Area unchanged.
- A stale selection is rejected if the Workspace changes before confirmation.
- A stale selection produces a translated visible explanation and refreshed
  candidates; it is never silently discarded.
- The dialog remains open after synchronous stale-selection rejection when
  the workflow supports it.
- The dialog never calls `Area.add_editor()` directly.

### 14.4 Application-Wide and Module Dialog Tests

- An application-wide dialog uses supplied public contracts and emits no state mutation
  before the user confirms.
- A Module dialog cannot resolve dependencies from another Module's private
  implementation.
- Persistent operations are dispatched through the documented Command or
  Task path.
- Import or configuration failure leaves existing state intact.
- Import discovery uses the shared TaskManager and does not block the GUI
  thread.

### 14.5 Ownership and Modality Tests

- Selection and configuration dialogs default to `WindowModal`.
- Destroying a dialog's parent destroys or invalidates the dialog without
  leaving callbacks or service subscriptions active.
- A non-modal dialog remains referenced by its controller and is released on
  close.
- A dialog does not expose competing result mechanisms.

---

## 15. Implementation Status

The base shell is implemented at
`src/cranioz/ui/dialogs/base/base_dialog.py`, with unit tests covering its
layout, result, keyboard, accessibility, language-change, and modality
contracts.

The generic selection composition is implemented at
`src/cranioz/ui/dialogs/base/item_selection_dialog.py`. It returns stable item
identifiers, supports single and multiple selection, searches title,
description, and tags, and covers disabled, empty, no-match, and
retranslation states. The `dialogs.base` architecture guard prevents
dependencies on Domain, Editors, Modules, or Workspace contracts.

| Component | Status |
|---|---|
| `dialogs` package structure | Existing |
| `BaseDialog` | Existing |
| `ItemSelectionDialog` | Existing |
| `AddEditorDialog` | Existing |
| `AddModuleDialog` | Planned |
| Shared progress surface for imports | Planned |
| `ImportObjectsDialog` | Planned |
| Module-specific dialogs | Backlog until first concrete use |

Implementation order:

1. [Complete 2026-12-03] `ItemSelectionDialog` with scope-boundary and
   selection tests.
2. [Complete 2026-12-03] `AddEditorDialog` with Area compatibility,
   categorized selection, search, and an inline stale-selection notice.
3. Implement `AddModuleDialog`.
4. Implement the shared progress surface and TaskManager integration needed
   by imports.
5. Implement `ImportObjectsDialog`.
6. Implement Module-specific dialogs as their first concrete use appears.

---

## 16. Rules Summary

1. Dialog windows live in `src/cranioz/ui/dialogs/`, not in `ui/widgets/`.
2. Reusable dialog infrastructure lives in `dialogs/base/`.
3. Feature-specific application-wide dialogs live in dedicated packages such as `dialogs/import_objects/`.
4. Workspace composition dialogs live in `dialogs/workspace/`.
5. Module-specific dialogs live in `dialogs/modules/<module_id>/`.
6. A dialog presents and returns; a controller validates and applies.
7. Compatibility filtering occurs before the dialog is populated.
8. One `AddEditorDialog` serves all Areas unless concrete differences justify
   specialization.
9. Dialogs consume the global theme and do not define independent styles.
10. Cancellation has no side effects.
11. All user-visible text and accessibility metadata are translatable.
12. Long-running work uses the shared TaskManager and never creates threads in
    the dialog.
13. Modal dialogs use `exec()` plus an immutable typed request; non-modal
    dialogs use one completion signal.
14. Selection and configuration dialogs default to `WindowModal`.
15. Enter confirms only from an allowed control and only when the primary
    action is enabled.
16. Theme and language changes update the existing dialog and preserve input.
17. The generic selection dialog does not become a configurable form
    framework.
