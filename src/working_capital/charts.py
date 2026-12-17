"""Interactive charts for the review dashboard."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .analysis import Report
from .metrics import DAYS

INK, TEAL, AMBER, BLUE = "#19374E", "#007E73", "#C66225", "#4376BA"


def _style(fig: go.Figure) -> go.Figure:
    """Keep chart controls and titles clear of the plotted series."""
    fig.update_layout(
        height=340,
        margin=dict(l=10, r=15, t=12, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", y=-0.18),
    )
    return fig


def days_chart(report: Report) -> go.Figure:
    """Plot all four day series on one scale."""
    fig = go.Figure()
    for key, colour in zip(DAYS, [TEAL, BLUE, AMBER, INK], strict=True):
        fig.add_scatter(
            x=report.metrics.index,
            y=report.metrics[key],
            name=key,
            mode="lines+markers",
            marker_size=5,
            hovertemplate="%{y:.1f} days",
            line=dict(color=colour, width=3 if key == "CCC" else 1.8),
        )
    fig.update_yaxes(title="Days")
    return _style(fig)


def nwc_chart(report: Report) -> go.Figure:
    """Show observed balances against the benchmark and reference band."""
    fig = go.Figure()
    peg = report.peg
    fig.add_scatter(
        x=report.metrics.index,
        y=report.metrics.NWC,
        mode="lines+markers",
        name="Operating NWC",
        line_color=TEAL,
        hovertemplate="A$%{y:,.0f}",
    )
    fig.add_hrect(
        y0=peg.low, y1=peg.high, fillcolor=TEAL, opacity=0.10, line_width=0, layer="below"
    )
    fig.add_hline(y=peg.value, line_color=AMBER, line_dash="dash", annotation_text="Normalised peg")
    fig.update_yaxes(tickprefix="A$")
    return _style(fig)


def seasonal_chart(report: Report) -> go.Figure:
    """Pair calendar-month mean balances and cycle length."""
    pattern = report.pattern
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(
        x=pattern.index,
        y=pattern.NWC,
        name="Mean NWC",
        marker_color=TEAL,
        hovertemplate="A$%{y:,.0f}",
    )
    fig.add_scatter(
        x=pattern.index,
        y=pattern.CCC,
        name="Mean CCC",
        line_color=AMBER,
        hovertemplate="%{y:.1f} days",
        secondary_y=True,
    )
    fig.update_yaxes(tickprefix="A$", secondary_y=False)
    fig.update_yaxes(title="Days", secondary_y=True)
    return _style(fig)
