# Settings Dialog — Implementation Plan

**Document type:** Development plan
**Status:** Part 1, Part 2A, and Part 2B implemented and verified (2026-12-25); Part 3 implementation started and the initial Workspace Right-Area host is implemented and verified (2026-12-26).
**Created:** 2026-12-25
**Scope:** Settings window structural and visual foundation, guided by the Configuration & Settings architecture.
**Authoritative sources:**
- `docs/architecture/settings/configs_and_settings.md` (§2.4, §4, §6–§10, §13–§14)
- `docs/architecture/dialogs/dialogs.md`
- `docs/architecture/widgets/widget_catalog.md`
- `docs/architecture/appearance/themes/themes_and_design_tokens.md`
- `docs/architecture/internationalization/internationalization.md`

> **Governance note:** This document does not modify `implementation_plan.md`,
> `next_steps.md`, approved architecture specifications, or ADRs.
> `configs_and_settings.md` remains authoritative for configuration behavior,
> scopes, policies, ownership, and persistence. Implementation is split into
> parts; Part 1, Part 2A (configuration backend), and Part 2B (backend
> bootstrap, legacy migration, consumer integration, editable UI, and host
> integration) are implemented (see §§11–13). Part 3 is implemented only as
> an initial Workspace Right-Area host; composition restoration and the
> complete Module/Extension discovery matrix remain outside the verified
> scope.

---

## 1. Purpose

Define the implementation path for the CranioZ settings window and its
reusable presentation view, starting with the structural and visual shell.

The prototype review established that:

- The mockup with `OK / Cancel / Apply` corresponds to the **Preferences
  Window** described in `configs_and_settings.md` §7.1: a standalone modal
  window available before a Project is opened.
- The **Settings Editor** described in §7.2 (Workspace-hosted, with
  `Apply / Revert`, no `OK / Cancel`) is a separate host and is not part of
  Part 1.
- Both hosts will share a `ConfigurationView` (§7.3). The shared view must
  therefore not own window chrome, dialog modality, or transaction buttons.
- All source text is English and routed through the translation service.
  Other language catalogs are added only after the user decides which
  languages to provide.
- `CollapsibleSection` is the established widget for expandable content
  sections and must be reused rather than reimplemented.
- `Restore Defaults` scope and behavior are deferred. It appears in Part 1
  only as a disabled structural action.

---

## 2. Verified Current State

The following facts were verified in the repository on 2026-12-25 after
Part 1, Part 2A, and Part 2B were implemented. Historical
pre-implementation constraints remain in §3–§5 where they define Part 1
scope.

### 2.1 Configuration infrastructure

- `docs/architecture/settings/configs_and_settings.md` defines the complete
  configuration architecture and UI contracts.
- `src/cranioz/config/` contains `loader.py`, `schema.py`, and `migration.py`.
  Part 2A extended `schema.py` with configuration scopes, owner types,
  application policies, data types, `SettingDefinition`, and
  `validate_setting_value`, and extended `migration.py` with
  `ConfigurationDocumentMigrator` while preserving `ConfigMigrator`.
- `src/cranioz/application/configuration/` implements
  `ConfigurationContext`, typed errors, `ConfigurationDocument` and store
  ports, `SettingDefinitionRegistry`, committed events, and
  `ConfigurationManager` (resolution, pending/preview policies, atomic
  commits with rollback, and restore defaults).
- `src/cranioz/infrastructure/configuration/` implements
  `FilesystemConfigurationStore`, its provider for Application, Machine,
  and Project scopes (Study unavailable), `InMemoryConfigurationStore`, and
  `InMemoryConfigurationStoreProvider` for tests and scripts.
- `src/cranioz/settings/preferences.py` defines the five initial built-in
  setting definitions matching legacy `KNOWN_KEYS`:
  `appearance.theme_mode` and `professional.ui.*`.
- `src/cranioz/__main__.py` builds the configuration subsystem at startup,
  registers the built-in definitions, and runs the one-time legacy
  migration before constructing consumers.
- `src/cranioz/infrastructure/settings/` still contains the legacy flat
  `settings.json` services, but production startup no longer instantiates
  `FilesystemSettingsService`. `legacy_migration.py` migrates the legacy
  file once into the owner-scoped configuration documents and renames it to
  a unique `.migrated` backup.
- Real definitions, validation, transactions, owner-scoped persistence,
  `ThemeService`, and `ProfessionalEditorSettings` are connected to the
  configuration subsystem. Part 2B connected the Settings UI as well
  (see §13).

### 2.2 Existing UI infrastructure

- `BaseDialog` (`src/cranioz/ui/dialogs/base/base_dialog.py`) provides:
  - shared dialog shell, modality, accessible name, size grip;
  - validation label, cancel action, primary action, and additive
    `add_secondary_action()` / `add_leading_action()` helpers (used for
    `Apply` and `Restore Defaults`);
  - optional frameless in-window header with expand and close buttons
    (no production dialog currently uses `in_window_header=True`);
  - `request()` / `accept()` / `reject()` contract;
  - `LanguageChange` handling via `retranslate_ui()`.
- `CollapsibleSection` (`src/cranioz/ui/widgets/sections/collapsible_section.py`)
  provides a clickable, keyboard-accessible header with expand/collapse
  state, arrow icon, optional drag handle, subtitle via `set_subtitle()`,
  body widget container, and `expanded_changed` signal.
- `SearchField` (`src/cranioz/ui/widgets/advanced/search_field.py`)
  provides a leading search button, clear button, `text_changed`, and
  `search_requested` signals.
- `DragList` is for reorderable sections and is **not** appropriate for the
  settings content (settings are not user-reorderable).
- Theme support is centralized:
  - semantic tokens for `DARK` / `LIGHT` / `SYSTEM`;
  - `ThemeCompiler` (`src/cranioz/ui/theme/compiler.py`) generates the
    application stylesheet and includes the Part 1 settings-window
    selectors using tokens;
  - card and `collapsible-section` styles already exist;
  - an `import_dialog_region` / splitter pattern already exists in the
    compiler.
- Part 1 created `src/cranioz/ui/settings/` (presentation descriptors,
  static English presentation catalog, navigation, and
  `ConfigurationView`) and
  `src/cranioz/ui/dialogs/settings/preferences_dialog.py`
  (`SettingsDialog`). Part 2B replaced the static catalog with a
  definition-derived catalog, integrated `ConfigurationManager` +
  `ConfigurationContext` into `ConfigurationView`, and connected
  `SettingsDialog` to the backend (see §13).
- Part 2B.1–2B.2 migrated `ThemeService` and
  `ProfessionalEditorSettings` to `ConfigurationManager` +
  `ConfigurationContext`; startup injects a ready
  `ProfessionalEditorSettings` instance into
  `PROFESSIONAL_SETTINGS_EXTRA`.
- The workspace, homepage, and project-management `settings_requested`
  signals open `SettingsDialog` through
  `MainWindow._on_settings_requested()`; production bootstrap injects the
  configuration manager and context (see §13).
- Translation uses `tr(key, source_text)` with English catalogs in
  `src/cranioz/translations/en/` and fallback to the supplied English
  `source_text`; Part 1 added `translations/en/settings.json`.
- `scripts/` contains `visual_object_list_tags.py`,
  `visual_settings_window.py`, and debug scripts updated to build the
  configuration manager with `InMemoryConfigurationStoreProvider`.

### 2.3 Prototype findings adopted

- Navigation groups collapse and expand; search stays at the top.
- The content area uses expandable cards corresponding to the second-level
  groups of the specification tree.
- The ambiguous per-card `…` menu is removed.
- Card subtitles must be meaningful English descriptions/summaries, not
  concatenated internal key names.
- Correct labels: `Restore Defaults`, `Cancel`, `Apply`, `OK`.
- No hardcoded colors; light and dark themes must both work.
- The left navigation needs a practical minimum width and resizable split.

---

## 3. Architecture and Responsibility Split

Per `configs_and_settings.md` §2.4 and §7.3:

| Component | Responsibility | Must not own |
|---|---|---|
| `SettingsDialog` (Preferences Window host) | Modal shell, window title, modality, host action bar (`OK`, `Cancel`, `Apply`, `Restore Defaults`) | Setting definitions, navigation structure, persistence |
| `ConfigurationView` (shared view) | Navigation groups, search field, page content, collapsible section cards, placeholder states | Window chrome, modality, commit/revert lifecycle |
| Presentation descriptors / catalog (Part 1 only) | Temporary English presentation tree and page/section metadata derived from §6 | Configuration values, schemas, scopes, policies, persistence |
| `CollapsibleSection` / `SearchField` | Reusable visual/interaction primitives | Settings-specific logic |

The shared view will later be hosted by the Workspace Settings Editor
without modification to its internals; only the outer host and action bar
change.

### 3.1 Proposed package layout

```text
src/cranioz/ui/settings/
├── __init__.py
├── descriptors.py           # Frozen presentation-only descriptors
├── catalog.py               # English presentation tree (temporary)
├── navigation.py            # Search + collapsible group/page navigation
└── configuration_view.py    # Shared view: navigation + page content

src/cranioz/ui/dialogs/settings/
├── __init__.py
└── preferences_dialog.py    # SettingsDialog(BaseDialog) — modal Preferences Window

src/cranioz/translations/en/settings.json   # English source catalog keys (no pt-BR yet)

scripts/visual_settings_window.py           # Visual debugging script
```

Notes:

- Dialog windows belong under `ui/dialogs/` per `dialogs.md`.
- The shared configuration view belongs under `ui/settings/` because it is
  a feature-level composite reused by two hosts, not a dialog and not a
  generic single-purpose system widget.
- No module under `ui/` may import `ConfigurationManager` logic in Part 1;
  the presentation catalog is static, clearly marked temporary, and has no
  access to `infrastructure/settings/` persistence.
- No new keys are added to `infrastructure/settings/keys.py`.

### 3.2 Presentation descriptors (Part 1)

Minimal frozen dataclasses, for example:

```python
@dataclass(frozen=True)
class SettingsSectionDescriptor:
    section_id: str
    title_key: str
    title: str | None
    subtitle: str | None = None
    description: str | None = None


@dataclass(frozen=True)
class SettingsPageDescriptor:
    page_id: str
    title_key: str
    title: str | None
    sections: tuple[SettingsSectionDescriptor, ...]


@dataclass(frozen=True)
class SettingsGroupDescriptor:
    group_id: str
    title_key: str
    title: str | None
    pages: tuple[SettingsPageDescriptor, ...]
```

Rules:
- IDs are stable, internal, dot-free identifiers (or clearly namespaced
  strings) used by tests and later by the `ConfigurationManager` adapter.
- Titles/descriptions are resolved through the translation service at
  build time.
- Empty `sections` is allowed for pages whose contents arrive in later
  parts; the page displays a localized neutral placeholder.
- Descriptors contain no default values, allowed scopes, validation rules,
  application policies, or ownership; those belong to the configuration
  definitions in `settings/preferences.py` and future definitions.

`catalog.py` builds the full navigation tree from
`configs_and_settings.md` §6 in English:

- Application: General, Appearance, Interface, Workspace, Accessibility,
  Language & Region, Shortcuts, Artificial Intelligence.
- Medical Data Visualization: Annotations, DICOM 2D, Volume Rendering,
  3D Models, Measurements, Cephalometric Points.
- Library: Asset Libraries, Installed Packages.
- Performance: Processing.
- Modules: Module Management, Module Settings.
- External Resources: Extensions, Integrations.

For the visual foundation, the `Processing` page defines the five groups
shown in the prototype:

- CPU (`Multithreading`, `Maximum Threads`, `Processing Parallelism`)
- GPU (`GPU Selection`, `Hardware Acceleration`, `GPU Memory`)
- Memory & Limits (`Memory Limits`, `Memory Management`)
- Cache (`Cache Location`, `Maximum Cache Size`, `Cache Management`)
- Background Processing (`Concurrent Tasks`, `Task Priorities`)

These group names become section-card titles and their short descriptions
become card subtitles/body placeholders. The exact card body content for
Part 1 is a project decision (see §10).

---

## 4. Part 1 — Structural and Visual Implementation

### Step 1 — `CollapsibleSection` optional subtitle

- Add an optional `subtitle: str = ""` constructor parameter and
  `set_subtitle()` method to `CollapsibleSection` (additive API).
- Render the subtitle as a secondary-text label beneath the title inside
  the `_SectionHeader`; hide it when empty so existing consumers are
  unaffected.
- Preserve existing object names, accessible name/description behavior,
  keyboard interaction, drag handle behavior, and signals.
- Update tests only if needed; add focused coverage for show/hide and text
  update.

### Step 2 — `BaseDialog` additive action support

- Keep the existing primary/cancel contract unchanged.
- Add a minimal API to place an additional secondary action (needed for
  `Apply`) and a leading neutral action (needed for `Restore Defaults`),
  both respecting the existing validation label and action bar layout.
  Suggested shape:
  - `add_secondary_action(text) -> QPushButton` inserted before the cancel
    button (or per confirmed action ordering; see §10);
  - `add_leading_action(text) -> QPushButton` placed at the left of the
    action bar after the validation label.
- Secondary and leading buttons must expose accessible names, be
  retranslated on language change through the dialog's `retranslate_ui()`
  override, and never become default buttons.
- Existing `BaseDialog` tests must remain green; add tests for the new
  buttons' placement, enabled state, and text.

### Step 3 — Navigation widget (`ui/settings/navigation.py`)

Structure:
- Header: `SearchField` (placeholder e.g. `Search settings`) with clear
  button enabled; no separate search action button required
  (`show_search_button=False` keeps the leading icon while typing filters).
- Scrollable vertical list of group headers and page items.

Behavior:
- Group header click toggles expanded/collapsed state; header exposes
  accessible expanded state and keyboard activation (`Space`, `Return`,
  `Enter`).
- Clicking a page selects it and emits `page_selected(page_id)`.
- Only one page active at a time; active item is visually marked with theme
  selection tokens and accessible selected state.
- Collapsed behavior: non-active groups collapse to header only. The group
  containing the active page has its active item kept visible even when
  collapsed (matches prototype frame 3); or all items hide if the user
  chooses the alternative in §10. This decision must be fixed before
  implementation.
- Search filters pages and section titles using case-insensitive substring
  matching against translated titles/descriptions; matching groups
  auto-expand; non-matching groups/items hide; empty state shows a
  localized "No settings match" message; clearing restores prior expansion
  state.
- Keyboard: `Tab` order is search → group headers/pages; `Esc` while the
  search field has focus clears the search and does not close the dialog.
  The host dialog handles `Esc` to cancel when search is empty/unfocused.
- State is in-memory only in Part 1 (no persistence keys).

### Step 4 — Shared `ConfigurationView` (`ui/settings/configuration_view.py`)

Layout:
- Horizontal `QSplitter`:
  - left: navigation widget, initial width about 220 px, minimum about
    180 px, maximum about 320 px, not collapsible;
  - right: page area in a `QScrollArea`, stretch factor 1.
- Right page header: page title (large/title role) and optional page
  description.
- Page body: vertical stack of `CollapsibleSection` cards, each with:
  - title = section title;
  - subtitle = English description/summary (not key list);
  - body = placeholder widget in Part 1 (no editing controls);
  - first section expanded by default; user can toggle;
  - no drag handle, no kebab menu.
- Empty page state when a page has no sections or no product content yet.
- Selection change swaps/reuses the page content for the selected page
  without recreating the whole window.
- Public contract (minimum):
  - `set_catalog(groups: tuple[SettingsGroupDescriptor, ...])`
  - `select_page(page_id: str)`
  - `current_page_id() -> str | None`
  - signal `page_changed(str)`
  - `focus_search()`
- Must not know whether it is displayed modally or embedded in a Workspace
  Area.

### Step 5 — Preferences Window host (`ui/dialogs/settings/preferences_dialog.py`)

- `SettingsDialog(BaseDialog[SettingsRequest | None])` or an initial
  placeholder request type until the remaining Part 2B UI work defines
  real changes; the dialog must not mutate any configuration state in
  Part 1.
- Window title: `Settings` (English source; aligned with existing
  `workspace.top_bar.extras_menu.settings` and homepage tooltip keys).
- Modality: `WindowModal` (the `BaseDialog` default) and modal dialog
  behavior (`exec()`), standalone window, not a Workspace Editor.
- Size: initial approximately 900×600 logical px; minimum size around
  720×480 px; size grip preserved.
- Content: the shared `ConfigurationView` via `set_content()`.
- Window decoration: prefer the default native OS decoration. If the
  frameless in-window header is required, extend the shared header title
  display rather than duplicating chrome; decision in §10.
- Actions:
  - left: `Restore Defaults` — present but disabled in Part 1.
  - right: `Apply` (disabled), `Cancel`, `OK` (primary). Exact order per
    §10. `OK` is the primary action; `Cancel` uses the shared cancel
    action. `Apply` and `Restore Defaults` are disabled because there is
    no pending-change model yet.
- `retranslate_ui()` updates all host-owned text without discarding
  navigation/search state.
- **Not wired into `MainWindow` in Part 1** unless explicitly confirmed
  (§10). This prevents exposing a non-functional settings screen before
  the remaining Part 2B UI work.

### Step 6 — Styling and theme integration

Add rules to `src/cranioz/ui/theme/compiler.py` using only semantic
tokens, with selectors for new object names/roles such as:

- settings navigation container/panel;
- group header (normal, hover, focus, active);
- page item (normal, hover, selected, focus);
- page title and description;
- section subtitle/description;
- no-match/empty-state label.

Rules:
- No per-widget `setStyleSheet()` calls; no hardcoded colors in widgets.
- Respect existing card and collapsible-section QSS rules; avoid
  duplicating them.
- Verify both `DARK` and `LIGHT` compilation and contrast.
- Reuse existing spacing/border/radius/typography tokens; add tokens only
  if a genuinely missing semantic role exists (requires approval).

### Step 7 — Internationalization

- Add English source entries under a new `settings` catalog area:
  `src/cranioz/translations/en/settings.json` with `_metadata` matching
  the established catalog format, covering:
  - window title;
  - actions (`OK`, `Cancel`, `Apply`, `Restore Defaults`);
  - search placeholder and clear/no-match messages;
  - group, page, section, and placeholder texts.
- All UI text uses `tr("settings.…", "English source")`; no pt-BR or other
  catalogs are created now. The user will choose target languages later.
- Stable semantic keys; no keys derived from visible text.
- `retranslate_ui()` paths tested where practical.

### Step 8 — Visual debugging script

Add `scripts/visual_settings_window.py` following
`visual_object_list_tags.py` conventions:

- launches a Qt application and shows `SettingsDialog` with the English
  catalog;
- supports inspecting at least DARK and LIGHT themes;
- opens on `Processing` with cards/selections visible;
- allows toggling group collapse for manual inspection;
- no automated test reliance; does not introduce new dependencies.

### Step 9 — Documentation

- This plan document (once copied to `docs/development/planning/`) records
  the phased implementation.
- If `CollapsibleSection` gains a subtitle, update the relevant
  `widget_catalog.md` note only if authorized; do not modify
  `configs_and_settings.md` without explicit approval.
- Do not update `implementation_plan.md` or `next_steps.md`.

---

## 5. Planned Tests and Verification

### 5.1 Unit tests

`tests/unit/ui/widgets/sections/test_collapsible_section.py` (extend):
- subtitle hidden by default;
- `set_subtitle()` shows/updates/hides correctly;
- expanded/collapsed and keyboard behavior unchanged.

`tests/unit/ui/dialogs/base/test_base_dialog.py` (extend):
- secondary/leading actions appear in expected order;
- accessible names and non-default behavior;
- existing cancel/primary/request behavior unchanged.

`tests/unit/ui/settings/test_navigation.py`:
- full §6 English tree renders expected groups/pages;
- selecting a page emits signal and updates active state;
- group expand/collapse toggles and accessible state;
- active item visibility in collapsed active group (per decision);
- search filters pages/sections, auto-expands matching groups, empty state,
  clear restores state;
- keyboard activation.

`tests/unit/ui/settings/test_configuration_view.py`:
- loads groups/catalog and selects default page;
- switching pages swaps content and emits `page_changed`;
- section cards are `CollapsibleSection` instances with titles/subtitles;
- first section expanded by default;
- no drag handle; no per-card overflow menu;
- splitter initial widths and minimum constraints.

`tests/unit/ui/dialogs/settings/test_settings_dialog.py`:
- modal Preferences Window title, modality, size constraints;
- embeds `ConfigurationView`;
- actions present; `Apply` and `Restore Defaults` disabled initially;
- `Cancel` rejects; `OK` accepts only with a valid placeholder request
  (or closes without changes per chosen request contract);
- `Esc` while search focused clears search first (host/search interaction
  test);
- `LanguageChange` retranslates host labels.

### 5.2 Focused checks to run

```powershell
uv run pytest tests/unit/ui/settings tests/unit/ui/dialogs/settings tests/unit/ui/dialogs/base/test_base_dialog.py tests/unit/ui/widgets/sections/test_collapsible_section.py
uv run ruff check src/cranioz/ui/settings src/cranioz/ui/dialogs/settings src/cranioz/ui/widgets/sections/collapsible_section.py src/cranioz/ui/dialogs/base/base_dialog.py src/cranioz/ui/theme/compiler.py tests/unit/ui/settings tests/unit/ui/dialogs/settings
uv run ruff format --check src/cranioz/ui/settings src/cranioz/ui/dialogs/settings
uv run mypy src
```

- Also run existing theme compiler tests to confirm DARK/LIGHT stylesheet
  generation remains valid.
- Full test suite only with explicit authorization.
- Manual visual inspection with `scripts/visual_settings_window.py` in both
  themes and at 100% / 150% scale where available.

### 5.3 Completion criteria for Part 1

- Settings modal opens (from script; or from menu if confirmed) with the
  full English navigation tree from §6.
- `Processing` page shows five `CollapsibleSection` cards with English
  titles/subtitles and first card expanded.
- Group expand/collapse, page selection, and basic search work with
  keyboard and mouse; `Esc` clears search first.
- Action bar matches the approved Preferences Window contract, with
  `Apply` and `Restore Defaults` disabled and documented as pending.
- DARK and LIGHT themes render using design tokens only.
- No persistence, settings keys, configuration values, or domain logic
  were introduced.
- Focused tests, Ruff, and mypy pass with actual results reported.

---

## 6. Out of Scope for Part 1 (Deferred Parts)

Part 2A (configuration base, infrastructure, and persistence) is
implemented and verified in §11. Part 2B (backend bootstrap, legacy
migration, consumer integration, editable UI, and host integration) is
implemented and verified in §§12–13. Part 3 has an initial verified
Right-Area implementation, with composition restoration and complete
Module/Extension discovery still deferred.

### Part 2B — Editable UI and host integration (implemented in §13)
- Use the existing `ConfigurationManager` (implemented in Part 2A, §11)
  and adapt it to UI transactions without bypassing its ports.
- Extend registered setting definitions beyond the five initial built-in
  definitions (`appearance.theme_mode` and `professional.ui.*`), adding
  IDs, owners, scopes, defaults, validation, application policies,
  `machine_local`, and `snapshot_on_create` metadata as needed.
- Derive navigation and section content from definitions/metadata instead
  of the static catalog.
- Reusable controls for setting types, validation feedback, pending
  changes, preview/revert, apply/commit, atomic dependent groups.
- Define and implement `Restore Defaults` scope (setting/panel/category/
  configuration scope) per §10.4.
- Search across labels/descriptions/keywords (and later values).
- Scope indicators, machine-local indicators, deferred/restart-required
  policy cues, dirty markers, error badges on collapsed sections.
- Connect `_on_settings_requested` to open the dialog and implement
  host request/transaction lifecycle.

### Part 3 — Workspace Settings Editor (initial implementation)
- Host `ConfigurationView` in a Right Area (`Area.Right`) using
  `editor.settings`.
- `Apply / Revert` host action bar, no `OK / Cancel`.
- Contextual Project/Study settings when contexts exist; no permanent
  Project/Study global nav categories.
- Dynamic Module and Extension settings discovery and availability states
  (active, inactive available, unavailable/incompatible) per §8.
- Security-sensitive settings/credentials handling per §12; AI privacy
  consent separate from provider configuration.
- Clinical reproducibility snapshots and audit records per §4.4.

Part 3 requires separate approval because it touches Editor routing,
Workspace composition, configuration persistence behavior, and application
lifecycle.

---

## 7. Decisions and Recommended Defaults

Part 1, Part 2A, and Part 2B were implemented using the relevant
recommended defaults below. The alternatives remain documented for future
review:

- Native OS window decoration.
- Section cards render editable setting fields in Part 2B instead of
  placeholders.
- `Settings` menu entry opens `SettingsDialog` through
  `MainWindow._on_settings_requested()` with injected manager/context.
- Action order: `Restore Defaults` on the left; `Apply`, `Cancel`, `OK`
  on the right.
- Collapsed active navigation group keeps the active page visible.
- `Restore Defaults` restores the current page's settings in their
  editable scopes after confirmation; non-`IMMEDIATE` restorations remain
  pending until commit.

1. **Window decoration**
   - Recommended: native OS title bar (existing `BaseDialog` default).
   - Alternative: frameless in-window header like the mockup; requires an
     additive title label in the shared dialog header and extra
     accessibility/resize verification.

2. **Processing page body in Part 1**
   - Recommended: placeholder body area with a neutral localized line
     ("Settings controls will appear here" / preview-only), clearly not
     editable.
   - Alternative: static visual examples of a few controls (not wired).

3. **Main menu entry**
   - Part 1 kept `Settings` unwired while controls were placeholders.
     Part 2B wires it to `SettingsDialog` once real controls and the
     transaction lifecycle are available (see §13).

4. **Action order**
   - Recommended: `Restore Defaults` on the left; right side
     `Apply`, `Cancel`, `OK` (OK primary and rightmost, consistent with
     `BaseDialog` cancel→primary convention).
   - Alternative: mockup order `OK`, `Cancel`, `Apply` (requires custom
     host action layout).

5. **Collapsed active navigation group**
   - Recommended: active group keeps its active page visible while
     collapsed (matches prototype frame 3).
   - Alternative: collapse hides all children; active page remains
     selected but hidden until expanded.

6. **`Restore Defaults` scope/behavior**
   - Part 1 kept only disabled button placement.
   - Part 2B implements explicit current-page restoration in each setting's
     editable scope after confirmation; non-`IMMEDIATE` restorations stay
     pending until applied (see §13).

---

## 8. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Shared `BaseDialog` changes regress existing dialogs | Keep changes additive; preserve existing method signatures/behavior; extend shell tests; run focused existing dialog tests. |
| Static presentation catalog is mistaken for configuration definitions | Keep it under `ui/settings/`, document as temporary presentation-only, avoid values/scopes/policies, no imports from config infrastructure; replace in the remaining Part 2B UI work. |
| Settings UI accesses persistence or invents keys prematurely | Explicitly forbid `QSettings`, JSON writes, and `KNOWN_KEYS` changes in Part 1; no persistence of expansion/splitter yet. |
| Navigation too narrow / text truncation with future translations | Splitter with minimum/preferred widths, elision where needed, English source first; revisit with chosen translations. |
| Search `Esc` conflicts with dialog cancel | Handle `Esc` in search field first (clear search) before dialog rejection; test both states. |
| Accordion hides errors/search results once real settings exist | Part 1 lays groundwork; remaining Part 2B work requires error badges, auto-expand on error/search matches, first-expanded default. |
| Visual drift from theme | All selectors/tokens in `ThemeCompiler`; verify DARK and LIGHT in visual script; no hardcoded colors. |
| Over-engineering presentation descriptors | Keep minimal frozen dataclasses and a plain catalog builder; introduce no service/controller abstraction beyond concrete needs. |

---

## 9. Documentation Impact

- New plan: `docs/development/planning/settings_dialog_implementation.md`
  (this document).
- Part 2B.1–2B.2 updated this plan and docstrings directly affected by the
  backend integration (theme service, Professional settings, preferences,
  and `AppPathResolver`).
- No changes were made to:
  - `docs/architecture/settings/configs_and_settings.md` (authoritative);
  - `docs/development/planning/implementation_plan.md`;
  - `docs/development/planning/next_steps.md`;
  - approved ADRs.
- `docs/architecture/widgets/widget_catalog.md`: optional minor update only
  if `CollapsibleSection` gains a subtitle API, subject to approval.
- No new documentation files beyond this plan unless requested.

---

## 10. Approval Gate

Part 1 was approved and implemented following the scope described in §§3–4,
the decisions in §7, and the additive changes to `BaseDialog` and
`CollapsibleSection`.

Part 2A (configuration base, infrastructure, and persistence) was
explicitly approved on 2026-12-25, implemented, and verified in §11.

Part 2B.1–2B.2 (backend configuration bootstrap, one-time legacy migration,
and `ThemeService`/`ProfessionalEditorSettings` integration) was explicitly
approved on 2026-12-25, implemented, and verified in §12.

The remaining Part 2B work (editable UI, definition-driven navigation and
controls, `Restore Defaults`, menu wiring, and host transaction lifecycle)
was explicitly approved on 2026-12-25, implemented, and verified in §13.

Part 3 (Workspace Settings Editor) was explicitly approved on 2026-12-25.
The initial Right-Area implementation was implemented and verified on
2026-12-26; composition restoration and complete discovery remain outside
the delivered scope.

---

## 11. Part 2A — Configuration Base, Infrastructure, and Persistence

**Status:** Implemented and verified (2026-12-25).
**Authoritative contract:** `docs/architecture/settings/configs_and_settings.md`;
Project persistence consistent with ADR-0009.
**Scope boundary:** backend only. No UI wiring and no changes to
`SettingsDialog`, `ConfigurationView`, the static presentation catalog,
`MainWindow`, `ThemeService`, `ProfessionalEditorSettings`,
`FilesystemSettingsService`, `settings.json`, or legacy `KNOWN_KEYS`.
No new dependencies and no edits to `implementation_plan.md`,
`next_steps.md`, approved ADRs, or architecture specifications.

### 11.1 Settled decisions

1. **Study scope** — `ConfigurationScope.STUDY` remains in models,
   resolution, and manager tests using an in-memory store. A filesystem
   Study store is deferred until an approved Study persistence layout
   exists; the filesystem provider reports `ConfigurationStoreUnavailable`
   for Study.
2. **Persistence format and locations** — one UTF-8 JSON document per
   owner with `owner_id`, `schema_version`, and `values`:
   - Application: `<settings_root>/application/<owner_id>.json`
   - Machine: `<settings_root>/machine/<owner_id>.json`
   - Project: `<project_dir>/configuration/<owner_id>.json`, resolved
     through an additive `ProjectPathResolver.configuration_dir` property.
3. **Legacy coexistence** — existing `settings.json` and its consumers
   remain unchanged in Part 2A. Legacy migration/integration was
   implemented in §12 and the editable UI in §13.
4. **Initial definitions** — the five existing keys are defined in
   `settings/preferences.py`: `appearance.theme_mode` (Machine,
   `machine_local=True`, `dark|light|system`, `PREVIEW`) and
   `professional.ui.*` (Application, `IMMEDIATE`).
5. **Deferred** — clinical reproducibility snapshots (`snapshot_on_create`
   field exists; capture on Project/Study creation deferred), audit
   records, secure credential storage, AI consent, and all UI changes.

### 11.2 Package layout

```text
src/cranioz/config/schema.py              # configuration model + validation (additive)
src/cranioz/config/migration.py           # configuration document migrator (additive)
src/cranioz/application/configuration/
├── __init__.py
├── context.py                            # ConfigurationContext
├── errors.py                             # ConfigurationError hierarchy
├── events.py                             # ConfigurationCommitted / CommittedChange
├── ports.py                              # ConfigurationDocument, store ports
├── registry.py                           # SettingDefinitionRegistry
└── manager.py                            # ConfigurationManager, PendingChange
src/cranioz/infrastructure/configuration/
├── __init__.py
├── filesystem_store.py                   # FilesystemConfigurationStore + provider
└── in_memory_store.py                    # InMemoryConfigurationStore
src/cranioz/settings/preferences.py       # Initial built-in definitions
src/cranioz/infrastructure/project/project_path_resolver.py  # additive property
```

### Block 2A.1 — Configuration model and validation

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/config/schema.py`.

- Add enums `ConfigurationScope` (`APPLICATION`, `MACHINE`, `PROJECT`,
  `STUDY`), `SettingOwnerType` (`CORE`, `MODULE`, `EXTENSION`),
  `ApplicationPolicy` (`PREVIEW`, `IMMEDIATE`, `DEFERRED`,
  `RESTART_REQUIRED`), and `SettingDataType` (`STRING`, `INTEGER`,
  `FLOAT`, `BOOLEAN`, `STRING_LIST`).
- Add immutable `SettingDefinition` with `id`, `owner_id`, `owner_type`,
  `data_type`, `default`, `allowed_scopes`, `validation`,
  `application_policy`, `machine_local`, `snapshot_on_create`,
  `metadata`, and `depends_on`.
- Enforce invariants at construction: valid ID/owner, non-empty scopes,
  valid typed default and custom validation, `machine_local=True` only
  with `MACHINE` exclusively, `MACHINE` requires `machine_local`, and no
  self/duplicate dependencies. Definition errors raise the typed
  `ConfigurationSchemaError` (under existing `ConfigError`).
- Expose `validate_setting_value(definition, value)` returning `None` or
  a reason; reject `bool` as integer/float and validate string-list items.
- Preserve existing `Config`, `AppConfig`, `PathsConfig`, `LoggingConfig`,
  and `build_config` behavior.

### Block 2A.2 — Configuration document migration

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/config/migration.py`.

- Keep `ConfigMigrator` unchanged in behavior.
- Add `ConfigurationDocumentMigrator` with deterministic, pure,
  owner-scoped migrations registered from an older to a newer schema
  version; apply sequential steps until the current version.
- Reject future schemas, missing migration paths, duplicate registrations,
  invalid version ranges, non-dict migration results, and migrations that
  change `owner_id` or fail to set the target `schema_version`.
- Never mutate the caller's document; failure preserves original data.
  Typed schema-layer errors are translated by the filesystem store.

### Block 2A.3 — Application configuration core

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/application/configuration/*`.

- `ConfigurationContext`: frozen, validated (`application_id` required;
  optional IDs non-empty when supplied; `study_id` requires `project_id`).
- `errors.py`: `ConfigurationError` hierarchy covering invalid context,
  unknown/duplicate settings, unsupported scope, validation, dependency
  errors, store errors (storage, document, migration, future schema,
  unavailable), and rollback failure.
- `ports.py`: frozen `ConfigurationDocument` (`owner_id`,
  `schema_version`, `values`), `ConfigurationStore` (`load`, `save`, and
  `delete` needed for rollback of newly created documents), and
  `ConfigurationStoreProvider.store(scope, context)`.
- `registry.py`: `SettingDefinitionRegistry` with registration, lookup,
  deterministic listing, duplicate/unknown typed errors.
- `events.py`: frozen `ConfigurationCommitted(context, changes)` and
  `CommittedChange(setting_id, scope, value, application_policy,
  restored_default)` published through `EventPublisher` only after
  successful persistence.
- `manager.py`: `ConfigurationManager`.

### Block 2A.4 — ConfigurationManager behavior

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/application/configuration/manager.py`.

- Public API: `register_definition`, `get_definition`,
  `list_definitions`, `get`, `resolve`, `set_value`, `pending_changes`,
  `discard_pending`, `commit`, `restore_defaults`.
- Resolution precedence: `Study → Project → Application → Schema Default`;
  machine-local definitions resolve only `MACHINE → Schema Default` and
  cannot be overridden by Project or Study. Missing contextual IDs skip
  unavailable scopes and never infer context; writes to `PROJECT`/`STUDY`
  require matching context. Persisted values are validated on resolution.
- Pending changes are keyed by explicit context and `(setting_id, scope)`.
  `PREVIEW` values/removals are reflected temporarily in resolution;
  `DEFERRED` and `RESTART_REQUIRED` remain unapplied until commit;
  `IMMEDIATE` validates, persists atomically, and publishes immediately.
- `commit(context)` validates all pending changes and dependency graph
  before writing, merges into owner documents preserving unknown values,
  rolls back on persistence failure (restoring previous docs or deleting
  newly created ones), clears pending and publishes only after success.
- `discard_pending(context)` drops drafts and reverts previews with no
  persistence or event.
- `restore_defaults(setting_ids, *, scope, context)` removes only the
  explicit scope's persisted override; restorations stay pending except
  `IMMEDIATE`, respect ownership/scopes/context, and publish committed
  events with `restored_default=True`.

### Block 2A.5 — Persistence infrastructure

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/infrastructure/configuration/*`,
`src/cranioz/infrastructure/project/project_path_resolver.py`.

- `FilesystemConfigurationStore`:
  - validates safe single-segment owner IDs;
  - loads missing file as `None`; rejects invalid JSON/structure,
    owner mismatch, future schema, and migration failures with typed
    errors without modifying the original file;
  - creates a versioned backup of the original before an older-schema
    migration; refuses overwrite after a load failure;
  - writes UTF-8 JSON (`owner_id`, `schema_version`, `values`) with
    2-space indentation, sorted keys, final newline, and atomic `.tmp` +
    replace; preserves unknown value keys; supports `delete` for rollback.
- `FilesystemConfigurationStoreProvider` caches stores and maps scopes to
  the approved locations; Project uses `ProjectPathResolver`; Study raises
  `ConfigurationStoreUnavailable`.
- `InMemoryConfigurationStore` for tests/composition (deep copies to avoid
  shared mutation).
- Add `ProjectPathResolver.configuration_dir` (`<project>/configuration`)
  and `CONFIGURATION_DIR_NAME`, without changing existing resolver paths
  or behavior.

### Block 2A.6 — Initial built-in definitions

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/settings/preferences.py`.

- Expose `builtin_setting_definitions()` with the five existing keys:
  - `appearance.theme_mode`: Core-owned, String, default `dark`, allowed
    `dark|light|system`, `MACHINE`, `machine_local=True`, `PREVIEW`.
  - `professional.ui.last_section`: Module-owned (`professional`), String,
    default `professional`, non-empty validation, `APPLICATION`, `IMMEDIATE`.
  - `professional.ui.navigation_order`, `collapsed_sections`,
    `visible_sections`: Module-owned, String list, default empty list,
    non-empty string items, `APPLICATION`, `IMMEDIATE`.
- Keep legacy `infrastructure/settings/*` untouched; tests assert the new
  IDs match existing `KNOWN_KEYS` without runtime coupling.

### Block 2A.7 — Focused tests and architecture boundaries

**Status:** Implemented (2026-12-25).
**Files:** new focused tests under `tests/unit/config`,
`tests/unit/application/configuration`, `tests/unit/infrastructure/configuration`,
`tests/unit/settings`, and `tests/architecture/test_configuration_boundaries.py`;
additive property test in `tests/unit/infrastructure/project/test_project_path_resolver.py`.

- Definition invariants, data types, custom validators, initial definitions.
- Migration sequencing, owner isolation, future-version rejection, failure
  preservation, immutability.
- Context/registry validation; resolution precedence, application default
  non-overwrite, machine-local isolation, scope/context enforcement.
- Pending/preview/immediate/deferred/restart policies, discard, validation
  and dependency failures, atomic multi-owner commits, rollback, events
  only after success, restore defaults at explicit scope.
- Filesystem store round-trip, exact format, atomic write, unknown values,
  corrupted/future/migration failure safe state, backup, path safety,
  delete; provider locations and Study unavailability; in-memory store.
- Architecture checks: config and settings have no higher-layer runtime
  imports; application configuration does not import infrastructure/UI/
  editors/modules/Qt; infrastructure configuration does not import UI/
  editors/modules.

### Block 2A.8 — Verification and completion criteria

**Status:** Verified (2026-12-25).
**Commands (to be executed and recorded with actual results):**

```powershell
uv run pytest tests/unit/config tests/unit/application/configuration tests/unit/infrastructure/configuration tests/unit/settings tests/unit/infrastructure/project/test_project_path_resolver.py tests/architecture/test_configuration_boundaries.py
uv run pytest tests/unit/infrastructure/settings/test_settings_service.py
uv run ruff check src/cranioz/config src/cranioz/application/configuration src/cranioz/infrastructure/configuration src/cranioz/settings src/cranioz/infrastructure/project/project_path_resolver.py tests/unit/config tests/unit/application/configuration tests/unit/infrastructure/configuration tests/unit/settings tests/architecture/test_configuration_boundaries.py
uv run ruff format --check <changed files>
uv run mypy src
```

Completion criteria:

- Backend is functional, isolated, and covered by focused tests.
- No legacy settings persistence, consumers, UI, dependencies, or approved
  architecture documents were modified.
- Ruff check/format and mypy pass; actual test and check results are
  recorded in this section.

### Verification results (2026-12-25)

- Focused test command from above — `239 passed`.
- `uv run pytest tests/unit/infrastructure/settings/test_settings_service.py`
  — `27 passed` (legacy behavior preserved).
- `uv run ruff check` on changed source and test paths — all checks passed.
- `uv run ruff format --check` on changed source and test paths — 30 files
  already formatted.
- `uv run mypy` on changed modules (17 source files) — success, no issues.
- `uv run mypy src` — 4 errors in 3 unrelated, unmodified files
  (`domain/scene/domain_object_store.py`,
  `infrastructure/material/filesystem_persistence.py`,
  `editors/builtin/object_properties/composer.py`); these are outside Part
  2A scope and left untouched.

---

## 12. Part 2B.1–2B.2 — Backend Bootstrap, Legacy Migration, and Consumer Integration

**Status:** Implemented and verified (2026-12-25).
**Authoritative contract:** `docs/architecture/settings/configs_and_settings.md`;
legacy file safety consistent with the existing `SettingsMigrator`.
**Scope boundary:** backend bootstrap, one-time legacy migration, and
migration of `ThemeService` and `ProfessionalEditorSettings` to the
configuration subsystem. No editable Settings UI, no `SettingsDialog` or
`ConfigurationView` wiring, no static catalog replacement, no `MainWindow`
menu wiring, no `Restore Defaults` behavior, no Project/Study configuration,
and no removal of the legacy `infrastructure/settings/` classes. No new
dependencies and no edits to approved ADRs, architecture specifications,
`implementation_plan.md`, or `next_steps.md`.

### 12.1 Settled decisions

1. **Production bootstrap** — startup builds
   `FilesystemConfigurationStoreProvider` from the application settings and
   projects roots, creates `ConfigurationManager` with the publisher from
   `EventBusAdapter`, registers all `builtin_setting_definitions()`, and
   creates `ConfigurationContext(application_id="cranioz")`.
2. **Startup order and failure isolation** — configuration is built after
   paths and before consumer construction. Legacy migration runs once
   before `ProfessionalEditorSettings`, `ThemeService`, and the UI are
   created. Migration failures log without blocking startup.
3. **Legacy migration policy** — only registered settings with a single
   `MACHINE` or `APPLICATION` scope are migrated. Destination wins; already
   persisted values are skipped. Invalid legacy values are logged and
   skipped while remaining values migrate. Malformed JSON, invalid/future
   schema versions, migration failures, corrupted destination documents,
   pending-changes conflicts, and storage/commit failures leave the legacy
   file untouched. Aborted migrations discard pending preview values.
   After successful migration the legacy file is renamed to a unique backup
   (`settings.json.migrated`, `.migrated.1`, `.migrated.2`, …). Migration is
   idempotent, and logs omit persisted values.
4. **`ThemeService` integration** — the service receives
   `configuration_manager` and `configuration_context` and resolves
   `appearance.theme_mode` through the manager. A missing persisted value
   (`source_scope is None`) uses `default_mode`; invalid persisted values and
   store/resolution errors log a warning and fall back to `default_mode`.
   `set_mode()` remains runtime-only; the caller owns persistence.
5. **`ProfessionalEditorSettings` integration** — the settings object
   receives `configuration_manager` and `configuration_context`. Reads use
   `ConfigurationManager.get` and fall back to defaults with a warning on
   configuration/store errors. Writes use
   `set_value(..., ConfigurationScope.APPLICATION)`; store/rollback errors
   are logged without crashing the editor interaction. Empty section IDs
   remain rejected locally with `ValueError`.
6. **Editor extra contract** — `PROFESSIONAL_SETTINGS_EXTRA` carries a
   ready `ProfessionalEditorSettings` instance built at startup.
   `ProfessionalEditor` validates the type and logs a warning for invalid
   extras instead of wrapping arbitrary objects.
7. **Reusable in-memory provider** — `InMemoryConfigurationStoreProvider`
   caches scope/context-keyed stores for tests and scripts. The test suite
   and migrated debug scripts use it instead of a custom settings service.

### 12.2 Package layout

```text
src/cranioz/__main__.py                         # bootstrap, migration call, injection
src/cranioz/infrastructure/settings/legacy_migration.py
src/cranioz/infrastructure/configuration/
├── in_memory_store.py                          # InMemoryConfigurationStoreProvider (additive)
└── __init__.py                                 # export
src/cranioz/infrastructure/app/app_path_resolver.py  # docstring clarification
src/cranioz/settings/preferences.py             # docstring clarification
src/cranioz/ui/theme/service.py                 # manager/context integration
src/cranioz/editors/builtin/professional/
├── settings.py                                 # manager/context integration
└── editor.py                                   # validated settings extra
tests/conftest.py                               # manager/theme/context factories
```

### Block 2B.1 — Configuration bootstrap and consumer integration

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/__main__.py`, `src/cranioz/ui/theme/service.py`,
`src/cranioz/editors/builtin/professional/settings.py`,
`src/cranioz/editors/builtin/professional/editor.py`.

- `_build_configuration_subsystem()` creates the filesystem provider,
  `ConfigurationManager`, registers `builtin_setting_definitions()`, and
  returns the manager plus `ConfigurationContext(application_id="cranioz")`.
- `_migrate_legacy_user_settings()` invokes `migrate_legacy_settings()` for
  `AppPathResolver.user_settings_path()` and logs failures without blocking
  startup.
- Production startup no longer instantiates `FilesystemSettingsService` or
  passes `SettingsService` into `ThemeService`.
- `ThemeService` accepts keyword-only `configuration_manager` and
  `configuration_context` parameters and keeps the persisted-resolution and
  fallback behavior described in §12.1.
- `ProfessionalEditorSettings` accepts keyword-only manager/context
  parameters, preserves its existing typed accessor API, and surfaces
  persistence failures via warnings.
- `_build_theme_service()` and startup inject the same manager/context into
  `ThemeService` and the `ProfessionalEditorSettings` instance placed in
  `editor_context_extras`.

### Block 2B.2 — Legacy settings migration

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/infrastructure/settings/legacy_migration.py`.

- Public entry point: `migrate_legacy_settings(*, legacy_path, manager,
  context, migrator=None) -> bool`.
- Uses `SettingsMigrator` to upgrade older legacy schema versions before
  looking up registered dotted setting IDs (`appearance.theme_mode`,
  `professional.ui.*`).
- Respects `MACHINE`/`APPLICATION` scopes and preserves destination values.
- Validates each migrated value through `ConfigurationManager.set_value`;
  invalid values are logged and skipped without aborting the rest.
- Commits only pending changes; on failure, discards pending values and
  leaves the legacy file untouched.
- Renames the legacy file only after successful commit to the next unused
  backup name.

### Block 2B.3 — Tests, scripts, and boundaries

**Status:** Implemented (2026-12-25).
**Files:** `tests/conftest.py`, updated icon/theme/Professional/workspace
tests, new `tests/unit/infrastructure/settings/test_legacy_migration.py`,
`tests/unit/ui/editors/professional/test_settings.py`,
`tests/unit/ui/test_configuration_bootstrap.py`, and updated `scripts/`.

- `tests/conftest.py` provides `make_configuration_manager` and
  `make_theme_service` plus an in-memory provider for focused tests.
- Migration tests cover destination-wins, invalid-value skipping, malformed
  JSON, future/invalid schema versions, migration/storage/commit failures,
  pending-change conflicts, and unique backups with idempotent retry.
- Bootstrap tests cover provider construction and built-in definition
  registration, migration-before-consumer ordering, and failure isolation
  when migration raises unexpectedly.
- `ProfessionalEditorSettings` tests cover read fallbacks, immediate
  `APPLICATION`-scope persistence, definition validation, store/rollback
  logging, and empty-section rejection.
- Theme, icon, Professional Editor, and workspace tests were updated to the
  new manager/context API.
- `scripts/visual_settings_window.py` and debug scripts now construct the
  manager with `InMemoryConfigurationStoreProvider`; the Professional debug
  script injects a `ProfessionalEditorSettings` instance into editor
  extras.
- Architecture boundary tests continue to pass.

### Block 2B.4 — Verification and completion criteria

**Status:** Verified (2026-12-25).
**Commands (executed and recorded with actual results):**

```powershell
uv run pytest tests/unit/infrastructure/settings tests/unit/infrastructure/configuration tests/unit/infrastructure/app/test_app_path_resolver.py tests/unit/application/configuration tests/unit/ui/theme tests/unit/ui/icons tests/unit/ui/editors/professional tests/integration/ui/editors/test_professional_editor_workspace.py tests/unit/ui/test_configuration_bootstrap.py tests/architecture -q
uv run ruff check <changed src and tests files>
uv run ruff format --check <changed src and tests files>
uv run ruff check <changed scripts>
uv run ruff format --check <changed scripts>
uv run mypy src
python -m py_compile <changed scripts>
```

Completion criteria:

- Startup builds and registers the configuration subsystem before consumers
  and runs legacy migration before constructing them.
- Legacy `settings.json` migrates once with destination-wins safety and
  preserves the file on any failure.
- `ThemeService` and `ProfessionalEditorSettings` use the
  `ConfigurationManager` directly with the required fallback/logging
  behavior.
- Tests, Ruff, and mypy results are recorded; no new mypy errors are
  introduced.
- No UI wiring, editable controls, legacy class removal, dependency
  changes, or authoritative documentation edits occurred.

### Verification results (2026-12-25)

- Focused test command — `531 passed in 9.50s`.
- `uv run ruff check` on the 20 changed `src/` and `tests/` files — all
  checks passed.
- `uv run ruff format --check` on those files — 20 files already formatted.
- `python -m py_compile` on the 11 modified scripts — success.
- `uv run ruff check .` and script-level checks report pre-existing lint
  findings in debug scripts (unused imports, `assert`, `E402`, import
  ordering/formatting, and long functions; 128 findings across the modified
  debug scripts). Two debug scripts would be reformatted by Ruff. These
  findings predate this part and were left untouched to avoid unrelated
  scope expansion; the migrated lines themselves follow project style.
- `uv run mypy src` — 4 errors in 3 unmodified files
  (`domain/scene/domain_object_store.py`,
  `infrastructure/material/filesystem_persistence.py`,
  `editors/builtin/object_properties/composer.py`); these are the known
  pre-existing baseline outside Part 2B scope. No new mypy errors appeared
  in Part 2B files.
- Full test suite and manual GUI script execution were not run (full suite
  requires separate authorization; scripts were syntax-checked only).
- Committed as `6b27cea`; commit subject:
  `feat: bootstrap user configuration and migrate legacy settings`.

---

## 13. Part 2B — Editable UI and Host Integration

**Status:** Implemented and verified (2026-12-25).
**Authoritative contract:** `docs/architecture/settings/configs_and_settings.md`
(§2.4, §4, §6–§10, §13–§14).
**Scope boundary:** editable Settings UI, definition-derived presentation
catalog, reusable controls, search/state indicators, host transaction
lifecycle, `Restore Defaults`, menu wiring, translation keys, and semantic
theme selectors. Part 3 (Workspace Settings Editor) and backend semantics
were not changed. No new dependencies and no edits to
`implementation_plan.md`, `next_steps.md`, approved ADRs, or architecture
specifications.

### 13.1 Settled decisions

1. **Definition-derived catalog** — `build_settings_catalog()` derives
   groups, pages, sections, and items from definitions registered in
   `ConfigurationManager`. Presentation hints live only in
   `SettingDefinition.metadata["ui"]` (titles, descriptions, keywords,
   ordering, choices, numeric bounds); no configuration values, scopes,
   validation, or persistence live in descriptors. Definitions without UI
   metadata fall back deterministically by owner type. Only definitions
   editable in the supplied `ConfigurationContext` are shown.
2. **Editable scope selection** — `editable_scope(definition, context)`
   selects `MACHINE` for machine-local settings and otherwise the most
   specific context-supported scope (`STUDY → PROJECT → APPLICATION`).
   Definitions with no editable scope in the current context are omitted.
3. **Manager-owned state** — `ConfigurationView` reads definitions, values,
   pending changes, and validation errors from `ConfigurationManager`; edits
   call `set_value()` with the editable scope and context. The view never
   accesses persistence, re-implements resolution, or validates values
   itself.
4. **Pending, preview, and dirty presentation** — pending drafts are shown
   from `pending_changes(context)`; `PREVIEW` values reflect immediately in
   resolution, `IMMEDIATE` edits persist through the manager, and
   `DEFERRED`/`RESTART_REQUIRED` drafts remain visibly pending until commit.
   Invalid edits show the manager's validation reason, mark the field dirty,
   block `Apply`/`OK`, and auto-expand their section.
5. **Indicators and search** — each field shows scope, machine-local,
   policy, dirty, and error indicators. Sections show status badges
   (`invalid`/`modified`) and auto-expand on errors or search matches.
   Navigation marks pages with pending/error state and searches pages,
   sections, item titles/descriptions/keywords, and setting IDs.
6. **Host lifecycle** — `SettingsDialog` owns `OK` (commit + accept),
   `Apply` (commit without closing), `Cancel`/`reject` (discard pending and
   revert previews), and `Restore Defaults`. Commit failures keep the dialog
   open and show a warning. The dialog requires injected manager/context; the
   shared view stays host-agnostic.
7. **Restore Defaults scope** — restores the current page's settings in each
   setting's editable persistence scope after an explicit `Yes/No`
   confirmation. Non-`IMMEDIATE` restorations remain pending until apply;
   `IMMEDIATE` restorations persist through the manager.
8. **MainWindow integration** — `MainWindow` accepts optional
   `configuration_manager` and `configuration_context`, and
   `_on_settings_requested()` opens the modal `SettingsDialog` when both are
   available. Production bootstrap injects them; tests can omit them.
   `scripts/visual_settings_window.py` passes the same manager/context.
9. **Theme and i18n** — new controls/badges use semantic tokens via
   `ThemeCompiler` only; no per-widget `setStyleSheet()` or hardcoded colors.
   New English source keys were added to `translations/en/settings.json`.

### 13.2 Package layout

```text
src/cranioz/ui/settings/
├── __init__.py                 # exports catalog, descriptors, controls, view
├── descriptors.py              # frozen presentation descriptors
├── catalog.py                  # definition-derived catalog + editable_scope
├── controls.py                 # reusable editors, SettingField, labels
├── navigation.py               # search (incl. items/keywords) + state marks
└── configuration_view.py       # manager-integrated shared view
src/cranioz/ui/dialogs/settings/preferences_dialog.py
                                # host transaction lifecycle + restore defaults
src/cranioz/ui/widgets/sections/collapsible_section.py
                                # additive status badge API
src/cranioz/ui/theme/compiler.py
                                # semantic selectors for fields/badges/status
src/cranioz/translations/en/settings.json
                                # badges, controls, choices, messages
src/cranioz/ui/main_window.py   # optional manager/context + dialog wiring
src/cranioz/__main__.py         # injects manager/context into MainWindow
scripts/visual_settings_window.py
                                # updated dialog construction
```

### Block 2B.5 — Controls, catalog, and shared view

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/ui/settings/controls.py`,
`src/cranioz/ui/settings/catalog.py`,
`src/cranioz/ui/settings/configuration_view.py`,
`src/cranioz/ui/settings/navigation.py`,
`src/cranioz/settings/preferences.py`.

- `SettingField` and typed editors (`StringSettingEditor`,
  `IntegerSettingEditor`, `FloatSettingEditor`, `BooleanSettingEditor`,
  `StringListSettingEditor`) map `SettingDataType` and `metadata["ui"]`
  hints to standard Qt controls, with scope/policy/dirty/error indicators.
- `ConfigurationView` renders `SettingField` per item, applies edits through
  `ConfigurationManager.set_value()`, reflects pending/preview/dirty/error
  state, toggles navigation indicators, and re-applies values on refresh,
  commit, discard, retranslate, and page changes.
- `SettingsNavigation` searches items/keywords and marks page error/pending
  state; `search_changed` allows the view to auto-expand matching sections.
- `CollapsibleSection` gained an additive `set_status(text, severity)` badge.

### Block 2B.6 — Host lifecycle, wiring, and theme

**Status:** Implemented (2026-12-25).
**Files:** `src/cranioz/ui/dialogs/settings/preferences_dialog.py`,
`src/cranioz/ui/main_window.py`, `src/cranioz/__main__.py`,
`src/cranioz/ui/theme/compiler.py`,
`src/cranioz/translations/en/settings.json`,
`scripts/visual_settings_window.py`.

- `SettingsDialog` requires `configuration_manager` and
  `configuration_context`, builds the catalog through the view, and
  implements `Apply`/`OK`/`Cancel`/`Restore Defaults` with manager commits,
  discards, confirmation, validation gating, and failure warnings.
- `MainWindow` accepts optional configuration manager/context and opens
  `SettingsDialog` from `_on_settings_requested()`; production startup
  passes the objects from `_build_configuration_subsystem()`.
- Theme selectors and English translation keys cover fields, badges, status
  badges, navigation states, restore confirmation, and error messages.

### Block 2B.7 — Tests and verification

**Status:** Verified (2026-12-25).

**Files:** new `tests/unit/ui/settings/test_catalog.py`,
`tests/unit/ui/settings/test_controls.py`; updated
`tests/unit/ui/settings/test_navigation.py`,
`tests/unit/ui/settings/test_configuration_view.py`,
`tests/unit/ui/dialogs/settings/test_settings_dialog.py`,
`tests/unit/ui/widgets/sections/test_collapsible_section.py`, and
`tests/integration/ui/test_main_window.py`.

**Focused test command executed:**

```powershell
uv run pytest tests/unit/ui/settings tests/unit/ui/dialogs/settings tests/unit/ui/dialogs/base/test_base_dialog.py tests/unit/ui/widgets/sections/test_collapsible_section.py tests/unit/settings tests/unit/ui/test_configuration_bootstrap.py tests/unit/ui/theme tests/integration/ui/test_main_window.py tests/architecture -q
```

**Actual results:**

- Focused tests — `324 passed in 57.99s`.
- `uv run ruff check` on the changed source/test paths — all checks passed.
- `uv run ruff check .` — 8 pre-existing findings in unrelated files
  (`domain/scene/domain_object_store.py`,
  `ui/workspace/areas/editor_stack.py`,
  `tests/integration/importing/test_mesh_pipeline.py`,
  `tests/unit/ui/editors/object_list/test_object_list_context_import.py`);
  left untouched as outside scope.
- `uv run ruff format --check` on the changed source/test paths (excluding
  `src/cranioz/ui/theme/compiler.py`) — `20 files already formatted`.
  `compiler.py` also fails format check at `HEAD`; the inserted selectors
  follow the surrounding style and were left with the rest of the file.
- `uv run mypy src` — 4 pre-existing errors in 3 unmodified files
  (`domain/scene/domain_object_store.py`,
  `infrastructure/material/filesystem_persistence.py`,
  `editors/builtin/object_properties/composer.py`); no new errors in Part
  2B files.
- `python -m py_compile scripts/visual_settings_window.py` — success.
- Full test suite and manual GUI execution were not run (full suite requires
  separate authorization; the visual script was syntax-checked only).
- Committed as `f45024d`; commit subject:
  `feat(settings): implement editable configuration UI and host integration`.

---

## 14. Detailed Part 3 — Workspace Settings Editor

**Status:** Initial implementation verified (2026-12-26). The Settings
Editor is hosted in `Area.Right`; full composition restoration and
complete Module/Extension discovery remain follow-up work.

**Authoritative contract:**
`docs/architecture/settings/configs_and_settings.md` (§3, §4, §7.2–§7.3,
§8–§10, §13–§14), `docs/architecture/editors/editors.md`,
`docs/architecture/workspace/workspace.md`, and
`docs/architecture/modules/modules.md`.

**Objective:**

Add an embedded `SettingsEditor` to the Workspace. It must reuse
`ConfigurationView` and `ConfigurationManager` without duplicating settings
logic or moving host responsibilities into the shared view.

### 14.1 Scope and out of scope

Part 3 may include:

- a system Editor registered under a stable ID, recommended:
  `editor.settings`, registered with `Placement.RIGHT` compatibility;
- a Right-Area `ModuleUISpec` containing a Central Placeholder and the
  Settings Editor;
- a `SettingsEditor` that materializes `ConfigurationView`;
- embedded `Apply` and `Revert` actions owned by the Workspace Editor host;
- Project and active Study context propagation;
- contextual Project and Study navigation provided only when those contexts
  exist;
- dynamic discovery of registered Module and Extension setting definitions;
- availability states for Module and Extension settings;
- lifecycle integration for Editor insertion, activation, deactivation,
  removal, and disposal;
- return to and preservation of the active clinical Module composition;
- focused unit, integration, and architecture tests.

Part 3 must not include:

- credentials or secrets editing;
- plugin loading or plugin security;
- a clinical reproducibility snapshot implementation;
- audit persistence;
- dynamic security-sensitive settings;
- changes to configuration backend semantics;
- an implementation of a Study domain/application subsystem if it does not
  already exist;
- permanent Project or Study navigation categories when no context exists;
- changes to `implementation_plan.md`, `next_steps.md`, approved ADRs,
  or the configuration architecture specification.

### 14.2 Requirements already established

- The Workspace exists only when a Project is open.
- `ConfigurationView` is already host-independent and definition-derived.
- `ConfigurationManager` owns resolution, validation, pending changes,
  preview, commit, discard, and restore semantics.
- `ConfigurationContext` requires explicit identifiers and validates
  `study_id` against `project_id`.
- The Editor contract is the canonical integration point for a functional
  experience hosted inside an Area.
- Module and Extension settings are discoverable dynamically from setting
  definitions; their availability does not require them to be active.
- The Settings Editor must support Project settings and Study settings only
  through real, explicit contexts.

### 14.3 Known implementation gaps

Before implementation, the code must resolve these existing gaps:

1. No active `StudyContext` or Study identifier service is currently exposed
   through the Workspace and `EditorContext`.
2. The `ModuleRegistry` is initialized during application bootstrap, but
   `MainWindow` does not currently receive or expose it for UI discovery.
3. `editor.settings` is now registered and implemented as a Right-Area-only
   system Editor.
4. The Extras action currently opens the modal `SettingsDialog`, including
   while the Workspace is active. Part 3 must replace or route this action
   according to the active application context.

These gaps are implementation prerequisites. They must not be filled with
ad-hoc global state or inferred context.

### 14.4 Recommended host model

Use the existing Editor and Area architecture rather than create a parallel
settings panel:

1. Register `SettingsEditor` in `EditorRegistry`.
2. Add `editor.settings` to `EditorCatalog` metadata and compatibility
   data.
3. Materialize the Editor in an explicit Workspace Area/Editor Layout
   operation.
4. Give `SettingsEditor` a construction contract that receives:
   - `icon_provider`;
   - `configuration_manager`;
   - `configuration_context`;
   - `translation_service` when required by the Editor lifecycle.
5. Keep `ConfigurationView` unchanged in host ownership: it continues to
   expose navigation, search, rendering, pending state, and field operations.

The implemented navigation is a dedicated Settings `ModuleUISpec` whose
Central Area contains a Placeholder and whose Right Area hosts
`ConfigurationView`. The Editor is compatible only with `Placement.RIGHT`.
Opening Settings shows the Right Area. Switching back and restoring the
previous Module composition remains a follow-up requirement.

The plan does not require an architectural change to `ModuleUISpec`.
The implementation may use the existing `AreaEditorController` to insert
and activate a system Editor, provided it is reconciled with the active
Area Layout and does not break the active Module contract.

### 14.5 Context construction

Create the Workspace Settings Editor context from explicit application
data:

- `application_id` from the existing application configuration identity;
- `project_id` from `ProjectContext.project_id`;
- `study_id` only when a real Study context/identifier becomes available;
- `module_id` from the definition owner or a selected module context;
- `extension_id` from the definition owner or a selected extension context.

The context must be immutable and recreated after a Project or Study context
changes. The Settings Editor must not infer context from `ProjectManager`,
global singletons, selected scene objects, or widgets.

Project settings remain available whenever the Workspace is open. Study
settings remain absent until `study_id` is available. Clinical object
selection must not be a prerequisite for opening or using the editor.

### 14.6 Host transaction lifecycle

`SettingsEditor` owns only the embedded host lifecycle:

- **Apply** commits pending changes through `ConfigurationManager.commit()`
  without closing or detaching the Editor;
- **Revert** discards pending changes and reverts preview values;
- commit/revert failures show the existing warning pattern and preserve
  pending state;
- validation blocks Apply; Revert remains available to discard invalid
  pending edits;
- Apply remains disabled while validation errors exist;
- switching or closing the Editor must discard preview/pending state with
  no silent persistence.

The exact warning and confirmation components must reuse existing Qt/i18n
patterns. `SettingsEditor` must not persist directly or reimplement
validation.

### 14.7 ConfigurationView additions

The existing `ConfigurationView` should remain reused. Part 3 may add only
bounded presentation support where needed:

- contextual page generation for Project and Study scopes;
- no permanent Project or Study navigation nodes outside a real context;
- owner labels for Core, Module, and Extension definitions;
- active, inactive available, unavailable, and incompatible states;
- module/extension availability metadata resolved from the configuration
  catalog and module lifecycle;
- section and page indicators for owner-specific pending and error states;
- refresh behavior after context, module, or definition changes;
- a clear host-neutral action contract for Apply/Revert state.

The view must continue to obtain values and definitions from
`ConfigurationManager`; it must not access configuration stores.

### 14.8 Dynamic Module and Extension discovery

Module and Extension settings should be discovered from registered
definitions and owner metadata, not hardcoded IDs.

For each owner, the catalog must distinguish:

| State | Meaning |
|---|---|
| Active | Owner and definitions are loaded and available |
| Inactive available | Definitions remain discoverable; owner is not active |
| Unavailable | No compatible implementation or required resource is available |
| Incompatible | Owner exists, but version/dependencies prevent activation |

The UI may show unavailable definitions without allowing edits unless the
setting's editable scope and context support it. Module and Extension
ownership must not be confused with configuration scope.

Discovery requires a stable application-facing service or registry contract.
Part 3 must not pass the concrete ModuleRegistry indiscriminately through
EditorContext; it may inject a narrow catalog/availability interface.

### 14.9 Restore Defaults

Retain the current Part 2B behavior and adapt it to the embedded host:

- restore the current page only;
- use each setting's editable scope;
- require explicit confirmation;
- keep non-`IMMEDIATE` restorations pending until Apply;
- persist `IMMEDIATE` restorations only through `ConfigurationManager`;
- disable Restore Defaults if the page has no editable settings;
- show commit/restore failures in the existing host warning pattern.

### 14.10 Workspace lifecycle

The implementation must cover:

- opening Settings Editor from Extras/Home actions while a Project is open;
- opening Preferences Window while no Project is open;
- context recreation when Project opens or closes;
- preservation of the previous Workspace Module/Area composition;
- deterministic restoration of the previous active Editor;
- disposal of the Settings Editor and its preview state;
- language changes through `LanguageChange/retranslate_ui`;
- theme changes using the existing semantic theme service and no hardcoded
  colors.

MainWindow routing is responsible for selecting the host:

- no Project: `SettingsDialog` (existing Preferences host);
- open Project: `SettingsEditor` in `Area.Right` (Workspace host).

This routing must not change until Part 3 is implemented and verified.

### 14.11 Package layout

Recommended additions:

```text
src/cranioz/editors/builtin/settings/
├── __init__.py
├── editor.py
└── constants.py

src/cranioz/ui/settings/
└── existing ConfigurationView and controls (additive changes only)

src/cranioz/ui/workspace/
└── settings host routing/adaptation if required

tests/unit/editors/builtin/settings/
tests/unit/ui/settings/
tests/unit/ui/workspace/
tests/integration/ui/
tests/architecture/
```

The exact package layout remains subject to implementation review and must
reuse existing Editor conventions.

### 14.12 Implementation blocks

#### Block 3.1 — Editor shell and registration

- add stable `SETTINGS_EDITOR_ID`;
- implement `SettingsEditor(Editor)` and Qt content lifecycle;
- register the Editor in bootstrap and `EditorRegistry`;
- add Editor catalog metadata with `Placement.RIGHT` compatibility;
- add constructor fixtures and unit tests.

#### Block 3.2 — Embedded host lifecycle

- add embedded Apply/Revert/Restore action bar;
- connect the actions to `ConfigurationManager.commit()` and
  `discard_pending_changes()`;
- validate and gate Apply;
- translate source text through existing catalogs;
- apply semantic theme selectors.

#### Block 3.3 — Project and context integration

- construct `ConfigurationContext` from application and Project identity;
- add context propagation to Editor initialization;
- refresh the view on context changes;
- ensure no context inference or accidental cross-Project access.

#### Block 3.4 — Workspace open/close routing

- route Extras/settings requests to the embedded Editor only when a Project
  is open;
- open the Right-Area Settings Editor and show `Placement.RIGHT`;
- restore the previous Workspace composition as follow-up lifecycle work;
- retain modal Preferences behavior outside the Workspace;
- add MainWindow integration tests.

#### Block 3.5 — Study context

- add Study context integration only if an approved, implemented Study
  context service exists;
- otherwise defer Study navigation and tests as explicitly unavailable;
- do not fabricate Study identifiers or persistence behavior.

#### Block 3.6 — Module and Extension discovery

- expose a narrow availability/discovery contract;
- adapt the existing settings catalog to owner and availability metadata;
- cover active, inactive, unavailable, and incompatible states;
- prevent edits outside the definition and context-supported scopes.

#### Block 3.7 — Verification and documentation

- run focused Part 3 tests;
- run relevant Ruff and mypy checks;
- run only the visual script when explicitly relevant;
- do not run the full suite or GUI manually without separate approval;
- update this plan and directly affected technical documentation only;
- do not update `implementation_plan.md` or `next_steps.md`.

### 14.13 Planned tests

Add focused unit and integration coverage for:

- Settings Editor registration and content lifecycle;
- Apply commits pending changes without closing;
- Revert discards pending and preview changes;
- commit and restore failures keep the host usable;
- Project context exposes Project settings;
- Study settings appear only with an explicit Study context;
- no Project/Study context leaks across context changes;
- Preferences routing remains modal outside the Workspace;
- Workspace routing opens the embedded host when a Project is open;
- previous Workspace Module composition is restored;
- inactive available Module settings remain discoverable;
- unavailable/incompatible owners cannot be edited;
- invalid settings gate Apply;
- retranslation and theme refresh behavior;
- host disposal discards pending state.

Use existing Qt fixtures and `InMemoryConfigurationStoreProvider` for
deterministic tests.

### 14.14 Acceptance criteria

The verified initial Part 3 scope is complete when:

- a Project-open Workspace exposes a real Settings Editor;
- no Project context opens the existing Preferences Window;
- the Editor reuses `ConfigurationView` and
  `ConfigurationManager`;
- Apply and Revert behave according to the embedded host contract;
- Project and any real Study context are explicit;
- no cross-Project or cross-Study leak occurs;
- focused tests pass;
- relevant source/test files pass Ruff;
- no new mypy errors are introduced;
- direct documentation is consistent with implementation.

The full Part 3 scope remains incomplete until:

- the previous Workspace Module composition is preserved and restored
  deterministically;
- dynamic Module/Extension definition discovery covers active, inactive,
  unavailable, and incompatible states;
- Study navigation is enabled only through an implemented Study context
  service.

### 14.15 Initial verification results

Verified on 2026-12-26:

- 44 focused Settings Editor and MainWindow tests passed;
- 69 broader focused Settings/MainWindow tests passed before the final
  Right-Area adjustment;
- Ruff passed for the changed Settings and Workspace paths;
- mypy passed for the changed Editor metadata, Workspace spec, and
  MainWindow modules.

### 14.16 Verification commands

After implementation approval, execute the smallest relevant command set,
for example:

```powershell
uv run pytest tests/unit/editors/builtin/settings tests/unit/ui/settings tests/unit/ui/workspace tests/unit/ui/dialogs/settings tests/integration/ui/test_main_window.py tests/architecture -q
uv run ruff check <changed source and test paths>
uv run ruff format --check <changed source and test paths>
uv run mypy src
python -m py_compile scripts/visual_settings_window.py
```

The visual script is optional and requires manual GUI verification only
through an explicit follow-up authorization.
