# Testing in CranioZ

## 1. Purpose

This document describes how CranioZ is tested: the tools, the structure, the levels, the conventions, and the boundaries of what is and is not covered.

It is intended for contributors who need to understand, extend, or review the test suite. It is not a tutorial on writing tests in general; it documents the specific decisions of this project.

This document also defines the relationship between local quality validation and the automated GitHub Actions workflows.

---

## 2. Tools

| Tool | Role |
|---|---|
| **pytest** | Test runner and assertion framework |
| **pytest-qt** | Qt widget testing, `QApplication` lifecycle, signal waiting |
| **pytest-cov** | Coverage measurement |
| **pytest-benchmark** | Performance benchmarks (opt-in, not part of the default suite) |
| **ruff** | Formatting, imports, style, and common lint errors |
| **mypy** | Static type checking |

### 2.1 Local quality validation

The following commands define the project's local quality validation workflow:

```bash
uv run ruff check .
uv run ruff format --check
uv run mypy
uv run pytest -q
```

A change is considered to have passed local quality validation only when all four checks pass.

These commands must be executed in the project's configured development environment, using the dependency versions defined by the lockfile.

### 2.2 Continuous integration

GitHub Actions provides automated quality validation on native Linux and Windows runners.

The current mandatory CI configuration uses:

- Python 3.12.
- Dependencies installed from `uv.lock`.
- Linux and Windows GitHub-hosted runners.
- Qt/VTK headless execution configuration.
- Non-mutating Ruff commands.
- Strict mypy type checking.
- The default pytest suite.

The CI workflow executes the same four quality checks defined in Section 2.1.

The CI environment must not depend on developer-specific datasets, local filesystem paths, or uncommitted configuration.

Python 3.13 compatibility is deferred. It is not currently part of the mandatory CI matrix.

### 2.3 Validation commands and mutation policy

Quality validation must not modify source files.

The following commands are appropriate for validation:

```bash
uv run ruff check .
uv run ruff format --check
uv run mypy
uv run pytest -q
```

Automatic formatting and fix operations, such as `ruff format` without `--check` and `ruff check --fix`, must be executed separately from CI validation.

---

## 3. Structure

The test tree is organized by test level and architectural or functional area. It does not require a strict one-to-one correspondence between source files and test files.

The following tree illustrates the principal groups. It is not an exhaustive inventory of the repository: ellipses mark groups with additional subdivisions, and subdirectories evolve as the project grows.

```text
tests/
├── architecture/
├── data/
│   └── fixtures/
├── fixtures/
├── infrastructure/
│   ├── i18n/
│   ├── imaging/
│   │   └── dicom/
│   ├── material/
│   ├── scene/
│   └── visualization/
├── integration/
│   ├── application/
│   ├── i18n/
│   ├── imaging/
│   ├── importing/
│   ├── scene/
│   └── ui/
│       ├── editors/
│       ├── home/
│       └── workspace/
├── performance/
├── ui/
│   └── editors/
│       └── tomography/
├── unit/
│   ├── application/
│   ├── config/
│   ├── domain/
│   ├── editors/
│   ├── infrastructure/
│   ├── modules/
│   ├── settings/
│   └── ui/
├── conftest.py
└── ...
```

Tests should be placed according to the behavior being validated, the dependencies involved, and the appropriate test level.

A source module may be covered by one or more test files. Conversely, a single test file may validate behavior involving multiple source modules.

The absence of a correspondingly named test file does not automatically indicate an uncovered module. Coverage and behavioral requirements should be used to identify actual testing gaps.

---

## 4. Levels

### 4.1 Unit tests

- **Location**: primarily `tests/unit/`.
- **Scope**: a single isolated unit — a function, a class, or a value object.
- **Characteristics**: fast, independent, deterministic, and focused on a well-defined contract.

Unit tests should avoid unnecessary dependencies on Qt, external services, real user data, or persistent filesystem state.

Temporary filesystem usage may be appropriate when filesystem behavior is itself part of the unit's contract, provided that the test remains isolated through fixtures such as `tmp_path`.

Examples:

- **test_project_id.py**: rejects empty values, equality by value, hashability.
- **test_layout_tree.py**: `LayoutTree.from_specs` builds the correct tree from a list of `AreaSpec`.
- **test_identity.py**: rejects whitespace-only `full_name`, accepts `photo_reference=None`.

### 4.2 Widget tests

- **Location**: editor UI tests are organized under `tests/ui/editors/` for the existing editor UI test group, and under `tests/integration/ui/editors/` for editor integration tests. Other widget tests live under `tests/unit/ui/` when they validate an isolated component or contract, or under `tests/integration/ui/` when they validate interactions between components or subsystems.
- **Scope**: the behavior of an isolated Qt widget or a small UI component (unit scope), or the interaction between multiple widgets/components (integration scope).
- **Qt runtime requirement**: a test that requires a running `QApplication` or `qtbot` needs the Qt application lifecycle; this is a runtime characteristic, not a test-level classification. A test requiring `QApplication` or `qtbot` is not automatically an integration test, and a test that does not require Qt runtime is not automatically a unit test. Importing a Qt module does not, by itself, make a test a widget test.

Examples:

- `test_area_widget.py`: empty area shows placeholder, multi-editor area shows tabs, `active_editor_changed` is emitted on tab switch.
- `test_toolbar.py`: clicking an action emits `tool_triggered`, toggling a `ToggleTool` changes state.

### 4.3 Integration tests

- **Location**: primarily `tests/integration/`, with additional specialized tests organized under relevant architectural or functional directories.
- **Scope**: the interaction between multiple components, adapters, services, or infrastructure boundaries.
- **Characteristics**: combine real components, may use `qtbot` or temporary filesystem resources, and test observable system behavior.

Integration tests should verify that components work together through their intended contracts. They should avoid dependence on developer-specific paths, private datasets, external services, or uncontrolled environment state.

Examples:

- `test_layout_builder.py`: `ModuleUISpec` → `LayoutBuilder.build()` → `BuildResult`, including editor creation via `EditorRegistry` and tree construction.
- `test_workspace.py`: `load_spec` materializes everything, `clear` removes everything, overlays are repositioned on layout change.

### 4.4 Infrastructure and adapter tests

- **Location**: `tests/infrastructure/` for project-owned adapters and their integrations; `tests/unit/infrastructure/` for isolated adapter units.
- **Scope**: the behavior of project-owned adapters and integrations with external systems and libraries.
- **Characteristics**: they may be implemented as unit tests when the adapter can be isolated, or as integration tests when the behavior depends on interactions between multiple components or external data formats.

Examples:

- `test_spacing_z.py` (`tests/infrastructure/imaging/dicom/`): verifies that `DicomSeriesReader` calculates Z spacing from `ImagePositionPatient` rather than relying on `SliceThickness`, using a synthetic DICOM series created with `pydicom` in `tmp_path`.
- DICOM parsing and metadata interpretation.
- Filesystem repository behavior.
- Application path resolution (`AppPathResolver`, `ProjectPathResolver`).
- VTK image adaptation.
- Serialization and persistence boundaries.

Tests must use synthetic data or controlled fixtures whenever practical. External datasets must not be required for the default test suite unless their use is explicitly documented and their availability is reliably managed.

The DICOM Z-spacing test was converted to a synthetic fixture to eliminate its previous dependency on a developer-local reference dataset.

---

## 5. Layer coverage

Tests follow the architectural boundaries while allowing the test level to reflect the behavior under validation.

| Area | Type | Typical test locations | What is validated |
|---|---|---|---|
| Domain | Architectural layer | `tests/unit/domain/` and relevant integration tests | Domain invariants (`ProjectId` non-empty, `ProjectMetadata` timezone ordering, cross-section rules in `Patient`) |
| Application | Architectural layer | `tests/unit/application/` and `tests/integration/application/` | Application contracts (`ProjectRepository` Protocol, `EventBus` dispatch), orchestration and use cases |
| Infrastructure | Architectural layer | `tests/unit/infrastructure/`, `tests/infrastructure/`, and relevant integration tests | Adapter behavior (`AppPathResolver`, `ProjectPathResolver`), persistence, DICOM handling, serialization and external-library integration |
| UI | Architectural layer | `tests/unit/ui/` and `tests/integration/ui/` | Widget behavior, layout composition, registry behavior and UI lifecycle |
| Editors | Functional subsystem | `tests/unit/editors/`, `tests/ui/editors/`, and `tests/integration/ui/editors/` | Editor UI behavior, lifecycle, and registry integration |
| Modules | Functional subsystem | `tests/unit/modules/` | Module specs, registration, and capability behavior |
| Config | Supporting component | `tests/unit/config/` | Configuration loading, schema validation, path resolution |
| Settings | Supporting component | `tests/unit/settings/` | Setting definitions, preferences, and defaults |

Architectural layers (Domain, Application, Infrastructure, UI) are distinct from functional subsystems (Editors, Modules) and supporting components (Config, Settings). This distinction is organizational: tests for all of them follow the same level conventions (unit or integration) described in Section 4.

The locations above describe the intended organization, not exclusive boundaries. A test may belong to a different directory when its scope or dependencies justify that placement.

A test requiring a running `QApplication` or `qtbot` has a Qt runtime requirement; this is separate from its classification as a unit or integration test. Tests that do not require Qt should remain runnable in environments without a graphical display.

---

## 6. Fixtures

Shared fixtures live in `tests/conftest.py`. More specialized fixtures may be defined in local `conftest.py` files or directly in test modules when their scope is limited.

### 6.1 qapp (session-scoped)

```python
@pytest.fixture(scope="session")
def qapp() -> QApplication:
    app = QApplication.instance()
    if isinstance(app, QApplication):
        return app
    return QApplication([])
```

Creating multiple `QApplication` instances breaks Qt. This fixture guarantees a single instance across the session.

### 6.2 Function-scoped fixtures

All other fixtures should generally be function-scoped to guarantee a clean state per test, unless a broader scope is explicitly justified.

- **Factories (`make_editor`, `make_area`)**: build objects with sensible defaults so each test declares only the fields that matter.
- **Registries (`tool_registry`, `theme_service`)**: pre-populated with default tools and services.
- **Environment (`workspace`, `area_manager`)**: a functional instance ready for use.

### 6.3 Temporary filesystem

Tests that touch the filesystem use `tmp_path` (provided by pytest) or another explicitly managed temporary resource.

No test should depend on the user's real home directory, real projects, or developer-specific paths.

Tests that require external resources must declare that dependency explicitly and must not silently rely on a developer's local environment.

### 6.4 Synthetic data

When practical, tests involving external data formats should generate synthetic inputs within the test itself.

Synthetic data should:

- Contain only the metadata and payload required by the behavior under test.
- Be deterministic and independent of external datasets.
- Use valid format identifiers and internally consistent metadata.
- Be created in temporary locations.
- Reproduce the relevant boundary condition or regression scenario.

For example, DICOM reader tests may generate synthetic DICOM instances using `pydicom` and `tmp_path`, rather than relying on a private CT dataset.

Synthetic data must be sufficiently realistic for the contract being tested. Simplified fixtures must not be interpreted as evidence of clinical or scientific validity.

---

## 7. Test conventions

### 7.1 Arrange-Act-Assert

Tests follow three explicit sections, separated by blank lines:

```python
def test_patient_age_with_birthday_already_occurred() -> None:
    # Arrange
    patient = _patient(birth_date=date(1990, 5, 12))

    # Act
    age = patient.age(at_date=date(2026, 6, 1))

    # Assert
    assert age == 36
```

### 7.2 One concept per test

A test name with "and" may indicate two independent behaviors that should be tested separately.

For example, `test_load_spec_builds_areas_and_registers_overlays` should be split into `test_load_spec_builds_areas` and `test_load_spec_registers_overlays` when the behaviors can fail independently.

If one assertion fails, the failure should point directly at the broken behavior.

### 7.3 Test the contract, not the implementation

A test must survive refactoring of private methods. It must break when the public contract changes.

Tests should not import or inspect private attributes of the code under test unless there is a specific, documented reason.

When a private attribute is referenced (for example, to verify that two extras dicts are distinct instances), the test explicitly documents the intent:

```python
# We reach into the private attribute only in the test to prove
# the invariant; production code never does this.
extras_a = a.persistent_state()["extras"]
extras_b = b.persistent_state()["extras"]
assert extras_a is not extras_b
```

### 7.4 Determinism

`time.sleep()` is prohibited. Asynchronous behavior is tested with `qtbot.waitSignal` or `qtbot.wait`.

No test should depend on:

- The system clock without a controlled time source.
- The network or an uncontrolled external service.
- Developer-specific paths or private datasets.
- The order of test execution.
- Global mutable state shared between tests.
- Uncontrolled random values.

When randomness is required, it must be seeded or otherwise controlled.

### 7.5 Frozen value objects

Tests verify immutability using `setattr` with a variable attribute name, not with direct assignment:

```python
def test_project_id_is_frozen() -> None:
    pid = ProjectId("abc")
    attr = "value"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(pid, attr, "other")
```

This pattern satisfies both mypy (which would reject direct assignment to a frozen attribute) and ruff (which rejects `setattr` with a constant attribute name, B010).

---

## 8. Contract tests

Protocols (e.g., `ProjectRepository`) are not concrete classes and cannot be instantiated. To validate the contract, the tests define an in-memory reference implementation that satisfies the Protocol and exercises every documented rule.

Examples:

- `ProjectRepository` is a Protocol. `InMemoryProjectRepository` is the reference implementation. `test_project_repository.py` validates the contract against it: `create` raises `ProjectAlreadyExists`, `get` raises `ProjectNotFound`, `list_metadata` returns `ProjectSummary` (not `Project`), etc.
- When the concrete implementation (`FilesystemProjectRepository`) is written, it is validated against the same contract tests. If it passes, it satisfies the Protocol's tested behavioral contract.

This is called a contract test: the test defines the expected behavior of any implementation, and every implementation is validated against this contract.

Passing contract tests does not establish that an implementation is correct in every possible scenario. They validate the documented behaviors covered by the contract suite.

---

## 9. Coverage

Coverage is measured with pytest-cov but is not pursued uniformly.

| Layer | Coverage target | Rationale |
|---|---|---|
| Domain | High (>90%) | Dense pure logic, invariants, cross-section rules |
| Application | High | Orchestration and contracts |
| Infrastructure | Selective | Adapters, filesystem boundaries, error translation and external-library integration |
| UI (widgets) | Integration-focused | Widgets that compose other widgets; pixel-level assertions are out of scope |
| UI (workspace composition) | Integration-focused | Layout composition, editor/area lifecycle |

Coverage percentages are indicators of which code paths have been exercised. They do not measure the quality of assertions, the correctness of expected results, or clinical validity.

The initial global line-and-branch coverage measurement was 85% on Windows at reference commit `6b0175343469f5c8a2472408070cc6de741b9e68`.

This value is a historical baseline, not a minimum threshold enforced by CI.

Coverage targets are goals for progressive improvement, not evidence that a specific threshold is already enforced by CI.

Coverage should be interpreted alongside architectural criticality, complexity, risk, and the quality of the tests.

Future coverage gates must be introduced progressively through the Quality Ratchet described in ADR-0019 and the Quality Assurance Implementation Plan. They must be based on reproducible measurements and meaningful test assertions.

Rule: if a behavior can be described in a sentence, it should have an appropriate test when that behavior is part of a defined project contract.

Examples:

- "PatientId rejects empty values." → test.
- "LayoutBuilder creates editors from editor_ids." → test.
- "The toolbar button is left-aligned." → not a test; design.

---

## 10. Out of scope

The following are intentionally not covered by the default automated test suite:

- **Visual design.** Colors, spacing, alignment. No pixel-level tests.
- **Performance.** `pytest-benchmark` measures specific hot paths; results are reviewed manually, not asserted as part of the default suite.
- **External library internals.** CranioZ does not duplicate the internal test suites of external libraries such as pydicom, VTK, OCCT, and CGAL; their correctness is the responsibility of those projects and is covered by their own test suites. This is distinct from **CranioZ integration testing**: project-owned adapters, integrations, data transformations, and domain behavior involving these libraries (for example, VTK image adaptation and DICOM metadata interpretation) are tested through the project's own contracts.
- **Configuration content.** `ConfigurationLoader` validates structure. The content of `app.json` and `paths.json` is reviewed according to the project's configuration and validation procedures.
- **Public API stability.** The project is in active development. API stability tests will be introduced when external plugins exist.

Automated engineering tests do not replace scientific or clinical validation. Geometric accuracy, segmentation performance, registration accuracy, anatomical validity, surgical planning accuracy, and clinical outcomes require dedicated validation methods, reference data, protocols, and appropriate evidence.

---

## 11. Definition of done

A piece is considered tested when:

- Every relevant public behavior has a corresponding test.
- The tests cover the documented invariants and expected failure conditions.
- `uv run ruff format --check` passes.
- `uv run ruff check .` passes.
- `uv run mypy` passes.
- `uv run pytest -q` passes, with any temporary exclusions explicitly documented in Section 13.
- No `time.sleep()` in the test suite.
- No unexplained flaky tests.
- No uncontrolled shared state between tests.
- Relevant coverage gaps have been evaluated.

For changes subject to the project's CI workflow, the corresponding GitHub Actions checks must also pass on the configured Linux and Windows runners.

A local pass does not replace CI verification. Likewise, a CI pass does not replace review of the change's functional and architectural correctness.

A piece does not move to the next until these conditions hold.

The Definition of Done applies to engineering quality. It does not imply scientific or clinical validation; those require dedicated validation protocols, datasets, and evidence (ADR-0019, Section 8; `quality-assurance-baseline.md`, Section 8).

---

## 12. Why this matters

CranioZ handles clinical data. A bug that corrupts a project can mean hours or days of lost surgical planning. A bug that miscalculates an osteotomy can compromise the quality of a surgical plan.

Automated tests protect software behavior and engineering quality. They are an essential defense against regressions, but they do not, by themselves, establish clinical validity, diagnostic accuracy, surgical planning accuracy, or patient safety.

Scientific and clinical validation require dedicated methods, reference datasets, measurable acceptance criteria, and appropriate evidence.

The question is not whether coverage is 100%. It is whether critical software behaviors are protected and whether the scientific and clinical claims made by the project are supported by appropriate validation.

In CranioZ, these responsibilities are addressed through distinct but complementary quality processes.

---

## 13. Temporary Test Exclusion Register

This register documents all temporarily excluded tests. Each entry includes the stable pytest node ID, classification, technical reason, responsible role, reference, review milestone, and concrete removal or reactivation criterion.

Decorators in test files contain only concise technical reasons; complete metadata lives here.

### Classification Legend

| Code | Meaning |
|---|---|
| ENV | Environment-dependent skip (external dataset, service, or configuration not available in a clean or CI environment) |
| TDF | Temporarily disabled functionality (feature intentionally disabled or deferred during development) |
| KFD | Known functional defect (reproducible failure with a tracking issue) |

Exclusions are an engineering-quality concern. Scientific and clinical validation are separate processes and do not alter this register.

### Register

| # | Test Node ID | Classification | Technical Reason | Responsible | Reference | Review Milestone | Removal / Reactivation Criterion |
|---|---|---|---|---|---|---|---|
| 1 | `tests/integration/ui/editors/test_tomography_editor_active_view.py::test_activating_view_emphasizes_its_view_level_toolbars` | TDF | View-level toolbars temporarily disabled (Block 5.5) to reduce visual noise in prototype | Editor maintainer | Block 5.5 | Review when Block 5.5 toolbar behavior is revisited | Reactivate when view-level toolbars are re-enabled and toolbar emphasis behavior is implemented and the test passes |
| 2 | `tests/integration/ui/editors/test_tomography_editor_active_view.py::test_editor_level_always_toolbar_unaffected` | TDF | Editor-level toolbars temporarily disabled (Block 5.5) to reduce visual noise in prototype | Editor maintainer | Block 5.5 | Review when Block 5.5 toolbar behavior is revisited | Reactivate when editor-level toolbars are re-enabled and toolbar emphasis behavior is implemented and the test passes |
| 3 | `tests/integration/i18n/test_flow_fixture_parity.py::test_fixtures_match_production_keys` | ENV | Production `flows_root` is not guaranteed to be available in a clean checkout; the test depends on developer home directory defaults, and broad exception handling can mask configuration errors | Configuration maintainer | `docs/development/planning/local_quality_ratchet.md`, Section 3.6 | Review when the production-flow source-of-truth decision is made; this investigation is independent of Phase 1A acceptance | Remove or redesign the exclusion after the production-flow source-of-truth decision is made (repository-managed definitions, explicit external test input, or removal of the external comparison) and the test is executable in a clean checkout |

### Decorator Convention

Test decorators must state only the concise technical justification. They may reference `testing.md` for additional context but must not duplicate the complete register metadata.

Examples:

```python
@pytest.mark.skip(
    reason="View-level toolbars temporarily disabled (Block 5.5); see testing.md"
)

@pytest.mark.skip(
    reason="Production flows_root not available in clean checkout; see testing.md Section 13, entry 3"
)
```

Do not use `pytest.mark.xfail(strict=True)` for intentionally disabled functionality.

Use `xfail(strict=True)` only for reproducible known defects where an unexpected pass must fail the suite. Such exclusions must have a documented cause, responsible role, tracking reference, and explicit removal criterion.

Every temporary exclusion must be reviewed periodically. A skip is not a permanent substitute for implementing, fixing, or redesigning the behavior under test.

The DICOM Z-spacing test is not listed as an active exclusion because it was converted to a synthetic fixture and no longer requires the developer-local dataset.
