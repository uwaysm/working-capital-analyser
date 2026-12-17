"""Period-end balances against trailing flows."""

import math

import pandas as pd

WINDOWS = {"monthly": 1, "quarterly": 3, "ltm": 12}
DAYS = ["DSO", "DIO", "DPO", "CCC"]


def calculate(
    data: pd.DataFrame, period: str = "monthly", days: float | None = None
) -> pd.DataFrame:
    """Use actual calendar days unless a fixed count for the entire window is given."""
    if period not in WINDOWS or len(data) < WINDOWS[period]:
        raise ValueError("Choose a period with at least one complete window")
    if days is not None and (not math.isfinite(days) or days <= 0):
        raise ValueError("Day count must be positive and finite")
    window = WINDOWS[period]
    totals = data[["revenue", "cogs"]].rolling(window).sum()
    if days is None:
        count = pd.Series(data.index.days_in_month, index=data.index).rolling(window).sum()
    else:
        count = days
    result = pd.DataFrame(index=data.index)
    result["DSO"] = data.receivables / totals.revenue * count
    result["DIO"] = data.inventory / totals.cogs * count
    result["DPO"] = data.payables / totals.cogs * count
    result["CCC"] = result.DSO + result.DIO - result.DPO
    result["NWC"] = (
        data.receivables
        + data.inventory
        + data.other_operating_current_assets
        - data.payables
        - data.other_operating_current_liabilities
    )
    result["NWC / revenue"] = result.NWC / totals.revenue
    return result
