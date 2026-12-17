"""Check financial rules and monthly input validation offline."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from working_capital.analysis import analyse, aud
from working_capital.ingest import load_monthly, validate
from working_capital.metrics import DAYS, calculate
from working_capital.peg import normalise
from working_capital.seasonality import extremes, seasonal_pattern

SAMPLE = Path(__file__).resolve().parents[1] / "data/sample/monthly_balances.csv"


def balances(n: int = 12) -> pd.DataFrame:
    """Create fictional monthly data with known ratios."""
    return pd.DataFrame(
        {
            "month": pd.date_range("2024-01-01", periods=n, freq="MS"),
            "revenue": 1000,
            "cogs": 500,
            "receivables": 300,
            "inventory": 200,
            "payables": 100,
        }
    )


@pytest.mark.parametrize(
    "column,value,reason",
    [
        ("month", "2024-02-30", "valid dates"),
        ("month", "2024-02-15", "Duplicate month"),
        ("month", "2023-11-01", "Missing month"),
        ("revenue", "0", "positive"),
        ("cogs", "-1", "positive"),
        ("inventory", "x", "finite"),
        ("payables", "inf", "finite"),
        ("receivables", "", "finite"),
    ],
)
def test_bad_input(column: str, value: str, reason: str) -> None:
    frame = balances().astype(str)
    frame.loc[0, column] = value
    with pytest.raises(ValueError, match=reason):
        validate(frame)


def test_schema() -> None:
    with pytest.raises(ValueError, match="Missing columns"):
        validate(balances().drop(columns="payables"))
    with pytest.raises(ValueError, match="at least one"):
        validate(balances(0))
    with pytest.raises(ValueError, match="Duplicate column"):
        validate(balances().assign(date="2024-01"))
    with pytest.raises(ValueError, match="xlsx"):
        load_monthly("unknown.txt")


def test_excel_import() -> None:
    buffer = BytesIO()
    buffer.name = "sample.xlsx"
    balances().iloc[::-1].rename(
        columns={"receivables": "Trade receivables", "month": "Date"}
    ).to_excel(buffer, index=False)
    buffer.seek(0)
    pd.testing.assert_frame_equal(load_monthly(buffer), validate(balances()))


@pytest.mark.parametrize(
    "period,months,days", [("monthly", 1, 31), ("quarterly", 3, 91), ("ltm", 12, 366)]
)
def test_days(period: str, months: int, days: int) -> None:
    table = calculate(validate(balances()), period)
    assert table[DAYS].iloc[: months - 1].isna().all().all()
    row = table.iloc[months - 1]
    assert row[DAYS].tolist() == pytest.approx(
        [ratio * days / months for ratio in (0.3, 0.4, 0.2, 0.5)]
    )
    assert row.NWC == 400
    assert row["NWC / revenue"] == pytest.approx(0.4 / months)


def test_closing_balances_and_fixed_count() -> None:
    raw = balances(3).assign(
        other_operating_current_assets=60, other_operating_current_liabilities=30
    )
    raw.loc[2, "receivables"] = 600
    latest = calculate(validate(raw), "quarterly", 90).iloc[-1]
    assert latest.DSO == pytest.approx(18)
    assert latest.NWC == 730
    with pytest.raises(ValueError, match="Day count"):
        calculate(validate(raw), days=0)
    with pytest.raises(ValueError, match="complete window"):
        calculate(validate(raw), "ltm")


def test_peg_methods_and_deal() -> None:
    values = pd.Series(
        [500] + [100] * 11 + [220], index=pd.date_range("2024-01", periods=13, freq="MS")
    )
    peg = normalise(values)
    assert (peg.value, peg.low, peg.high) == (110, 100, 220)
    assert peg.adjustment(150) == 40
    assert peg.adjustment(90) == -20
    assert aud(-1200) == "-A$1,200"
    assert normalise(values, "median").value == 100
    seasonal = normalise(values, "seasonal")
    assert (seasonal.value, seasonal.low, seasonal.high) == (360, 220, 500)
    with pytest.raises(ValueError, match="13 months"):
        normalise(values.tail(12), "seasonal")
    with pytest.raises(ValueError, match="finite"):
        peg.adjustment(float("nan"))


def test_seasonality() -> None:
    table = pd.DataFrame(
        {"NWC": [100, 50, 200], "CCC": [10, 90, 40]},
        index=pd.to_datetime(["2023-01-01", "2023-02-01", "2024-01-01"]),
    )
    pattern = seasonal_pattern(table)
    assert pattern.loc["Jan"].tolist() == [150, 25]
    assert extremes(pattern) == [
        "NWC peaks in Jan and bottoms in Feb.",
        "CCC peaks in Feb and bottoms in Jan.",
    ]


def test_review_flags() -> None:
    report = analyse(load_monthly(SAMPLE))
    assert report.peg.value == pytest.approx(1742322.25)
    for label in [
        "Rising DSO",
        "Inventory build",
        "CCC deterioration",
        "Unusual NWC in May 2024",
        "NWC volatility",
    ]:
        assert any(label in flag for flag in report.flags)
    assert not analyse(validate(balances()), days=30).flags
    assert not analyse(validate(balances(1))).flags


def test_duplicate_csv_headers(tmp_path: Path) -> None:
    file = tmp_path / "sample.csv"
    frame = balances(1)
    frame["second"] = 10
    frame.rename(columns={"second": "revenue"}).to_csv(file, index=False)
    with pytest.raises(ValueError, match="Duplicate column"):
        load_monthly(file)


def test_month_precision_and_aliases() -> None:
    raw = balances(2).assign(month=["2024-01", "2024-02"])
    raw = raw.rename(columns={"payables": " Trade Payables "})
    pd.testing.assert_frame_equal(validate(raw), validate(balances(2)))
    raw.loc[0, "month"] = "2024"
    with pytest.raises(ValueError, match="valid dates"):
        validate(raw)


def test_bad_workbook(tmp_path: Path) -> None:
    file = tmp_path / "sample.xlsx"
    file.write_bytes(b"invalid")
    with pytest.raises(ValueError, match="Cannot read monthly data"):
        load_monthly(file)


def test_short_trailing_period() -> None:
    report = analyse(validate(balances(4)), period="quarterly")
    assert report.metrics.CCC.isna().tolist() == [True, True, False, False]
    assert report.pattern.CCC.isna().tolist() == [True, True, False, False]
    assert report.peg.value == 400
    assert "4-month" in report.peg.explanation
    assert not report.flags
