

# Task: Implement Phase 1A — Local Quality Ratchet Prerequisites

You are working on **CranioZ**, an open-source cranio-maxillofacial virtual surgical planning platform.

Your task is to implement a bounded first slice of Phase 1 of the independent Quality Assurance strategy defined in:

- `docs/adr/ADR-0019_Independent_Quality_Assurance.md`
- `docs/development/standards/quality-assurance-baseline.md`
- `docs/development/standards/quality-assurance-implementation-plan.md`

The last document is the canonical source for phases, status, and acceptance criteria. This task is a Phase 1A
implementation slice covering test portability, exclusion governance, and focused static-configuration cleanup.
Completing it does not complete Phase 1 as defined by the canonical plan. In particular, it does not establish a
general local regression framework or a coverage threshold.

## 1. Operating Rules

Follow these rules strictly:

1. Inspect `AGENTS.md`, the canonical QA plan, the baseline, relevant documentation, ADRs, and the existing implementation before making changes.
2. Do not assume that the proposed solution is compatible with the current architecture. Verify it against the actual codebase.
3. Do not modify files before presenting an implementation plan and receiving explicit approval.
4. Do not introduce unnecessary abstractions, dependencies, scripts, or configuration layers.
5. Preserve existing architectural decisions and public APIs unless a change is strictly necessary.
6. Keep changes focused, minimal, and independently verifiable.
7. Use Python 3.12+ compatibility.
8. Preserve strict mypy compliance and Ruff standards.
9. Use English for source code, comments, docstrings, and technical documentation.
10. Do not commit, push, or publish changes.
11. Do not execute validation tests during implementation. The project owner performs test validation manually.

If repository instructions conflict with this task, identify the conflict before proceeding.

### Documentation Modification Boundaries

Only the following documentation changes are authorized for this task:

- `docs/development/planning/local_quality_ratchet.md`: update to keep this implementation scope accurate.
- `docs/development/standards/testing.md`: update only for the test-exclusion policy defined in Section 3.3.

The following documents must not be modified during this task:

- `docs/adr/ADR-0019_Independent_Quality_Assurance.md`.
- `docs/development/standards/quality-assurance-implementation-plan.md`.
- Other planning documents, unless the maintainer provides specific authorization.
- Any other document not listed above.

These boundaries govern documentation changes only. Implementation changes remain limited to the files explicitly
approved in the implementation plan.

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

Known skipped tests:

1. `tests/infrastructure/imaging/dicom/test_spacing_z.py`
2. `tests/integration/i18n/test_flow_fixture_parity.py`
3. `tests/integration/ui/editors/test_tomography_editor_active_view.py:124`
4. `tests/integration/ui/editors/test_tomography_editor_active_view.py:147`

The two toolbar tests are temporarily disabled due to Block 5.5.

The DICOM and production flow tests have environment-dependent skips.

Do not treat skipped tests as passed tests.

The measurements above are copied from the canonical baseline and were not reproduced while preparing this task plan.
Unless an implementation changes the measured behavior, the canonical baseline remains authoritative.

## 3. Scope of Implementation

Implement the following improvements.

### 3.1 DICOM Test Portability

Inspect:

`tests/infrastructure/imaging/dicom/test_spacing_z.py`

Current implementation contains a developer-specific Windows path:

```python
_DEFAULT_DICOM_PATH = Path(r"C:\Users\JozeiasNote2026\Downloads\TC")
_DICOM_PATH = Path(os.environ.get("CRANIOZ_TEST_DICOM_PATH", _DEFAULT_DICOM_PATH))
```

Required changes:

- Replace the dataset-dependent regression test with a deterministic synthetic DICOM series created with `pydicom` in
  `tmp_path`.
- Use slice positions from `ImagePositionPatient` that deliberately differ from `SliceThickness`. For example, use
  positions at `0.0`, `0.2`, `0.4`, and `0.6` mm while declaring `SliceThickness = 1.0` mm.
- Assert that the resulting Z spacing is approximately `0.2` mm. This must distinguish the correct source from
  `SliceThickness` and preserve the original regression purpose.
- Reuse the existing synthetic DICOM patterns in `tests/unit/infrastructure/imaging/dicom/test_dicom_series_reader.py`.
  Do not add a shared DICOM framework for a single test.
- Remove the developer-specific absolute path and the module-level dependency on `CRANIOZ_TEST_DICOM_PATH`.
- Do not add an optional personal-dataset test unless it verifies a distinct compatibility concern that the synthetic
  test cannot cover. Such a test must remain outside the required baseline.
- Do not copy clinical datasets into the repository.
- Do not weaken the assertion or replace the geometry check with a superficial smoke test.
- Write all test documentation, assertion messages, and comments in English.

The synthetic fixture is technically appropriate because the repository already contains a `pydicom` construction
pattern and the test targets metadata interpretation rather than real acquisition compatibility. It verifies the
spacing regression without adding significant infrastructure, but it does not establish clinical compatibility with
real acquisitions.

### 3.2 Production Flow Fixture Parity

Inspect:

- `tests/integration/i18n/test_flow_fixture_parity.py`
- `src/cranioz/infrastructure/app/app_path_resolver.py`
- `src/cranioz/config/loader.py`
- `src/cranioz/config/defaults/paths.json`
- Relevant flow definitions and test fixtures.

Current behavior:

The parity test obtains the production flow directory through `ConfigurationLoader` and `AppPathResolver`.

The resolver defaults to:

`Path.home() / "Documents" / "CranioZ" / "Flows"`

The repository does not contain versioned production flow definitions. The only `flow.json` files in the repository are
test fixtures, and `tests/integration/i18n/test_flow_catalog_translation.py` explicitly says that these fixtures are not
production flows. The current parity test therefore compares the fixtures with mutable data from the developer's home
directory.

The test initializes the resolver with `create=False`. `AppPathResolver.initialize()` validates all five configured
roots, so the resolver can fail before it reaches `flows_root`. The resulting skip does not reliably mean that the flow
directory is unavailable.

The current helper uses:

```python
except (AppPathInaccessible, Exception):
    return None
```

The second exception makes the first redundant and converts every programming or configuration error into an
environmental skip.

Required changes:

- Do not use a resolver error as evidence that `flows_root` is unavailable. Keep resolver validation tests separate from
  flow-catalog parity tests.
- Do not use a developer home directory or other machine-local default as a test input.
- Do not catch `Exception` or the broad tuple containing it. Unexpected configuration, JSON, schema, and programming
  errors must fail the test with their original diagnostics.
- Obtain the maintainer's explicit decision from Section 3.6 before modifying the parity test. The decision must select
  one supported source of truth and execution model.
- If the decision retains an external comparison, use an explicit, platform-independent test input and skip only for
  that input's documented absence. Do not classify unrelated resolver failures as environmental skips.
- If the decision creates repository-managed definitions, test those exact versioned assets without resolving user
  paths.
- If no canonical production definitions exist, do not retain a core test that compares against optional user data.
  Preserve the existing fixture translation-contract tests instead.
- Preserve the purpose of detecting localization key divergence when a stable production source exists.

Do not modify `AppPathResolver` production behavior merely to make the test pass.

No change to the parity test is authorized until the source-of-truth decision is explicit. This restriction blocks
only production-flow parity work. It does not block the DICOM test, exclusion governance, static-configuration cleanup,
or coverage preparation.

### 3.3 Skipped Test Governance

Inspect the existing test suite for current skip and xfail conventions.

Establish a minimal and maintainable policy for temporary test exclusions.

Each temporary exclusion should have:

- A clear technical reason.
- A tracking reference or issue when appropriate.
- An explicit removal criterion.
- A responsible maintenance context.
- A review milestone or date where practical.

Distinguish between:

- Environment-dependent skips.
- Temporarily disabled functionality.
- Known functional defects.

Use `pytest.mark.xfail(strict=True)` only for reproducible known failures where an unexpected pass should fail the suite.

Do not convert every existing skip to xfail.

Record the policy in the existing `docs/development/standards/testing.md`; do not create a separate exclusion framework.
Prefer a short register over new automation. Store the complete metadata in `testing.md`: stable pytest node ID,
classification, technical reason, responsible role, reference, and concrete removal or reactivation criterion.

Keep each test decorator concise. Its reason must state only the technical justification and may refer to `testing.md`
when additional context is useful. Do not duplicate the complete registry metadata or its management fields in the
decorator.

For the two toolbar tests:

- Preserve the existing skips and classify them as temporary functional exclusions, not known test failures.
- Keep concise decorator reasons that identify whether view-level or editor-level toolbars are temporarily disabled.
  Put the responsible role, reference, and reactivation criterion only in the `testing.md` register.
- Reactivate each test only after the corresponding toolbar functionality is restored.
- Do not use `xfail` for behavior that is intentionally disabled before its implementation exists.

Environment-dependent skips must not be included in the count of successfully validated behavior. DICOM skips should
disappear with the deterministic synthetic test.

### 3.4 Static Quality Configuration

Inspect the current Ruff and mypy configuration.

Known mypy output:

```text
pyproject.toml: note: unused section(s): module = ['cupy.*', 'cv2.*', 'numba.*', 'reportlab.*', 'scipy.*']
Success: no issues found in 464 source files
```

The unused sections are obsolete for the current typed source tree: no module imports those dependencies. Remove
`cupy.*`, `cv2.*`, `numba.*`, `reportlab.*`, and `scipy.*` from the current mypy override list. Retaining speculative
exceptions conflicts with strict mypy and `warn_unused_configs`. If a future implementation introduces one of these
dependencies, mypy must report it so support can be added deliberately.

Do not remove overrides for modules currently used by the typed source tree. Do not change Ruff rules to suppress
findings.

Preserve:

- Ruff lint compliance.
- Ruff formatting compliance.
- Strict mypy.
- Existing Python compatibility.
- Locked dependency management.

Do not weaken static checks to obtain a clean output.

### 3.5 Coverage Ratchet Preparation

The Windows reference coverage is 85%, including branch coverage.

The current configuration defines:

- `branch = true`
- `source = ["src/cranioz"]`

It does not define `fail_under`; Coverage.py therefore uses its effective default of `0.0`. Describe this accurately
in documentation without adding a threshold to `pyproject.toml`.

Do not introduce or change a global coverage threshold in this phase.

Instead:

- Verify the existing coverage configuration.
- Document how future thresholds should be introduced.
- Consider architectural layers and critical subsystems separately.
- Preserve the principle that new changes must not silently reduce established quality.

Do not modify coverage behavior unless strictly necessary and approved.

Measurements remain diagnostic in this phase. No coverage gate should be declared from the documented Windows baseline
alone.

### 3.6 Decision Required for Production Flow Parity

Before the flow parity test can be implemented consistently, the maintainer must choose one of these options:

1. **Repository-managed canonical definitions.** Add versioned platform flow definitions as the production source and
   compare fixtures against them. This changes asset ownership or distribution and requires architectural approval.
2. **Explicit external test input.** Retain an optional parity comparison using a clearly documented external path.
   This produces a reproducible test when configured but does not verify parity in a clean checkout.
3. **Remove the external comparison.** Keep fixture schema and translation-contract tests until the platform owns
   versioned production definitions.

Record the selected option in this document after approval. Do not make an architectural choice implicitly while
implementing another item.

This decision is an independent blocker for production-flow parity work only. Its absence must be reported separately
and must not prevent completion of the DICOM, exclusion-governance, static-configuration, or coverage-preparation
items in Phase 1A.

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
- Full execution of the canonical Phase 1 acceptance criteria.
- Changes to Phase 0 or other planning documents outside this task.

These belong to subsequent phases.

## 5. Required Workflow

### Step 1 — Repository Inspection

Inspect the relevant files, test conventions, existing documentation, and project instructions.

Identify all dependencies and potential side effects.

Do not edit files.

### Step 2 — Diagnosis

For each identified issue, report:

- Current behavior.
- Root cause.
- Whether it is a real defect or an environmental limitation.
- Proposed correction.
- Files affected.
- Compatibility and regression risks.

Treat the DICOM finding as a confirmed portability defect. Treat the flow result as an indeterminate test assumption
until the cause of the skip is separated from the source-of-truth decision. Do not report either skipped test as a
product failure or as a passing verification.

### Step 3 — Implementation Plan

Present the implementation plan before modifying code or tests. After approval, update
`docs/development/planning/local_quality_ratchet.md` only if needed to keep the implemented scope accurate. Do not
modify the ADR, the canonical plan, or another planning document.

Present:

- Proposed file changes.
- Technical approach.
- Test strategy.
- Expected behavior.
- Risks and alternatives.

Call out the unresolved flow source-of-truth decision as an independent blocker. It must block only production-flow
parity work; do not present that work as ready while the decision is absent. Continue planning and implementing the
other approved Phase 1A items independently.

Then stop and wait for explicit approval.

### Step 4 — Implementation

After approval:

- Apply the smallest viable changes.
- Preserve architectural boundaries.
- Avoid unrelated refactoring.
- Apply the synthetic DICOM test and mypy cleanup independently from the flow decision.
- Update only the documentation authorized in Section 1.
- Add or adjust tests when necessary.

### Step 5 — Verification

Do not execute validation tests while implementing this task. The project owner performs test validation manually.
Document the commands that must be available for that verification:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src/cranioz
uv run pytest -q
```

The manual verification must also execute focused tests for the approved changes. Record their exact pytest node IDs
and outcomes. If any remaining optional test was skipped, report the documented reason. Production-flow parity
verification remains deferred while its independent gate is open.

Do not claim full validation when a test was skipped.

Static checks may be reported only when they were actually executed. Do not describe commands in this plan as observed
results.

### Step 6 — Final Report

Report:

1. Files modified.
2. Problems corrected.
3. Architectural decisions preserved.
4. Tests added or changed.
5. Commands executed and their results.
6. Remaining skips and their reasons.
7. Outstanding issues.
8. Status of the independent production-flow parity gate, without treating it as a blocker for the other Phase 1A
   items.

Report the production-flow parity decision separately from the completed Phase 1A items. An open flow decision does
not make the unblocked Phase 1A work incomplete. Report Phase 1 as incomplete after this task; successful Phase 1A
work can satisfy only the bounded criteria in Section 6.1.

Do not commit or push.

## 6. Acceptance Criteria and Independent Decision Gates

### 6.1 Phase 1A Acceptance Criteria

Phase 1A is complete when all unblocked criteria are satisfied:

- The DICOM spacing regression runs without a personal dataset or environment-specific default.
- A synthetic DICOM series uses distinct `ImagePositionPatient` spacing and `SliceThickness` values and verifies the
  correct source of Z spacing.
- The DICOM test documentation and messages are in English.
- Temporary exclusions have complete metadata in `testing.md`, including reason, responsible role, reference, and
  removal or reactivation criterion.
- Test decorators contain concise technical reasons without duplicating the complete registry metadata.
- The two toolbar exclusions remain classified as temporarily disabled functionality rather than failures.
- Unused mypy overrides listed in Section 3.4 are removed without weakening checks for used modules.
- Ruff and strict mypy remain compliant.
- No unexplained skip or failure is introduced.
- Coverage configuration remains consistent with the established baseline.
- No coverage threshold is added or changed.
- Documentation accurately reflects the implemented behavior and does not claim more than local verification observed.
- Phase 1 remains marked incomplete in the canonical plan.

Production-flow parity is not an acceptance criterion for Phase 1A completion.

### 6.2 Independent Production-Flow Parity Gate

Production-flow parity remains pending until the maintainer explicitly selects a source of truth from Section 3.6.
Until then:

- Do not modify `tests/integration/i18n/test_flow_fixture_parity.py`.
- Do not add repository-managed production flow assets.
- Do not weaken or remove the existing parity test implicitly.
- Do not report production-flow parity as corrected or validated.

After the decision, the corresponding test or asset changes require their own implementation plan and explicit
approval. An open production-flow parity gate does not prevent completion of Phase 1A.

## 7. Final Instruction

**Start with repository inspection and diagnosis only.**

Do not modify source code, tests, configuration, or documentation until you have presented the implementation plan and received explicit approval.

The objective is to establish a maintainable quality ratchet for CranioZ, not to introduce a larger QA framework than the project currently requires.

