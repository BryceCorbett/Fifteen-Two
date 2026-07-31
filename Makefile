# Cribbage project tasks. Run `make help` for the list.

.PHONY: help install test lint data dashboard computer-strength clean

help:
	@echo "make install     - editable install + dev tools (pip install -e .[dev])"
	@echo "make test        - run the test suite (pytest)"
	@echo "make lint        - run ruff"
	@echo "make data        - regenerate the crib table + lead CSV (slow)"
	@echo "make dashboard   - render the Quarto dashboard to HTML"
	@echo "make computer-strength - smart-vs-greedy computer tournament (needs Node)"
	@echo "make clean       - remove caches and regenerated outputs"

install:
	pip install -e ".[dev]"

test:
	pytest -q

lint:
	ruff check .

# Regenerate the analysis data. crib_safety.csv feeds cribbage/crib_table.py and
# the dashboard's window.DASH.crib (paste the matrix into both after a rerun).
data:
	python3 analysis/crib_safety.py --out analysis/crib_safety.csv
	python3 analysis/lead_pegging.py --deals 30000 --seed 1 --out analysis/lead_pegging.csv

dashboard:
	quarto render cribbage_dashboard.qmd

computer-strength:
	node analysis/js_tournament.js 300 30

clean:
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
	find . -name '.DS_Store' -delete 2>/dev/null || true
	rm -rf _site
	rm -f cribbage_dashboard.html analysis/*.png
