.PHONY: install lint format type test coverage audit build check clean

install:
	pip install -e ".[dev]"

lint:
	ruff check .

format:
	ruff format --check .

type:
	mypy

test:
	pytest

coverage:
	pytest --cov=doubao_checkin --cov-report=term-missing --cov-report=xml --cov-fail-under=75

audit:
	pip-audit --strict --skip-editable

build:
	python -m build
	twine check dist/*

check: lint format type coverage build

clean:
	rm -rf .coverage coverage.xml htmlcov .pytest_cache .ruff_cache .mypy_cache build dist *.egg-info
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
