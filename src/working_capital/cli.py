"""Command-line entry point."""

import argparse
from pathlib import Path

from .analysis import analyse, aud
from .excel import export_excel
from .ingest import load_monthly
from .metrics import DAYS, WINDOWS
from .peg import METHODS
from .seasonality import extremes


def main() -> None:
    """Print the latest analysis and optionally write an Excel file."""
    parser = argparse.ArgumentParser(prog="working-capital")
    command = parser.add_subparsers(required=True).add_parser("analyse")
    command.add_argument("--monthly", required=True, type=Path)
    command.add_argument("--period", choices=WINDOWS, default="monthly")
    command.add_argument("--days", type=float, help="Day count for a full period")
    command.add_argument("--method", choices=METHODS, default="average")
    command.add_argument("--proposed-peg", type=float)
    command.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        report = analyse(load_monthly(args.monthly), args.period, args.days, args.method)
        peg = report.peg
        print(f"{report.metrics.index[-1]:%B %Y} · {report.basis}")
        for key in DAYS:
            values = report.metrics[key]
            print(f"{key}  latest {values.iloc[-1]:.1f} days  average {values.mean():.1f} days")
        print(f"Normalised peg {aud(peg.value)}  range {aud(peg.low)} to {aud(peg.high)}")
        print(peg.explanation)
        if args.proposed_peg is not None:
            change = peg.adjustment(args.proposed_peg)
            print(
                f"Proposed peg {aud(args.proposed_peg)}  price adjustment to seller proceeds {aud(change)}"
            )
            print("Assumes the normalised target replaces the proposal at unchanged closing NWC.")
        print(*extremes(report.pattern), sep="\n")
        print("Flags", *(report.flags or ["No flags raised"]), sep="\n")
        if args.out:
            if args.out.suffix.lower() != ".xlsx" or args.out.resolve() == args.monthly.resolve():
                command.error("Choose a separate .xlsx output file")
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_bytes(export_excel(report, args.proposed_peg))
            print(f"Saved {args.out}")
    except (ValueError, OSError) as exc:
        command.error(str(exc))


if __name__ == "__main__":
    main()
