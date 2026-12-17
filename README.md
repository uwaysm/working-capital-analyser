# Working Capital and Cash Conversion Analyser

Analyses DSO, DIO and DPO and the cash conversion cycle, proposes a normalised net working capital peg for a deal, and shows seasonality and charts.

Run offline after installation with Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
working-capital analyse --monthly data/sample/monthly_balances.csv --out exports/working_capital.xlsx
streamlit run app/streamlit_app.py
```

Use the fictional sample or supply a CSV or XLSX with the same monthly headings. Run `working-capital analyse --help` for period, day count and peg options.

MIT licence.
