

# Task: Review and Complete Phase 1A — Local Quality Ratchet

You are working on **CranioZ**, an open-source cranio-maxillofacial virtual surgical planning platform.

Your task is to review the implementation of Phase 1A of the independent Quality Assurance strategy and complete only the remaining authorized work.

The strategy is defined by:

- `docs/adr/ADR-0019_Independent_Quality_Assurance.md`
- `docs/development/standards/quality-assurance-baseline.md`
- `docs/development/planning/quality-assurance-implementation-plan.md`

The canonical QA implementation plan is the authoritative source for phase definitions, status, and acceptance criteria.

Phase 1A is a bounded implementation slice covering:

- DICOM test portability.
- Temporary test-exclusion governance.
- Focused static-configuration cleanup.
- Coverage-ratchet preparation.

This task does not complete Phase 1 as defined by the canonical plan. In particular, it does not establish a general local regression framework or introduce a coverage threshold.

Several Phase 1A changes have already been implemented, committed, and published. The task must therefore begin by reviewing the actual repository state. Do not repeat completed work or assume that previously reported changes are correct without inspecting the current implementation.

## 1. Operating Rules

Follow these rules strictly:

1. Inspect `AGENTS.md`, the canonical QA plan, the baseline, relevant documentation, ADRs, and the existing implementation before making changes.
2. Verify the actual repository state using Git history, the working tree, and the current file contents.
3. Do not assume that a proposed solution is compatible with the current architecture. Verify it against the actual codebase.
4. Do not modify files before presenting an implementation plan and receiving explicit approval.
5. Do not introduce unnecessary abstractions, dependencies, scripts, or configuration layers.
6. Preserve existing architectural decisions and public APIs unless a change is strictly necessary.
7. Keep changes focused, minimal, and independently verifiable.
8. Use Python 3.12+ compatibility.
9. Preserve strict mypy compliance and Ruff standards.
10. Use English for source code, comments, docstrings, and technical documentation.
11. Do not commit, push, or publish changes.
12. Do not execute validation tests during implementation. The project owner performs test validation manually.
13. Do not claim that a check passed unless its execution and result are available as evidence.
14. Distinguish between changes already implemented, changes requiring correction, and changes that remain unverified.

If repository instructions conflict with this task, identify the conflict before proceeding.

### 1.1 Documentation Modification Boundaries

Only the following documentation changes are authorized:

- `docs/development/planning/local_quality_ratchet.md`: update only if necessary to accurately reflect the implementation scope and current status.
- `docs/development/standards/testing.md`: update only if the temporary test-exclusion policy or its register remains inconsistent with the requirements in Section 3.3.

The following documents must not be modified:

- `docs/adr/ADR-0019_Independent_Quality_Assurance.md`
- `docs/development/planning/quality-assurance-implementation-plan.md`
- `docs/development/standards/quality-assurance-baseline.md`
- Any other planning, standards, or architectural document not explicitly authorized above.

These boundaries govern documentation changes only. Implementation changes remain limited to the files explicitly authorized in the approved implementation plan.

Do not modify an already correct document merely to create a new commit or demonstrate activity.

## 2. Current Quality Baseline

The reference commit is:

`6b0175343469f5c8a2472408070cc6de741b9e68`

Observed results on 2026-12-29:

| Metric | Windows | Linux |
|---|---:|---:|
| Passed tests | 3,262 | 3,260 |
| Skipped tests | 2 | 4 |
| Failed tests | 0 | 0 |
| Ruff check | Passed | Passed |
| Ruff format | Passed | Passed |
| mypy | 464 files, no errors | 464 files, no errors |
| Global coverage | 85% | Not measured |

These results describe the historical baseline at the reference commit. They must not be presented as current validation results for subsequent commits.

### 2.1 Historical Skipped Tests

The baseline recorded the following exclusions:

1. `tests/infrastructure/imaging/dicom/test_spacing_z.py`
2. `tests/integration/i18n/test_flow_fixture_parity.py`
3. `tests/integration/ui/editors/test_tomography_editor_active_view.py:124`
4. `tests/integration/ui/editors/test_tomography_editor_active_view.py:147`

The two toolbar tests were temporarily disabled due to Block 5.5.

The DICOM and production-flow tests had environment-dependent skips.

Important distinctions:

- The DICOM test has subsequently been replaced with a deterministic synthetic test. Its historical skip must not be carried forward as a current exclusion without checking the current test.
- The production-flow parity investigation remains independent and unresolved.
- The two toolbar tests remain temporary functional exclusions unless the current repository demonstrates otherwise.
- Skipped tests must never be counted as successfully validated behavior.

The historical measurements above are copied from the canonical baseline. They were not reproduced while preparing this task specification.

Unless an implementation changes the measured behavior, the canonical baseline remains authoritative as a historical reference.

## 3. Scope of Review and Implementation

### 3.1 DICOM Test Portability — Implemented, Requires Review

Inspect:

`tests/infrastructure/imaging/dicom/test_spacing_z.py`

The original test contained a developer-specific Windows path and an environment-variable dependency:

```python
_DEFAULT_DICOM_PATH = Path(r"C:\Users\JozeiasNote2026\Downloads\TC")
_DICOM_PATH = Path(os.environ.get("CRANIOZ_TEST_DICOM_PATH", _DEFAULT_DICOM_PATH))
```

This implementation was replaced in commit `1350790` with a deterministic synthetic DICOM series generated using `pydicom` in `tmp_path`.

The implementation reportedly includes:

- A synthetic DICOM writer using `pydicom`.
- Unique Study, Series, SOP Instance, and implementation UIDs.
- Explicit DICOM file metadata and transfer syntax.
- Pixel data compatible with the declared image attributes.
- Four slices with `ImagePositionPatient` positions at `0.0`, `0.2`, `0.4`, and `0.6` mm.
- `SliceThickness = 1.0` mm.
- An assertion that the resulting Z spacing is approximately `0.2` mm.

The test is intended to verify that Z spacing is derived from spatial slice positions rather than from `SliceThickness`.

#### Required review

Inspect the current implementation and confirm:

1. The developer-specific absolute path has been removed.
2. The test no longer depends on `CRANIOZ_TEST_DICOM_PATH`.
3. The synthetic series is generated in `tmp_path`.
4. The DICOM metadata and pixel payload are internally consistent.
5. The test exercises the actual `DicomSeriesReader` and spatial sorting path.
6. The expected spacing is derived from `ImagePositionPatient`.
7. The assertion distinguishes the expected `0.2` mm spacing from the declared `1.0` mm slice thickness.
8. The test remains deterministic and platform-independent.
9. Comments, messages, and documentation are in English.
10. No clinical dataset or developer-specific data is required.

The existing implementation should be reviewed rather than rewritten.

Do not introduce a shared DICOM framework for a single test.

Do not add an optional personal-dataset test unless it verifies a distinct compatibility concern that the synthetic test cannot cover. Such a test must remain outside the required baseline.

Do not weaken the assertion or replace the geometry check with a superficial smoke test.

The synthetic fixture is appropriate because the repository already contains a `pydicom` construction pattern and the test targets metadata interpretation rather than real acquisition compatibility.

It verifies the spacing regression without adding significant infrastructure. It does not establish clinical compatibility with real acquisitions.

**Expected status:** implemented in the repository, subject to review and subsequent manual validation by the project owner.

### 3.2 Production Flow Fixture Parity — Independent Blocker

Inspect:

- `tests/integration/i18n/test_flow_fixture_parity.py`
- `src/cranioz/infrastructure/app/app_path_resolver.py`
- `src/cranioz/config/loader.py`
- `src/cranioz/config/defaults/paths.json`
- Relevant flow definitions and test fixtures.

The current known behavior is:

The parity test obtains the production flow directory through `ConfigurationLoader` and `AppPathResolver`.

The resolver defaults to:

`Path.home() / "Documents" / "CranioZ" / "Flows"`

The repository does not contain versioned production flow definitions. The known `flow.json` files in the repository are test fixtures, and `tests/integration/i18n/test_flow_catalog_translation.py` explicitly states that these fixtures are not production flows.

The parity test initializes the resolver with `create=False`. `AppPathResolver.initialize()` validates all five configured roots, so it can fail before reaching `flows_root`.

Consequently, a resolver failure does not reliably establish that the production flow directory is unavailable.

The previously identified helper also used:

```python
except (AppPathInaccessible, Exception):
    return None
```

The broad `Exception` makes the first exception redundant and converts unrelated programming or configuration errors into environmental skips.

#### Required review

Confirm whether these conditions still exist in the current implementation.

Do not modify the parity test as part of this task.

Do not use a resolver error as evidence that `flows_root` is unavailable.

Do not use a developer home directory or another machine-local default as a test input.

Do not catch `Exception` or a broad tuple containing it to convert unexpected failures into skips.

Do not modify `AppPathResolver` production behavior merely to make the test pass.

The production-flow parity test must remain unchanged until the maintainer explicitly selects a source of truth and execution model.

#### Independent decision required

The maintainer must choose one of the following options:

1. **Repository-managed canonical definitions.** Add versioned platform flow definitions as the production source and compare fixtures against them. This changes asset ownership or distribution and requires architectural approval.
2. **Explicit external test input.** Retain an optional parity comparison using a clearly documented external path. This provides a reproducible test when configured but does not verify parity in a clean checkout.
3. **Remove the external comparison.** Keep fixture schema and translation-contract tests until the platform owns versioned production definitions.

Do not record a choice on behalf of the maintainer.

If the decision retains an external comparison, use an explicit, platform-independent test input and skip only for that input's documented absence.

If the decision creates repository-managed definitions, test those exact versioned assets without resolving user paths.

If no canonical production definitions exist, do not retain a core test that compares against optional user data. Preserve the existing fixture translation-contract tests.

Preserve the purpose of detecting localization key divergence when a stable production source exists.

This is an independent blocker for production-flow parity work only. It must not prevent completion of the other Phase 1A items.

**Expected status:** unresolved independent decision. No implementation is authorized for this item.

### 3.3 Skipped Test Governance — Implemented, Requires Review

Inspect the existing test suite for current skip and xfail conventions.

The temporary exclusion policy has already been incorporated into:

`docs/development/standards/testing.md`

The file was subsequently corrected, committed, and pushed by the project owner.

Do not rewrite or replace that work unnecessarily.

#### Required review

Confirm that the current `testing.md` contains a concise exclusion register with the following metadata for each temporary exclusion:

- Stable pytest node ID.
- Classification.
- Technical reason.
- Responsible maintenance role.
- Tracking reference or issue, where appropriate.
- Concrete removal or reactivation criterion.
- Review milestone or date, where practical.

The register must distinguish:

- Environment-dependent skips.
- Temporarily disabled functionality.
- Known functional defects.

Use `pytest.mark.xfail(strict=True)` only for reproducible known failures where an unexpected pass should fail the suite.

Do not convert every existing skip to xfail.

#### Decorator conventions

Keep each test decorator concise.

Its reason should state only the technical justification and may refer to `testing.md` when additional context is useful.

Do not duplicate the complete registry metadata or its management fields in the decorator.

#### Toolbar tests

For the two toolbar tests:

- Preserve the existing skips unless the corresponding functionality has been restored.
- Classify them as temporary functional exclusions, not known test failures.
- Keep concise decorator reasons identifying whether view-level or editor-level toolbars are temporarily disabled.
- Keep the responsible role, reference, and reactivation criterion in the `testing.md` register.
- Reactivate each test only after its corresponding toolbar functionality is restored.
- Do not use `xfail` for behavior that is intentionally disabled before its implementation exists.

Environment-dependent skips must not be included in the count of successfully validated behavior.

The DICOM skip should no longer exist if the synthetic replacement is correctly implemented.

#### Documentation boundaries

If the current `testing.md` satisfies these requirements, do not modify it.

If a specific inconsistency is found, correct only the relevant exclusion-policy content. Preserve unrelated sections and existing documentation structure.

**Expected status:** policy documented and published; verify the current file without repeating completed changes.

### 3.4 Static Quality Configuration — Implemented, Requires Review

Inspect the current Ruff and mypy configuration in:

`pyproject.toml`

The historical mypy output included:

```text
pyproject.toml: note: unused section(s): module = ['cupy.*', 'cv2.*', 'numba.*', 'reportlab.*', 'scipy.*']
Success: no issues found in 464 source files
```

Commit `1350790` reportedly removed the following unused mypy overrides:

- `cupy.*`
- `cv2.*`
- `numba.*`
- `reportlab.*`
- `scipy.*`

The removal was based on the absence of direct imports of these modules in the typed source tree.

#### Required review

Confirm that:

1. The five unused overrides have been removed.
2. Overrides for modules currently used by the typed source tree remain intact.
3. `warn_unused_configs` remains enabled.
4. Strict mypy configuration has not been weakened.
5. Ruff rules have not been changed to suppress findings.
6. Python compatibility and locked dependency management remain unchanged.

Do not remove overrides for modules currently used by the typed source tree.

If a future implementation introduces one of the removed dependencies, mypy must report it so support can be added deliberately.

Do not make additional configuration changes without identifying a concrete issue and obtaining approval.

**Expected status:** implemented in commit `1350790`, subject to review and subsequent manual validation.

### 3.5 Coverage Ratchet Preparation — Review Only

The historical Windows reference coverage is 85%, including branch coverage.

The current configuration is known to define:

```toml
branch = true
source = ["src/cranioz"]
```

It does not define `fail_under`. Coverage.py therefore uses its effective default of `0.0`.

#### Required review

Verify the current coverage configuration and confirm that:

- Branch coverage remains enabled.
- The source remains `src/cranioz`.
- No global coverage threshold has been introduced.
- Existing coverage exclusions have not been broadened to conceal missing coverage.
- Coverage behavior has not been modified without approval.

Document the following principles in the existing authorized documentation only if they are currently missing:

- Coverage measurements remain diagnostic in this phase.
- The historical 85% Windows measurement is not a sufficient basis for declaring a coverage gate.
- Future thresholds should be introduced only after a stable baseline and explicit approval.
- Architectural layers and critical subsystems should be considered separately.
- A global percentage must not conceal inadequate coverage in critical components.
- New changes must not silently reduce established quality.

Do not introduce or change a global coverage threshold.

Do not modify coverage behavior unless strictly necessary and explicitly approved.

**Expected status:** preparation and review only. No coverage gate is authorized.

### 3.6 Independent Production-Flow Parity Decision

This section governs the independent decision described in Section 3.2.

The maintainer must explicitly select one of the three source-of-truth options:

1. Repository-managed canonical definitions.
2. Explicit external test input.
3. Removal of the external comparison until canonical definitions exist.

The selected option must be recorded in:

`docs/development/planning/local_quality_ratchet.md`

Only after the maintainer's explicit decision may a separate implementation plan be prepared for production-flow parity.

Do not modify the canonical QA plan or ADR.

An open flow decision does not block the other Phase 1A work.

## 4. Explicitly Out of Scope

Do not implement:

- GitHub Actions workflows.
- Windows/Linux CI matrices.
- Python 3.13 CI validation.
- Branch protection or GitHub Rulesets.
- Docker-based validation.
- Automatic dependency updates.
- New CI-specific infrastructure.
- Clinical validation pipelines.
- New global coverage gates.
- Broad test-suite refactoring.
- A general local regression framework.
- Full execution of the canonical Phase 1 acceptance criteria.
- Changes to Phase 0 or other planning documents outside this task.
- Production-flow parity changes before the independent source-of-truth decision.

These belong to subsequent phases or separate approved work.

## 5. Required Workflow

### Step 1 — Repository Inspection

Inspect the current repository state before proposing changes.

Read:

- `AGENTS.md`.
- `docs/adr/ADR-0019_Independent_Quality_Assurance.md`.
- `docs/development/standards/quality-assurance-baseline.md`.
- `docs/development/planning/quality-assurance-implementation-plan.md`.
- `docs/development/planning/local_quality_ratchet.md`.
- `docs/development/standards/testing.md`.
- Relevant implementation and test files.
- Relevant Git history.

Use the actual paths listed above. Do not rely on outdated paths from previous task specifications.

Inspect:

- `git status --short`
- Relevant commit history.
- Relevant commit diffs.
- Current file contents.

Identify whether the reported changes are present, whether additional uncommitted modifications exist, and whether the current implementation differs from the previous review.

Do not edit files.

### Step 2 — Diagnosis

For each item, report:

- Current repository state.
- Previous implementation or relevant commit, when identifiable.
- Current behavior.
- Root cause of any remaining issue.
- Whether it is a real defect, an environmental limitation, or an unresolved architectural decision.
- Whether the item is already complete, requires correction, or remains unverified.
- Proposed correction, if needed.
- Files affected.
- Compatibility and regression risks.

Use these classifications:

| Classification | Meaning |
|---|---|
| Implemented | The required change is present in the current repository. |
| Implemented, unverified | The change is present, but manual validation remains pending. |
| Requires correction | A concrete deviation from the approved requirements exists. |
| Pending decision | Work requires an explicit maintainer decision. |
| Deferred | Work belongs to a later phase or separate authorization. |

Treat the DICOM change as previously implemented, not as an unimplemented task.

Treat the mypy cleanup as previously implemented, not as an unimplemented task.

Treat the exclusion governance documentation as previously updated and published, subject to inspection.

Treat flow parity as an indeterminate test assumption and unresolved source-of-truth decision. Do not report the skipped test as a product failure or as passing verification.

Do not report historical baseline results as current results.

### Step 3 — Implementation Plan

Present an implementation plan before modifying any file.

The plan must distinguish:

1. Changes already implemented and requiring no further action.
2. Remaining corrections that are justified by repository evidence.
3. Documentation changes, if genuinely necessary.
4. Items blocked by the independent flow decision.
5. Manual validation that must be performed by the project owner.

The plan must specify:

- Proposed file changes.
- Technical approach.
- Test strategy.
- Expected behavior.
- Risks and alternatives.
- Explicitly excluded files and operations.

The unresolved flow source-of-truth decision must be called out as an independent blocker.

Do not present production-flow parity work as ready for implementation while the decision is absent.

Do not propose changes to already correct files merely to create activity.

Then stop and wait for explicit approval.

### Step 4 — Implementation

After approval:

- Apply only the approved changes.
- Apply the smallest viable corrections.
- Preserve architectural boundaries.
- Avoid unrelated refactoring.
- Do not repeat the DICOM synthetic implementation if it is already correct.
- Do not repeat the mypy cleanup if it is already correct.
- Do not rewrite `testing.md` if its exclusion policy is already correct.
- Update `local_quality_ratchet.md` only if necessary to accurately reflect the implemented scope.
- Do not modify the ADR, canonical QA plan, or baseline.
- Do not modify the production-flow parity test or production flow assets while the independent decision remains open.
- Do not commit, push, or publish changes.

### Step 5 — Verification

Do not execute validation tests or static checks during implementation.

The project owner performs validation manually.

Document the commands required for manual verification:

```bash
uv run ruff check .
uv run ruff format --check
uv run mypy
uv run pytest -q
```

The manual verification must also include focused tests for the approved changes.

For the DICOM test, record the exact pytest node ID and outcome.

For the toolbar exclusions, report the current skip status and the corresponding documented reasons.

For the flow parity test, report its status separately. Do not claim that production-flow parity has been corrected or validated while the independent decision remains open.

If any test is skipped, report the exact node ID and documented reason.

Do not count skipped tests as passing tests.

Do not claim full validation when a test was skipped.

Static checks may be reported only when they were actually executed.

Do not describe commands listed in this task as observed results.

### Step 6 — Final Report

Report:

1. Files inspected.
2. Files modified.
3. Changes already implemented and confirmed by inspection.
4. Problems corrected during this task.
5. Architectural decisions preserved.
6. Tests added or changed.
7. Commands executed and their results, if any.
8. Manual validation still required.
9. Remaining skips and their documented reasons.
10. Outstanding issues.
11. Status of the independent production-flow parity gate.

Report the production-flow parity decision separately from the Phase 1A items.

An open flow decision does not make the unblocked Phase 1A work incomplete.

Report Phase 1 as incomplete after this task. Successful Phase 1A work satisfies only its bounded acceptance criteria.

Do not commit or push.

## 6. Acceptance Criteria and Independent Decision Gates

### 6.1 Phase 1A Acceptance Criteria

Phase 1A is complete when all applicable, unblocked criteria are satisfied:

- The DICOM spacing regression runs without a personal dataset or environment-specific default.
- The synthetic DICOM series uses distinct `ImagePositionPatient` spacing and `SliceThickness` values.
- The test verifies that the correct source of Z spacing is used.
- The DICOM test documentation and messages are in English.
- Temporary exclusions have complete metadata in `testing.md`, including reason, responsible role, reference where appropriate, and removal or reactivation criterion.
- Test decorators contain concise technical reasons without duplicating the complete registry metadata.
- The two toolbar exclusions remain classified as temporarily disabled functionality rather than failures.
- Unused mypy overrides listed in Section 3.4 are removed without weakening checks for used modules.
- Ruff and strict mypy configuration remain intact.
- No unexplained skip or failure is introduced by the implementation.
- Coverage configuration remains consistent with the established baseline.
- No coverage threshold is added or changed.
- Documentation accurately reflects the implemented behavior and does not claim more than the available verification supports.
- The canonical QA plan remains unchanged.
- Phase 1 remains marked incomplete in the canonical plan.

A change may be classified as implemented but unverified until the project owner performs manual validation. Do not present such a change as fully validated.

Production-flow parity is not an acceptance criterion for Phase 1A completion.

**Phase 1A status: Completed**, limited to its approved acceptance criteria (Section 6.1). Production-flow parity remains an independent pending decision and does not block Phase 2.

### 6.2 Independent Production-Flow Parity Gate

Production-flow parity remains pending until the maintainer explicitly selects a source of truth from Section 3.6.

Until that decision:

- Do not modify `tests/integration/i18n/test_flow_fixture_parity.py`.
- Do not add repository-managed production flow assets.
- Do not weaken or remove the existing parity test implicitly.
- Do not convert unexpected resolver or configuration errors into environmental skips.
- Do not report production-flow parity as corrected or validated.

After the decision, the corresponding test or asset changes require their own implementation plan and explicit approval.

An open production-flow parity gate does not prevent completion of the unblocked Phase 1A work.

## 7. Final Instruction

**Start with repository inspection and diagnosis only.**

Do not modify source code, tests, configuration, or documentation until you have presented the implementation plan and received explicit approval.

The objective is to establish a maintainable quality ratchet for CranioZ, not to introduce a larger QA framework than the project currently requires.

