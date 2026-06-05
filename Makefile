.PHONY: install init-db seed run test

install:
	python -m pip install -r requirements.txt

init-db:
	python -m app.cli init-db

seed:
	python -m app.cli seed

run:
	uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

test:
	pytest -q

