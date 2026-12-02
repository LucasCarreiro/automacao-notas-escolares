"""Command-line interface: ``school-grades EXPORT -o REPORT``."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

from school_grades import __version__
from school_grades.core import (
    DEFAULT_COLUMNS,
    compute_term_averages,
    load_report_card,
    write_report,
)

logger = logging.getLogger("school_grades")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="school-grades",
        description=(
            "Compute weighted term averages and letter grades from a school "
            "report-card export and save them to Excel, one sheet per term."
        ),
        epilog=(
            "examples:\n"
            "  school-grades Boletim.xlsx\n"
            '  school-grades Boletim.xlsx -o report.xlsx --terms "1º BIM" "2º BIM"\n'
            "  school-grades export.xlsx --columns A,B,C,D,E,F,G"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=Path("Boletim.xlsx"),
        help="report-card export to read (default: %(default)s)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("term_averages.xlsx"),
        help="Excel file to create (default: %(default)s)",
    )
    parser.add_argument(
        "--columns",
        default=DEFAULT_COLUMNS,
        help=(
            "comma-separated Excel column letters for student ID, assessment, "
            "subject, term, score, class code and grade level (default: %(default)s)"
        ),
    )
    parser.add_argument(
        "--terms",
        nargs="+",
        metavar="TERM",
        help='only export these terms, e.g. --terms "1º BIM" "2º BIM" '
        "(default: every term in the file)",
    )
    verbosity = parser.add_mutually_exclusive_group()
    verbosity.add_argument(
        "-q", "--quiet", action="store_true", help="only print warnings and errors"
    )
    verbosity.add_argument("-v", "--verbose", action="store_true", help="print debugging details")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return the exit code (0 on success)."""
    args = build_parser().parse_args(argv)

    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(
        logging.WARNING if args.quiet else logging.DEBUG if args.verbose else logging.INFO
    )
    try:
        return _run(args)
    finally:
        logger.removeHandler(handler)


def _run(args: argparse.Namespace) -> int:
    source: Path = args.input
    output: Path = args.output
    if not source.is_file():
        logger.error("Input file not found: %s", source)
        return 1
    if output.suffix.lower() != ".xlsx":
        output = output.with_name(output.name + ".xlsx")

    try:
        data = load_report_card(source, args.columns)
        averages = compute_term_averages(data)
        terms = write_report(averages, output, args.terms)
    except PermissionError:
        logger.error("Can't write %s. Is it open in Excel? Close it and try again.", output)
        return 1
    except ValueError as error:
        logger.error("%s", error)
        return 1

    logger.info(
        "Graded %d student/subject pair(s) across %d term(s): %s",
        int(averages["term"].isin(terms).sum()),
        len(terms),
        ", ".join(terms),
    )
    logger.info("Report saved to %s", output)
    return 0
