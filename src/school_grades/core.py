"""Load a report-card export, compute weighted term averages and write the report."""

from __future__ import annotations

import io
import logging
from bisect import bisect_right
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

#: Fields read from the export, in the order their column letters are given.
#: The comment shows the header used by the school management system.
FIELDS = (
    "student_id",  # RA
    "assessment",  # DESCPROVA
    "subject",  # DISCIPLINA
    "term",  # ETAPADESCRICAO
    "score",  # NOTAFINAL
    "class_code",  # CODTURMA
    "grade_level",  # SERIE
)

#: Excel column letters holding each field above, in the same order.
DEFAULT_COLUMNS = "E,K,L,N,O,X,AE"

#: Assessment code -> weight in the term average.
ASSESSMENT_WEIGHTS: dict[str, int] = {
    "PI": 2,
    "ST": 3,
    "BQ": 1,
    "SP": 1,
}

#: Lower bound of each letter grade on the 0-4 scale, in ascending order.
#: An average gets the letter of the highest bound it reaches; anything below
#: the first bound fails.
GRADE_SCALE: tuple[tuple[float, str], ...] = (
    (0.50, "D-"),
    (0.75, "D"),
    (1.25, "D+"),
    (1.50, "C-"),
    (1.75, "C"),
    (2.25, "C+"),
    (2.50, "B-"),
    (2.75, "B"),
    (3.20, "B+"),
    (3.40, "A-"),
    (3.60, "A"),
    (3.75, "A+"),
)
FAILING_GRADE = "F"

#: Averages are rounded before grading so floating-point noise
#: (e.g. 3.1999999999999997) never drops a student into a lower grade.
AVERAGE_DECIMALS = 4

OUTPUT_COLUMNS = [
    "student_id",
    "subject",
    "average",
    "letter_grade",
    "term",
    "class_code",
    "grade_level",
]

_GRADE_BOUNDS = [bound for bound, _ in GRADE_SCALE]
_GRADE_LETTERS = [FAILING_GRADE] + [letter for _, letter in GRADE_SCALE]
_KEYS = ["term", "student_id", "subject"]
_INVALID_SHEET_CHARS = str.maketrans(dict.fromkeys("[]:*?/\\", "-"))
_SHEET_NAME_MAX = 31


def letter_grade(average: float) -> str:
    """Convert a weighted average on the 0-4 scale to a letter grade."""
    return _GRADE_LETTERS[bisect_right(_GRADE_BOUNDS, average)]


def column_index(letter: str) -> int:
    """Convert an Excel column letter (``A``, ``Z``, ``AE``...) to a 0-based index.

    Raises:
        ValueError: ``letter`` isn't a column letter.
    """
    letter = letter.strip().upper()
    if not letter or not letter.isascii() or not letter.isalpha():
        raise ValueError(f"Invalid Excel column letter: {letter!r}")
    index = 0
    for char in letter:
        index = index * 26 + (ord(char) - ord("A") + 1)
    return index - 1


def load_report_card(path: str | Path, columns: str = DEFAULT_COLUMNS) -> pd.DataFrame:
    """Read the export and return a clean DataFrame with the :data:`FIELDS` columns.

    ``columns`` lists the Excel column letters of each field, in ``FIELDS`` order.

    Raises:
        ValueError: ``columns`` doesn't name one unique column per field.
    """
    positions = [column_index(letter) for letter in columns.split(",")]
    if len(positions) != len(FIELDS):
        raise ValueError(
            f"Expected {len(FIELDS)} column letters ({', '.join(FIELDS)}), "
            f"got {len(positions)}: {columns}"
        )
    if len(set(positions)) != len(positions):
        raise ValueError(f"Column letters must be unique: {columns}")

    # openpyxl is named explicitly so results don't change with pandas' defaults.
    raw = pd.read_excel(path, usecols=positions, engine="openpyxl")
    # pandas returns the columns in sheet order; put them back in FIELDS order.
    sheet_order = sorted(positions)
    data = raw.iloc[:, [sheet_order.index(position) for position in positions]]
    return clean_report_card(data.set_axis(list(FIELDS), axis=1))


def clean_report_card(data: pd.DataFrame) -> pd.DataFrame:
    """Normalize text fields and scores, and drop rows that can't be graded."""
    data = data.loc[:, list(FIELDS)].copy()

    for field in ("assessment", "subject", "term"):
        data[field] = data[field].astype("string").str.strip()

    score = data["score"]
    if not pd.api.types.is_numeric_dtype(score):
        # Accept text scores such as "2,5" (decimal comma).
        score = score.astype("string").str.strip().str.replace(",", ".", regex=False)
    numeric = pd.to_numeric(score, errors="coerce")
    invalid = numeric.isna() & score.notna()
    if invalid.any():
        logger.warning("Ignoring %d score(s) that are not numbers.", int(invalid.sum()))
    data["score"] = numeric

    incomplete = data[_KEYS].isna().any(axis=1)
    if incomplete.any():
        logger.warning(
            "Skipping %d row(s) without a student ID, subject or term.",
            int(incomplete.sum()),
        )
        data = data[~incomplete]

    # Student IDs come back as floats (123.0) when the column has blank cells.
    ids = data["student_id"]
    if pd.api.types.is_float_dtype(ids) and (ids % 1 == 0).all():
        data["student_id"] = ids.astype("Int64")

    return data.reset_index(drop=True)


def compute_term_averages(data: pd.DataFrame) -> pd.DataFrame:
    """Return one row per term, student and subject with the average and grade.

    Each assessment counts with its weight from :data:`ASSESSMENT_WEIGHTS`. A
    missing assessment counts as 0; if an assessment appears more than once,
    the last score wins. Rows keep the order they first appear in the export.
    """
    details = data.groupby(_KEYS, sort=False)[["class_code", "grade_level"]].first()

    graded = data[data["assessment"].isin(list(ASSESSMENT_WEIGHTS)) & data["score"].notna()]
    if graded.empty:
        scores = pd.DataFrame(index=details.index)
    else:
        scores = graded.pivot_table(
            index=_KEYS, columns="assessment", values="score", aggfunc="last"
        )
    scores = scores.reindex(index=details.index, columns=list(ASSESSMENT_WEIGHTS)).fillna(0)

    weights = pd.Series(ASSESSMENT_WEIGHTS, dtype=float)
    average = (scores.mul(weights).sum(axis=1) / weights.sum()).round(AVERAGE_DECIMALS)

    result = details.assign(average=average, letter_grade=average.map(letter_grade))
    return result.reset_index()[OUTPUT_COLUMNS]


def write_report(
    averages: pd.DataFrame, output: str | Path, terms: Sequence[str] | None = None
) -> list[str]:
    """Write one sheet per term to ``output`` and return the terms written.

    By default every term in ``averages`` is written; pass ``terms`` to choose.

    Raises:
        ValueError: None of the requested terms has data.
    """
    available = sorted(str(term) for term in averages["term"].unique())
    if terms:
        unknown = [term for term in terms if term not in available]
        if unknown:
            logger.warning("No data for term(s): %s", ", ".join(unknown))
        selected = [term for term in terms if term in available]
    else:
        selected = available
    if not selected:
        raise ValueError(
            "Nothing to write: no data for the requested terms. "
            f"Terms in the file: {', '.join(available) or 'none'}"
        )

    # Build the workbook in memory first so a failure never leaves a
    # half-written file behind.
    buffer = io.BytesIO()
    used_names: set[str] = set()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for term in selected:
            sheet_name = sheet_name_for(term, used_names)
            sheet = averages[averages["term"] == term]
            sheet.to_excel(writer, sheet_name=sheet_name, index=False)
            _format_sheet(writer.sheets[sheet_name], sheet)
    Path(output).write_bytes(buffer.getvalue())
    return selected


def sheet_name_for(term: str, used: set[str]) -> str:
    """Make a valid, unique Excel sheet name (max 31 characters, none of ``[]:*?/\\``).

    ``used`` holds the names already taken (lower case) and is updated.
    """
    base = str(term).translate(_INVALID_SHEET_CHARS).strip()[:_SHEET_NAME_MAX] or "Sheet"
    name, counter = base, 2
    while name.lower() in used:
        suffix = f" ({counter})"
        name = base[: _SHEET_NAME_MAX - len(suffix)] + suffix
        counter += 1
    used.add(name.lower())
    return name


def _format_sheet(worksheet: Any, frame: pd.DataFrame) -> None:
    """Freeze the header row, turn on filters and size columns to their contents."""
    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    for position, column in enumerate(frame.columns, start=1):
        longest = max([len(str(column))] + [len(str(value)) for value in frame[column]])
        letter = worksheet.cell(row=1, column=position).column_letter
        worksheet.column_dimensions[letter].width = min(longest + 2, 50)
