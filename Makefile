PYTHON ?= python3

.PHONY: install lint format format-check type test coverage build check clean

install:
	$(PYTHON) -m pip install -e ".[dev]"

lint:
	$(PYTHON) -m ruff check .

format:
	$(PYTHON) -m ruff format .

format-check:
	$(PYTHON) -m ruff format --check .

type:
	$(PYTHON) -m mypy

test:
	$(PYTHON) -m pytest

coverage:
	$(PYTHON) -m pytest --cov=doubao_checkin --cov-report=term-missing --cov-report=xml --cov-fail-under=75

build:
	$(PYTHON) -m build
	$(PYTHON) -m twine check dist/*

check: lint format-check type coverage build

clean:
	rm -rf .coverage coverage.xml htmlcov .pytest_cache .ruff_cache .mypy_cache build dist *.egg-info
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
