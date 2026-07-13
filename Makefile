PYTHON_CMD = python
ARGS ?= maps/easy/01_linear_path.txt

install:
	uv sync


run:
	uv run $(PYTHON_CMD) __main__.py $(ARGS)

debug:
	uv run $(PYTHON_CMD) -m pdb __main__.py $(ARGS)

lint:
	uv run flake8 *.py
	uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf .mypy_cache
	rm -fr .python-version

.PHONY: install run debug lint clean build