"""Deal benchmarks in Australian dollars."""

import math
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Peg:
    value: float
    low: float
    high: float
    explanation: str

    def adjustment(self, proposed: float) -> float:
        """Change to seller proceeds when replacing the proposed target at fixed close NWC."""
        if not math.isfinite(proposed):
            raise ValueError("Proposed peg must be finite")
        return proposed - self.value


METHODS = ("average", "median", "seasonal")


def normalise(nwc: pd.Series, method: str = "average") -> Peg:
    """Calculate a benchmark and observed range for the selected reference months."""
    if nwc.empty or method not in METHODS:
        raise ValueError("Choose a valid peg method and provide monthly NWC")
    values = nwc.tail(12)
    if method == "seasonal":
        values = nwc[nwc.index.month == nwc.index[-1].month]
        if len(values) < 2:
            raise ValueError("Seasonal peg needs at least 13 months")
        description = f"Mean of {len(values)} observations for {nwc.index[-1]:%B}"
    else:
        description = f"Trailing {len(values)}-month {method}"
    value = values.median() if method == "median" else values.mean()
    return Peg(
        float(value),
        float(values.min()),
        float(values.max()),
        description + ". Range shows the minimum and maximum for those months.",
    )
