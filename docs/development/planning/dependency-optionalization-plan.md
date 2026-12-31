# Dependency Optionalization Plan

**Document type:** Implementation Plan  
**Project:** CranioZ  
**Status:** Draft — awaiting user approval  
**Related spec:** `docs/development/standards/dependency-management-and-test-environment.md`  
**Branch:** None (changes go directly to `main` per project convention)  

---

## 1. Objective

Move **OpenCV, numba, reportlab, httpx, and pydantic** from `[project.dependencies]` (mandatory) to `[project.optional-dependencies]` (optional per feature), so that the minimal nucleus installation (`uv sync --no-dev --locked`) remains light enough to stay true on a "conventional computer", without libraries that are not used by the source code.

---

## 2. Context and evidence

### 2.1 Actual usage in source code

An exhaustive search in `src/`, `tests/`, and `scripts/` returned **zero imports** of all five libraries:

- `cv2` / `opencv-python` — not imported in any Python module.
- `numba` — not imported in any Python module.
- `reportlab` — not imported in any Python module.
- `httpx` — not imported in any Python module.
- `pydantic` — not imported in any Python module.

### 2.2 Existing signal

`mypy` already reported unused override sections:

```text
unused section(s): module = ['cupy.*', 'cv2.*', 'numba.*', 'reportlab.*', 'scipy.*']
```

(Conform `docs/development/standards/quality-assurance-baseline.md:253` and `local_quality_ratchet.md:314`.)

`scipy.*` remains mandatory because it is used by the nucleus; it is not part of this plan.

### 2.3 Documentation inconsistency

`AGENTS.md` lists `OpenCV, numba` as "Core technologies", but they are not used by the nucleus. This line must be corrected.

---

## 3. Proposed changes

### 3.1 `pyproject.toml`

**Remove from `[project.dependencies]`:**

```toml
"opencv-python>=4.9,<5.0",
"numba>=0.59,<1.0",
"reportlab>=4.0,<5.0",
"httpx>=0.27,<1.0",
"pydantic>=2.6,<3.0",
```

**Add to `[project.optional-dependencies]`:**

```toml
opencv = ["opencv-python-headless>=4.9,<5.0"]
numba = ["numba>=0.59,<1.0"]
reporting = ["reportlab>=4.0,<5.0"]
network = ["httpx>=0.27,<1.0"]
validation = ["pydantic>=2.6,<3.0"]

extended = [
    "cranioz[opencv]",
    "cranioz[numba]",
    "cranioz[reporting]",
    "cranioz[network]",
    "cranioz[validation]",
]
```

**Justification for `opencv-python-headless`:** avoids pulling GUI backends (GTK/Qt) that could conflict with PySide6 and VTK in headless Linux environments. Do not install both standard and headless OpenCV distributions in the same environment.

### 3.2 `AGENTS.md`

Correct the "Core technologies" section:

```diff
- NumPy, SciPy, OpenCV, numba
+ NumPy, SciPy
```

### 3.3 `uv.lock`

Regenerate with `uv lock` after the `pyproject.toml` changes. Never edit manually.

### 3.4 `docs/development/standards/dependency-management-and-test-environment.md`

Update the table in section 2 to reflect the decision made:

| Dependency | Direction | Status |
|---|---|---|
| OpenCV | Optional | Implemented |
| Numba | Optional | Implemented |
| ReportLab | Optional | Implemented |
| HTTPX | Optional | Implemented |
| Pydantic | Optional | Implemented |

Change the document status from **Proposed** to **Implemented**.

---

## 4. Implementation flow

Phase 1 — Plan approval (this document).
Phase 2 — Edit the files listed above.
Phase 3 — Regenerate lockfile and validate.
Phase 4 — Completion report.

Do not create branches, commits, tags, or push without explicit user approval.

---

## 5. Validation

Execute after changes:

```powershell
# 1. Minimal nucleus installation (no dev, no extras)
uv sync --no-dev --locked

# 2. Nucleus tests
uv run pytest

# 3. Static analysis
uv run ruff check .
uv run ruff format --check .
uv run mypy src

# 4. Install all extras at once
uv sync --extra extended --locked

# 5. Verify optional imports work in extended environments
```

Acceptance criteria:

1. `uv sync --no-dev --locked` installs without OpenCV, numba, reportlab, httpx, pydantic.
2. All nucleus tests (3.246 passing, 0 failures, 0 errors on baseline) continue passing.
3. `ruff check .` and `ruff format --check .` pass.
4. `mypy src` passes in strict mode.
5. `uv sync --extra extended --locked` installs all extras without error.
6. Import of all nucleus modules works in the minimal environment.

---

## 6. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Future code imports `cv2`/`numba`/`reportlab`/`httpx`/`pydantic` without checking availability | Use local imports + `try/except ImportError` + `pytest.importorskip()` in extended tests. |
| `opencv-python-headless` incompatible with PySide6/VTK on some platform | Test on CI (Linux and Windows). If conflict, document fallback to `opencv-python` in the extra. |
| Pydantic expected by future configuration modules | The `validation` extra remains available; activation is trivial when needed. |
| `uv.lock` out of sync | Regenerate with `uv lock`; never edit manually. |

---

## 7. Documentation affected

| File | Change |
|---|---|
| `pyproject.toml` | Move 5 deps to extras; add `extended` group. |
| `AGENTS.md` | Remove OpenCV and numba from "Core technologies". |
| `uv.lock` | Regenerated automatically. |
| `docs/development/standards/dependency-management-and-test-environment.md` | Status → Implemented; table updated. |

---

## 8. Next step

Await explicit user approval before editing any file.
