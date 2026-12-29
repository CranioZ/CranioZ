# Quality Assurance Implementation Plan

**Related ADR:** ADR-0019 — Independent Quality Assurance  
**Status:** Proposed  
**Target location:** `docs/development/quality-assurance-implementation-plan.md`

---

## 1. Purpose

This document defines the practical implementation plan for the independent quality assurance infrastructure adopted in ADR-0019.

The objective is to make CranioZ quality checks reproducible, automated, traceable, and independent of the developer's local environment.

The plan establishes an incremental transition from manually executed checks to an automated Continuous Integration (CI) workflow using GitHub Actions and native GitHub-hosted runners.

Implementation must be gradual. Existing technical debt must be measured and controlled before stricter quality requirements are introduced.

## 2. Guiding Principles

The implementation must follow these principles:

1. **Independent verification:** Quality checks must run independently of the developer's machine.
2. **Reproducibility:** The same commit and dependency lockfile must produce comparable validation results.
3. **Incremental adoption:** Existing failures must be measured and controlled rather than hidden or ignored.
4. **Traceability:** Every exception must have an identifiable reason, owner, and removal criterion.
5. **Automation:** CI must execute objective checks automatically for relevant pull requests and branch updates.
6. **Human responsibility:** Automated checks support, but do not replace, architectural review and scientific or clinical validation.
7. **Minimal infrastructure:** Prefer native GitHub Actions runners and existing Python tooling. Docker is not required.
8. **Maintainability:** Prefer simple workflows and configurations that can be understood and maintained by the project team.

## 3. Scope

### 3.1 Included

- Repository and tooling assessment.
- Establishment of a reproducible quality baseline.
- Automated formatting and linting checks.
- Static type checking.
- Automated test execution.
- Coverage measurement and progressive enforcement.
- Linux and Windows compatibility checks.
- GitHub Actions workflows.
- Pull request quality gates.
- Main branch protection.
- Technical debt tracking and controlled reduction.
- Documentation of validation procedures and exceptions.

### 3.2 Excluded from the Initial Implementation

The following activities are outside the initial scope:

- Docker-based CI environments.
- GPU-dependent validation.
- Clinical certification or regulatory approval.
- Automated certification of segmentation accuracy.
- Automated validation of surgical planning outcomes.
- Mandatory performance thresholds before reliable benchmarks exist.
- Complete elimination of existing technical debt before CI adoption.

These activities may be addressed in subsequent development stages.

## 4. Responsibilities

| Role | Responsibilities |
|---|---|
| Developer or coding agent | Implement changes, run relevant local checks, investigate failures, and provide evidence in pull requests. |
| CI infrastructure | Execute automated checks, preserve results, and report failures independently of the developer's environment. |
| Maintainer | Define quality policies, review pull requests, approve exceptions, and manage technical debt. |
| Scientific/clinical reviewer | Define and review scientific and clinical validation protocols when applicable. |

The maintainer should not need to manually execute every quality check or reproduce every developer environment. CI is responsible for routine automated verification.

## 5. Implementation Phases

## Phase 0 — Repository Assessment and Baseline

**Objective:** Establish the actual quality state of the repository before introducing automated enforcement.

### Tasks

1. Identify the exact commit used as the initial baseline.
2. Inspect the existing project configuration:
   - `pyproject.toml`
   - `uv.lock`
   - Test configuration.
   - Ruff configuration.
   - Mypy configuration.
   - Coverage configuration.
   - Existing scripts and development dependencies.
3. Verify the supported Python versions and current dependency compatibility.
4. Identify the current local development environment and relevant operating system dependencies.
5. Execute the complete test suite.
6. Repeat selected test executions to identify intermittent failures.
7. Execute the existing Ruff checks.
8. Execute the existing mypy checks.
9. Measure test coverage, where supported by the current configuration.
10. Record execution time and relevant environment information.
11. Classify observed failures.

### Failure Classification

Each failure must be assigned to an appropriate category:

| Category | Description |
|---|---|
| Code defect | Failure caused by incorrect project implementation. |
| Test defect | Failure caused by an incorrect or outdated test. |
| Environment | Failure caused by operating system, configuration, or environment differences. |
| Dependency | Failure caused by an installed package or incompatible dependency version. |
| Qt/VTK | Failure associated with GUI, rendering, graphics, or visualization infrastructure. |
| Intermittent | Failure that does not reproduce consistently. |
| Unknown | Failure whose cause has not yet been established. |

Failures classified as unknown must remain visible until investigated.

### Deliverables

- Initial quality baseline.
- Test execution report.
- Ruff report.
- Mypy report.
- Coverage report, if available.
- Failure classification register.
- Documented environment and commit information.

### Exit Criteria

Phase 0 is complete when:

- The baseline is associated with an exact commit.
- The relevant validation tools and configurations have been identified.
- Existing failures have been documented and classified.
- Intermittent failures have been distinguished from reproducible failures as far as practical.
- The project team has sufficient evidence to define the initial quality ratchet.

**Important:** No existing failure count or coverage percentage should be assumed in advance. The actual values must be measured during this phase.

## Phase 1 — Local Quality Ratchet

**Objective:** Prevent new technical debt while preserving visibility of existing problems.

### Tasks

1. Define which quality checks are mandatory.
2. Establish version-controlled baseline records for existing violations.
3. Define stable violation identities rather than relying exclusively on aggregate counts.
4. Define how each tool's results are compared against the approved baseline.
5. Establish an exception management policy.
6. Define the procedure for removing resolved violations from the baseline.
7. Document the local validation procedure.

### Baseline Management

The baseline must identify existing violations individually whenever the tool supports stable identification.

A baseline based only on total violation counts is insufficient: one violation could disappear while a new, unrelated violation is introduced without changing the total.

Each recorded exception should contain, where applicable:

- Unique identifier or stable violation signature.
- Tool and rule involved.
- Relevant file and location.
- Description of the issue.
- Reason for temporary acceptance.
- Responsible owner.
- Related issue or tracking reference.
- Review date.
- Removal criteria.

Baseline changes must be reviewed. They must not be automatically regenerated and accepted merely because a validation command produces a different result.

### Test Quarantine Policy

Known, deterministic test failures may be temporarily quarantined using `xfail(strict=True)` when appropriate.

Such cases must:

- Have a documented reason.
- Be associated with a tracking issue.
- Have an assigned owner.
- Include a review date and removal criteria.
- Remain visible in test reports.

`xfail(strict=True)` must not be used to conceal intermittent failures, environment setup problems, crashes, or failures whose cause is unknown.

An unexpected pass must be reported as a failure, prompting review and removal of the obsolete exception.

Quarantined tests must not be counted twice in the quality baseline. The project must distinguish between tests intentionally marked as expected failures and tests that fail unexpectedly.

### Deliverables

- Version-controlled quality baselines.
- Exception management policy.
- Test quarantine policy.
- Local validation instructions.
- Initial quality ratchet rules.

### Exit Criteria

- Existing violations are recorded and identifiable.
- New violations can be distinguished from accepted legacy debt.
- Exceptions have ownership and removal criteria.
- Baseline updates require review.
- The team can reproduce the defined checks locally.

## Phase 2 — Initial GitHub Actions Pipeline

**Objective:** Introduce independent automated validation using Linux runners.

### Tasks

1. Create the GitHub Actions workflow configuration.
2. Configure execution for relevant pull request and branch events.
3. Use a native GitHub-hosted Ubuntu runner.
4. Install the supported Python version.
5. Install and use `uv`.
6. Install dependencies from the committed lockfile.
7. Execute the approved Ruff checks.
8. Execute mypy.
9. Execute the relevant test suites.
10. Configure the Qt environment for headless execution where required.
11. Generate machine-readable test and coverage reports where supported.
12. Preserve useful reports as workflow artifacts.
13. Configure minimum workflow permissions.
14. Review third-party Actions and pin them to trusted versions or immutable references according to project policy.

### Recommended Job Separation

The initial workflow should separate checks according to their purpose:

| Job | Responsibility |
|---|---|
| Formatting and linting | Verify code formatting and Ruff rules. |
| Static typing | Execute mypy against the configured source scope. |
| Fast tests | Execute a reliable subset suitable for rapid feedback. |
| Full tests | Execute the complete automated test suite. |
| Reporting | Preserve test and coverage reports when applicable. |

The final job structure should be based on the actual test architecture and execution time measured in Phase 0.

Avoid excessive job fragmentation when it does not improve maintainability or feedback time.

### Qt and VTK Considerations

GUI-related tests must use an appropriate headless configuration when possible.

The implementation must distinguish between:

- Tests that can run without a graphical display.
- Tests that require Qt initialization.
- Tests that require VTK rendering capabilities.
- Tests that depend on platform-specific graphics infrastructure.

A headless configuration must not be assumed to provide equivalent validation for every rendering feature.

### Deliverables

- Initial GitHub Actions workflow.
- Automated Linux validation.
- Test and coverage artifacts, where applicable.
- Documented workflow execution procedure.

### Exit Criteria

- The workflow executes successfully on GitHub-hosted infrastructure.
- Checks are associated with the relevant commit.
- Pull requests receive visible validation results.
- Failures are reported clearly.
- The workflow does not depend on the developer's local machine.
- No Docker dependency has been introduced.

## Phase 3 — Platform Compatibility and Branch Governance

**Objective:** Expand independent validation and prevent unverified changes from entering the main branch.

### Tasks

1. Add Windows native runners.
2. Evaluate Python 3.12 and 3.13 compatibility.
3. Include only Python versions supported by the project's dependencies and declared compatibility policy.
4. Execute the relevant test suite across the selected platform matrix.
5. Investigate operating-system-specific failures.
6. Verify Qt and VTK behavior on supported platforms.
7. Configure GitHub branch protection or repository rulesets.
8. Require pull requests before merging into `main`.
9. Configure mandatory status checks.
10. Define the policy for exceptional administrative bypasses.

### Initial Platform Matrix

The intended matrix is:

| Operating System | Python |
|---|---|
| Ubuntu | 3.12 |
| Ubuntu | 3.13 |
| Windows | 3.12 |
| Windows | 3.13 |

This matrix is a target, not an unconditional compatibility claim. Each combination must first be verified against the project's dependencies and actual support requirements.

If a combination is not supported, document the reason and revise the matrix.

### Main Branch Governance

The `main` branch should require:

- Pull request review.
- Successful mandatory CI checks.
- Resolution of relevant review comments.
- No direct pushes under normal development conditions.

Administrative bypasses, if permitted, must be exceptional and documented.

### Deliverables

- Linux and Windows CI matrix.
- Verified Python compatibility matrix.
- Main branch protection configuration.
- Documented pull request and merge policy.

### Exit Criteria

- Supported platform combinations are validated automatically.
- Required checks are enforced before normal merges.
- The main branch cannot routinely receive unverified changes.
- Platform-specific failures are traceable to their execution environment.

## Phase 4 — Continuous Quality Improvement

**Objective:** Progressively reduce technical debt and introduce more advanced engineering validation.

### Tasks

1. Review the quality baseline periodically.
2. Remove resolved violations.
3. Reduce the number of accepted exceptions.
4. Tighten Ruff and mypy requirements progressively.
5. Introduce or increase coverage thresholds only when measurement is sufficiently stable.
6. Evaluate pre-commit hooks as a local convenience.
7. Introduce deterministic integration tests.
8. Establish performance benchmarks for selected operations.
9. Define regression thresholds based on measured behavior.
10. Preserve relevant benchmark and validation artifacts.
11. Develop separate scientific and clinical validation protocols.

### Coverage Policy

Coverage thresholds must not be arbitrary.

Before enforcing a minimum threshold:

- Confirm that coverage measurement is reliable.
- Identify the relevant test scope.
- Understand exclusions and generated files.
- Establish a representative baseline.
- Define how the threshold will increase over time.

Coverage is a measure of exercised code, not proof of correctness.

### Performance Validation

Performance tests should be introduced only after representative workloads and reproducible execution conditions have been defined.

Initial benchmarks should focus on important operations, such as:

- DICOM loading and processing.
- Volume operations.
- Segmentation-related computations.
- Mesh processing.
- Registration.
- Scene updates and visualization.

Thresholds must be based on measured baselines and should account for runner variability.

### Scientific and Clinical Validation

Scientific and clinical validation must remain distinct from ordinary engineering quality gates.

Potential future validation domains include:

- Geometric accuracy.
- Segmentation reproducibility.
- Registration accuracy.
- Anatomical landmark accuracy.
- Surgical movement and planning consistency.
- Numerical stability.
- Reproducibility of research results.

Each validation domain requires its own protocol, reference data, acceptance criteria, and qualified review.

Passing CI must never be interpreted as proof of clinical safety or effectiveness.

### Deliverables

- Reduced technical debt.
- Progressive quality thresholds.
- Integration and performance validation.
- Documented scientific validation strategy.
- Updated quality assurance documentation.

### Exit Criteria

Phase 4 is continuous rather than a final milestone. Its progress must be measured through baseline reduction, test reliability, improved coverage, and the maturity of validation protocols.

## 6. Developer Workflow

The intended development workflow is:

1. Create a feature branch.
2. Implement the change.
3. Execute relevant local checks.
4. Commit the change.
5. Open a pull request.
6. Allow GitHub Actions to execute the mandatory checks.
7. Inspect failures and reports.
8. Correct defects or document justified exceptions.
9. Request review.
10. Merge only after the required checks and reviews are complete.

The local environment provides rapid feedback. CI provides independent verification.

A developer should not need to manually reproduce the entire CI environment before every pull request.

## 7. Maintainer Workflow

The maintainer is responsible for governing the quality system rather than manually executing every validation step.

Routine responsibilities include:

- Reviewing pull requests.
- Evaluating architectural and domain-level changes.
- Approving or rejecting quality exceptions.
- Monitoring technical debt.
- Reviewing changes to quality baselines.
- Maintaining branch protection requirements.
- Deciding when stricter quality gates can be introduced.
- Reviewing scientific and clinical validation proposals.

The maintainer must ensure that automated checks remain relevant to the project's architecture and development priorities.

## 8. Security and Data Protection

The CI infrastructure must follow basic security practices:

- Use minimum required workflow permissions.
- Protect repository secrets.
- Avoid exposing secrets to untrusted pull request code.
- Review third-party Actions before adoption.
- Prefer trusted and pinned Action references.
- Avoid executing untrusted code with privileged credentials.
- Use public or anonymized datasets for automated tests.
- Never upload identifiable patient data as CI artifacts.
- Review artifact retention and access policies.

CI workflows must be treated as part of the project's software supply chain.

## 9. Risks and Mitigation

| Risk | Mitigation |
|---|---|
| Existing failures prevent CI adoption | Establish a measured baseline and introduce a quality ratchet. |
| Intermittent tests produce unreliable results | Repeat executions, investigate causes, and track flaky tests separately. |
| Qt/VTK tests behave differently across platforms | Classify test requirements and validate platform-specific behavior. |
| CI execution becomes too slow | Separate fast feedback from full validation and optimize based on measurements. |
| Baselines become a permanent repository for technical debt | Require ownership, review dates, and removal criteria. |
| Coverage thresholds encourage superficial tests | Evaluate test quality and meaningful assertions, not only percentages. |
| Workflow complexity becomes difficult to maintain | Prefer simple jobs and avoid unnecessary infrastructure. |
| CI success is interpreted as clinical validation | Maintain separate engineering and scientific/clinical validation criteria. |

## 10. Progress Tracking

The following table should be updated as implementation progresses.

| Phase | Description | Status |
|---|---|---|
| 0 | Repository assessment and baseline | Not started |
| 1 | Local quality ratchet | Not started |
| 2 | Initial Linux GitHub Actions pipeline | Not started |
| 3 | Windows compatibility and branch governance | Not started |
| 4 | Continuous quality improvement | Not started |

A phase must not be marked complete solely because its configuration files exist. Completion requires evidence that its acceptance criteria have been met.

## 11. Overall Acceptance Criteria

The initial quality assurance implementation is considered operational when:

- The repository has a documented and reproducible quality baseline.
- Existing technical debt is identifiable and controlled.
- New violations cannot silently increase accepted technical debt.
- GitHub Actions independently executes the mandatory checks.
- Supported Linux and Windows environments are validated.
- Pull requests require successful CI checks.
- The `main` branch is protected against routine unverified changes.
- Test and validation results are traceable to commits.
- Exceptions are documented and reviewed.
- The maintainer can govern quality without manually executing every routine check.

## 12. Maintenance

This document must evolve with the project.

Review it when:

- The Python support policy changes.
- Major dependencies are introduced or replaced.
- The testing architecture changes.
- New operating systems become supported.
- CI workflows are substantially modified.
- Quality gates or exception policies change.
- Scientific or clinical validation requirements are introduced.

Changes to mandatory quality policies must be reviewed and documented.

---

**End of document**