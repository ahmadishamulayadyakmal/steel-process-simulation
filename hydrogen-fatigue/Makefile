PYTHON ?= python
PY := PYTHONPATH=src $(PYTHON)

.PHONY: install test run all clean

install:
	$(PYTHON) -m venv .venv
	.venv/Scripts/python -m pip install -r requirements.txt 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt

test:
	$(PY) -m pytest -q

run:
	$(PY) -m h2icme.cli --out results

all: test run

clean:
	rm -rf .pytest_cache results/results.json results/results.md
