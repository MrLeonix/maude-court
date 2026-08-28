.PHONY: dev test lint typecheck fixtures run-local

dev:
	uv sync

test:
	uv run pytest

lint:
	uv run ruff check .

typecheck:
	uv run mypy src

fixtures:
	uv run python -m maudecourt.tools.fetch_fixtures

run-local:
	uv run python -m maudecourt.console.app
