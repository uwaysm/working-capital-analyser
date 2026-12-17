# Working Capital and Cash Conversion Analyser

<!-- INLINE VIDEO URL -->

[![Preview of the Working Capital and Cash Conversion Analyser dashboard](docs/media/demo-preview.gif)](docs/media/demo.mp4)

[▶ Watch the full demo with narration and captions (MP4, 1 min 21 sec)](docs/media/demo.mp4)

*See how long a business ties up cash in stock and unpaid invoices, and how much working capital the seller should leave behind.*

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-245777)
[![MIT licence](https://img.shields.io/badge/licence-MIT-00786e)](LICENSE)
[![Tests](https://github.com/uwaysm/working-capital-analyser/actions/workflows/tests.yml/badge.svg)](https://github.com/uwaysm/working-capital-analyser/actions/workflows/tests.yml)

## What it does

When a business changes hands, the buyer and seller often agree on a target for net working capital, called the peg. For a wholesaler, that’s mainly the value of stock plus what customers owe, less what the business owes suppliers. This tool uses monthly accounts to estimate how long cash stays tied up between paying suppliers and collecting from customers. It suggests a peg based on past balances and shows how changing the target affects what the seller receives. The full analysis can be downloaded as a formatted Excel workbook.

## Why it matters

- **Puts a dollar figure on the negotiation.** With the same working capital at closing, a lower target means the buyer pays more. The deal team can see how much more in seconds.
- **Shows where cash gets tied up.** The charts separate slower customer payments from longer periods holding stock.
- **Puts the closing date in context.** A wholesaler stocking up for its busiest month may need more working capital than its annual average suggests.
- **Gives the deal team questions to ask.** If stock has risen sharply, which customer orders will it fill?

## Screenshots

**The dashboard shows how long cash stays tied up and how monthly working capital compares with the target.**

![Dashboard showing a 59.8-day cash conversion cycle and monthly working capital against a dashed A$1,742,322 target and shaded range](docs/img/dashboard.png)

**The deal comparison shows how much more the seller would receive, with seasonal patterns and five items to review below.**

![Switching from the A$1.8 million proposal to the average peg adds A$57,678 for the seller. Working capital peaks in November and the flags include rising stock levels.](docs/img/detail.png)

## Results at a glance

Figures from the bundled sample, **Laneway Industrial Supplies Pty Ltd, a fictional Perth wholesaler**. The sample runs from January 2023 to December 2025. Figures are for December 2025 unless otherwise stated. All amounts are in Australian dollars.

| | Sample business |
| --- | ---: |
| Time to collect from customers | 48.8 days |
| Time stock spent on the shelf | 42.0 days |
| Time to pay suppliers | 31.0 days |
| Cash conversion cycle (time cash was tied up) | 59.8 days |
| Average cash conversion cycle over 36 months | 51.7 days |
| Net working capital at month end | A$2,054,308 |
| Suggested peg (12-month average) | A$1,742,322 |
| Lowest and highest monthly balances in 2025 | A$1,424,980 to A$2,280,040 |
| Highest and lowest average working capital by month (2023–2025) | November and January |

In the demo, replacing the buyer's proposed A$1,800,000 peg with the 12-month average gives the seller A$57,678 more, assuming working capital at closing stays the same.

*The sample business and all its figures are fictional and for demonstration only.*

## Key features

- **Use the sample or upload monthly accounts** from a CSV or Excel file.
- **Track the cash conversion cycle** and its three parts month by month.
- **Compare targets** based on the average, the median or the same calendar month across years.
- **Check the effect on the sale price** by entering a proposed peg.
- **Spot seasonal peaks and unusual months** in the charts and review flags.
- **Download a formatted Excel workbook** with six sheets.
- **Works offline** with no accounts, API keys or paid services.

---

## For developers

### Quickstart

Use Python 3.11 or newer and run these commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
working-capital analyse --monthly data/sample/monthly_balances.csv --out exports/working_capital.xlsx
streamlit run app/streamlit_app.py
```

### Command line

```bash
working-capital analyse --monthly data/sample/monthly_balances.csv --out exports/working_capital.xlsx
working-capital analyse --monthly data/sample/monthly_balances.csv --proposed-peg 1800000
```

The CLI prints the latest and average days, the normalised peg and range, seasonal highs and lows, and review flags. Use `--proposed-peg` to calculate the change in seller proceeds and `--out` to save the workbook. Run `working-capital analyse --help` for all options.

### Monthly data

[`data/sample/monthly_balances.csv`](data/sample/monthly_balances.csv) shows the format. Supply a CSV or the first sheet of an XLSX workbook with one row per consecutive month. Use `month` (YYYY-MM or YYYY-MM-DD), monthly `revenue` and `cogs` (cost of goods sold), and month-end `receivables`, `inventory` and `payables`.

Enter amounts as numbers in AUD with no blanks. Revenue and cost of goods sold must be positive. The optional columns `other_operating_current_assets` and `other_operating_current_liabilities` default to zero if omitted.

### Modelling conventions

- `--period` uses trailing totals for one month (`monthly`, the default), three months (`quarterly`) or 12 months (`ltm`). Days metrics use complete periods and actual calendar days unless `--days` sets a fixed count for the whole period.
- Days sales outstanding (DSO) = month-end receivables ÷ period revenue × days.
- Days inventory outstanding (DIO) and days payable outstanding (DPO) use month-end inventory and payables respectively, divided by period cost of goods sold and multiplied by days.
- Cash conversion cycle (CCC) = DSO + DIO − DPO.
- Net working capital (NWC) = receivables + inventory + other operating current assets − payables − other operating current liabilities. NWC as a share of revenue uses the selected period's revenue.
- `--method average` (default) and `--method median` use the latest 12 months, or all available months if fewer. `--method seasonal` averages all observations for the latest calendar month and requires at least 13 months. The range is the minimum and maximum for the months used.
- Change in seller proceeds = proposed peg − normalised peg, holding closing NWC constant.

### Excel export

The six sheets are Monthly data, Days metrics, NWC and peg, Seasonality, Flags and Summary.

### Project layout

```
src/working_capital/   ingest, metrics, peg, seasonality, flags, analysis, charts, excel, cli
app/                   Streamlit dashboard
data/sample/           fictional monthly accounts
scripts/               demo recorder and screenshot capture
tests/                 pytest suite
```

### Tests and CI

```bash
pytest -q
```

27 offline tests cover input validation, days and working capital calculations, peg methods, seasonality, flags, seller proceeds, the Excel workbook, the CLI, the dashboard and the demo. Two demo tests skip when Playwright is unavailable. GitHub Actions runs the suite on Python 3.11 and 3.12.

### Demo video

`python scripts/record_demo.py` records the narrated walkthrough (Playwright, Piper TTS, FFmpeg) to `docs/media/demo.mp4` and `docs/media/demo-preview.gif`. `python scripts/capture_screenshots.py <app-url>` refreshes the screenshots from a running dashboard.

## Licence

[MIT licence](LICENSE) © 2026 Uways Minty · [Project on GitHub](https://github.com/uwaysm/working-capital-analyser)
