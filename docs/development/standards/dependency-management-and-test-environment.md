# Dependency Management and Test Environment Optimization

**Document type:** Development Standard and Implementation Specification  
**Project:** CranioZ  
**Status:** Implemented

## 1. Objective

Optimize CranioZ dependency management to reduce unnecessary installation requirements and development overhead without compromising application functionality, architecture, or test coverage.

The implementation must distinguish between:

- **Core dependencies:** Required for fundamental application operation.
- **Optional dependencies:** Required only by specialized features.
- **Development dependencies:** Required for development, testing, and static analysis.

Dependency removal must be justified by actual usage and measurable benefits. Large dependencies must not be removed if they are essential to the current architecture.

## 2. Dependency Classification

Inspect all declared dependencies and their actual usage before proposing changes.

The initial investigation must prioritize:

| Dependency | Direction | Status | Considerations |
|---|---|---|---|
| OpenCV | Optional | Implemented | Moved to `opencv` extra using `opencv-python-headless` to avoid Qt/VTK conflicts. |
| Numba | Optional | Implemented | Moved to `numba` extra; not used by the nucleus. |
| ReportLab | Optional | Implemented | Moved to `reporting` extra; PDF export is a specialized feature. |
| HTTPX | Optional | Implemented | Moved to `network` extra; restricted to optional network operations. |
| Pydantic | Optional | Implemented | Moved to `validation` extra; not used by the nucleus. |

Also review the remaining mandatory dependencies, particularly PySide6, VTK, NumPy, SciPy, and pydicom.

### Classification rules

- Runtime requirements belong in `[project.dependencies]`.
- Optional features belong in `[project.optional-dependencies]`.
- Development tools belong in `[dependency-groups]`.
- Avoid duplicate declarations and unnecessary dependency groups.
- Preserve Clean Architecture and domain independence from infrastructure libraries.

Do not pursue optionality when the expected benefit is marginal compared with the implementation and maintenance cost.

## 3. Import Isolation and Specialized Behavior

Optional dependencies must not be imported unconditionally by unrelated modules or during Core initialization.

Inspect import chains throughout `src/cranioz/`, particularly `domain/`, `application/`, `infrastructure/`, `ui/`, and `modules/`.

Use local imports, appropriate infrastructure boundaries, and explicit capability checks where necessary.

### 3.1. Numba

When Numba provides only numerical acceleration:

- Implement an equivalent NumPy fallback.
- Test both execution paths.
- Define and document operation-specific numerical tolerances.
- Verify numerical equivalence, including relevant boundary conditions.

Missing Numba must not disable functionality that NumPy can provide.

### 3.2. OpenCV

Evaluate `opencv-python-headless` as the preferred optional distribution.

Verify compatibility with PySide6, VTK, Linux, and Windows. Do not install both standard and headless OpenCV distributions in the same environment.

## 4. UV and Pytest Configuration

Use UV to maintain reproducible environments.

**Important:** `uv sync` installs the default development dependency group. Therefore, the actual minimal runtime installation requires `--no-dev`.

Expected installation scenarios:

```powershell
# Minimal runtime
uv sync --no-dev --locked

# Core development and testing
uv sync --locked

# Core tests without modifying the environment
uv run --no-sync pytest

# Complete environment
uv sync --all-extras --all-groups --locked
```

Adapt commands to the final configuration.

Regenerate `uv.lock` through UV; never edit it manually.

### 4.1. Test levels

Organize test execution into three logical levels:

| Level | Scope |
|---|---|
| Core | Tests that require only mandatory dependencies and development tools. |
| Extended | Tests requiring specific optional dependencies. |
| Full | Complete test suite with all required extras installed. |

Reuse existing Pytest markers wherever possible. Avoid unnecessary marker proliferation.

### 4.2. Collection and import isolation

Markers alone do not prevent collection-time import failures.

Review specialized tests for top-level imports of optional dependencies. Use local imports or `pytest.importorskip()` where appropriate.

In the Full environment, explicitly verify all expected optional dependencies before running tests. A broken installation must fail CI rather than produce misleading skips.

Create an automated test that imports all Core modules in the minimal environment. Application startup alone is insufficient to prove import isolation.

## 5. Baseline and Validation

Before modifying anything, establish a reproducible baseline.

The currently reported baseline is:

- 3,246 passing tests.
- 0 failing tests.
- 0 errors.
- 2 skipped tests.

Verify these figures against the current repository.

Record:

- Collected test node IDs.
- Passed, failed, and skipped test IDs.
- Collection errors and deselected tests.
- Coverage.
- Installation time and environment size.
- Pytest collection and execution times.
- Peak memory consumption, when practical.

After implementation, compare test IDs and individual results, not just total counts. Unexpected skips, missing tests, and collection errors must be investigated.

Preserve existing coverage requirements.

### 5.1. Static analysis

- Ruff must continue running in the development environment.
- Strict mypy must run in the complete environment with the relevant optional dependencies installed.
- Do not weaken static analysis configuration to accommodate missing dependencies.

### 5.2. Numerical validation

Validate both Numba and NumPy implementations using documented, operation-specific tolerances.

## 6. CI Integration

Adapt existing GitHub Actions workflows without changing the established infrastructure:

- Native Linux and Windows runners.
- Python and UV.
- No Docker requirement.

The CI should validate:

| Job | Requirements |
|---|---|
| Core | Standard development environment, Core tests, and Core module import verification. |
| Extended | Relevant extras and specialized tests. |
| Full | All extras, explicit dependency import checks, complete tests, baseline comparison, Ruff, and strict mypy. |

Keep the workflow matrix small and avoid redundant jobs.

## 7. Performance and Distribution Considerations

Measure performance before implementation and repeat the same measurements afterward.

Prioritize:

- Environment size.
- Installation time.
- Pytest collection time.
- Core and Full execution time.
- Memory consumption.

OpenCV and Numba deserve priority because they may contribute more significantly to installation and initialization overhead. HTTPX and Pydantic may offer smaller benefits.

Also investigate the intended distribution model:

- Conventional Python installation.
- Developer-managed environment.
- Desktop installer containing all runtime dependencies.

If the final installer bundles all dependencies, the primary benefits may be limited to development and CI rather than end-user installation.

Do not claim improvements without comparative measurements.

## 8. Implementation Workflow

The AI agent must follow this approval-based process.

### Phase 1 — Repository inspection and baseline

Inspect `AGENTS.md`, `pyproject.toml`, `uv.lock`, existing CI workflows, Pytest configuration, architecture documentation, and relevant source files.

Establish the complete test and performance baseline before making changes.

### Phase 2 — Dependency audit

Identify actual usage, import chains, transitive dependencies, installation impact, compatibility risks, and refactoring costs.

Present a dependency classification report.

### Phase 3 — Implementation proposal

Present:

- Audit findings.
- Proposed dependency classification.
- Exact files requiring modification.
- Required import isolation and fallback changes.
- Pytest and CI strategy.
- Performance expectations and risks.
- Validation commands.

**STOP AND WAIT FOR EXPLICIT USER APPROVAL.**

Do not modify project files before approval.

### Phase 4 — Implementation

Implement only approved changes. Preserve existing architecture, tests, and behavior. Update UV configuration and regenerate the lockfile.

### Phase 5 — Verification

Validate minimal, Core, Extended, and Full environments; compare test IDs and results against the baseline; run static analysis and platform checks; measure performance again.

### Phase 6 — Final report

Summarize modified files, dependency decisions, test results, baseline comparison, measured improvements, and remaining limitations.

## 9. Acceptance Criteria

The implementation is complete when:

1. Mandatory dependencies are justified by actual Core requirements.
2. Optional dependencies do not prevent Core initialization or module imports.
3. Numba has a validated NumPy fallback where applicable.
4. OpenCV distribution compatibility is verified.
5. Core, Extended, and Full test execution are operational.
6. Full validation detects missing or broken optional dependencies.
7. Test IDs, skips, and coverage are preserved against the baseline.
8. UV lockfile reproducibility is maintained.
9. Ruff and strict mypy remain successful.
10. Linux and Windows CI validation remain operational.
11. Before-and-after performance measurements are documented.

---

**Architectural principle:** Mandatory dependencies must represent actual requirements of the fundamental application. Specialized features should introduce their own dependencies when justified. Optimization must improve maintainability and resource efficiency without sacrificing scientific, clinical, or architectural integrity.