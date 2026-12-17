"""Transparent review rules for trends and unusual balances."""

import pandas as pd


def flags(data: pd.DataFrame, metrics: pd.DataFrame) -> list[str]:
    """Compare three-month averages and check NWC dispersion across all months."""
    findings = []
    for series, label in [
        (metrics.DSO, "Rising DSO"),
        (metrics.CCC, "CCC deterioration"),
        (data.inventory, "Inventory build"),
    ]:
        recent = series.dropna().tail(6)
        if len(recent) < 6:
            continue
        prior, latest = recent.iloc[:3].mean(), recent.iloc[3:].mean()
        if series.name == "inventory":
            if latest - prior > abs(prior) * 0.10:
                findings.append(f"{label} exceeds 10% versus the prior three months.")
        elif latest - prior > (1 if series.name == "DSO" else 2):
            findings.append(f"{label} of {latest - prior:.1f} days versus the prior three months.")
    nwc = metrics.NWC
    if len(nwc) >= 6:
        low, high = nwc.quantile([0.25, 0.75])
        margin = 1.5 * (high - low)
        for month in nwc.index[~nwc.between(low - margin, high + margin)]:
            findings.append(f"Unusual NWC in {month:%b %Y} outside the 1.5 IQR fences.")
        if nwc.std(ddof=0) > abs(nwc.mean()) * 0.20:
            findings.append("NWC volatility exceeds 20% of the absolute mean.")
    return findings
