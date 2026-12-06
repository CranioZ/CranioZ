# Next Steps

**Document type:** Active execution handoff
**Status:** Active
**Active phase:** Phase 4B - Import & Visualization UI
**Current task:** Restore the validation baseline and close Delivery 4
**Next task:** Slice 4B.3 - Unified Import Dialog
**Last updated:** 2026-12-05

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
- Delivery 4 is not closed because the current full suite is red and the
  remaining Delivery 4 documentation reconciliation is pending.
- The current full-suite attempt has 3 failing tests, 46 files requiring Ruff
  formatting, and 1 mypy error. Functional product blockers are not recorded.
- Professional screens 3-7 and extended Professional widgets remain deferred
  and do not block Phase 4B.

## 3. Immediate Queue

| Order | Work | State | Completion condition |
|---|---|---|---|
| 1 | Fix the current validation regressions | Ready | The 3 failing tests, Ruff formatting, and mypy error are resolved |
| 2 | Run the complete validation suite | Blocked by 1 | Ruff, formatting, mypy, and the full pytest suite pass |
| 3 | Reconcile Delivery 4 documentation | Ready | Slice decision and path references match the implemented Option B design |
| 4 | Close Delivery 4 | Blocked by 2-3 | Verified results and documentation are recorded |
| 5 | Start Slice 4B.3, Unified Import Dialog | Next | Its slice plan and contracts are ready for implementation |

### 3.1 Full validation

Run from the repository root:

```powershell
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m ruff format --check
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
```

The 2026-12-05 attempt is not green:

- pytest: 2298 passed, 3 failed, 2 skipped.
- `ruff check .`: clean.
- `ruff format --check`: 46 files would be reformatted.
- `mypy src`: 1 error in `src/cranioz/__main__.py`.

The pytest failures are:

- `test_catalog_assets_are_source_recolorable`: at least one registered SVG
  asset uses a literal fill instead of `currentColor`.
- `test_toolbar_and_popover_opacity_are_theme_invariant` and
  `test_top_bar_opacity_is_subtle_but_visible`: the dark top-bar opacity is
  `0.27`, while the accepted tests require the theme-invariant value `0.85`.

The mypy error reports that `QCoreApplication` has no `setWindowIcon` attribute
at the window-icon initialization in `src/cranioz/__main__.py`.

If a check fails, fix the relevant source, test, or contract, then rerun the
complete sequence. Do not describe focused validation or a red run as a green
full-suite baseline.

On success:

- Record the date, test counts, skips, and tool results in Section 4.
- Update the baseline in `implementation_plan.md` only if the new evidence
  supersedes the current recorded baseline.

### 3.2 Documentation reconciliation

Before closing Delivery 4:

- Update `editor_tab_bar_slice.md` section 4.2 to record that Option B, a
  concrete EditorCatalog, superseded the local category-map approach.
- Reconcile `editor_tab_bar_slice.md` section 6 with `dialogs.md` section 4.3:
  the Editor selection dialog belongs under
  `src/cranioz/ui/dialogs/workspace/`, not `ui/workspace/areas/`.
- Replace references to retired `next_steps.md` section numbers in affected
  documents with semantic references to this roadmap, active handoff, or the
  owning architecture specification.
- Confirm that `implementation_plan.md`, this file, and the slice document use
  the same Delivery 4 status.

### 3.3 Delivery 4 closure

Close Delivery 4 only after Sections 3.1 and 3.2 are complete. The closure
record should be concise:

- Full validation result.
- Confirmation that the EditorCatalog contract and Area `+` workflow are
  integrated.
- Links to the dialog and Editor architecture contracts.
- Any residual limitation, or an explicit statement that none is known.

### 3.4 Next slice

The next roadmap item is the Unified Import Dialog. Start by converting its
scope from `implementation_plan.md` into a concrete slice plan covering:

- Import categories and sources.
- Dialog request/result contracts.
- Per-category importer boundaries.
- Scene and DomainObjectStore integration.
- `TaskManager` progress, cancellation, and error handling.
- Unit, UI, integration, and regression tests.

The slice must preserve all Phase 4A imaging checks. Flow mutation,
WorkflowEngine, PanelRegistry, and layout persistence remain Phase 5 work.

## 4. Validation Evidence

### Latest full-suite attempt

2026-12-05, including the recent Editor visualization refinements:

- 2298 passed.
- 3 failed.
- 2 skipped.
- 12 warnings.
- `ruff check .` clean.
- `ruff format --check` not clean; 46 files would be reformatted.
- `mypy src` not clean; 1 error.

This run replaces the previous test count as the latest execution evidence, but
it is not a green baseline.

### Last green full-suite baseline

2026-12-02, before the dialog foundation:

- 2123 passed.
- 2 skipped.
- 0 failed.
- `ruff check` and `ruff format --check` clean.
- `mypy src` clean.

### Latest focused evidence

2026-12-03:

- 397 tests passed across dialog, widget, theme, Workspace, MainWindow, and
  architecture regression coverage.
- 45 targeted MainWindow and Scene persistence tests passed.
- 208 integration UI tests passed; 2 were skipped.
- Ruff and formatting checks passed for the affected source and tests.
- `mypy src` passed for the affected scope.

These focused results are evidence for the current implementation, but they do
not replace the pending full-suite baseline.

## 5. Open Follow-Ups

| Item | State | Owner / reference |
|---|---|---|
| Full-suite test, formatting, and typing regressions | Ready | Section 3.1; SVG catalog, theme tokens, `src/cranioz/__main__.py` |
| Option B and dialog-path documentation reconciliation | Ready | Section 3.2; `editor_tab_bar_slice.md`; `dialogs.md` |
| Duplicate Scene relationships are currently allowed | Deferred technical follow-up | `scene.md` section 14 |
| `AddObjectToSceneHandler` does not validate DomainObjectStore membership | Deferred technical follow-up | `scene.md` section 7 |
| `RemoveObjectFromProjectCommand` and handler are absent | Deferred technical follow-up | ADR-0008 section 2.3 |
| `test_scene_query_adapter.py` remains a stub | Deferred test follow-up | Infrastructure tests |
| Logs Monitor implementation | Deferred, unscheduled | `monitor_logs.md` |

Phase-level deferrals and their destinations are maintained only in
`implementation_plan.md`.

## 6. References

- [Implementation roadmap](implementation_plan.md)
- [Current Phase 4B slice](editor_tab_bar_slice.md)
- [Dialog architecture](../../architecture/dialogs/dialogs.md)
- [Editor contracts](../../architecture/editors/editors.md)
- [Workspace contracts](../../architecture/workspace/workspace.md)
- [Widget catalog](../../architecture/widgets/widget_catalog.md)
- [Testing standard](../standards/testing.md)
- [Appearance architecture](../../architecture/appearance/appearance.md)
- [Logs Monitor specification](../../architecture/home_page/monitor_logs.md)
- [Accepted ADRs](../../adr/)
