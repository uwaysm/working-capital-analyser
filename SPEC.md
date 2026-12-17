# SPEC.md: Working Capital and Cash Conversion Analyser

## Purpose
Analyses receivables, inventory and payables days and monthly cash conversion to flag working capital issues before an offer. It proposes a normalised net working capital (NWC) peg for a deal, with a range, and shows seasonality. It demonstrates diligence on the balance sheet and cash flow.

Portfolio project by Uways Minty, aimed at search fund (ETA), private equity and boutique M&A analyst and intern roles.

## Stack
- Python 3.11+
- pandas
- openpyxl for Excel import/export
- Plotly
- Streamlit
- pytest

## Repository layout
```
Pyproject.toml
.gitignore
README.md
LICENSE
AGENTS.md
SPEC.md
.github/workflows/tests.yml
Data/sample/monthly_balances.csv
Src/working_capital/
  __init__.py
  ingest.py
  metrics.py       # DSO, DIO, DPO, CCC
  peg.py           # normalised NWC peg and range
  seasonality.py
  flags.py
  charts.py
  excel.py
  cli.py
App/streamlit_app.py
Tests/
```

## Common engineering requirements
- `pyproject.toml`: package `working_capital`, Python >= 3.11, dependencies, `dev` extra with pytest, console script `working-capital`.
- `src/working_capital/`: package modules with type hints.
- `app/streamlit_app.py`: Streamlit UI.
- `.github/workflows/tests.yml`: on push and pull_request, Python 3.11 and 3.12 matrix, `pip install -e ".[dev]"`, `pytest`.
- `tests/`: pytest, fast, offline.
- `.gitignore` already ignores `.venv/`, caches, `exports/`.
- Minimal `README.md` already exists; keep it minimal.

## Sample data (fictional, AUD)
A fictional Perth wholesale distribution business, e.g. "Laneway Industrial Supplies Pty Ltd": 24–36 months of monthly data with revenue, COGS, trade receivables, inventory, trade payables, and optionally other operating current assets/liabilities. Include seasonality (e.g. inventory build before peak season), a gradual increase in DSO, and one unusual month, so trends and flags are visible. Label as fictional sample data.

All sample data must be clearly fictional and labelled as sample data.

## Functional requirements
1. **Import.** Monthly balances and flows from CSV/Excel; validate columns and dates.
2. **Days metrics.** DSO = receivables / revenue × days, DIO = inventory / COGS × days, DPO = payables / COGS × days, using monthly, quarterly or LTM revenue/COGS (configurable day count, default 365 or days in period). CCC = DSO + DIO − DPO.
3. **Net working capital.** Operating NWC per month (receivables + inventory + other operating current assets − payables − other operating current liabilities), NWC as % of revenue.
4. **Normalised NWC peg.** Propose a peg using e.g. trailing 12-month average, with alternatives (median, seasonally adjusted) and a range (e.g. min–max or percentile band). Explain the method.
5. **Seasonality.** Monthly seasonal pattern of NWC and CCC; identify peak and trough months.
6. **Trends and flags.** Rising DSO, inventory build, CCC deterioration, unusual months (outliers), NWC volatility.
7. **Deal view.** Compare a proposed peg to the normalised peg and estimate the price adjustment.

## Interfaces

### CLI (`working-capital`)
```bash
Working-capital analyse --monthly data/sample/monthly_balances.csv --out exports/working_capital.xlsx
Working-capital analyse --monthly data/sample/monthly_balances.csv --proposed-peg 1200000
```
Print latest and average DSO/DIO/DPO/CCC, the proposed normalised peg and range, and flags.

### Streamlit UI (`app/streamlit_app.py`)
- Upload monthly data or use the sample.
- KPI cards: DSO, DIO, DPO, CCC, normalised NWC peg and range.
- Trend charts for days metrics and CCC.
- NWC by month with peg line and range band.
- Seasonality chart.
- Flags list and deal peg comparison.
- Excel download.
- Works offline.

### Excel export
Sheets: Monthly data, Days metrics, NWC and peg, Seasonality, Flags, Summary. Formatted headers, AUD formats, days with one decimal, frozen header.

## Tests (pytest)
- Import validation.
- DSO, DIO, DPO and CCC formulas on known values.
- NWC calculation.
- Peg methods and range.
- Seasonality aggregation.
- Flag rules on the sample's deliberate issues.
- Deal peg comparison.
- Excel export sheets.
- CLI smoke test.

Tests must be fast and need no network.

## Acceptance criteria
- `pip install -e ".[dev]"` works and `pytest -q` passes.
- The CLI and Streamlit UI run offline on the sample data.
- - The normalised peg, range, CCC trend and seasonality are produced for the sample.
- Excel export includes metrics, peg and flags.
- CI workflow passes on GitHub Actions.
- No secrets, emails, phone numbers or 0X Technologies figures anywhere.
