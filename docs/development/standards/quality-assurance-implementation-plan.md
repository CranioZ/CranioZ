

# Quality Assurance Implementation Plan

**Status:** In Progress  
**Reference ADR:** ADR-0019 — Independent Quality Assurance  
**Reference commit:** `6b0175343469f5c8a2472408070cc6de741b9e68`  
**Last updated:** 2026-12-29

## 1. Purpose

This document defines the implementation roadmap for an independent, reproducible, and progressively enforced quality assurance infrastructure for CranioZ.

The objective is to ensure that software quality does not depend exclusively on the developer's local environment or manual verification.

The quality assurance process will provide:

- Automated validation on every relevant code change.
- Consistent development environments.
- Cross-platform compatibility verification.
- Static analysis and strict type checking.
- Automated testing and coverage monitoring.
- Progressive enforcement of quality requirements.
- Traceable quality evidence for commits and pull requests.

This plan follows the architectural and governance decisions established in ADR-0019.

## 2. Guiding Principles

The implementation must follow these principles:

1. **Reproducibility:** validation must use locked dependencies and documented commands.
2. **Independence:** quality checks must run independently of the developer's local machine.
3. **Incremental enforcement:** existing technical debt must not prevent the introduction of automated quality gates.
4. **Regression prevention:** new changes must not introduce quality regressions.
5. **Cross-platform compatibility:** Windows and Linux are supported development and validation environments.
6. **Transparency:** skipped tests, exceptions, and known limitations must be documented.
7. **Clinical separation:** engineering quality gates must remain separate from scientific and clinical validation.
8. **Maintainability:** CI configuration must remain simple enough for the project maintainers to understand and maintain.

## 3. Target Infrastructure

### 3.1 CI Platform

GitHub Actions will be used as the continuous integration platform.

The initial infrastructure will use native GitHub-hosted runners.

Docker is not required for the initial implementation.

### 3.2 Development and Validation Matrix

| Component | Target |
|---|---|
| Operating systems | Ubuntu and Windows |
| Python versions | 3.12 and 3.13 |
| Package manager | uv |
| Dependency management | `uv.lock` |
| Static analysis | Ruff |
| Formatting | Ruff format |
| Type checking | mypy strict |
| Testing | Pytest |
| Coverage | Coverage.py with branch coverage |
| Qt testing | Offscreen platform where applicable |

The initial CI matrix will prioritize Linux and Windows compatibility using the supported Python versions.

### 3.3 Validation Commands

The following commands represent the current local validation workflow:

```bash
uv sync --locked --extra dev

uv run ruff check .
uv run ruff format --check
uv run mypy
uv run pytest -q
```

Coverage execution will follow the configuration established in `pyproject.toml`.

CI jobs must use non-mutating validation commands.

The following operations must not be performed automatically by validation jobs:

- `ruff check --fix`
- `ruff format`
- Automatic dependency updates.
- Automatic modifications to source files.

## 4. Implementation Phases

## Phase 0 — Initial Quality Baseline

**Status:** Complete

**Objective:** Establish a reproducible reference for the current state of the repository before introducing automated enforcement.

### 4.1 Activities

- [x] Identify and record the reference commit.
- [x] Verify the Windows development environment.
- [x] Execute the complete test suite on Windows.
- [x] Execute the complete test suite on Linux.
- [x] Execute Ruff checks on Windows.
- [x] Execute Ruff checks on Linux.
- [x] Verify formatting compliance on both platforms.
- [x] Execute strict mypy on both platforms.
- [x] Measure global coverage on Windows.
- [x] Measure coverage by architectural layer and subsystem.
- [x] Inspect the existing coverage configuration.
- [x] Classify the skipped tests.
- [x] Compare Windows and Linux results.
- [x] Document environmental limitations.
- [x] Establish the initial QA baseline document.

### 4.2 Reference Results

| Metric | Windows | Linux |
|---|---:|---:|
| Tests passed | 3,262 | 3,260 |
| Tests skipped | 2 | 4 |
| Tests failed | 0 | 0 |
| Ruff check | Passed | Passed |
| Ruff format | Passed | Passed |
| mypy | 464 files, no errors | 464 files, no errors |
| Global coverage | 85% | Not measured |

The difference in skipped tests is explained by environmental dependencies:

- The local DICOM reference dataset was not configured in Linux.
- Production flow definitions were unavailable in the Linux environment.
- Two toolbar integration tests remain temporarily skipped on both platforms.

### 4.3 Deliverables

- `docs/development/standards/quality-assurance-baseline.md`
- Updated implementation plan.
- Recorded environmental limitations and follow-up actions.

The baseline is considered established. Its known limitations remain documented and must not be interpreted as successful test execution.

## Phase 1 — Local Quality Ratchet

**Status:** Pending

**Objective:** Establish local quality enforcement before introducing mandatory CI gates.

The quality ratchet must prevent new regressions without requiring the immediate correction of all pre-existing technical debt.

### 4.4 Activities

#### 4.4.1 Baseline Preservation

- Preserve the reference commit and its associated measurements.
- Establish a traceable record of existing quality limitations.
- Ensure that future quality improvements do not silently weaken existing checks.

#### 4.4.2 Test Exclusion Governance

Review the existing skipped tests and establish explicit rules for temporary exclusions.

Each temporary exclusion must have:

- A documented technical reason.
- A responsible maintainer.
- A related issue or tracked follow-up action.
- A removal criterion.
- A review date or milestone.

Use `pytest.mark.xfail(strict=True)` only when the test represents a known, reproducible defect with an expected failure.

Environmental skips must remain distinguishable from known functional defects.

#### 4.4.3 DICOM Test Portability

- Remove the developer-specific absolute path from `test_spacing_z.py`.
- Retain explicit dataset configuration through `CRANIOZ_TEST_DICOM_PATH`.
- Evaluate synthetic DICOM fixtures or a controlled public anonymized reference dataset.
- Ensure that automated CI does not depend on personal clinical datasets.

#### 4.4.4 Production Flow Test Portability

Review `test_flow_fixture_parity.py` and its dependency on the production `flows_root`.

Determine whether production flow definitions should be available through a repository-managed test resource or another reproducible development configuration.

Avoid introducing dependencies on developer-specific filesystem locations.

Review broad exception handling in `_production_flows_root()` so that unexpected configuration failures remain diagnosable rather than silently becoming environmental skips.

#### 4.4.5 Static Quality Enforcement

- Preserve Ruff check and format validation.
- Preserve strict mypy validation.
- Review unused mypy configuration sections.
- Ensure that local validation commands match CI commands.

#### 4.4.6 Coverage Ratchet Preparation

The initial global coverage baseline is 85%.

Before introducing coverage gates:

- Confirm the coverage configuration remains stable.
- Define how new and modified code will be evaluated.
- Identify critical modules that require stronger coverage.
- Avoid raising global thresholds above the measured baseline without evidence.

### 4.5 Deliverables

- Documented temporary test exclusions.
- Portable DICOM test configuration.
- Reproducible production flow fixture strategy.
- Defined local quality validation workflow.
- Coverage ratchet proposal.

### 4.6 Acceptance Criteria

- Existing tests can be executed through documented commands.
- Temporary exclusions have explicit reasons and removal criteria.
- Local quality checks do not modify source files.
- Existing static quality standards remain enforced.
- New changes cannot silently reduce established quality.

## Phase 2 — Basic GitHub Actions CI

**Status:** Pending

**Objective:** Introduce automated quality validation on Linux.

### 4.7 Activities

#### 4.7.1 Workflow Structure

Create the initial GitHub Actions workflow under:

`.github/workflows/`

The workflow must:

- Run on relevant pull requests.
- Run on pushes to the designated integration branch.
- Use a native Ubuntu runner.
- Install the configured Python version.
- Install uv.
- Synchronize dependencies using the lockfile.
- Execute static quality checks.
- Execute the test suite.
- Publish execution results.

#### 4.7.2 Initial Quality Jobs

The initial workflow must include:

1. Dependency installation.
2. Ruff lint validation.
3. Ruff formatting validation.
4. Strict mypy validation.
5. Pytest execution.
6. Coverage reporting, once its execution and reporting behavior are stabilized.

Qt-based tests must use the appropriate offscreen configuration.

#### 4.7.3 Failure Handling

The workflow must fail when mandatory quality checks fail.

Skipped tests must remain visible in the test report.

A successful workflow must not be interpreted as evidence of clinical validation.

### 4.8 Deliverables

- Initial GitHub Actions workflow.
- Linux CI execution.
- Automated test and static quality reports.
- Documented CI maintenance procedure.

### 4.9 Acceptance Criteria

- CI runs automatically on relevant changes.
- Dependency installation is reproducible.
- Static checks and tests execute successfully.
- Failures are visible and traceable to the corresponding commit or pull request.
- No local developer-specific datasets or credentials are required.

## Phase 3 — Cross-Platform CI and Branch Governance

**Status:** Pending

**Objective:** Expand automated validation to Windows and the supported Python versions.

### 4.10 Activities

#### 4.10.1 CI Matrix

Implement the supported matrix:

| Operating system | Python 3.12 | Python 3.13 |
|---|---|---|
| Ubuntu | Required | Required |
| Windows | Required | Required |

The matrix may be adjusted if a dependency or platform limitation is identified, but deviations must be documented.

#### 4.10.2 Cross-Platform Validation

Verify:

- Dependency installation.
- Filesystem path handling.
- DICOM-related tests.
- Qt offscreen compatibility.
- Persistence and serialization.
- Test fixture availability.
- Platform-specific behavior.

#### 4.10.3 Branch Governance

Configure GitHub branch protection or repository rulesets.

Mandatory status checks should include the relevant CI jobs.

The main integration branch must reject changes that fail required quality checks.

Direct pushes and bypass permissions must follow the project's maintenance policy.

### 4.11 Deliverables

- Windows and Linux CI matrix.
- Python 3.12 and 3.13 validation.
- Required GitHub status checks.
- Documented branch protection policy.

### 4.12 Acceptance Criteria

- All supported matrix combinations execute successfully.
- Platform-specific failures are identified and documented.
- Required checks are enforced before merging.
- CI results are associated with the corresponding pull request and commit.

## Phase 4 — Progressive Quality Hardening

**Status:** Pending

**Objective:** Improve quality enforcement progressively while reducing technical debt.

### 4.13 Activities

#### 4.13.1 Coverage Gates

Introduce coverage thresholds progressively.

The initial global reference is 85% combined line and branch coverage.

Future gates must:

- Prevent regressions below the established baseline.
- Increase gradually when supported by evidence.
- Consider architectural layers and critical subsystems.
- Avoid relying exclusively on global coverage.
- Prioritize domain logic, application commands, persistence, and data import.

Coverage thresholds must be documented and reviewed before enforcement.

#### 4.13.2 Pre-commit Validation

Evaluate pre-commit integration for local developer workflows.

Potential checks include:

- Ruff lint.
- Ruff format.
- Basic repository consistency checks.

Pre-commit must complement CI rather than replace it.

#### 4.13.3 Test Quality Improvements

- Increase meaningful unit and integration test coverage.
- Reduce unjustified skips.
- Remove obsolete quarantine entries.
- Improve deterministic test fixtures.
- Reduce unnecessary test dependencies on local environments.
- Review test execution time and reliability.

#### 4.13.4 Advanced Engineering Validation

Evaluate additional automated checks where justified:

- Performance regression tests.
- Dependency vulnerability monitoring.
- Packaging and installation verification.
- Build validation.
- Static security analysis.
- Additional compatibility checks.

These capabilities must be introduced only when they provide measurable value and can be maintained reliably.

### 4.14 Deliverables

- Progressive coverage gates.
- Improved test reliability.
- Reduced technical debt.
- Documented pre-commit workflow.
- Additional engineering quality checks where justified.

### 4.15 Acceptance Criteria

- New code meets the established quality thresholds.
- Critical modules have meaningful test coverage.
- Temporary exclusions are progressively removed.
- CI remains reliable and maintainable.
- Quality improvements do not weaken existing architectural constraints.

## 5. Clinical and Scientific Validation

**Status:** Separate validation workstream

Engineering CI is not a substitute for scientific or clinical validation.

A separate validation strategy must be developed for clinically relevant CranioZ functionality.

Potential validation domains include:

- DICOM spatial accuracy.
- Image registration.
- Segmentation accuracy.
- Anatomical landmark detection.
- Three-dimensional reconstruction.
- Orthognathic surgical planning measurements.
- Geometric transformations and coordinate systems.
- Reproducibility of scientific results.

Each validation domain must define:

- Reference datasets.
- Validation protocols.
- Quantitative metrics.
- Acceptance criteria.
- Documented evidence.
- Limitations and known sources of error.

Clinical and scientific validation must remain distinct from ordinary engineering CI checks.

## 6. Security and Data Governance

All implementation phases must follow these requirements:

- Never expose patient-identifiable information in CI.
- Use synthetic, public, or appropriately anonymized datasets.
- Keep local clinical datasets outside the repository.
- Protect CI secrets.
- Use least-privilege GitHub Actions permissions.
- Review third-party Actions before adoption.
- Restrict access to sensitive workflow resources.
- Treat untrusted pull request code as untrusted input.

## 7. Implementation Priorities

The following order defines the immediate execution sequence.

| Priority | Activity | Phase |
|---|---|---|
| P0 | Establish and document the initial baseline | Complete |
| P1 | Define temporary test exclusion governance | Phase 1 |
| P1 | Remove developer-specific DICOM path dependency | Phase 1 |
| P1 | Make production flow parity testing reproducible | Phase 1 |
| P1 | Finalize local quality ratchet | Phase 1 |
| P2 | Implement basic Linux GitHub Actions CI | Phase 2 |
| P2 | Validate CI behavior and reports | Phase 2 |
| P3 | Expand to Windows and Python 3.13 | Phase 3 |
| P3 | Configure required branch checks | Phase 3 |
| P4 | Introduce progressive coverage gates | Phase 4 |
| P4 | Improve test reliability and reduce technical debt | Phase 4 |
| P4 | Evaluate additional engineering checks | Phase 4 |

## 8. Maintenance Responsibilities

The project maintainer is responsible for:

- Defining and reviewing quality criteria.
- Maintaining the QA architecture and documentation.
- Reviewing changes that affect quality gates.
- Approving exceptions and temporary exclusions.
- Reviewing CI failures and their causes.
- Managing technical debt.
- Ensuring that engineering validation remains distinct from clinical validation.

CI automation is responsible for executing the defined checks consistently and reporting their results.

The maintainer is not expected to manually reproduce every automated check after each successful CI execution.

## 9. Completion Criteria

The initial QA infrastructure will be considered established when:

- The reference baseline is documented.
- Local quality checks are reproducible.
- Linux CI executes automatically.
- Windows and Linux compatibility checks are available.
- Supported Python versions are validated.
- Mandatory branch checks prevent unvalidated changes from being merged.
- Quality exceptions are documented and governed.
- Coverage gates are introduced progressively.
- CI execution and maintenance procedures are documented.

Clinical and scientific validation remains an independent, ongoing responsibility.

## 10. Related Documents

- `docs/adr/ADR-0019-independent-quality-assurance.md`
- `docs/development/standards/quality-assurance-baseline.md`

