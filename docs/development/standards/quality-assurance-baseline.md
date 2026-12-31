# Quality Assurance Baseline

**Status:** Initial Baseline — Updated 2026-12-31  
**Reference commit:** `6b0175343469f5c8a2472408070cc6de741b9e68`  
**Assessment date:** 2026-12-29  
**Last updated:** 2026-12-31  
**Platforms assessed:** Windows and Linux (Ubuntu 24.04 LTS on WSL 2); GitHub-hosted Linux and Windows CI runners

## 1. Purpose

This document records the initial engineering quality baseline for CranioZ and subsequent implementation evidence relevant to its interpretation.

Its purpose is to establish a reproducible reference for automated quality assurance, independent of the developer's machine, operating system, or execution time.

The baseline provides evidence for:

- Test suite execution and stability.
- Static analysis and formatting compliance.
- Type checking.
- Test coverage, including branch coverage.
- Cross-platform compatibility.
- Known environmental limitations and temporary test exclusions.
- The transition from local baseline assessment to independent GitHub Actions verification.

This document distinguishes historical measurements at the reference commit from later CI results. Later successful CI runs do not retroactively change the measurements recorded at the reference commit.

This document describes engineering quality. It does not establish clinical or scientific validation.

## 2. Reference Environment

### 2.1 Repository

| Property | Value |
|---|---|
| Repository | `CranioZ/CranioZ` |
| Reference commit | `6b0175343469f5c8a2472408070cc6de741b9e68` |
| Working tree | Clean when the reference commit was identified |
| Python target | 3.12 |
| Package manager | uv |
| Dependency lock | `uv.lock` |

### 2.2 Windows Environment

| Component | Version / Configuration |
|---|---|
| Operating system | Windows |
| Python | 3.12.16 |
| Pytest | 8.4.2 |
| PySide6 / Qt | 6.12.0 |
| Coverage.py | 7.17.2 |
| Ruff | Repository-locked version |
| mypy | Repository-locked version |

### 2.3 Linux Environment

| Component | Version / Configuration |
|---|---|
| Operating system | Ubuntu 24.04 LTS |
| Execution environment | WSL 2 |
| Architecture | x86_64 |
| Linux kernel | 6.18.58.1-1 |
| Python target | 3.12 |
| Package manager | uv 0.14.0 |
| Dependencies | Installed using `uv sync --locked --extra dev` |

The Linux environment was configured using the repository's locked dependencies.

### 2.4 Automated CI Environment

GitHub Actions workflows were subsequently established for native GitHub-hosted Linux and Windows runners.

The CI configuration uses Python 3.12 and installs dependencies from the committed lockfile. It executes Ruff linting, Ruff formatting verification, mypy, and the complete pytest suite.

The workflows include platform-specific configuration for Qt/VTK headless execution and Windows line-ending consistency.

The CI implementation is separate from the historical reference measurements in Sections 3–6.

## 3. Test Suite Baseline

### 3.1 Windows Results — Reference Commit

| Metric | Result |
|---|---:|
| Passed | 3,262 |
| Skipped | 2 |
| Failed | 0 |
| Total collected | 3,264 |
| Execution time (`pytest -q`) | 251.56 seconds |
| Execution time (with coverage) | 416.39 seconds |

### 3.2 Linux Results — Reference Commit

| Metric | Result |
|---|---:|
| Passed | 3,260 |
| Skipped | 4 |
| Failed | 0 |
| Total collected | 3,264 |
| Execution time | 165.18 seconds |

### 3.3 Cross-Platform Comparison

Both platforms executed the same reference commit and collected 3,264 tests.

The difference of two passed tests between Windows and Linux is explained by two additional environment-dependent skips on Linux.

No test failures were observed on either platform.

Execution times are recorded for reference only. They must not be interpreted as a direct performance comparison because the environments and hardware conditions differ.

### 3.4 Subsequent GitHub Actions Verification

After the reference baseline was established, GitHub Actions workflows were implemented for Linux and Windows.

The cross-platform workflow completed successfully, including:

- Dependency installation from `uv.lock`.
- Ruff linting.
- Ruff formatting verification.
- Strict mypy type checking.
- Pytest execution.

This successful run demonstrates that the configured CI checks execute successfully on the tested GitHub-hosted environments. It does not replace the historical test counts or coverage measurements recorded above.

The current CI compatibility target is Python 3.12. Python 3.13 is deferred and is not part of the mandatory verification matrix.

## 4. Skipped Tests and Environmental Limitations

Skipped tests are not considered passed tests. Each skip must have a documented reason and an appropriate follow-up action.

### 4.1 Temporary Toolbar Exclusions

Two tests are skipped on both platforms:

- `tests/integration/ui/editors/test_tomography_editor_active_view.py:124`
- `tests/integration/ui/editors/test_tomography_editor_active_view.py:147`

Reasons:

- View-level toolbars are temporarily disabled (Block 5.5).
- Editor-level toolbars are temporarily disabled (Block 5.5).

**Classification:** Temporary functional exclusions.

**Follow-up:** Re-enable these tests when the corresponding toolbar functionality is restored. The tests must pass before the associated functionality is considered complete.

These exclusions must not be counted as successful validation. Their ownership, tracking, and removal criteria remain subject to the test exclusion governance process described in `docs/development/standards/testing.md`.

### 4.2 DICOM Z-Spacing Test Portability

Test:

`tests/infrastructure/imaging/dicom/test_spacing_z.py`

The test verifies that Z-axis spacing is calculated from `ImagePositionPatient`, rather than relying on `SliceThickness`.

At the time of the initial baseline assessment, the test depended on a developer-local DICOM dataset and was skipped on Linux when that dataset was unavailable.

**Subsequent change:** The test was converted to use a synthetic DICOM series generated within the test's temporary directory. The fixture provides controlled slice positions and metadata, removing the dependency on a developer-specific absolute path and local clinical dataset.

**Classification:** Portability issue addressed.

**Current implication:** The test can execute without `CRANIOZ_TEST_DICOM_PATH` or a developer-local DICOM directory. This change improves engineering test portability; it does not constitute clinical validation of DICOM geometry.

### 4.3 Production Flow Directory and Fixture Parity

Test:

`tests/integration/i18n/test_flow_fixture_parity.py`

The test compares localization keys in test fixtures against the production flow definitions.

The `AppPathResolver` derives its default production flow directory from:

`Path.home() / "Documents" / "CranioZ" / "Flows"`

The repository's default `paths.json` defines all path entries as `null`, so the resolver uses its platform-specific default directories.

The test initializes the resolver with `create=False`. Consequently, it skips when the production flow directory is not available.

**Classification:** Environment-dependent skip.

**Impact:** Production-to-fixture localization parity is not guaranteed by the current portable test setup.

**Follow-up:**

- Determine whether production flow definitions should be available in the development environment.
- Ensure that the test's behavior is explicit and reproducible.
- Evaluate whether production flow definitions can be supplied as a repository-managed test resource without introducing runtime dependencies on developer-specific directories.
- Review `_production_flows_root()` and the associated exception-handling behavior as part of the portability investigation.

The current result does not demonstrate a localization defect. Production-flow fixture parity remains an open portability item.

## 5. Static Quality Baseline

### 5.1 Ruff

Commands:

```bash
uv run ruff check .
uv run ruff format --check
```

| Platform | Ruff check | Ruff format |
|---|---|---|
| Windows | Passed | Passed |
| Linux | Passed | Passed |

Observed Linux result at the reference baseline:

```text
All checks passed!
929 files already formatted
```

The Windows formatting verification reported 930 files already formatted.

The difference in reported file counts was not associated with a formatting violation. Both environments completed the formatting check successfully.

Subsequent GitHub Actions execution also completed Ruff linting and formatting verification on Linux and Windows.

The Windows workflow required explicit handling of Git line-ending conversion. The CI setup configures `core.autocrlf` to `false` before checkout so that repository formatting checks operate on consistent file contents.

CI must use non-mutating commands. Automatic formatting and fix operations must not be executed by validation jobs.

### 5.2 mypy

The repository configuration defines:

```toml
[tool.mypy]
python_version = "3.12"
files = ["src/cranioz"]
strict = true
```

Command:

```bash
uv run mypy
```

Both platforms reported:

```text
Success: no issues found in 464 source files
```

The initial configuration also produced an unused-section warning for module overrides:

```text
unused section(s): module = ['cupy.*', 'cv2.*', 'numba.*', 'reportlab.*', 'scipy.*']
```

This was a configuration warning rather than a type-checking failure.

**Subsequent change:** The unused mypy override sections were removed while retaining the necessary overrides for dependencies that still require them.

Strict type checking remains enabled. The removal of unused overrides did not require weakening strictness.

Subsequent GitHub Actions execution completed mypy successfully on both configured operating systems.

## 6. Test Coverage Baseline

Coverage was measured on Windows at the reference commit.

### 6.1 Global Coverage

| Metric | Result |
|---|---:|
| Statements | 27,817 |
| Missed statements | 3,174 |
| Branches | 6,630 |
| Partial branches | 1,252 |
| Combined line and branch coverage | 85% |

Coverage configuration:

- `branch = true`
- `source = ["src/cranioz"]`
- `data_file = ".coverage"`
- `fail_under = 0.0`
- `relative_files = false`

The coverage configuration excludes test files, `__main__.py`, `conftest.py`, documentation, and scripts according to the repository's `pyproject.toml`.

No minimum coverage gate is currently enforced.

The Linux coverage measurement was not repeated as part of the initial cross-platform assessment. Therefore, the 85% result remains the Windows reference measurement and must not be interpreted as a verified Linux coverage result.

### 6.2 Coverage by Architectural Layer and Subsystem

The following measurements were obtained on Windows.

| Architectural layer / subsystem | Coverage |
|---|---:|
| Domain | 92.52% |
| Application | 86.72% |
| Infrastructure | 84.37% |
| UI | 89.34% |
| Editors | 77.85% |
| Modules | 82.86% |
| Config | 97.16% |
| Settings | 100% |

These categories do not all represent equivalent architectural levels:

- `domain`, `application`, `infrastructure`, and `ui` are architectural layers.
- `editors` and `modules` are functional subsystems.
- `config` and `settings` are supporting components.

Their coverage values should be interpreted according to their respective roles rather than as a single architectural hierarchy.

### 6.3 Areas Requiring Attention

The initial coverage analysis identified several areas with comparatively low coverage.

Examples include:

- `editors/tool_properties/editor.py`
- `application/importing/handlers/other.py`
- `application/document.py`
- `application/image_2d.py`
- `application/vti.py`
- `domain/geometry/validation.py`
- `domain/material/assignment.py`
- `infrastructure/rendering/qt_opengl_config.py`
- `infrastructure/i18n/translation_service.py`

These results should guide subsequent test development.

Coverage alone does not establish correctness. Prioritization must consider architectural responsibility, clinical relevance, failure impact, and complexity.

## 7. Coverage Governance

The initial global coverage result is 85%.

This value is a reference measurement, not a permanent quality target or an enforced threshold.

Future coverage gates must:

- Be introduced only after the baseline is stable.
- Never accommodate a reduction in coverage without explicit justification.
- Prevent new code from reducing established coverage when the corresponding gate is implemented.
- Consider architectural layers and critical subsystems separately.
- Prioritize domain logic, application commands, persistence, and data import.
- Avoid rewarding superficial tests that increase coverage without meaningful assertions.

Coverage thresholds must be introduced progressively through the Quality Ratchet defined in ADR-0019.

The complete architectural classification and reproducible cross-platform coverage comparison remain pending. No minimum threshold is currently enforced.

## 8. Engineering Quality vs. Clinical and Scientific Validation

The current baseline evaluates engineering quality.

It does not establish clinical safety, clinical effectiveness, scientific validity, or regulatory compliance.

A separate validation strategy is required for clinically relevant functionality, including:

- DICOM geometry and spatial calibration.
- Image registration accuracy.
- Segmentation accuracy.
- Anatomical landmark localization.
- Three-dimensional reconstruction.
- Surgical planning measurements.
- Reproducibility of scientific results.

Clinical and scientific validation must use appropriate reference datasets, documented protocols, acceptance criteria, and evidence.

Engineering CI must not be presented as clinical certification.

## 9. Security and Data Governance

Automated quality assurance must follow these principles:

- Never use identifiable patient data in CI.
- Use synthetic, public, or appropriately anonymized datasets.
- Keep developer-specific datasets outside the repository.
- Avoid committing absolute local filesystem paths.
- Protect CI secrets and restrict their availability to trusted workflows.
- Use least-privilege permissions for GitHub Actions.
- Review third-party Actions before adoption.
- Treat code from untrusted pull requests as untrusted input.

The local DICOM reference dataset used during the initial baseline assessment is not part of the production configuration and must not be included in the repository.

The synthetic DICOM fixture introduced for the Z-spacing test is suitable for deterministic engineering tests and does not contain patient-identifiable information.

## 10. Baseline Completion Status

| Assessment item | Status |
|---|---|
| Reference commit established | Complete |
| Windows test suite at reference commit | Complete |
| Linux test suite at reference commit | Complete |
| Windows Ruff validation | Complete |
| Linux Ruff validation | Complete |
| Windows mypy validation | Complete |
| Linux mypy validation | Complete |
| Windows global coverage | Complete |
| Windows layer/subsystem coverage measurements | Complete |
| Linux coverage comparison | Not performed |
| Initial Linux environmental skips classified | Complete |
| Temporary toolbar skips documented | Complete; resolution pending |
| DICOM Z-spacing test portability | Addressed with synthetic fixture |
| Production-flow fixture parity portability | Pending |
| Cross-platform reference comparison | Complete |
| GitHub Actions Linux workflow | Operational; successful run recorded |
| GitHub Actions Windows workflow | Operational; successful run recorded |
| Python 3.13 CI verification | Deferred |
| Automated Quality Ratchet enforcement | Pending |
| Branch protection and mandatory status checks | Pending |
| Complete architectural coverage classification | Pending |

The initial engineering baseline has been established for Windows and Linux at the reference commit.

Subsequent GitHub Actions workflows provide independent verification on native Linux and Windows runners using Python 3.12. The successful CI run confirms the configured checks passed in that run; it does not establish Linux coverage equivalence or complete the remaining governance work.

The DICOM Z-spacing portability issue has been addressed through a synthetic fixture. Production-flow fixture parity, automated baseline enforcement, complete coverage governance, and branch protection remain open items.

The baseline can be used as the reference for subsequent quality assurance work, subject to the limitations and follow-up actions described in this document and ADR-0019.

## 11. Related Documents

- `docs/adr/ADR-0019-independent-quality-assurance.md`
- `docs/development/planning/quality-assurance-implementation-plan.md`
- `docs/development/standards/testing.md`