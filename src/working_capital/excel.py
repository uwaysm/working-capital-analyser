"""Create an offline Excel workbook with numeric AUD and day values."""

from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .analysis import Report
from .metrics import DAYS
from .seasonality import extremes

AUD = '"A$"#,##0.00;[Red]-"A$"#,##0.00'


def _sheet(book: Workbook, name: str, frame: pd.DataFrame, formats: list[str]) -> None:
    """Write a table without its index and style it for review."""
    sheet = book.create_sheet(name)
    sheet.freeze_panes = "A2"
    sheet.append(list(frame.columns))
    for row in frame.itertuples(index=False, name=None):
        sheet.append([None if pd.isna(item) else item for item in row])
    for i, (column, fmt) in enumerate(zip(sheet.columns, formats, strict=True), start=1):
        header = column[0]
        header.font = Font(bold=True, color="FFFFFF")
        header.fill = PatternFill("solid", fgColor="123B49")
        for cell in column[1:]:
            cell.number_format = fmt
        width = max(len(str(cell.value)) for cell in column)
        sheet.column_dimensions[get_column_letter(i)].width = max(19, width + 4)


def export_excel(report: Report, proposed: float | None = None) -> bytes:
    """Return six review sheets for download or local use."""
    book = Workbook()
    book.remove(book.active)
    metrics, peg = report.metrics, report.peg
    date = "mmm yyyy"
    _sheet(
        book, "Monthly data", report.data.reset_index(), [date] + [AUD] * len(report.data.columns)
    )
    _sheet(book, "Days metrics", metrics[DAYS].reset_index(), [date] + ["0.0"] * 4)
    balances = metrics[["NWC", "NWC / revenue"]].assign(Peg=peg.value, Low=peg.low, High=peg.high)
    _sheet(book, "NWC and peg", balances.reset_index(), [date, AUD, "0.0%", AUD, AUD, AUD])
    _sheet(book, "Seasonality", report.pattern.reset_index(), ["General", AUD, "0.0"])
    _sheet(
        book,
        "Flags",
        pd.DataFrame({"Review notes": report.flags or ["No flags raised"]}),
        ["General"],
    )
    summary = {"Normalised peg": peg.value, "Minimum": peg.low, "Maximum": peg.high}
    if proposed is not None:
        summary.update(
            {"Proposed peg": proposed, "Change in seller proceeds": peg.adjustment(proposed)}
        )
    _sheet(book, "Summary", pd.DataFrame([summary]), [AUD] * len(summary))
    sheet = book["Summary"]
    notes = [
        f"{metrics.index[0]:%b %Y} – {metrics.index[-1]:%b %Y} · {report.basis}",
        peg.explanation,
        *extremes(report.pattern),
    ]
    if proposed is not None:
        notes.append(
            "Change in seller proceeds equals proposed less normalised peg at fixed closing NWC."
        )
    for note in notes:
        sheet.append([note])
        row = sheet.max_row
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=len(summary))
        sheet.cell(row, 1).alignment = Alignment(wrap_text=True, vertical="center")
        sheet.row_dimensions[row].height = 32
    sheet.append(["Days", "Latest", "Average"])
    for cell in sheet[sheet.max_row][:3]:
        cell.font = Font(bold=True, color="123B49")
    book.active = sheet
    for key in DAYS:
        sheet.append([key, metrics[key].iloc[-1], metrics[key].mean()])
        for col in (2, 3):
            sheet.cell(sheet.max_row, col).number_format = "0.0"
    output = BytesIO()
    book.save(output)
    return output.getvalue()
