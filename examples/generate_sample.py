"""Create a fake report-card export to try the script without real student data.

The file mimics the layout of the school system's export: the fields the
script needs sit in columns E, K, L, N, O, X and AE, surrounded by other
columns that are ignored.

Usage:
    python examples/generate_sample.py            # writes examples/sample_report_card.xlsx
    school-grades examples/sample_report_card.xlsx
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

import pandas as pd

# Column letter -> header used by the school system export.
LAYOUT = {
    "E": "RA",
    "K": "DESCPROVA",
    "L": "DISCIPLINA",
    "N": "ETAPADESCRICAO",
    "O": "NOTAFINAL",
    "X": "CODTURMA",
    "AE": "SERIE",
}
LAST_COLUMN = "AE"

SUBJECTS = ["Mathematics", "Portuguese", "Science", "History"]
ASSESSMENTS = ["PI", "ST", "BQ", "SP"]
TERMS = ["1º BIM", "2º BIM", "3º BIM"]
CLASSES = {"6A": "6th grade", "7B": "7th grade"}
STUDENTS_PER_CLASS = 5


def _letters(last: str) -> list[str]:
    """All Excel column letters from A up to ``last``."""
    letters, index = [], 0
    while True:
        name, n = "", index + 1
        while n:
            n, remainder = divmod(n - 1, 26)
            name = chr(ord("A") + remainder) + name
        letters.append(name)
        if name == last:
            return letters
        index += 1


def build_sample(seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    student_id = 20230001
    for class_code, grade_level in CLASSES.items():
        for _ in range(STUDENTS_PER_CLASS):
            for term in TERMS:
                for subject in SUBJECTS:
                    for assessment in ASSESSMENTS:
                        rows.append(
                            {
                                "RA": student_id,
                                "DESCPROVA": assessment,
                                "DISCIPLINA": subject,
                                "ETAPADESCRICAO": term,
                                "NOTAFINAL": round(rng.uniform(0, 4), 1),
                                "CODTURMA": class_code,
                                "SERIE": grade_level,
                            }
                        )
            student_id += 1

    fields = pd.DataFrame(rows)
    columns = {}
    for letter in _letters(LAST_COLUMN):
        header = LAYOUT.get(letter)
        columns[header or f"UNUSED_{letter}"] = fields[header] if header else ""
    return pd.DataFrame(columns)


def main() -> int:
    output = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("sample_report_card.xlsx")
    )
    build_sample().to_excel(output, index=False)
    print(f"Sample export written to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
