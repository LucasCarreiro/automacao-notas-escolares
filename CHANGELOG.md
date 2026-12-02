# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-02

First packaged release. The original script becomes an installable
command-line tool and Python library. Averages and letter grades are the same
as before for every student.

### Added

- `school-grades` command (also available as `python -m school_grades`).
- `--output`, `--columns`, `--terms`, `--quiet`, `--verbose` and `--version` options.
- Every term in the export is processed (the 4th term used to be ignored).
- One workbook with a sheet per term, frozen header row, filters and sized columns.
- Text scores with a decimal comma (`2,5`), extra spaces and blank rows are handled.
- Clear errors for a missing input file, invalid column letters, unknown terms
  and an output file left open in Excel.
- Typed Python API: `load_report_card`, `compute_term_averages`, `write_report`
  and more.
- Sample data generator, test suite, type checking, linting and CI on Linux,
  Windows and macOS.

### Changed

- Project renamed to **school-grades** and translated to English.
- Output column headers are in English: `student_id`, `subject`, `average`,
  `letter_grade`, `term`, `class_code`, `grade_level`.
- Averages are rounded to 4 decimal places before grading, so floating-point
  noise can't lower a grade.
- Student/subject lookup rewritten with pandas grouping (much faster on large exports).

### Removed

- The `DESCPROVA` output column, which only held whichever assessment appeared first.

### Fixed

- A blank score made the script crash (`All arrays must be of the same length`).

## [0.1.0] - 2022-10-07

### Added

- Script that reads the report-card export and writes one Excel file per term
  with each student's weighted average and letter grade.

[Unreleased]: https://github.com/LucasCarreiro/school-grades/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/LucasCarreiro/school-grades/releases/tag/v1.0.0
