"""Exercise the installed command, workbook and Streamlit sample."""

import subprocess
import sys
from pathlib import Path
from shutil import which

import openpyxl
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data/sample/monthly_balances.csv"


def test_cli_and_excel(tmp_path: Path) -> None:
    output = tmp_path / "exports" / "working_capital.xlsx"
    executable = which("working-capital")
    cli = [executable] if executable else [sys.executable, "-m", "working_capital.cli"]
    result = subprocess.run(
        [
            *cli,
            "analyse",
            "--monthly",
            str(SAMPLE),
            "--proposed-peg",
            "1200000",
            "--out",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    for term in [
        "DSO",
        "DIO",
        "DPO",
        "CCC",
        "latest",
        "average",
        "Normalised peg",
        "range",
        "Flags",
        "-A$542,322",
    ]:
        assert term in result.stdout
    workbook = openpyxl.load_workbook(output)
    assert workbook.sheetnames == [
        "Monthly data",
        "Days metrics",
        "NWC and peg",
        "Seasonality",
        "Flags",
        "Summary",
    ]
    for sheet in workbook:
        assert sheet.freeze_panes == "A2"
        assert sheet["A1"].font.bold
    assert workbook["Days metrics"]["E2"].value == pytest.approx(37, abs=0.001)
    assert workbook["Days metrics"]["E2"].number_format == "0.0"
    assert workbook["NWC and peg"]["D2"].value == 1742322.25
    assert "A$" in workbook["NWC and peg"]["D2"].number_format
    assert workbook["Summary"]["E2"].value == -542322.25
    assert workbook["Flags"].max_row == 6
    assert workbook["Seasonality"].max_row == 13


def test_dashboard() -> None:
    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.metric[4].value == "A$1,742,322"
    assert len(app.get("plotly_chart")) == 3
    app.number_input[0].set_value(1200000.0).run()
    assert not app.exception
    assert app.metric[-1].value == "-A$542,322"


def test_excel_incomplete_windows() -> None:
    from io import BytesIO

    from working_capital.analysis import analyse
    from working_capital.excel import export_excel
    from working_capital.ingest import load_monthly

    report = analyse(load_monthly(SAMPLE), period="ltm", days=365, method="seasonal")
    workbook = openpyxl.load_workbook(BytesIO(export_excel(report)))
    assert workbook["Days metrics"]["E12"].value is None
    assert workbook["Days metrics"]["E13"].value == pytest.approx(report.metrics.CCC.iloc[11])
    assert workbook["NWC and peg"]["B2"].value == report.metrics.NWC.iloc[0]
    assert workbook["NWC and peg"]["C2"].value is None
    assert workbook["Summary"]["A2"].value == pytest.approx(report.metrics.NWC.iloc[11::12].mean())
