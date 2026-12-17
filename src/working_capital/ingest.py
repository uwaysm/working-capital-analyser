"""Read and validate monthly balance and flow data."""

from pathlib import Path
from typing import BinaryIO
from zipfile import BadZipFile

import numpy as np
import pandas as pd
from openpyxl.utils.exceptions import InvalidFileException

FLOWS = ["revenue", "cogs"]
REQUIRED = [*FLOWS, "receivables", "inventory", "payables"]
OPTIONAL = ["other_operating_current_assets", "other_operating_current_liabilities"]


def load_monthly(source: str | Path | BinaryIO) -> pd.DataFrame:
    """Read a CSV or XLSX file with one row per consecutive month."""
    name = source if isinstance(source, (str, Path)) else getattr(source, "name", "")
    suffix = Path(name).suffix.lower()
    try:
        if suffix == ".csv":
            frame = pd.read_csv(source, header=None, dtype=object)
        elif suffix == ".xlsx":
            frame = pd.read_excel(source, engine="openpyxl", header=None, dtype=object)
        else:
            raise ValueError("Expected .csv or .xlsx")
    except (ValueError, OSError, BadZipFile, InvalidFileException, KeyError) as exc:
        raise ValueError(f"Cannot read monthly data. {exc}") from exc
    if frame.empty:
        raise ValueError("Provide a header and at least one month")
    # Read headers as data so pandas cannot silently rename duplicate fields.
    frame.columns = frame.iloc[0].tolist()
    return validate(frame.iloc[1:])


def validate(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a sorted frame indexed by month start with numeric AUD columns."""
    frame = frame.copy()
    frame.columns = frame.columns.astype(str).str.strip().str.lower().str.replace(" ", "_")
    frame = frame.rename(
        columns={"date": "month", "trade_receivables": "receivables", "trade_payables": "payables"}
    )
    if frame.columns.has_duplicates:
        raise ValueError("Duplicate column names")
    missing = sorted(set(["month", *REQUIRED]) - set(frame.columns))
    if missing:
        raise ValueError("Missing columns " + ", ".join(missing))
    if frame.empty:
        raise ValueError("Provide at least one month")
    raw = frame.pop("month").astype(str).str.strip().str.removesuffix(" 00:00:00")
    dates = pd.to_datetime(raw, format="ISO8601", errors="coerce")
    if dates.isna().any() or not raw.str.fullmatch(r"\d{4}-\d{2}(-\d{2})?").all():
        raise ValueError("Use valid dates in YYYY-MM or YYYY-MM-DD format")
    frame.index = pd.DatetimeIndex(dates, name="month").to_period("M").to_timestamp()
    frame = frame.sort_index()
    if frame.index.has_duplicates:
        raise ValueError("Duplicate month")
    if not frame.index.equals(pd.date_range(frame.index[0], frame.index[-1], freq="MS")):
        raise ValueError("Missing month in data")
    for field in OPTIONAL:
        if field not in frame:
            frame[field] = 0.0
    frame = frame[REQUIRED + OPTIONAL].apply(pd.to_numeric, errors="coerce")
    if not np.isfinite(frame.to_numpy(dtype=float)).all():
        raise ValueError("Amounts must be finite numbers with no blanks")
    if (frame[FLOWS] <= 0).any().any():
        raise ValueError("Monthly revenue and COGS must be positive")
    return frame
