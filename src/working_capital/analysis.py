"""Shared report for the CLI, dashboard and workbook."""

from dataclasses import dataclass

import pandas as pd

from .flags import flags
from .metrics import calculate
from .peg import Peg, normalise
from .seasonality import seasonal_pattern


def aud(amount: float) -> str:
    """Format an amount in Australian dollars."""
    return f"{'-' if amount < 0 else ''}A${abs(amount):,.0f}"


@dataclass
class Report:
    data: pd.DataFrame
    metrics: pd.DataFrame
    peg: Peg
    pattern: pd.DataFrame
    flags: list[str]
    basis: str


def analyse(
    data: pd.DataFrame, period: str = "monthly", days: float | None = None, method: str = "average"
) -> Report:
    """Calculate a single consistent view of the supplied data."""
    metrics = calculate(data, period, days)
    basis = f"{period.upper()} · " + ("actual days" if days is None else f"{days:g} days")
    return Report(
        data,
        metrics,
        normalise(metrics.NWC, method),
        seasonal_pattern(metrics),
        flags(data, metrics),
        basis,
    )
