# Settings Dialog — Implementation Plan

**Document type:** Development plan
**Status:** Part 1 and Part 2A implemented and verified (2026-12-25); Parts 2B–3 pending approval.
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
> parts; Part 1 and Part 2A (backend) are implemented (see §11), and
> remaining parts require separate approval.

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
Part 1 and Part 2A were implemented. Historical pre-implementation
constraints remain in §3–§5 where they define Part 1 scope.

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
  and Project scopes (Study unavailable), and
  `InMemoryConfigurationStore`.
- `src/cranioz/settings/preferences.py` defines the five initial built-in
  setting definitions matching legacy `KNOWN_KEYS`:
  `appearance.theme_mode` and `professional.ui.*`.
- `src/cranioz/infrastructure/settings/` remains unchanged and active for
  the legacy flat `settings.json` document. Legacy migration/integration
  into the new configuration subsystem is deferred to Part 2B.
- Real definitions, validation, transactions, and owner-scoped persistence
  are available in the backend, but the Settings UI is not yet connected
  to them.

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
  (`SettingsDialog`). The catalog is presentation-only and
  `ConfigurationView` has no configuration-backend wiring yet.
- The workspace and homepage `settings_requested` signals still route to
  `MainWindow._on_settings_requested()`, which shows a future-feature
  placeholder ("piece 7.6d (Settings)"); the dialog is not wired into
  `MainWindow` yet.
- Translation uses `tr(key, source_text)` with English catalogs in
  `src/cranioz/translations/en/` and fallback to the supplied English
  `source_text`; Part 1 added `translations/en/settings.json`.
- `scripts/` contains `visual_object_list_tags.py` and Part 1's
  `visual_settings_window.py`.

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
  application policies, or ownership; those belong to configuration
  definitions (Part 2B+).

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
  placeholder request type until Part 2B defines real changes; the dialog
  must not mutate any configuration state in Part 1.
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
  Part 2B.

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
implemented and verified in §11. The remaining deferred work for Part 2B
and Part 3 is kept below.

### Part 2B — Legacy migration, integration, and editable UI (future approval)
- Use the existing `ConfigurationManager` (implemented in Part 2A, §11)
  and adapt it to UI transactions without bypassing its ports.
- Extend registered setting definitions with IDs, owners, scopes, defaults,
  validation, application policies, `machine_local`, and
  `snapshot_on_create` metadata beyond the five initial definitions in
  Part 2A.
- Map and migrate legacy `settings.json` keys into the configuration
  subsystem while preserving legacy data safety.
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

### Part 3 — Workspace Settings Editor (future approval)
- Host `ConfigurationView` in a Workspace Area.
- `Apply / Revert` host action bar, no `OK / Cancel`.
- Contextual Project/Study settings when contexts exist; no permanent
  Project/Study global nav categories.
- Dynamic Module and Extension settings discovery and availability states
  (active, inactive available, unavailable/incompatible) per §8.
- Security-sensitive settings/credentials handling per §12; AI privacy
  consent separate from provider configuration.
- Clinical reproducibility snapshots and audit records per §4.4.

These parts require separate approval because they touch configuration
architecture, persistence, and application behavior.

---

## 7. Decisions and Recommended Defaults

Part 1 and Part 2A were implemented using the recommended defaults below.
The alternatives remain documented for future review:

- Native OS window decoration.
- Neutral placeholder line inside each section body.
- `Settings` menu entry not wired into `MainWindow` yet (deferred to
  Part 2B).
- Action order: `Restore Defaults` on the left; `Apply`, `Cancel`, `OK`
  on the right.
- Collapsed active navigation group keeps the active page visible.
- `Restore Defaults` remains disabled; its scope and behavior are deferred
  to Part 2B.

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
   - Recommended: do not wire `Settings` to `MainWindow` yet; use the
     visual debug script and tests. Wire in Part 2B when settings are real.
   - Alternative: wire now to open the structural window with disabled
     actions.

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
   - Deferred to Part 2B; only disabled button placement in Part 1.
   - Needs explicit scope semantics and confirmation design before enabling.

---

## 8. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Shared `BaseDialog` changes regress existing dialogs | Keep changes additive; preserve existing method signatures/behavior; extend shell tests; run focused existing dialog tests. |
| Static presentation catalog is mistaken for configuration definitions | Keep it under `ui/settings/`, document as temporary presentation-only, avoid values/scopes/policies, no imports from config infrastructure; replace in Part 2B. |
| Settings UI accesses persistence or invents keys prematurely | Explicitly forbid `QSettings`, JSON writes, and `KNOWN_KEYS` changes in Part 1; no persistence of expansion/splitter yet. |
| Navigation too narrow / text truncation with future translations | Splitter with minimum/preferred widths, elision where needed, English source first; revisit with chosen translations. |
| Search `Esc` conflicts with dialog cancel | Handle `Esc` in search field first (clear search) before dialog rejection; test both states. |
| Accordion hides errors/search results once real settings exist | Part 1 lays groundwork; Part 2B requires error badges, auto-expand on error/search matches, first-expanded default. |
| Visual drift from theme | All selectors/tokens in `ThemeCompiler`; verify DARK and LIGHT in visual script; no hardcoded colors. |
| Over-engineering presentation descriptors | Keep minimal frozen dataclasses and a plain catalog builder; introduce no service/controller abstraction beyond concrete needs. |

---

## 9. Documentation Impact

- New plan: `docs/development/planning/settings_dialog_implementation.md`
  (this document).
- No changes proposed to:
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

Part 2B (legacy migration/integration and editable UI) and Part 3
(Workspace Settings Editor) remain subject to separate approval.
Implementation must not begin until the user authorizes each part.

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
   remain unchanged. Legacy migration/integration is the next separately
   approved step before the editable UI.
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
