.PHONY: install dev worker test lint migrate
install:
	pip install '.[dev]'
dev:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers
worker:
	python -m app.worker
test:
	pytest -q
lint:
	ruff check .
migrate:
	alembic upgrade head
