from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from school_grades import __version__
from school_grades.cli import main

from helpers import EXPORT_ROWS, write_export


@pytest.fixture
def export(tmp_path: Path) -> Path:
    return write_export(tmp_path / "Boletim.xlsx", EXPORT_ROWS)


def test_writes_one_sheet_per_term(tmp_path: Path, export: Path) -> None:
    output = tmp_path / "out.xlsx"
    assert main([str(export), "-o", str(output)]) == 0

    sheets = pd.read_excel(output, engine="openpyxl", sheet_name=None)
    assert list(sheets) == ["1º BIM", "2º BIM"]
    assert sheets["1º BIM"].loc[0, "student_id"] == 101
    assert sheets["1º BIM"].loc[0, "letter_grade"] == "A+"
    assert len(sheets["2º BIM"]) == 2


def test_custom_columns_and_term_filter(tmp_path: Path) -> None:
    columns = "B,A,C,D,E,F,G"
    source = write_export(tmp_path / "export.xlsx", EXPORT_ROWS, columns)
    output = tmp_path / "out.xlsx"

    args = [str(source), "-o", str(output), "--columns", columns, "--terms", "2º BIM"]
    assert main(args) == 0

    sheets = pd.read_excel(output, engine="openpyxl", sheet_name=None)
    assert list(sheets) == ["2º BIM"]
    assert sheets["2º BIM"]["student_id"].tolist() == [101, 102]


def test_adds_xlsx_extension(tmp_path: Path, export: Path) -> None:
    assert main([str(export), "-o", str(tmp_path / "report")]) == 0
    assert (tmp_path / "report.xlsx").is_file()


def test_quiet_hides_progress(
    tmp_path: Path, export: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG):
        assert main([str(export), "-q", "-o", str(tmp_path / "out.xlsx")]) == 0
    assert "Report saved" not in caplog.text


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"school-grades {__version__}"


def test_missing_input(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR):
        assert main([str(tmp_path / "missing.xlsx")]) == 1
    assert "Input file not found" in caplog.text


def test_unknown_term(tmp_path: Path, export: Path) -> None:
    output = tmp_path / "out.xlsx"
    assert main([str(export), "-o", str(output), "--terms", "4º BIM"]) == 1
    assert not output.exists()


def test_output_open_in_excel(
    tmp_path: Path,
    export: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def locked(*args: object, **kwargs: object) -> None:
        raise PermissionError

    monkeypatch.setattr("school_grades.cli.write_report", locked)
    with caplog.at_level(logging.ERROR):
        assert main([str(export), "-o", str(tmp_path / "out.xlsx")]) == 1
    assert "open in Excel" in caplog.text


def test_runs_as_module(tmp_path: Path, export: Path) -> None:
    output = tmp_path / "out.xlsx"
    result = subprocess.run(
        [sys.executable, "-m", "school_grades", str(export), "-o", str(output)],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).parents[1] / "src")},
    )
    assert result.returncode == 0, result.stderr
    assert output.is_file()
