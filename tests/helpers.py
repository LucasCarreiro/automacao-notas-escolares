from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from school_grades.core import DEFAULT_COLUMNS, FIELDS, column_index

Row = tuple[Any, ...]


def make_rows(*rows: Row) -> pd.DataFrame:
    """Report-card rows from (student, assessment, subject, term, score) tuples."""
    return pd.DataFrame([(*row, "6A", "6th grade") for row in rows], columns=list(FIELDS))


def write_export(path: Path, rows: list[Row], columns: str = DEFAULT_COLUMNS) -> Path:
    """Write full rows into an .xlsx laid out like the school export.

    Each field goes to the Excel column given for it in ``columns``; every
    other column up to the last one used is left blank.
    """
    positions = [column_index(letter) for letter in columns.split(",")]
    sheet = pd.DataFrame({f"col{i}": [""] * len(rows) for i in range(max(positions) + 1)})
    frame = pd.DataFrame(rows, columns=list(FIELDS))
    for field, position in zip(FIELDS, positions, strict=True):
        sheet[f"col{position}"] = frame[field]
    sheet.to_excel(path, index=False)
    return path


EXPORT_ROWS: list[Row] = [
    (101, "PI", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "ST", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "BQ", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "SP", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "PI", "Math", "2º BIM", 1.0, "6A", "6th grade"),
    (102, "ST", "Math", "2º BIM", 2.0, "6A", "6th grade"),
]
