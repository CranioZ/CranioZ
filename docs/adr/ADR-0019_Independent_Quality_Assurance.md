# ADR-0019: Independent Quality Assurance and Automated Quality Gates

- **Status:** Accepted
- **Date:** 2026-12-28
- **Last Updated:** 2026-12-31
- **Decision Owners:** Project Maintainer
- **Scope:** Repository governance, development infrastructure, automated testing, and software quality assurance
- **Related Documents:**
    - `docs/development/planning/quality-assurance-implementation-plan.md`
    - `docs/development/standards/quality-assurance-baseline.md`
    - `docs/development/standards/testing.md`

## 1. Context

CranioZ has an established development structure based on automated tests, static analysis, type checking, and
architectural documentation. However, these verification mechanisms initially depended primarily on manual execution by
the developer.

This created several limitations:

- Verification depended on the developer's initiative.
- Results could vary according to the local development environment.
- Existing failures were not consistently classified or monitored.
- Static analysis and type-checking tolerances were not enforced through an independent mechanism.
- Test results were manually recorded and could become outdated.
- Unverified changes could be integrated into the main branch without mandatory automated checks.
- Compatibility across supported operating systems was not continuously verified.

The problem was therefore not merely the absence of CI. It was the absence of an independent, reproducible, and
auditable quality assurance process.

The project has since established GitHub Actions workflows for Linux and Windows. The initial cross-platform CI
implementation is operational, but several quality governance mechanisms remain incomplete.

## 2. Decision

CranioZ shall maintain an independent quality assurance infrastructure based on automated verification, using GitHub
Actions as its Continuous Integration platform.

The infrastructure shall progressively reduce dependence on developer-controlled validation and establish objective,
version-controlled criteria for accepting software changes.

The system shall follow these principles:

1. **Developer-independent validation:** Verification must execute automatically, independently of the developer's local
   environment and initiative.
2. **Reproducibility:** Verification environments must be configured using version-controlled dependencies and
   deterministic installation procedures whenever possible.
3. **Auditability:** Every verification result must be associated with the corresponding commit or Pull Request.
4. **Regression prevention:** New changes must not increase accepted technical debt.
5. **Progressive improvement:** Existing failures may be temporarily tolerated under explicit and measurable conditions,
   but accepted debt must progressively decrease.
6. **Platform compatibility:** Supported operating systems must be verified through automated execution.
7. **Separation of responsibilities:** Developers produce changes, automated infrastructure verifies objective criteria,
   and maintainers govern acceptance decisions.
8. **Proportionate enforcement:** Quality gates must be introduced progressively and must be supported by reproducible
   measurements.

## 3. CI Platform and Execution Environment

### 3.1. GitHub Actions

GitHub Actions is the project's CI platform.

Workflows are stored in:

`.github/workflows/`

Workflow definitions are version-controlled and reviewed together with other project changes.

The initial workflow is triggered by:

- Pushes to the `main` branch.
- Pull Requests targeting `main`.

The CI workflow executes the project's mandatory static analysis, formatting, type checking, and automated test suite.

### 3.2. Native Runners

The implementation uses GitHub-hosted native runners.

The currently configured environments are:

- Ubuntu Linux.
- Microsoft Windows.

Docker and container-based execution are excluded from the current CI architecture.

Native runners were selected to verify operating-system compatibility directly and avoid unnecessary infrastructure
complexity.

Linux execution includes the system dependencies required for Qt and VTK headless testing. Windows execution includes
configuration to prevent Git line-ending conversion from interfering with repository formatting checks.

### 3.3. Python Environment Management

Python dependencies are managed through the existing `uv` configuration.

The committed `uv.lock` file is used to reproduce dependency installation.

The officially validated Python version for the current CI configuration is:

- Python 3.12.

Python 3.13 is deferred. It is not part of the current mandatory compatibility matrix and its absence must not block the
current quality assurance roadmap.

Future Python versions may be introduced after an explicit compatibility assessment and corresponding CI validation.

CI environments must use clean installations rather than relying on previously configured developer machines.

## 4. Quality Assurance Architecture

The quality assurance infrastructure incorporates the following verification categories.

### 4.1. Static Analysis

Automated checks include:

- Ruff linting.
- Ruff formatting verification.
- Strict mypy type checking.

The current CI workflow executes these checks on both configured operating systems.

Existing violations must be measured and controlled through explicit baselines whenever baseline-based enforcement is
introduced.

### 4.2. Automated Testing

The test infrastructure includes:

- Unit tests.
- Application and integration tests.
- Infrastructure tests.
- GUI tests using Qt offscreen execution when applicable.
- Complete test suite execution.

Tests execute using the project's established testing configuration.

Known failures and skipped tests must be explicitly classified and monitored. A skipped test must not be interpreted as
a passing test.

### 4.3. Coverage Monitoring

Coverage is monitored against a documented initial baseline.

The current configuration enables branch coverage. The existing configuration does not enforce a minimum coverage
threshold.

The initial global coverage measurement is approximately 85%. This value is a historical baseline, not an enforced
acceptance threshold.

Coverage percentages must not replace assessment of test quality or meaningful behavioral verification.

Global coverage and architectural-layer coverage shall be treated as separate indicators.

Architectural coverage classification must account for all relevant source directories before comprehensive layer-level
gates are established.

No new minimum coverage threshold shall be imposed until:

- The measurement configuration is stable and reproducible.
- Relevant source directories are classified.
- Global and architectural-layer measurements are clearly distinguished.
- The impact of a proposed threshold has been evaluated.

Coverage governance is part of Progressive Quality Hardening.

### 4.4. Platform Compatibility

The current CI configuration verifies the project on Linux and Windows using Python 3.12.

Compatibility failures must be distinguishable from application-level test failures.

Additional operating systems or Python versions may be introduced when supported by an explicit compatibility decision
and validated dependencies.

## 5. Regression Control: The Quality Ratchet

CranioZ adopts a regression-control principle referred to as the **Quality Ratchet**.

The ratchet establishes that existing technical debt may be temporarily tolerated, but new changes must not increase it.

The baseline represents the accepted state of the project at a specific commit and must be progressively reduced.

The policy is adopted, but its complete automated enforcement remains pending.

### 5.1. Baseline Requirements

Separate baselines shall be maintained for:

- Pytest failures and relevant test exclusions.
- Ruff violations.
- Mypy errors.
- Test coverage.

The baseline should identify existing violations rather than relying exclusively on aggregate counts.

This prevents new violations from replacing resolved violations while preserving the same total.

Coverage baselines shall record global and architectural-layer measurements. Classification rules and measurement
configuration must remain consistent between comparisons.

### 5.2. Regression Prevention

New changes shall not introduce additional violations beyond the approved baseline.

The intended verification system shall compare current results against the approved baseline.

A change that increases technical debt shall fail the corresponding quality gate once that gate has been implemented and
enabled.

Improvements shall be accepted when existing violations are resolved without introducing new ones.

### 5.3. Baseline Modification

Baseline modifications require explicit maintainer approval.

Baseline increases shall not be accepted as a routine mechanism for accommodating regressions.

Any exceptional modification must include:

- A documented technical justification.
- Identification of the affected violations or measurements.
- An associated corrective plan.
- Explicit maintainer approval.

## 6. Test Exclusion and Quarantine Policy

Known failing tests may be temporarily isolated through an explicit quarantine mechanism.

Where appropriate, pytest's `xfail(strict=True)` shall be used.

This mechanism provides two important guarantees:

- Known failures remain visible in test reports.
- Tests unexpectedly passing cause verification failure, requiring removal of the quarantine classification.

Each quarantined test shall have:

- A unique test identifier.
- A documented failure classification.
- A reference to an issue or investigation record.
- The date of quarantine.
- A defined removal criterion.

Quarantine shall not be used to conceal environmental failures or avoid investigating unexpected behavior.

The use of `skip` shall not replace the quarantine policy for known, reproducible failures.

Existing skipped tests shall be separately documented and investigated. Their status must not be confused with passing
tests or quarantined expected failures.

Known exclusion categories and existing exclusions are documented in the testing standards. However, complete ownership,
follow-up criteria, and automated quarantine governance remain part of the implementation work.

Quarantined and skipped tests shall remain part of the project's technical debt monitoring.

## 7. Pull Request and Main Branch Governance

The `main` branch is the project's integration branch.

The target governance model requires:

- Pull Requests for changes targeting `main`.
- Successful completion of mandatory CI checks.
- Review and approval according to the project's governance policy.

A Pull Request failing mandatory quality gates shall not be eligible for normal integration.

The maintainer remains responsible for reviewing architectural, functional, scientific, and clinical implications that
cannot be established through automated checks.

The Linux and Windows CI workflows are operational. However, repository branch protection and mandatory status-check
enforcement remain pending configuration and verification.

Until branch protection is enabled, successful CI execution provides verification evidence but does not, by itself,
technically prevent direct integration into `main`.

## 8. Separation of Engineering Quality and Clinical Validation

CranioZ shall distinguish engineering quality assurance from scientific and clinical validation.

### 8.1. Engineering Quality Assurance

This category includes:

- Static analysis.
- Type checking.
- Automated tests.
- Integration verification.
- Operating-system compatibility.
- Dependency reproducibility.
- Coverage monitoring.
- Performance and regression testing.
- Packaging and build verification.
- Security-oriented engineering checks.

These criteria may be progressively automated through GitHub Actions.

### 8.2. Scientific and Clinical Validation

This category includes requirements such as:

- Geometric accuracy.
- Segmentation accuracy.
- Image registration accuracy.
- Anatomical correspondence.
- Surgical planning accuracy.
- Algorithmic performance under defined clinical conditions.
- Experimental reproducibility.
- Clinical workflow validation.

These requirements shall have dedicated validation protocols, datasets, acceptance criteria, and documented evidence.

Engineering tests involving coordinate systems, transformations, numerical tolerances, serialization, or geometric
invariants provide software verification evidence. They do not, by themselves, establish scientific validity or clinical
accuracy.

Passing engineering quality gates shall not be interpreted as proof of clinical safety, clinical effectiveness, or
regulatory compliance.

Clinical validation remains subject to appropriate scientific and professional assessment.

## 9. Responsibilities

Quality assurance shall follow a separation of responsibilities.

### 9.1. Developer or AI Coding Agent

Responsible for:

- Implementing requested changes.
- Following architectural and development guidelines.
- Executing relevant local checks during development.
- Investigating implementation-related failures.
- Preparing changes and supporting evidence for review.

Local verification remains useful but does not replace independent CI execution.

### 9.2. Automated CI Infrastructure

Responsible for:

- Preparing controlled execution environments.
- Running mandatory verification procedures.
- Reporting failures and verification results.
- Associating evidence with commits and Pull Requests.
- Enforcing configured quality gates.

Automated comparison against approved technical-debt baselines will be introduced as the corresponding mechanisms become
operational.

### 9.3. Project Maintainer

Responsible for:

- Defining and approving quality criteria.
- Approving baseline policies and exceptional deviations.
- Reviewing architectural and functional changes.
- Evaluating unresolved technical debt.
- Approving Pull Requests.
- Governing scientific and clinical validation requirements.
- Configuring and maintaining repository governance policies.

The maintainer shall not be required to manually execute routine verification procedures for every change.

## 10. Implementation Strategy

The infrastructure is implemented incrementally. Operational progress and phase-specific acceptance criteria are
maintained in the Quality Assurance Implementation Plan.

### Phase 0 — Baseline Assessment

**Status: Completed as an initial assessment; some classification and reproducibility work remains.**

The initial baseline was established using a clean Windows working tree and a reference commit.

Reference commit:

`6b0175343469f5c8a2472408070cc6de741b9e68`

The initial assessment recorded:

- Python 3.12.16.
- PySide6 / Qt 6.12.0.
- 3,262 passed tests.
- 2 skipped tests.
- 0 failed tests.
- Ruff check passed.
- Ruff formatting verification completed.
- Strict mypy passed across 464 source files.
- Approximately 85% global combined coverage.
- Branch coverage enabled.

Initial directory-based coverage measurements were:

| Layer          | Coverage |
|----------------|---------:|
| Domain         |   92.52% |
| Application    |   86.72% |
| Infrastructure |   84.37% |
| UI             |   89.34% |

These measurements are historical directory-based results. They do not establish a complete architectural coverage
classification.

The two skipped tests were associated with toolbars temporarily disabled in Block 5.5 and require continued tracking.

The initial baseline and its environment are documented in:

`docs/development/standards/quality-assurance-baseline.md`

Remaining activities include:

- Completing architectural classification of relevant source directories.
- Reviewing test exclusion ownership and resolution criteria.
- Maintaining consistent coverage measurement rules.
- Distinguishing historical baseline measurements from current CI results.

### Phase 1 — Local Quality Ratchet

**Status: Partially completed.**

Activities:

- Replace environment-dependent tests with portable fixtures where applicable.
- Document test exclusion categories and known exclusions.
- Remove unnecessary static-analysis exceptions.
- Maintain explicit quality baselines.
- Establish automated regression comparison.
- Introduce and govern test quarantine.
- Preserve stable violation identities and documented exceptions.

The DICOM spacing test was converted to use a synthetic DICOM series generated within the test environment, removing
dependence on a developer-specific absolute path.

Testing documentation includes an exclusion register for known categories.

Ruff and strict mypy checks are integrated into the CI workflow, and unnecessary mypy overrides have been removed.

The following work remains pending:

- Review production-flow fixture portability and parity.
- Complete governance metadata for existing exclusions.
- Implement executable local regression-control mechanisms.
- Implement automated comparison against approved violation baselines.
- Complete coverage governance preparation.

The existence of documentation and successful CI checks does not mean the full local Quality Ratchet is operational.

### Phase 2 — Basic GitHub Actions CI

**Status: Completed.**

The initial GitHub Actions infrastructure was established with:

- Version-controlled workflow definitions.
- Native GitHub-hosted runners.
- Python and `uv` setup.
- Locked dependency installation.
- Ruff linting.
- Ruff formatting verification.
- Strict mypy type checking.
- Pytest execution.
- Qt offscreen configuration where applicable.

Linux CI is operational.

### Phase 3 — Cross-Platform CI and Branch Governance

**Status: Partially completed.**

The CI workflow has been expanded to include:

- Ubuntu Linux runners.
- Microsoft Windows runners.
- Python 3.12.
- Native operating-system execution.
- Platform-specific environment configuration.
- Automated execution of static analysis, type checking, formatting, and tests.

The cross-platform workflow completed successfully in GitHub Actions.

Python 3.13 has been deferred and is not a current compatibility requirement.

The following activities remain pending:

- Configure branch protection for `main`.
- Require successful completion of the appropriate CI checks.
- Verify the resulting Pull Request and merge restrictions.

### Phase 4 — Progressive Quality Hardening

**Status: Pending.**

This phase will strengthen the quality infrastructure without introducing arbitrary or unsupported acceptance
thresholds.

It includes five work areas:

1. **Coverage Governance**
    - Confirm reproducibility of line and branch coverage.
    - Complete architectural source classification.
    - Assess coverage by module and architectural layer.
    - Establish gradual and evidence-based quality gates.

2. **Test Reliability**
    - Improve test determinism.
    - Review skipped and quarantined tests.
    - Improve fixture isolation and test diagnostics.
    - Monitor execution time and environmental dependencies.

3. **Domain and Geometry Validation**
    - Verify RAS/LPS coordinate transformations.
    - Test rigid transformation invariants.
    - Verify inverse and composition operations.
    - Validate serialization and numerical tolerances.
    - Distinguish engineering invariants from scientific and clinical acceptance criteria.

4. **Developer Quality Tooling**
    - Evaluate lightweight pre-commit checks.
    - Avoid unnecessarily duplicating the complete CI pipeline during every local commit.
    - Keep local tooling proportionate to its measurable benefit.

5. **Advanced Engineering Checks**
    - Evaluate performance and regression testing.
    - Review dependency security.
    - Verify packaging and build integrity.
    - Evaluate static security analysis.
    - Assess compatibility and repository integrity.

Each activity shall be introduced only when its scope, expected benefit, and acceptance criteria are sufficiently
defined.

Scientific and clinical validation remains a separate workstream and shall not be considered completed merely through
engineering quality hardening.

## 11. Consequences

### 11.1. Positive Consequences

- Reduced dependence on developer-controlled validation.
- Earlier detection of regressions.
- Reproducible verification environments.
- Objective and auditable quality evidence.
- Automated verification on Linux and Windows.
- Controlled reduction of existing technical debt.
- More reliable external contributions.
- Consistent verification of AI-generated changes.
- Infrastructure capable of supporting future scientific and clinical validation.

### 11.2. Negative Consequences and Trade-offs

- Initial implementation and maintenance effort.
- CI execution time and possible resource limitations.
- Additional work to resolve platform-specific dependency issues.
- Potential complexity associated with Qt and VTK headless execution.
- Need to maintain workflow definitions and third-party Actions.
- Existing failures may initially prevent some quality gates from passing until baseline and quarantine mechanisms are
  established.
- Additional governance work is required before branch protection and automated baseline enforcement are fully
  operational.

These trade-offs are considered acceptable given the project's long-term quality and reproducibility requirements.

## 12. Security and Reliability Considerations

The CI infrastructure shall follow security-conscious defaults.

Requirements include:

- Minimum necessary workflow permissions.
- Explicit permission declarations.
- Careful handling of secrets and credentials.
- Controlled use and maintenance of third-party Actions.
- Avoidance of privileged execution for untrusted Pull Request code.
- Review of dependency updates and workflow changes.

The CI system shall not require access to clinical patient data.

Synthetic, public, or appropriately anonymized datasets shall be preferred for automated testing and validation.

Clinical datasets and other sensitive patient information must remain outside the repository and CI environment unless a
separately approved governance process explicitly permits their use.

## 13. Acceptance Criteria

The implementation of this architectural decision shall be evaluated in two levels.

### 13.1. Initial CI Infrastructure

The initial CI infrastructure is considered operational when:

1. A documented initial quality baseline exists.
2. GitHub Actions executes independently of the developer's local environment.
3. Linux and Windows workflows execute the mandatory static analysis, formatting, type checking, and test suite.
4. Verification results are associated with commits and Pull Requests.
5. Dependency installation uses the committed lockfile.
6. CI execution does not require access to clinical patient data.

These initial infrastructure criteria have been achieved.

### 13.2. Complete Quality Assurance Roadmap

The broader quality assurance roadmap will be considered implemented when:

1. Baseline measurements and classification rules are reproducible.
2. Architectural coverage classification and measurement rules are complete.
3. Regression-control mechanisms are operational.
4. Test exclusion and quarantine governance is operational.
5. Automated quality gates prevent increases in accepted technical debt.
6. Mandatory CI checks are enforced through repository branch governance.
7. Existing technical debt is monitored through explicit baselines.
8. Engineering quality and clinical validation have distinct acceptance criteria.
9. Progressive Quality Hardening activities have defined and verified acceptance criteria.

Implementation progress and phase-specific acceptance criteria shall be maintained in:

`docs/development/planning/quality-assurance-implementation-plan.md`

## 14. References

- GitHub Actions documentation: https://docs.github.com/en/actions
- GitHub Actions workflow syntax: https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- GitHub protected
  branches: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- pytest documentation: https://docs.pytest.org/
- pytest xfail documentation: https://docs.pytest.org/en/stable/how-to/skipping.html
- Ruff documentation: https://docs.astral.sh/ruff/
- mypy documentation: https://mypy.readthedocs.io/
- uv documentation: https://docs.astral.sh/uv/

---

**Decision status:** Accepted.

This ADR establishes the architectural direction for independent quality assurance in CranioZ. The initial
cross-platform CI infrastructure is operational. Remaining implementation details, operational procedures, and
phase-specific acceptance criteria are defined in the associated Quality Assurance Implementation Plan.