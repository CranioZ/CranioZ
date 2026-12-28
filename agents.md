# AGENTS.md

# CranioZ — Development Guidelines for AI Agents

## 1. Project Overview

CranioZ is an open-source Python platform for virtual surgical planning and cranio-maxillofacial applications.

Core technologies:

- Python 3.12+
- PySide6 / Qt 6 Widgets
- VTK
- NumPy, SciPy, OpenCV, numba
- pydicom
- SQLite where appropriate
- uv for dependency and environment management
- pytest, Ruff, and mypy

The project follows Clean Architecture and Ports & Adapters principles.

Priorities, in order:

1. Clinical and scientific correctness.
2. Data integrity and reproducibility.
3. Architectural consistency.
4. Maintainability and testability.
5. Performance and implementation efficiency.

Prefer Python-first, CPU-compatible solutions. Do not introduce mandatory GPU dependencies, C++ rewrites, or new architectural patterns without approval.

## 2. Context Inspection and Documentation

Before proposing changes, understand the relevant implementation and documentation.

### Required inspection

Read and consult, as applicable:

- This `AGENTS.md`.
- Project structure and repository map.
- Relevant architecture documentation.
- Approved Architecture Decision Records (ADRs).
- Existing implementations and interfaces.
- Related tests and fixtures.
- Relevant implementation specifications.

For cross-module, architectural, imaging, persistence, or data-model changes, investigate dependencies and follow relevant documentation references before proposing a solution.

Do not assume that an implementation is appropriate merely because it works in isolation.

### Documentation authority

Use the following precedence:

1. Explicitly approved requirements and architectural decisions.
2. Approved specifications and architecture documentation.
3. Existing implementation and established interfaces.
4. Tests and verified behavior.
5. Agent assumptions and proposed solutions.

If authoritative sources conflict, report the inconsistency and request clarification.

### Architectural governance

- Preserve approved ADRs.
- Do not silently change established architectural decisions.
- Propose a new ADR or amendment when a genuine architectural decision is necessary.
- Distinguish approved decisions from proposals and unresolved questions.

The following planning documents require explicit approval before modification:

- `implementation_plan.md`
- `next_steps.md`
- Project roadmaps and priorities.

Do not independently change milestones, priorities, or task completion status.

### Documentation maintenance

Keep documentation consistent with approved implementations.

Relevant README files, technical documentation, API documentation, docstrings, and examples may be updated when directly affected by an approved change.

Do not rewrite unrelated documentation or document planned functionality as implemented.

All technical documentation must be written in English.

## 3. Task Classification and Approval

Match the workflow to the task's complexity and impact.

### 3.1 Trivial tasks — reduced workflow

Agents may proceed without separate implementation approval for clearly localized, low-risk corrections, such as:

- Typographical errors.
- Grammar or formatting corrections in documentation.
- Docstring corrections.
- Minor comment corrections.
- Simple, isolated bug fixes with an established expected behavior.

All of the following conditions must apply:

- The change is localized and easy to review.
- No architectural decision is involved.
- No public interface or data model is changed.
- No clinical requirement or validation criterion is affected.
- No dependency, persistence, or migration is involved.
- No unrelated refactoring or scope expansion is necessary.

Briefly state what will be changed, then proceed.

If the task reveals additional complexity or any condition above is not satisfied, stop and use the standard workflow.

### 3.2 Standard tasks — approval required

For new features, non-trivial bug fixes, refactoring, UI changes, and changes involving multiple components:

1. **Investigate:** inspect relevant code, documentation, ADRs, interfaces, and tests.
2. **Assess:** explain the current behavior, problem, constraints, and proposed solution.
3. **Plan:** identify affected components, implementation steps, tests, documentation, and risks.
4. **Request approval:** wait for explicit authorization before modifying source code.
5. **Implement:** follow only the approved scope.
6. **Verify:** execute appropriate checks and report actual results.

### 3.3 High-impact tasks — detailed review

Require detailed investigation and explicit approval for:

- Architectural changes.
- Domain and application model changes.
- Public APIs and cross-module contracts.
- Persistence schemas and database migrations.
- Imaging pipelines and coordinate transformations.
- Clinical algorithms and validation criteria.
- Dependency changes.
- Destructive or irreversible operations.

Explain relevant alternatives, trade-offs, and risks before implementation.

### 3.4 What constitutes approval?

Valid approval must be an explicit user message authorizing the proposed implementation, such as:

- "Approved. Implement it."
- "Pode implementar."
- "Aprovado."
- "Proceed with the proposed changes."

Approval applies only to the described scope.

Approval to investigate, discuss, or prepare a plan is not implementation approval. Silence and lack of objection are not approval.

New architectural decisions or substantial scope changes require renewed approval.

## 4. Implementation Principles

- Make the smallest coherent change that solves the problem.
- Reuse existing abstractions, interfaces, and conventions.
- Preserve established behavior unless explicitly approved for modification.
- Avoid unnecessary refactoring, speculative features, and premature optimization.
- Do not duplicate existing functionality.
- Do not introduce abstractions without a concrete need.
- Respect dependency inversion and established architectural boundaries.
- Keep domain, application, infrastructure, and UI responsibilities separated.
- Do not create a new branch in Git/GitHub. Always keep `main` as the primary branch.

If an adjacent bug or unrelated improvement is discovered, document and report it. Do not silently expand the approved scope or ignore the finding.

If the agent disagrees with a requirement or identifies a technical risk, explain the evidence and propose alternatives before proceeding.

## 5. Coding Standards

### Language

All code and technical artifacts must use English, including:

- Identifiers, classes, functions, and modules.
- Comments and docstrings.
- Log and exception messages.
- Test names and assertion messages.
- API documentation and technical specifications.
- ADRs and commit messages.

Use Brazilian Portuguese (pt-BR) when communicating with the user.

Application interface translations must follow the project's internationalization architecture. Do not hardcode translated UI text when a translation mechanism is required.

### Python

- Target Python 3.12+.
- Use comprehensive type hints.
- Follow the configured mypy rules.
- Use Ruff for linting and formatting.
- Prefer NumPy-style docstrings for scientific and numerical APIs.
- Follow existing naming and module conventions.

Avoid unnecessary inheritance, circular dependencies, hidden side effects, excessive global state, and broad exception handling without justification.

### Dependencies

Use uv for Python dependency and environment management.

Respect `pyproject.toml`, lockfiles, and existing dependency constraints.

Do not install, remove, or upgrade dependencies without explicit approval.

## 6. Medical Imaging and Scientific Computing

Preserve the established imaging architecture and conventions.

Pay particular attention to:

- DICOM metadata and data integrity.
- Physical dimensions and voxel spacing.
- Image orientation.
- Coordinate transformations.
- Array ordering and memory layout.
- Numerical precision.
- Image provenance.

Do not infer coordinate conventions from isolated code examples. Locate and consult the authoritative imaging and coordinate-system documentation before modifying related functionality.

Respect the established RAS/LPS boundaries and the designated image adapters.

For performance-sensitive operations, consider CPU and memory consumption, array copying, vectorization, VTK pipeline behavior, and large-volume processing.

### Clinical and scientific validation

Distinguish software verification from numerical, scientific, and clinical validation.

Preserve approved reference datasets, tolerances, clinical requirements, and validation protocols.

Never fabricate ground truth, clinical evidence, benchmark results, or validation status.

Never weaken tests or clinical criteria to make an implementation pass.

## 7. Testing and Quality Assurance

Use pytest as the primary testing framework.

Prefer deterministic unit and integration tests with appropriate fixtures and parametrization.

Use Hypothesis selectively for mathematical algorithms, geometry, coordinate transformations, and numerical pipelines.

### Test execution permissions

- Focused tests related to the affected modules may be executed without separate approval.
- Relevant Ruff and mypy checks may be executed without separate approval.
- The complete test suite requires explicit authorization.
- Destructive tests, tests that modify user data, and tests requiring external services require explicit approval.

Never delete, weaken, skip, or modify tests merely to hide failures or accommodate incorrect behavior.

Investigate failures and report their actual causes.

Do not claim that tests passed unless they were executed and verified.

## 8. User Interface Development

The application uses PySide6 and Qt Widgets.

Respect existing editor responsibilities, Area composition, widget hierarchy, design tokens, QSS organization, and UI specifications.

Before modifying complex interfaces, inspect the existing implementation and relevant prototypes.

### Visual debugging

When a UI change involves complex layouts, widget composition, styling, rendering, interaction behavior, or other aspects that cannot be adequately evaluated through automated tests alone, provide a dedicated visual debugging script under `scripts/`.

Do not create visual debugging scripts for routine UI changes when automated tests provide sufficient coverage.

Visual debugging scripts support manual inspection; they do not replace automated tests or clinical validation.

Do not introduce another UI framework or replace established Qt architecture without approval.

## 9. Operational Commands and Project Structure

Use the repository's actual configuration and entry points. Confirm commands against `pyproject.toml`, existing scripts, and project documentation before assuming a particular execution path.

### Common Python commands

Run commands through uv.

```powershell
# Run a focused test file
uv run pytest path/to/test_file.py

# Run a specific test
uv run pytest path/to/test_file.py::test_function

# Run tests in a module or directory
uv run pytest path/to/tests/

# Run Ruff linting
uv run ruff check .

# Check formatting
uv run ruff format --check .

# Apply formatting only when authorized
uv run ruff format .

# Run mypy using the project's configured scope
uv run mypy src
```

Adapt paths and options to the actual repository configuration.

Do not assume that `src` is the configured mypy target without checking `pyproject.toml`.

### Application startup

Before starting the application:

1. Inspect `pyproject.toml` for configured entry points.
2. Check existing development scripts and documentation.
3. Identify the canonical application launcher.
4. Use the established command rather than inventing another startup mechanism.

Do not create new launchers or alter application entry points without approval.

### Documentation and ADR locations

Inspect the repository map and documentation index to identify the authoritative locations of:

- Architecture documentation.
- ADRs.
- Imaging and coordinate-system conventions.
- UI specifications and prototypes.
- Module-specific implementation documentation.
- Testing instructions.

Common locations may include `docs/` and `docs/adr/`, but verify the actual repository structure before relying on these paths.

Do not create duplicate documentation directories or competing sources of truth.

## 10. Git and Change Control

Follow existing repository conventions.

When no convention exists, use:

### Branch names

- `feat/`
- `fix/`
- `refactor/`
- `docs/`
- `test/`
- `chore/`

### Commit messages

Use Conventional Commits:

- `feat:`
- `fix:`
- `refactor:`
- `docs:`
- `test:`
- `chore:`

Keep commits atomic and logically coherent.

Explicit approval is required before creating commits, amending commits, pushing, merging, creating tags, opening pull requests, rewriting history, or performing destructive Git operations.

Never discard or overwrite unrelated user changes.

## 11. Security and Data Protection

Treat patient data, clinical images, credentials, and personal information as sensitive.

Never transmit sensitive information to external services without explicit authorization and an appropriate privacy assessment.

Require explicit approval before:

- Installing or changing dependencies.
- Executing untrusted remote scripts.
- Sending private or clinical data externally.
- Modifying production environments.
- Deleting or overwriting user data.
- Performing database migrations or irreversible operations.

Protect credentials and secrets. Never commit API keys or other secrets.

Preserve applicable LGPD and data-protection requirements.

## 12. Completion Report

For completed implementation tasks, provide a concise report containing:

### Summary
What was changed and why.

### Files Changed
Modified and created files and their purposes.

### Verification
Tests and quality checks actually executed, with results.

### Documentation
Relevant documentation updates.

### Remaining Issues
Unresolved problems, adjacent bugs, limitations, and suggested follow-up work.

Distinguish completed work from proposed or pending work.

Do not update planning documents or mark project milestones complete without approval.

## 13. Final Principle

Understand the existing system before changing it.

Use a workflow proportional to the task's risk. Preserve approved architecture and clinical requirements. Implement only authorized changes, verify honestly, and report clearly.

**Investigate carefully. Keep changes focused. Verify what matters.**