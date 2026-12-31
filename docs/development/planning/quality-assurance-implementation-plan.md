# Quality Assurance Implementation Plan

**Status:** In Progress  
**Reference ADR:** ADR-0019 — Independent Quality Assurance  
**Reference baseline commit:** `6b0175343469f5c8a2472408070cc6de741b9e68`  
**Current implementation reference:** `d97cc67` — `ci: establish cross-platform quality workflows`  
**Last updated:** 2026-12-31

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
8. **Maintainability:** CI configuration must remain simple enough for project maintainers to understand and maintain.
9. **Evidence-based enforcement:** thresholds and additional checks must be introduced only when supported by reliable measurements and a maintainable implementation.

## 3. Target Infrastructure

### 3.1 CI Platform

GitHub Actions is the continuous integration platform.

The implementation uses native GitHub-hosted runners. Docker is not required for the current infrastructure.

### 3.2 Development and Validation Matrix

| Component | Current target / policy |
|---|---|
| Operating systems | Ubuntu and Windows |
| Officially validated Python | 3.12 |
| Future compatibility evaluation | Python 3.13, non-blocking and deferred |
| Package manager | uv |
| Dependency management | `uv.lock` |
| Static analysis | Ruff |
| Formatting | Ruff format |
| Type checking | mypy strict |
| Testing | Pytest |
| Coverage | Coverage.py with branch coverage; enforcement deferred |
| Qt testing | Offscreen platform where applicable |

Python 3.12 is the current officially validated interpreter for CI. Python 3.13 is not a current support or merge requirement. It may be evaluated later when dependency compatibility and project priorities justify the additional CI matrix cost.

The active CI validates Linux and Windows on Python 3.12. Expanding the matrix must be an explicit maintenance decision, not an automatic requirement to test every available Python release.

### 3.3 Validation Commands

The current validation workflow is:

```bash
uv sync --locked --extra dev

uv run ruff check .
uv run ruff format --check
uv run mypy
uv run pytest -q
```

Coverage execution follows the configuration established in `pyproject.toml`. A coverage threshold is not currently enforced.

CI jobs must use non-mutating validation commands. The following operations must not be performed automatically by validation jobs:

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
- [x] Execute Ruff checks on Windows and Linux.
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

The baseline is considered established. Its known limitations remain documented and must not be interpreted as successful test execution.

### 4.3 Deliverables

- `docs/development/standards/quality-assurance-baseline.md`
- Updated implementation plan.
- Recorded environmental limitations and follow-up actions.

## Phase 1 — Local Quality Ratchet

**Status:** Partially Complete

**Objective:** Establish local quality enforcement before and alongside the introduction of CI, preventing new regressions without requiring immediate correction of all pre-existing technical debt.

### 4.4 Activities

#### 4.4.1 Baseline Preservation

- [x] Preserve the reference commit and associated baseline measurements.
- [x] Maintain a traceable record of known quality limitations.
- [x] Retain non-mutating local validation commands.
- [ ] Continue reviewing changes that could weaken existing quality checks.

#### 4.4.2 Test Exclusion Governance

- [x] Document environmental and test-exclusion categories in the testing documentation.
- [x] Record known temporary exclusions and their technical context.
- [ ] Ensure every temporary exclusion has a responsible maintainer, tracked follow-up, removal criterion, and review milestone.
- [ ] Periodically review exclusions and remove obsolete entries.

Use `pytest.mark.xfail(strict=True)` only when a test represents a known, reproducible defect with an expected failure. Environmental skips must remain distinguishable from known functional defects.

#### 4.4.3 DICOM Test Portability

- [x] Remove the developer-specific absolute path dependency from `test_spacing_z.py`.
- [x] Replace the affected test data dependency with a synthetic DICOM fixture.
- [x] Ensure this test does not depend on personal clinical datasets.
- [ ] Retain `CRANIOZ_TEST_DICOM_PATH` only where an explicitly configured external reference dataset is still required by other tests.

#### 4.4.4 Production Flow Test Portability

- [ ] Review `test_flow_fixture_parity.py` and its dependency on the production `flows_root`.
- [ ] Determine whether production flow definitions should be available through a repository-managed test resource or another reproducible development configuration.
- [ ] Avoid developer-specific filesystem dependencies.
- [ ] Review broad exception handling in `_production_flows_root()` so unexpected configuration failures remain diagnosable rather than silently becoming environmental skips.

This item remains an identified follow-up. It is not represented as completed by the DICOM portability work.

#### 4.4.5 Static Quality Enforcement

- [x] Preserve Ruff lint and format validation.
- [x] Preserve strict mypy validation.
- [x] Remove reviewed, unused mypy configuration sections.
- [x] Align documented local validation commands with the commands used by CI.
- [ ] Continue ensuring that local and CI checks remain equivalent when workflows change.

#### 4.4.6 Coverage Ratchet Preparation

The initial measured global coverage reference is 85%. This is a baseline, not an automatically enforced threshold.

- [x] Inspect the existing coverage configuration, including branch coverage.
- [ ] Confirm repeatability of the coverage measurement across supported environments.
- [ ] Define how new and modified code will be evaluated.
- [ ] Identify critical modules requiring stronger coverage.
- [ ] Prepare a coverage ratchet proposal.
- [ ] Avoid raising global thresholds above the measured baseline without evidence.

### 4.5 Deliverables

- Documented temporary test-exclusion policy and register.
- Portable synthetic DICOM test fixture.
- Reproducible production flow fixture strategy.
- Defined local quality validation workflow.
- Coverage ratchet proposal.

### 4.6 Acceptance Criteria

- Existing tests can be executed through documented commands.
- Temporary exclusions have explicit reasons and removal criteria.
- Local quality checks do not modify source files.
- Existing static quality standards remain enforced.
- New changes cannot silently reduce established quality.
- Tests that require production resources fail diagnostically or use an explicitly governed environmental skip.

## Phase 2 — Basic GitHub Actions CI

**Status:** Complete

**Objective:** Introduce automated quality validation on Linux.

### 4.7 Activities

#### 4.7.1 Workflow Structure

The GitHub Actions workflow is maintained under `.github/workflows/`.

- [x] Run on relevant pull requests targeting `main`.
- [x] Run on pushes to `main`.
- [x] Use a native Ubuntu runner.
- [x] Install Python and uv.
- [x] Synchronize dependencies using the lockfile.
- [x] Execute static quality checks.
- [x] Execute the test suite.
- [x] Associate execution results with the corresponding commit or pull request.

#### 4.7.2 Initial Quality Jobs

- [x] Dependency installation using `uv sync --locked --extra dev`.
- [x] Ruff lint validation.
- [x] Ruff formatting validation.
- [x] Strict mypy validation.
- [x] Pytest execution.
- [ ] Coverage reporting, deferred until execution and reporting behavior are stabilized.

Qt-based tests use the appropriate offscreen configuration. Linux runner dependencies required by Qt, VTK, and software OpenGL are installed explicitly.

#### 4.7.3 Failure Handling

- [x] Mandatory quality checks fail the workflow when they fail.
- [x] Skipped tests remain visible in test output.
- [x] CI results are traceable to the corresponding commit or pull request.
- [x] CI success is not interpreted as evidence of clinical validation.

### 4.8 Deliverables

- [x] Initial Linux GitHub Actions workflow.
- [x] Successful Linux CI execution.
- [x] Automated test and static quality results.
- [x] Cross-platform workflow subsequently consolidated under Phase 3.

### 4.9 Acceptance Criteria

- [x] CI runs automatically on relevant changes.
- [x] Dependency installation is reproducible.
- [x] Static checks and tests execute successfully.
- [x] Failures are visible and traceable.
- [x] No developer-specific datasets or credentials are required.

## Phase 3 — Cross-Platform CI and Branch Governance

**Status:** Partially Complete

**Objective:** Provide automated validation on the supported operating systems and establish repository-level merge governance.

### 4.10 Activities

#### 4.10.1 CI Matrix

The current validated matrix is:

| Operating system | Python 3.12 | Python 3.13 |
|---|---|---|
| Ubuntu | Validated | Deferred; non-blocking |
| Windows | Validated | Deferred; non-blocking |

- [x] Implement Linux CI using a native GitHub-hosted runner.
- [x] Implement Windows CI using a native GitHub-hosted runner.
- [x] Validate both operating systems with Python 3.12.
- [x] Use locked dependency installation.
- [x] Execute Ruff, Ruff format, mypy, and pytest on both operating systems.
- [ ] Evaluate Python 3.13 compatibility when justified by dependency readiness and project priorities.

Python 3.13 is explicitly deferred. It is not required for the current CI acceptance criteria or for merging changes.

#### 4.10.2 Cross-Platform Validation

- [x] Dependency installation on Linux and Windows.
- [x] Filesystem and Git line-ending behavior relevant to Windows checkout.
- [x] DICOM test portability for the synthetic fixture introduced in Phase 1.
- [x] Qt offscreen compatibility in CI.
- [x] Execution of the test suite on both operating systems.
- [ ] Continue investigating any platform-specific skips or limitations, including production flow fixture parity.
- [ ] Expand targeted persistence, serialization, and platform-specific tests when gaps are identified.

The Windows workflow includes an explicit Git line-ending configuration to ensure consistent checkout behavior.

#### 4.10.3 Branch Governance

- [ ] Configure GitHub branch protection or repository rulesets for `main`.
- [ ] Identify the exact required status checks corresponding to the Linux and Windows CI jobs.
- [ ] Require successful CI checks before merging pull requests.
- [ ] Define direct-push and bypass permissions according to the project's maintenance policy.
- [ ] Document the branch protection policy.

The presence of working CI workflows does not by itself establish branch protection. This activity remains pending until repository settings are configured and verified.

### 4.11 Deliverables

- [x] Linux and Windows CI workflows.
- [x] Python 3.12 validation on both operating systems.
- [ ] Required GitHub status checks.
- [ ] Documented branch protection policy.
- [ ] Optional Python 3.13 compatibility evaluation, if approved.

### 4.12 Acceptance Criteria

- [x] Linux and Windows CI jobs execute successfully on Python 3.12.
- [x] Platform-specific workflow configuration is documented.
- [ ] Required checks are enforced before merging.
- [x] CI results are associated with the corresponding pull request and commit.
- [ ] Any future supported Python version is explicitly selected and validated before being declared supported.

## Phase 4 — Progressive Quality Hardening

**Status:** Pending

**Objective:** Improve quality enforcement progressively while reducing technical debt. This phase builds on the established baseline and CI infrastructure; it must not introduce arbitrary thresholds or unnecessary tooling.

### 4.13 Activities

#### 4.13.1 Coverage Governance

Establish reliable, measurable coverage controls before enforcing thresholds.

Activities:

- Confirm repeatability of line and branch coverage measurements.
- Preserve the measured 85% global coverage as a reference, not as an assumed gate.
- Define coverage evaluation for new and modified code.
- Identify critical modules and architectural areas that require stronger coverage.
- Evaluate coverage by architectural layer and subsystem.
- Introduce thresholds only after documenting their rationale and verifying measurement stability.
- Prevent regressions against accepted baselines.
- Increase thresholds gradually when supported by evidence.
- Avoid relying exclusively on a global coverage percentage.

Priority areas include domain logic, application commands and use cases, persistence, data import, geometry, and imaging.

No coverage threshold is to be introduced merely to increase a percentage. Coverage must be interpreted alongside test assertions, behavioral relevance, and risk.

#### 4.13.2 Test Reliability

Improve the determinism, diagnostic quality, and maintainability of the test suite.

Activities:

- Increase meaningful unit and integration test coverage.
- Reduce unjustified skips and remove obsolete quarantine entries.
- Improve deterministic and isolated fixtures.
- Reduce dependencies on developer-specific filesystems, datasets, and environment variables.
- Make environmental prerequisites explicit.
- Ensure unexpected setup and configuration errors are not silently converted into skips.
- Review test execution time and identify slow or unstable tests.
- Improve failure diagnostics and reproducibility.
- Keep synthetic, public, or appropriately anonymized test data separate from personal clinical data.

#### 4.13.3 Domain and Geometry Validation

Strengthen engineering tests for domain rules, mathematical operations, and spatial invariants.

Activities:

- Identify critical domain invariants and encode them as tests.
- Add property-based or parameterized tests where they provide meaningful coverage.
- Verify coordinate-system conversion consistency, including RAS/LPS boundary behavior.
- Verify rigid transformation invariants, such as preservation of distances and angles within defined numerical tolerances.
- Verify transformation composition and inverse behavior according to documented conventions.
- Test serialization and deserialization preservation for relevant domain and geometric data.
- Define tolerances explicitly and justify them according to numerical behavior.
- Keep engineering correctness tests separate from scientific accuracy studies and clinical validation.

These tests verify implementation properties. They do not establish clinical accuracy or suitability.

#### 4.13.4 Developer Quality Tooling

Evaluate lightweight local checks that prevent common mistakes before changes are committed.

Potential checks:

- Ruff lint.
- Ruff format validation or formatting workflow.
- Basic repository consistency checks.
- Other fast, deterministic checks justified by recurring issues.

Pre-commit integration may be evaluated. It must complement CI rather than replace it.

The local workflow should remain fast and predictable. Running the complete pytest suite or strict mypy on every commit is not a default requirement; execution frequency should be justified by runtime and developer feedback.

#### 4.13.5 Advanced Engineering Checks

Evaluate additional automated checks only when they provide measurable value and can be maintained reliably.

Potential areas:

- **Performance:** benchmarks and regression checks for identified critical operations.
- **Dependency security:** vulnerability monitoring and review of dependency updates.
- **Packaging:** installation and distribution validation.
- **Build:** build and artifact validation.
- **Static security analysis:** focused checks appropriate to the Python and Qt codebase.
- **Compatibility:** additional platform or interpreter checks when officially supported.
- **Repository integrity:** checks for generated artifacts, configuration consistency, and packaging metadata.

Each additional check must have a clear purpose, an owner or maintenance path, and actionable failure output. Avoid adding tools that duplicate existing checks without a demonstrated benefit.

### 4.14 Deliverables

- Documented coverage governance and progressive thresholds.
- Improved test reliability and deterministic fixtures.
- Domain and geometry invariant test strategy and implementation.
- Documented lightweight local validation workflow.
- Pre-commit integration decision and configuration, if justified.
- Additional engineering checks only where justified by measurable value.

### 4.15 Acceptance Criteria

- Coverage measurements are reproducible and interpreted by risk and architectural area.
- New or modified code follows documented coverage expectations.
- Critical modules have meaningful behavioral tests.
- Temporary exclusions are reviewed and progressively removed.
- Geometry and domain invariants have explicit, testable expectations where applicable.
- Local tooling remains maintainable and does not replace CI.
- Advanced checks produce actionable results and have a sustainable maintenance path.
- CI remains reliable and does not weaken existing architectural constraints.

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

Clinical and scientific validation must remain distinct from ordinary engineering CI checks. Passing unit, integration, property, or geometry-invariant tests does not establish clinical validity.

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

The following order defines the remaining execution sequence.

| Priority | Activity | Phase | Status |
|---|---|---|---|
| P0 | Establish and document the initial baseline | Phase 0 | Complete |
| P1 | Complete temporary test-exclusion governance | Phase 1 | In progress |
| P1 | Preserve portable synthetic DICOM tests | Phase 1 | Complete |
| P1 | Make production flow parity testing reproducible | Phase 1 | Pending |
| P1 | Finalize local quality ratchet and coverage proposal | Phase 1 | In progress |
| P2 | Implement and validate Linux GitHub Actions CI | Phase 2 | Complete |
| P3 | Implement and validate Windows CI on Python 3.12 | Phase 3 | Complete |
| P3 | Configure required branch checks and protection | Phase 3 | Pending |
| P3 | Evaluate Python 3.13 compatibility | Phase 3 | Deferred; non-blocking |
| P4 | Establish coverage governance and progressive gates | Phase 4 | Pending |
| P4 | Improve test reliability and reduce technical debt | Phase 4 | Pending |
| P4 | Add domain and geometry invariant tests | Phase 4 | Pending |
| P4 | Evaluate lightweight developer quality tooling | Phase 4 | Pending |
| P4 | Evaluate advanced engineering checks | Phase 4 | Pending |

## 8. Maintenance Responsibilities

The project maintainer is responsible for:

- Defining and reviewing quality criteria.
- Maintaining the QA architecture and documentation.
- Reviewing changes that affect quality gates.
- Approving exceptions and temporary exclusions.
- Reviewing CI failures and their causes.
- Managing technical debt.
- Ensuring that engineering validation remains distinct from clinical validation.
- Deciding when additional Python versions, tools, and quality gates are justified.

CI automation is responsible for executing the defined checks consistently and reporting their results.

The maintainer is not expected to manually reproduce every automated check after each successful CI execution.

## 9. Completion Criteria

### 9.1 Initial QA Infrastructure

The initial QA infrastructure is considered established when:

- [x] The reference baseline is documented.
- [x] Local quality checks are reproducible.
- [x] Linux CI executes automatically.
- [x] Windows CI executes automatically on Python 3.12.
- [x] CI uses locked dependencies and non-mutating checks.
- [ ] Quality exceptions and temporary exclusions have complete governance records.
- [ ] Required branch checks prevent unvalidated changes from being merged.
- [ ] CI execution and maintenance procedures are documented and current.

The core Linux and Windows CI workflows are implemented and have passed. The remaining unchecked items represent governance and documentation work, not a failure of the current CI jobs.

### 9.2 Full Quality Assurance Roadmap

The broader QA roadmap is complete only when:

- Phase 1 acceptance criteria are satisfied.
- Phase 2 acceptance criteria remain satisfied.
- Phase 3 branch governance is configured and verified.
- Phase 4 coverage, test reliability, domain/geometry validation, developer tooling, and justified advanced checks are implemented according to their acceptance criteria.

Clinical and scientific validation remains an independent, ongoing responsibility and is not completed by this engineering QA plan.

## 10. Related Documents

- `docs/adr/ADR-0019-independent-quality-assurance.md`
- `docs/development/standards/quality-assurance-baseline.md`
- `docs/development/standards/testing.md`