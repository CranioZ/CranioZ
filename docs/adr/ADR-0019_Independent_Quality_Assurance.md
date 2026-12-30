# ADR-0019: Independent Quality Assurance and Automated Quality Gates

- **Status:** Proposed
- **Date:** 2026-12-28
- **Last Updated:** 2026-12-29
- **Decision Owners:** Project Maintainer
- **Scope:** Repository governance, development infrastructure, automated testing, and software quality assurance
- **Related Documents:**
    - `docs/development/planning/quality-assurance-implementation-plan.md`
    - `docs/development/standards/quality-assurance-baseline.md`

## 1. Context

CranioZ has an established development structure based on automated tests, static analysis, type checking, and
architectural documentation. However, these verification mechanisms currently depend primarily on manual execution by
the developer.

There is no centralized Continuous Integration (CI) infrastructure ensuring that every relevant change undergoes the
same verification procedures in a controlled and independent environment.

The current process presents several limitations:

- Verification depends on the developer's initiative.
- Results may vary according to the local development environment.
- Existing failures are not consistently classified or monitored.
- Static analysis and type-checking tolerances are not enforced through an independent mechanism.
- Test results are manually recorded and may become outdated.
- There is no automated mechanism preventing unverified changes from being integrated into the main branch.
- Compatibility across supported operating systems and Python versions is not continuously verified.

This creates a structural dependency: the person or agent implementing a change is also primarily responsible for
executing, interpreting, and reporting its verification.

The problem is therefore not merely the absence of CI. It is the absence of an independent, reproducible, and auditable
quality assurance process.

## 2. Decision

CranioZ shall establish an independent quality assurance infrastructure based on automated verification, with GitHub
Actions as its Continuous Integration platform.

The infrastructure shall progressively reduce dependence on developer-controlled validation and establish objective,
version-controlled criteria for accepting software changes.

The system shall follow these principles:

1. **Developer-independent validation:** Verification must execute automatically, independently of the developer's local
   environment and initiative.
2. **Reproducibility:** Verification environments must be configured using version-controlled dependencies and
   deterministic installation procedures whenever possible.
3. **Auditability:** Every verification result must be associated with the corresponding commit or Pull Request.
4. **Regression prevention:** Existing technical debt must not increase as a consequence of new changes.
5. **Progressive improvement:** Existing failures may be temporarily tolerated under explicit and measurable conditions,
   but the accepted debt must progressively decrease.
6. **Platform compatibility:** Supported operating systems and Python versions must be verified through automated
   execution.
7. **Separation of responsibilities:** Developers produce changes, automated infrastructure verifies objective criteria,
   and maintainers govern acceptance decisions.

## 3. CI Platform and Execution Environment

### 3.1. GitHub Actions

GitHub Actions shall be the primary CI platform.

Workflows shall be stored in the repository under:

`.github/workflows/`

Workflow definitions shall be version-controlled and reviewed together with other project changes.

The initial infrastructure shall prioritize the following events:

- Push to the main branch.
- Pull Request targeting the main branch.
- Manual workflow execution when necessary.

### 3.2. Native Runners

The initial implementation shall use GitHub-hosted native runners.

Supported environments shall progressively include:

- Ubuntu Linux.
- Microsoft Windows.

Docker and container-based execution are explicitly excluded from the initial implementation.

The decision to use native runners prioritizes direct verification of operating-system compatibility and reduces
unnecessary infrastructure complexity.

### 3.3. Python Environment Management

Python dependencies shall be managed through the existing `uv` configuration.

The committed `uv.lock` file shall be used to reproduce dependency installation.

The initial Python compatibility targets shall be:

- Python 3.12.
- Python 3.13.

CI environments shall use clean installations rather than relying on previously configured developer machines.

## 4. Quality Assurance Architecture

The quality assurance infrastructure shall progressively incorporate the following verification categories.

### 4.1. Static Analysis

Automated checks shall include:

- Ruff linting.
- Ruff formatting verification.
- Strict mypy type checking.

Existing violations shall be measured and controlled through explicit baselines.

### 4.2. Automated Testing

The test infrastructure shall include:

- Unit tests.
- Application and integration tests.
- Infrastructure tests.
- GUI tests using Qt offscreen execution when applicable.
- Complete test suite execution.

Tests shall execute using the project's established testing configuration.

Known failures shall be explicitly classified and monitored.

### 4.3. Coverage Monitoring

Coverage shall initially be monitored against a documented baseline.

The minimum coverage threshold shall be progressively established and enforced as the existing test suite becomes more
reliable.

Coverage percentages shall not replace assessment of test quality or meaningful behavioral verification.

Coverage measurement shall include branch coverage. Global coverage and architectural-layer coverage shall be treated as
separate indicators.

Architectural coverage classification must account for all relevant source directories before comprehensive layer-level
gates are established.

### 4.4. Platform Compatibility

The CI infrastructure shall progressively verify the project across the supported operating systems and Python versions.

Compatibility failures shall be reported separately from application-level test failures.

## 5. Regression Control: The Quality Ratchet

CranioZ shall adopt a regression-control principle referred to as the **Quality Ratchet**.

The ratchet establishes that existing technical debt may be temporarily tolerated, but new changes must not increase it.

The baseline shall represent the accepted state of the project at a specific commit and shall be progressively reduced.

### 5.1. Baseline Requirements

Separate baselines shall be maintained for:

- Pytest failures.
- Ruff violations.
- Mypy errors.
- Test coverage.

The baseline shall identify existing violations rather than relying exclusively on aggregate counts.

This prevents new violations from replacing resolved violations while preserving the same total.

Coverage baselines shall record both global and architectural-layer measurements. The classification rules and
measurement configuration must remain consistent between comparisons.

### 5.2. Regression Prevention

New changes shall not introduce additional violations beyond the accepted baseline.

The verification system shall compare the current results against the approved baseline.

A change that increases technical debt shall fail the corresponding quality gate.

Improvements shall be accepted when existing violations are resolved without introducing new ones.

### 5.3. Baseline Modification

Baseline modifications shall require explicit maintainer approval.

Baseline increases shall not be accepted as a routine mechanism for accommodating regressions.

Any exceptional modification must include a documented technical justification and an associated corrective plan.

## 6. Test Quarantine Policy

Known failing tests may be temporarily isolated through an explicit quarantine mechanism.

Where appropriate, pytest's `xfail(strict=True)` shall be used.

This mechanism provides two important guarantees:

- Known failures remain visible in test reports.
- Tests unexpectedly passing shall cause verification failure, requiring removal of the quarantine classification.

Each quarantined test shall have:

- A unique test identifier.
- A documented failure classification.
- A reference to an issue or investigation record.
- The date of quarantine.
- A defined removal criterion.

Quarantine shall not be used to conceal environmental failures or avoid investigating unexpected behavior.

The use of `skip` shall not replace the quarantine policy for known, reproducible failures.

Existing skipped tests shall be separately documented and investigated. Their status must not be confused with passing
tests or with quarantined expected failures.

Quarantined and skipped tests shall remain part of the project's technical debt monitoring.

## 7. Pull Request and Main Branch Governance

The main branch shall progressively become a protected integration branch.

The target workflow shall require:

- Pull Requests for changes targeting `main`.
- Successful completion of mandatory CI checks.
- Review and approval according to the project's governance policy.

A Pull Request failing mandatory quality gates shall not be eligible for normal integration.

The maintainer remains responsible for reviewing architectural, functional, scientific, and clinical implications that
cannot be established through automated checks.

Branch protection shall be enabled after the CI pipeline has demonstrated sufficient reliability.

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
- Comparing results against approved baselines.
- Reporting failures and verification results.
- Associating evidence with commits and Pull Requests.
- Preventing normal integration when mandatory quality gates fail.

### 9.3. Project Maintainer

Responsible for:

- Defining and approving quality criteria.
- Approving baseline policies and exceptional deviations.
- Reviewing architectural and functional changes.
- Evaluating unresolved technical debt.
- Approving Pull Requests.
- Governing scientific and clinical validation requirements.

The maintainer shall not be required to manually execute routine verification procedures for every change.

## 10. Implementation Strategy

The infrastructure shall be implemented incrementally.

### Phase 0 — Baseline Assessment

Establish the actual quality state of the repository.

Activities:

- Identify the exact baseline commit.
- Record Python, uv, and dependency versions.
- Execute the complete test suite.
- Identify and classify skipped and failing tests.
- Measure Ruff and mypy violations.
- Record global test coverage.
- Calculate coverage by architectural layer.
- Inspect and document the effective coverage configuration.
- Preserve the reference results and associate them with the exact commit.
- Reproduce the baseline in Linux and investigate platform-specific differences.
- Classify remaining source directories for comprehensive architectural coverage reporting.

Deliverable: documented and reproducible initial quality baseline.

#### 10.1.1. Initial Baseline Assessment — 2026-12-29

The first baseline assessment was performed on Windows and is documented in:

`docs/development/standards/quality-assurance-baseline.md`

Reference commit:

`6b0175343469f5c8a2472408070cc6de741b9e68`

The repository working tree was clean when the reference commit was identified.

Observed environment:

| Component              | Result           |
|------------------------|------------------|
| Operating system       | Windows          |
| Python                 | 3.12.16          |
| pytest                 | 8.4.2            |
| PySide6 / Qt           | 6.12.0           |
| Coverage configuration | `pyproject.toml` |

Test results:

| Metric          | Result |
|-----------------|-------:|
| Passed          |  3,262 |
| Skipped         |      2 |
| Failed          |      0 |
| Total collected |  3,264 |

The two skipped tests are associated with toolbars temporarily disabled in Block 5.5 and require continued tracking.

Static quality results:

| Tool        | Result                        |
|-------------|-------------------------------|
| Ruff check  | Passed                        |
| Ruff format | 930 files formatted           |
| mypy        | No errors in 464 source files |

Coverage results:

| Metric                   | Result |
|--------------------------|-------:|
| Statements               | 27,817 |
| Missed statements        |  3,174 |
| Branches                 |  6,630 |
| Partial branches         |  1,252 |
| Global combined coverage |    85% |

Initial directory-based coverage measurements:

| Layer          | Coverage |
|----------------|---------:|
| Domain         |   92.52% |
| Application    |   86.72% |
| Infrastructure |   84.37% |
| UI             |   89.34% |

Coverage.py branch measurement is enabled. The current configuration has `fail_under = 0.0`, so no minimum coverage gate
is enforced.

These results establish an initial Windows measurement baseline. They do not yet constitute a fully validated
cross-platform baseline.

The following activities remain pending:

- Reproduce the baseline on Linux.
- Classify `editors/`, `modules/`, `settings/`, and `config/` within the architectural coverage model.
- Confirm comparable results across supported environments.
- Complete the documentation of skipped-test resolution criteria.

No minimum coverage threshold shall be established until the baseline classification and reproducibility requirements
have been addressed.

### Phase 1 — Local Regression Ratchet

Establish local mechanisms for controlling technical debt.

Activities:

- Introduce explicit violation baselines.
- Implement test quarantine.
- Prevent increases in accepted violations.
- Integrate regression checks into the local development workflow.
- Preserve stable violation identities and documented exceptions.

Deliverable: executable local regression-control mechanisms.

### Phase 2 — Basic GitHub Actions CI

Establish the first independent CI workflow.

Activities:

- Create the initial GitHub Actions workflow.
- Configure Ubuntu runners.
- Install Python and uv.
- Execute Ruff, mypy, and Pytest.
- Configure Qt offscreen execution where applicable.
- Publish verification results.

Deliverable: automated CI execution for relevant repository changes.

### Phase 3 — Platform Compatibility and Branch Protection

Expand the verification environment.

Activities:

- Introduce Windows runners.
- Expand the Python matrix to versions 3.12 and 3.13.
- Evaluate compatibility-related failures.
- Configure branch protection and mandatory status checks.
- Establish the branch → Pull Request → merge workflow.

Deliverable: protected integration workflow with automated platform verification.

### Phase 4 — Progressive Quality Hardening

Gradually strengthen quality requirements.

Activities:

- Reduce existing violation baselines.
- Establish and enforce coverage thresholds.
- Introduce pre-commit where appropriate.
- Expand integration and performance testing.
- Introduce dedicated scientific and clinical validation workflows.

Deliverable: progressively hardened and extensible quality assurance infrastructure.

## 11. Consequences

### 11.1. Positive Consequences

- Reduced dependence on developer-controlled validation.
- Earlier detection of regressions.
- Reproducible verification environments.
- Objective and auditable quality evidence.
- Improved confidence in Windows compatibility.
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
- Existing failures may initially prevent some quality gates from passing until the baseline and quarantine mechanisms
  are established.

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

Public and anonymized datasets shall be preferred for automated testing and validation.

## 13. Acceptance Criteria

This architectural decision shall be considered implemented when:

1. A documented baseline exists and can be reproduced.
2. Architectural coverage classification and measurement rules are documented.
3. Regression-control mechanisms are operational.
4. GitHub Actions executes mandatory quality checks independently.
5. Verification results are associated with commits and Pull Requests.
6. Linux and Windows compatibility checks are operational.
7. Python 3.12 and 3.13 are included in the supported verification matrix.
8. Mandatory quality checks are enforced before normal integration into `main`.
9. Existing technical debt is monitored through explicit baselines.
10. Engineering quality and clinical validation have distinct acceptance criteria.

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

**Decision status:** Proposed.

This ADR establishes the architectural direction for independent quality assurance in CranioZ. Implementation details,
operational procedures, and phase-specific acceptance criteria are defined in the associated implementation plan.