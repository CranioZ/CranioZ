.venv\Scripts\python.exe -m ruff check . --fix
.venv\Scripts\python.exe -m ruff format
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q


.venv\Scripts\python.exe -m pytest tests/integration/ui/editors/test_tomography_editor_active_view.py


uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src/cranioz

# Code quality
.venv\Scripts\python.exe -m ruff check . --fix
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy src

# Automated tests
.venv\Scripts\python.exe -m pytest tests/unit/ui/widgets/files/test_file_navigator.py

# Coverage
.venv\Scripts\python.exe -m coverage run -m pytest
.venv\Scripts\python.exe -m coverage report


# Teste com log
.venv\Scripts\python.exe -u -m pytest -v --tb=short -x 2>&1 | Tee-Object -FilePath pytest_debug.log

# Suite completa
.venv\Scripts\python.exe -m ruff check . --fix
.venv\Scripts\python.exe -m ruff format
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m coverage run -m pytest
.venv\Scripts\python.exe -m coverage report

