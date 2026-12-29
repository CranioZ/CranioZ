<p align="center">
  <img src="src/cranioz/assets/logo/cranioz_banner.png" alt="CranioZ — Virtual Surgical Planning" width="100%">
</p>
**Open-source virtual surgical planning for cranio-maxillofacial surgery.**

*Built by surgeons, for surgeons.*

[![Status: Alpha](https://img.shields.io/badge/status-alpha-orange.svg)](https://github.com)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![License: AGPL-3.0-or-later](https://img.shields.io/badge/license-AGPL--3.0--or--later-blue.svg)](LICENSE)

## Overview

**CranioZ** is an open-source software platform for virtual surgical planning (VSP) in cranio-maxillofacial surgery,
with an initial focus on orthognathic surgery.

The project aims to provide an integrated, modular, and extensible environment for medical image processing, anatomical
modeling, surgical planning, and the development of patient-specific surgical solutions.

CranioZ is being developed through a Python-first approach, combining established scientific and visualization libraries
with a dedicated desktop application architecture.

The project follows an open-source development model, encouraging collaboration between surgeons, researchers,
engineers, and software developers.

## Project Status

<badge color="warning">Development — Alpha</badge>

CranioZ is under active development. Its core architecture and desktop application foundation are being established
progressively.

The current implementation includes application infrastructure, workspace and editor management, project organization,
object management, and initial professional tools.

Advanced clinical workflows and their scientific validation remain under development.

**CranioZ is not currently intended for independent clinical use.** It has not been established as a validated medical
device. Its outputs must not be used as the sole basis for diagnosis, treatment planning, or clinical decision-making.

## Core Technologies

| Component                          | Technology            |
|------------------------------------|-----------------------|
| Programming language               | Python 3.12+          |
| Desktop interface                  | PySide6 / Qt 6        |
| UI styling                         | Qt Style Sheets (QSS) |
| 3D visualization                   | VTK                   |
| Medical imaging                    | pydicom               |
| Scientific computing               | NumPy, SciPy          |
| Image processing                   | OpenCV                |
| Performance optimization           | Numba                 |
| Package and environment management | uv                    |
| Testing                            | pytest, pytest-qt     |
| Code quality                       | Ruff, mypy            |

The architecture follows **Clean Architecture** and **Ports and Adapters**, separating domain logic, application
services, infrastructure, and user interface components.

External dependencies are introduced according to concrete implementation requirements.

## Development Environment

### Requirements

- Python 3.12 or later.
- [uv](https://docs.astral.sh/uv/).
- Git.

### Installation

Clone the repository:

```bash
git clone <repository-url>
cd CranioZ
```

Install the project dependencies:

```bash
uv sync --locked
```

This installs the development environment, including the dependencies required for testing and code quality checks.

### Running CranioZ

```bash
uv run python -m cranioz
```

### Running Tests

Run the complete test suite:

```bash
uv run pytest -q
```

### Code Quality

Run the project's quality checks:

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src
```

All checks should pass before submitting changes.

## Project Structure

The source code is organized into architectural layers and functional components.

```text
CranioZ/
├── src/
│   └── cranioz/
│       ├── domain/
│       ├── application/
│       ├── infrastructure/
│       ├── ui/
│       ├── editors/
│       ├── modules/
│       ├── settings/
│       ├── assets/
│       └── translations/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── ...
│
├── docs/
│   ├── adr/
│   ├── architecture/
│   ├── developer/
│   └── user/
│
├── pyproject.toml
├── uv.lock
├── LICENSE
└── README.md
```

The architecture is documented through Architecture Decision Records (ADRs) and supporting technical documentation.

## Development Principles

CranioZ development is guided by the following principles:

- **Clinical relevance:** software design must address real needs in cranio-maxillofacial surgery.
- **Scientific rigor:** algorithms and clinical workflows must be subject to appropriate technical and scientific
  validation.
- **Modularity:** components should have clear responsibilities and well-defined interfaces.
- **Maintainability:** prioritize readable, typed, testable, and well-documented code.
- **Interoperability:** favor established medical imaging and scientific data standards.
- **Open development:** promote transparency, reproducibility, and collaboration.

## Contributing

Contributions from the scientific, clinical, and software development communities are welcome.

Before proposing significant architectural changes or new dependencies, consult the existing documentation and
Architecture Decision Records.

Contributions should include appropriate tests and documentation and comply with the project's code quality standards.

## License

CranioZ is distributed under the **GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later)**.

See the [LICENSE](LICENSE) file for the complete license terms.

---

**CranioZ — Built by surgeons, for surgeons.**