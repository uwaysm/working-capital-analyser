"""Offline working capital dashboard."""

from pathlib import Path

import streamlit as st

from working_capital.analysis import analyse, aud
from working_capital.charts import days_chart, nwc_chart, seasonal_chart
from working_capital.excel import export_excel
from working_capital.ingest import load_monthly
from working_capital.metrics import DAYS, WINDOWS
from working_capital.peg import METHODS
from working_capital.seasonality import extremes

SAMPLE = Path(__file__).resolve().parents[1] / "data/sample/monthly_balances.csv"
st.set_page_config(page_title="Working capital analyser", layout="wide")
with st.sidebar:
    st.header("Analysis settings")
    upload = st.file_uploader("Monthly balances", type=["csv", "xlsx"])
    st.caption("Leave empty to explore the fictional sample. Use the sample headings for uploads.")
    st.download_button("Download sample CSV", SAMPLE.read_bytes(), SAMPLE.name, "text/csv")
    period = st.selectbox("Flow period", list(WINDOWS), format_func=str.upper)
    days = None
    if st.checkbox("Set days per period"):
        days = st.number_input(
            "Days", min_value=1, value={"monthly": 30, "quarterly": 90, "ltm": 365}[period]
        )
    else:
        st.caption("Uses actual calendar days in each complete trailing period.")
    method = st.selectbox(
        "Peg method",
        METHODS,
        format_func=str.title,
        help="Seasonal uses every observation for the latest calendar month.",
    )

st.title("Working capital & cash conversion")
try:
    report = analyse(load_monthly(upload if upload is not None else SAMPLE), period, days, method)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

metrics, peg = report.metrics, report.peg
source = (
    upload.name
    if upload
    else "Laneway Industrial Supplies Pty Ltd · Fictional Perth wholesale sample"
)
st.caption(f"{source} · {metrics.index[0]:%b %Y} – {metrics.index[-1]:%b %Y} · AUD")
descriptions = [
    "Days sales outstanding",
    "Days inventory outstanding",
    "Days payable outstanding",
    "Cash conversion cycle",
]
for column, key, description in zip(st.columns(4), DAYS, descriptions, strict=True):
    column.metric(
        key,
        f"{metrics[key].iloc[-1]:.1f} days",
        help=f"{description} · Period average {metrics[key].mean():.1f} days",
        border=True,
    )

left, right = st.columns(2)
with left:
    st.subheader("Cash conversion cycle")
    st.plotly_chart(days_chart(report), width="stretch")
    st.caption("CCC equals receivables days plus inventory days less payables days.")
with right:
    st.subheader("Working capital against peg")
    st.plotly_chart(nwc_chart(report), width="stretch")
    st.caption(f"Normalised peg **{aud(peg.value)}** · {peg.explanation}")

st.divider()
st.subheader("Deal comparison")
proposal = st.number_input("Proposed peg (AUD)", value=round(peg.value, 2), step=10000.0)
for col, (label, amount) in zip(
    st.columns(4),
    [
        ("Normalised peg", peg.value),
        ("Range low", peg.low),
        ("Range high", peg.high),
        ("Change in seller proceeds", peg.adjustment(proposal)),
    ],
    strict=True,
):
    col.metric(label, aud(amount))
st.caption(
    "The price adjustment equals the proposed peg minus the normalised peg. A positive amount increases seller proceeds if closing NWC stays the same."
)

left, right = st.columns([3, 2])
with left:
    st.subheader("Seasonality")
    st.plotly_chart(seasonal_chart(report), width="stretch")
    st.caption(" ".join(extremes(report.pattern)))
with right:
    st.subheader("Review flags")
    for finding in report.flags:
        st.warning(finding)
    if not report.flags:
        st.info("No flags raised.")
    st.caption(
        "Checks require six observations. The latest three-month averages trigger flags "
        "when DSO increases by over one day, CCC by over two days or inventory by over "
        "10% versus the preceding three months."
    )
with st.expander("Monthly calculations"):
    st.dataframe(
        metrics.assign(**{"NWC / revenue": metrics["NWC / revenue"] * 100}),
        column_config={
            **{key: st.column_config.NumberColumn(format="%.1f") for key in DAYS},
            "NWC": st.column_config.NumberColumn(format="A$%.2f"),
            "NWC / revenue": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )
st.download_button(
    "Download Excel report",
    export_excel(report, proposal),
    "working_capital.xlsx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    type="primary",
)
