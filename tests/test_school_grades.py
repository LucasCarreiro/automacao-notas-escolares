import pandas as pd
import pytest

import school_grades as sg


def make_rows(*rows):
    """Build a report-card DataFrame from (student, assessment, subject, term, score) tuples."""
    return pd.DataFrame(
        [(*row, "6A", "6th grade") for row in rows],
        columns=list(sg.FIELDS),
    )


def averages_for(*rows):
    return sg.compute_term_averages(sg.clean_report_card(make_rows(*rows)))


def write_export(path, rows, columns=sg.DEFAULT_COLUMNS):
    """Write rows into an .xlsx laid out like the school export (fields in given columns)."""
    positions = [sg.column_index(letter) for letter in columns.split(",")]
    width = max(positions) + 1
    sheet = pd.DataFrame({f"col{i}": [""] * len(rows) for i in range(width)})
    frame = pd.DataFrame(rows, columns=list(sg.FIELDS))
    for field, position in zip(sg.FIELDS, positions):
        sheet[f"col{position}"] = frame[field]
    sheet.to_excel(path, index=False)


# --- letter grades -------------------------------------------------------

@pytest.mark.parametrize(
    "average, expected",
    [
        (0.0, "F"), (0.49, "F"),
        (0.5, "D-"), (0.74, "D-"),
        (0.75, "D"), (1.24, "D"),
        (1.25, "D+"),
        (1.5, "C-"),
        (1.75, "C"), (2.24, "C"),
        (2.25, "C+"),
        (2.5, "B-"),
        (2.75, "B"), (3.19, "B"),
        (3.2, "B+"),
        (3.4, "A-"),
        (3.6, "A"),
        (3.75, "A+"), (4.0, "A+"),
    ],
)
def test_letter_grade_boundaries(average, expected):
    assert sg.letter_grade(average) == expected


# --- averages ------------------------------------------------------------

def test_weighted_average():
    result = averages_for(
        (1, "PI", "Math", "1º BIM", 4.0),
        (1, "ST", "Math", "1º BIM", 3.0),
        (1, "BQ", "Math", "1º BIM", 2.0),
        (1, "SP", "Math", "1º BIM", 1.0),
    )
    # (2*4 + 3*3 + 1*2 + 1*1) / 7 = 20 / 7
    assert result.loc[0, "average"] == pytest.approx(20 / 7, abs=1e-4)
    assert result.loc[0, "letter_grade"] == "B"


def test_missing_assessment_counts_as_zero():
    result = averages_for((1, "ST", "Math", "1º BIM", 4.0))
    assert result.loc[0, "average"] == pytest.approx(12 / 7, abs=1e-4)


def test_blank_score_counts_as_zero_instead_of_crashing():
    result = averages_for(
        (1, "PI", "Math", "1º BIM", None),
        (1, "ST", "Math", "1º BIM", 4.0),
    )
    assert result.loc[0, "average"] == pytest.approx(12 / 7, abs=1e-4)


def test_last_repeated_score_wins():
    result = averages_for(
        (1, "ST", "Math", "1º BIM", 1.0),
        (1, "ST", "Math", "1º BIM", 4.0),
    )
    assert result.loc[0, "average"] == pytest.approx(12 / 7, abs=1e-4)


def test_unknown_assessment_codes_are_ignored():
    result = averages_for(
        (1, "XX", "Math", "1º BIM", 4.0),
        (1, "ST", "Math", "1º BIM", 2.0),
    )
    assert result.loc[0, "average"] == pytest.approx(6 / 7, abs=1e-4)


def test_one_row_per_term_student_and_subject():
    result = averages_for(
        (1, "PI", "Math", "1º BIM", 3.0),
        (1, "PI", "Math", "2º BIM", 2.0),
        (1, "PI", "Science", "1º BIM", 1.0),
        (2, "PI", "Math", "1º BIM", 4.0),
    )
    assert len(result) == 4
    assert list(result.columns) == sg.OUTPUT_COLUMNS


def test_float_noise_does_not_lower_the_grade():
    # Every score 3.2 -> average exactly 3.2 (B+), even if floats add up to 3.1999...
    rows = [(1, code, "Math", "1º BIM", 3.2) for code in sg.ASSESSMENT_WEIGHTS]
    result = averages_for(*rows)
    assert result.loc[0, "letter_grade"] == "B+"


# --- cleaning ------------------------------------------------------------

def test_text_scores_with_decimal_comma_and_spaces():
    data = make_rows(
        (1, " PI ", "Math", "1º BIM ", "3,5"),
        (1, "ST", "Math", "1º BIM", "abc"),
    )
    cleaned = sg.clean_report_card(data)
    assert cleaned.loc[0, "assessment"] == "PI"
    assert cleaned.loc[0, "term"] == "1º BIM"
    assert cleaned.loc[0, "score"] == 3.5
    assert pd.isna(cleaned.loc[1, "score"])


def test_rows_without_student_subject_or_term_are_dropped():
    data = make_rows(
        (1, "PI", "Math", "1º BIM", 3.0),
        (None, "PI", "Math", "1º BIM", 3.0),
        (2, "PI", None, "1º BIM", 3.0),
        (3, "PI", "Math", None, 3.0),
    )
    assert len(sg.clean_report_card(data)) == 1


def test_student_ids_stay_integers():
    data = make_rows((1, "PI", "Math", "1º BIM", 3.0), (None, "PI", "Math", "1º BIM", 3.0))
    data["student_id"] = data["student_id"].astype(float)
    assert sg.clean_report_card(data)["student_id"].tolist() == [1]


# --- column letters ------------------------------------------------------

@pytest.mark.parametrize("letter, index", [("A", 0), ("e", 4), ("Z", 25), ("AA", 26), ("AE", 30)])
def test_column_index(letter, index):
    assert sg.column_index(letter) == index


@pytest.mark.parametrize("letter", ["", "1", "A1", "Ç"])
def test_column_index_rejects_invalid_letters(letter):
    with pytest.raises(ValueError):
        sg.column_index(letter)


# --- end to end ----------------------------------------------------------

ROWS = [
    (101, "PI", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "ST", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "BQ", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "SP", "Math", "1º BIM", 4.0, "6A", "6th grade"),
    (101, "PI", "Math", "2º BIM", 1.0, "6A", "6th grade"),
    (102, "ST", "Math", "2º BIM", 2.0, "6A", "6th grade"),
]


def test_main_writes_one_sheet_per_term(tmp_path):
    source, output = tmp_path / "Boletim.xlsx", tmp_path / "out.xlsx"
    write_export(source, ROWS)

    assert sg.main([str(source), "-o", str(output)]) == 0

    sheets = pd.read_excel(output, sheet_name=None)
    assert list(sheets) == ["1º BIM", "2º BIM"]
    first = sheets["1º BIM"]
    assert first.loc[0, "student_id"] == 101
    assert first.loc[0, "letter_grade"] == "A+"
    assert len(sheets["2º BIM"]) == 2


def test_main_with_custom_columns_and_term_filter(tmp_path):
    source, output = tmp_path / "export.xlsx", tmp_path / "out.xlsx"
    columns = "B,A,C,D,E,F,G"  # fields in a different order than the sheet
    write_export(source, ROWS, columns)

    assert sg.main([str(source), "-o", str(output), "--columns", columns, "--terms", "2º BIM"]) == 0

    sheets = pd.read_excel(output, sheet_name=None)
    assert list(sheets) == ["2º BIM"]
    assert sheets["2º BIM"]["student_id"].tolist() == [101, 102]


def test_main_adds_xlsx_extension(tmp_path):
    source = tmp_path / "Boletim.xlsx"
    write_export(source, ROWS)
    assert sg.main([str(source), "-o", str(tmp_path / "report")]) == 0
    assert (tmp_path / "report.xlsx").is_file()


def test_main_fails_cleanly_on_missing_file(tmp_path):
    assert sg.main([str(tmp_path / "missing.xlsx")]) == 1


def test_main_fails_cleanly_on_unknown_term(tmp_path):
    source, output = tmp_path / "Boletim.xlsx", tmp_path / "out.xlsx"
    write_export(source, ROWS)
    assert sg.main([str(source), "-o", str(output), "--terms", "4º BIM"]) == 1
    assert not output.exists()


def test_sheet_names_are_valid_and_unique():
    used = set()
    assert sg._sheet_name("1º BIM", used) == "1º BIM"
    assert sg._sheet_name("a/b:c", used) == "a-b-c"
    long_name = "x" * 40
    first = sg._sheet_name(long_name, used)
    second = sg._sheet_name(long_name, used)
    assert len(first) <= 31 and len(second) <= 31
    assert first != second
