from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from school_grades import core

from helpers import EXPORT_ROWS, Row, make_rows, write_export


def averages_for(*rows: Row) -> pd.DataFrame:
    return core.compute_term_averages(core.clean_report_card(make_rows(*rows)))


class TestLetterGrade:
    @pytest.mark.parametrize(
        ("average", "expected"),
        [
            (0.0, "F"),
            (0.49, "F"),
            (0.5, "D-"),
            (0.74, "D-"),
            (0.75, "D"),
            (1.24, "D"),
            (1.25, "D+"),
            (1.5, "C-"),
            (1.75, "C"),
            (2.24, "C"),
            (2.25, "C+"),
            (2.5, "B-"),
            (2.75, "B"),
            (3.19, "B"),
            (3.2, "B+"),
            (3.4, "A-"),
            (3.6, "A"),
            (3.75, "A+"),
            (4.0, "A+"),
        ],
    )
    def test_boundaries(self, average: float, expected: str) -> None:
        assert core.letter_grade(average) == expected


class TestComputeTermAverages:
    def test_weighted_average(self) -> None:
        result = averages_for(
            (1, "PI", "Math", "1º BIM", 4.0),
            (1, "ST", "Math", "1º BIM", 3.0),
            (1, "BQ", "Math", "1º BIM", 2.0),
            (1, "SP", "Math", "1º BIM", 1.0),
        )
        # (2*4 + 3*3 + 1*2 + 1*1) / 7 = 20 / 7
        assert result.loc[0, "average"] == pytest.approx(20 / 7, abs=1e-4)
        assert result.loc[0, "letter_grade"] == "B"

    def test_missing_assessment_counts_as_zero(self) -> None:
        result = averages_for((1, "ST", "Math", "1º BIM", 4.0))
        assert result.loc[0, "average"] == pytest.approx(12 / 7, abs=1e-4)

    def test_blank_score_counts_as_zero(self) -> None:
        result = averages_for(
            (1, "PI", "Math", "1º BIM", None),
            (1, "ST", "Math", "1º BIM", 4.0),
        )
        assert result.loc[0, "average"] == pytest.approx(12 / 7, abs=1e-4)

    def test_only_blank_scores(self) -> None:
        result = averages_for((1, "PI", "Math", "1º BIM", None))
        assert result.loc[0, "average"] == 0
        assert result.loc[0, "letter_grade"] == "F"

    def test_last_repeated_score_wins(self) -> None:
        result = averages_for(
            (1, "ST", "Math", "1º BIM", 1.0),
            (1, "ST", "Math", "1º BIM", 4.0),
        )
        assert result.loc[0, "average"] == pytest.approx(12 / 7, abs=1e-4)

    def test_unknown_assessment_codes_are_ignored(self) -> None:
        result = averages_for(
            (1, "XX", "Math", "1º BIM", 4.0),
            (1, "ST", "Math", "1º BIM", 2.0),
        )
        assert result.loc[0, "average"] == pytest.approx(6 / 7, abs=1e-4)

    def test_one_row_per_term_student_and_subject(self) -> None:
        result = averages_for(
            (1, "PI", "Math", "1º BIM", 3.0),
            (1, "PI", "Math", "2º BIM", 2.0),
            (1, "PI", "Science", "1º BIM", 1.0),
            (2, "PI", "Math", "1º BIM", 4.0),
        )
        assert len(result) == 4
        assert list(result.columns) == core.OUTPUT_COLUMNS

    def test_float_noise_does_not_lower_the_grade(self) -> None:
        # Every score 3.2 -> average exactly 3.2 (B+), even if floats add up to 3.1999...
        result = averages_for(
            *[(1, code, "Math", "1º BIM", 3.2) for code in core.ASSESSMENT_WEIGHTS]
        )
        assert result.loc[0, "letter_grade"] == "B+"


class TestCleanReportCard:
    def test_text_scores_with_decimal_comma_and_spaces(self) -> None:
        data = make_rows(
            (1, " PI ", "Math", "1º BIM ", "3,5"),
            (1, "ST", "Math", "1º BIM", "abc"),
        )
        cleaned = core.clean_report_card(data)
        assert cleaned.loc[0, "assessment"] == "PI"
        assert cleaned.loc[0, "term"] == "1º BIM"
        assert cleaned.loc[0, "score"] == 3.5
        assert pd.isna(cleaned.loc[1, "score"])

    def test_rows_without_student_subject_or_term_are_dropped(self) -> None:
        data = make_rows(
            (1, "PI", "Math", "1º BIM", 3.0),
            (None, "PI", "Math", "1º BIM", 3.0),
            (2, "PI", None, "1º BIM", 3.0),
            (3, "PI", "Math", None, 3.0),
        )
        assert len(core.clean_report_card(data)) == 1

    def test_student_ids_stay_integers(self) -> None:
        data = make_rows((1, "PI", "Math", "1º BIM", 3.0), (None, "PI", "Math", "1º BIM", 3.0))
        data["student_id"] = data["student_id"].astype(float)
        assert core.clean_report_card(data)["student_id"].tolist() == [1]


class TestColumns:
    @pytest.mark.parametrize(
        ("letter", "index"), [("A", 0), ("e", 4), ("Z", 25), ("AA", 26), ("AE", 30)]
    )
    def test_column_index(self, letter: str, index: int) -> None:
        assert core.column_index(letter) == index

    @pytest.mark.parametrize("letter", ["", "1", "A1", "Ç"])
    def test_invalid_column_letters(self, letter: str) -> None:
        with pytest.raises(ValueError, match="Invalid Excel column letter"):
            core.column_index(letter)

    def test_wrong_number_of_columns(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="Expected 7 column letters"):
            core.load_report_card(tmp_path / "unused.xlsx", columns="A,B,C")

    def test_duplicate_columns(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="must be unique"):
            core.load_report_card(tmp_path / "unused.xlsx", columns="A,A,B,C,D,E,F")

    def test_fields_in_any_column_order(self, tmp_path: Path) -> None:
        columns = "B,A,C,D,E,F,G"  # student ID after the assessment code in the sheet
        source = write_export(tmp_path / "export.xlsx", EXPORT_ROWS, columns)
        data = core.load_report_card(source, columns)
        assert data["student_id"].tolist()[:2] == [101, 101]
        assert data["assessment"].tolist()[:2] == ["PI", "ST"]


class TestWriteReport:
    def test_one_formatted_sheet_per_term(self, tmp_path: Path) -> None:
        from openpyxl import load_workbook

        averages = averages_for((1, "PI", "Math", "1º BIM", 4.0), (1, "PI", "Math", "2º BIM", 2.0))
        output = tmp_path / "report.xlsx"
        assert core.write_report(averages, output) == ["1º BIM", "2º BIM"]

        workbook = load_workbook(output)
        assert workbook.sheetnames == ["1º BIM", "2º BIM"]
        assert workbook["1º BIM"].freeze_panes == "A2"
        assert workbook["1º BIM"].auto_filter.ref == "A1:G2"

    def test_unknown_terms_only(self, tmp_path: Path) -> None:
        averages = averages_for((1, "PI", "Math", "1º BIM", 4.0))
        with pytest.raises(ValueError, match="Terms in the file: 1º BIM"):
            core.write_report(averages, tmp_path / "report.xlsx", terms=["4º BIM"])
        assert not (tmp_path / "report.xlsx").exists()

    def test_sheet_names_are_valid_and_unique(self) -> None:
        used: set[str] = set()
        assert core.sheet_name_for("1º BIM", used) == "1º BIM"
        assert core.sheet_name_for("a/b:c", used) == "a-b-c"
        first = core.sheet_name_for("x" * 40, used)
        second = core.sheet_name_for("x" * 40, used)
        assert len(first) <= 31
        assert len(second) <= 31
        assert first != second
