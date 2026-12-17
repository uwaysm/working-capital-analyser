"""Calendar month comparisons."""

from calendar import month_abbr

import pandas as pd


def seasonal_pattern(metrics: pd.DataFrame) -> pd.DataFrame:
    """Average across years, retaining calendar order and complete CCC observations."""
    pattern = metrics.groupby(metrics.index.month)[["NWC", "CCC"]].mean()
    pattern.index = pattern.index.map(lambda month: month_abbr[month])
    pattern.index.name = "Month"
    return pattern


def extremes(pattern: pd.DataFrame) -> list[str]:
    """Report the first peak and trough for each series in calendar order."""
    return [
        f"{key} peaks in {pattern[key].idxmax()} and bottoms in {pattern[key].idxmin()}."
        for key in pattern
    ]
