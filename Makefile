.PHONY: venv install convert validate validate-strategy backtest optimize plot portfolio-backtest papertrade marketdata live-papertrade api dashboard-install dashboard-dev clean test test-unit test-integration test-regression

PYTHON := python3
VENV := .venv
PIP := $(VENV)/bin/pip
PY := $(VENV)/bin/python

venv:
	$(PYTHON) -m venv $(VENV)

install: venv
	$(PIP) install -r requirements.txt

convert:
	$(PY) apps/convert/main.py

validate:
	$(PY) apps/validate-data/main.py

validate-strategy:
	.venv/bin/python apps/validate/main.py

backtest:
	$(PY) apps/backtest/main.py

optimize:
	.venv/bin/python apps/optimize/main.py

plot:
	$(PY) apps/plot/main.py

portfolio-backtest:
	.venv/bin/python apps/portfolio_backtest/main.py

papertrade:
	.venv/bin/python apps/papertrade/main.py

marketdata:
	.venv/bin/python apps/marketdata/main.py

live-papertrade:
	.venv/bin/python apps/live_papertrade/main.py

api:
	.venv/bin/uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000

dashboard-install:
	cd dashboard && npm install

dashboard-dev:
	cd dashboard && npm run dev

test:
	$(PY) -m pytest tests -v

test-unit:
	$(PY) -m pytest tests/unit -v

test-integration:
	$(PY) -m pytest tests/integration -v

test-regression:
	$(PY) -m pytest tests/regression -v

clean:
	rm -rf reports
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
