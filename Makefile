PYTHON ?= .venv/bin/python

.PHONY: setup data db pipeline app test lint

setup:
	uv venv --python 3.12 .venv
	uv pip install --python $(PYTHON) -r requirements.txt -r requirements-dev.txt

data:
	$(PYTHON) scripts/get_data.py --download

db:
	docker compose up -d --wait

pipeline:
	$(PYTHON) -m src.pipeline

app:
	$(PYTHON) -m streamlit run src/main.py

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check src tests scripts/get_data.py
