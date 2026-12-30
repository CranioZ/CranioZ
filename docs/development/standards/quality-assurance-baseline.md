# Quality Assurance Baseline

**Status:** Initial Baseline  
**Reference commit:** `6b0175343469f5c8a2472408070cc6de741b9e68`  
**Assessment date:** 2026-12-29  
**Platforms assessed:** Windows and Linux (Ubuntu 24.04 LTS on WSL 2)

## 1. Purpose

This document records the initial engineering quality baseline for CranioZ.

Its purpose is to establish a reproducible reference for automated quality assurance, independent of the developer's machine, operating system, or execution time.

The baseline provides evidence for:

- Test suite execution and stability.
- Static analysis and formatting compliance.
- Type checking.
- Test coverage, including branch coverage.
- Cross-platform compatibility.
- Known environmental limitations and temporary test exclusions.

This document describes the observed state of the repository at the reference commit. It does not establish clinical or scientific validation.

## 2. Reference Environment

### 2.1 Repository

| Property | Value |
|---|---|
| Repository | `CranioZ/CranioZ` |
| Reference commit | `6b0175343469f5c8a2472408070cc6de741b9e68` |
| Working tree | Clean |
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

## 3. Test Suite Baseline

### 3.1 Windows Results

| Metric | Result |
|---|---:|
| Passed | 3,262 |
| Skipped | 2 |
| Failed | 0 |
| Total collected | 3,264 |
| Execution time (`pytest -q`) | 251.56 seconds |
| Execution time (with coverage) | 416.39 seconds |

### 3.2 Linux Results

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

These exclusions must not be counted as successful validation.

### 4.2 DICOM Reference Dataset Unavailable on Linux

Test:

`tests/infrastructure/imaging/dicom/test_spacing_z.py`

The test uses a local reference DICOM dataset to verify that the Z-axis spacing is calculated from `ImagePositionPatient`, rather than relying on `SliceThickness`.

The Windows environment has the dataset available locally. Its current location is:

`C:\Users\JozeiasNote2026\Downloads\TC`

This path is a developer-local test resource and must not become a production dependency or be committed to the repository.

The test already supports an environment variable:

`CRANIOZ_TEST_DICOM_PATH`

On Linux, this variable was not configured and the reference dataset was unavailable.

**Classification:** Environment-dependent skip.

**Impact:** The DICOM spacing regression test was not executed on Linux.

**Follow-up:**

- Remove the machine-specific default path from the test.
- Retain explicit configuration through `CRANIOZ_TEST_DICOM_PATH`.
- Consider a synthetic DICOM fixture or a controlled public and anonymized reference dataset for reproducible automated execution.
- Ensure that GitHub Actions does not depend on developer-local clinical datasets.

The absence of this dataset does not indicate a failure in DICOM loading or spacing calculation.

### 4.3 Production Flow Directory Unavailable on Linux

Test:

`tests/integration/i18n/test_flow_fixture_parity.py`

The test compares localization keys in test fixtures against the production flow definitions.

The `AppPathResolver` derives its default production flow directory from:

`Path.home() / "Documents" / "CranioZ" / "Flows"`

The repository's default `paths.json` defines all path entries as `null`, so the resolver uses its platform-specific default directories.

The test initializes the resolver with `create=False`. Consequently, it skips when the production flow directory is not available.

**Classification:** Environment-dependent skip.

**Impact:** Production-to-fixture localization parity was not verified on Linux.

**Follow-up:**

- Determine whether production flow definitions should be available in the development environment.
- Ensure that the test's behavior is explicit and reproducible.
- Evaluate whether the production flow definitions can be supplied as a repository-managed test resource without introducing runtime dependencies on developer-specific directories.

The current result does not demonstrate a localization defect.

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

Observed Linux result:

```text
All checks passed!
929 files already formatted
```

The Windows formatting verification reported 930 files already formatted.

The difference in reported file counts is not currently associated with a formatting violation. Both environments completed the formatting check successfully.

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

The following configuration note was observed:

```text
unused section(s): module = ['cupy.*', 'cv2.*', 'numba.*', 'reportlab.*', 'scipy.*']
```

This is a configuration warning rather than a type-checking failure.

It should be reviewed separately, without weakening strict type checking.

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

The Linux coverage measurement was not repeated as part of this cross-platform assessment. Therefore, the 85% result remains the Windows reference measurement and must not be interpreted as a verified Linux coverage result.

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

This value is a reference measurement, not a permanent quality target.

Future coverage gates must:

- Be introduced only after the baseline is stable.
- Never exceed the measured baseline without an explicit justification.
- Prevent new code from reducing established coverage.
- Consider architectural layers and critical subsystems separately.
- Prioritize domain logic, application commands, persistence, and data import.
- Avoid rewarding superficial tests that increase coverage without meaningful assertions.

Coverage thresholds must be introduced progressively through the quality ratchet defined in ADR-0019.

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

The local DICOM reference dataset used during this baseline assessment is not part of the production configuration and must not be included in the repository.

## 10. Baseline Completion Status

| Assessment item | Status |
|---|---|
| Reference commit established | Complete |
| Windows test suite | Complete |
| Linux test suite | Complete |
| Windows Ruff validation | Complete |
| Linux Ruff validation | Complete |
| Windows mypy validation | Complete |
| Linux mypy validation | Complete |
| Windows global coverage | Complete |
| Windows architectural coverage analysis | Complete |
| Linux coverage comparison | Not performed |
| Linux environmental skips classified | Complete |
| Temporary toolbar skips documented | Complete |
| Cross-platform comparison | Complete |

The initial engineering baseline has been established for Windows and Linux.

The remaining limitations are documented and do not represent observed test failures.

The baseline can be used as the reference for the next quality assurance implementation phase, subject to the follow-up actions described in this document and ADR-0019.

## 11. Related Documents

- `docs/adr/ADR-0019-independent-quality-assurance.md`
- `docs/development/planning/quality-assurance-implementation-plan.md`

