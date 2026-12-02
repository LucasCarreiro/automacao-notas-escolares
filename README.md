# school-grades

[![CI](https://github.com/LucasCarreiro/school-grades/actions/workflows/ci.yml/badge.svg)](https://github.com/LucasCarreiro/school-grades/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Code style: Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://img.shields.io/badge/mypy-strict-2a6db2)](https://mypy-lang.org/)

**Turn a school report-card export into weighted term averages and letter
grades, in seconds.**

School management systems export every assessment score as its own row, so
working out each student's term average means hours of spreadsheet work for
teachers and coordinators. `school-grades` reads that export, applies the
school's weighting and grading scale, and writes a clean Excel workbook with
one sheet per term.

```console
$ school-grades Boletim.xlsx
INFO: Graded 120 student/subject pair(s) across 3 term(s): 1º BIM, 2º BIM, 3º BIM
INFO: Report saved to term_averages.xlsx
```

## Features

- **Weighted averages** per student, subject and term, with a configurable letter-grade scale (F to A+).
- **Ready-to-share output**: one workbook, one sheet per term, with a frozen header row, filters and sized columns.
- **Handles messy exports**: blank or text scores (`2,5`), extra spaces, blank rows, repeated assessments and IDs read as decimals.
- **Flexible layout**: choose which spreadsheet columns hold each field, and which terms to export.
- **Helpful errors**: missing input file, invalid column letters, unknown terms, output file left open in Excel.
- **Library too**: a small, fully typed Python API.

## Installation

Requires Python 3.10 or newer.

```bash
pipx install git+https://github.com/LucasCarreiro/school-grades.git
```

or, with pip:

```bash
pip install git+https://github.com/LucasCarreiro/school-grades.git
```

## Usage

```bash
# Default: read Boletim.xlsx, write term_averages.xlsx
school-grades

# Choose the input and output files
school-grades exports/report_card_2026.xlsx -o grades_2026.xlsx

# Only some terms
school-grades Boletim.xlsx --terms "1º BIM" "2º BIM"

# An export with a different column layout
school-grades export.xlsx --columns A,B,C,D,E,F,G
```

| Option | Default | Description |
|---|---|---|
| `INPUT` | `Boletim.xlsx` | Report-card export to read |
| `-o`, `--output PATH` | `term_averages.xlsx` | Excel file to create |
| `--columns LETTERS` | `E,K,L,N,O,X,AE` | Column letters for student ID, assessment, subject, term, score, class code and grade level |
| `--terms TERM ...` | every term | Only export these terms |
| `-q`, `--quiet` | off | Only print warnings and errors |
| `-v`, `--verbose` | off | Print debugging details |
| `--version` | | Show the version and exit |

The command exits with status `0` on success and `1` on error.

## Input format

The export is read from the first sheet. Only these columns are used;
everything else is ignored:

| Column | Header in the export | Meaning |
|:-:|---|---|
| E | `RA` | Student ID |
| K | `DESCPROVA` | Assessment code (`PI`, `ST`, `BQ`, `SP`) |
| L | `DISCIPLINA` | Subject |
| N | `ETAPADESCRICAO` | Term (e.g. `1º BIM`) |
| O | `NOTAFINAL` | Score (0–4) |
| X | `CODTURMA` | Class code |
| AE | `SERIE` | Grade level |

If your export uses other columns, list them with `--columns` in the order of
the table above.

## Output

`term_averages.xlsx`, with one sheet per term:

| student_id | subject | average | letter_grade | term | class_code | grade_level |
|---|---|--:|:-:|---|---|---|
| 20230001 | Mathematics | 2.8571 | B | 1º BIM | 6A | 6th grade |
| 20230001 | Portuguese | 1.9714 | C | 1º BIM | 6A | 6th grade |

## Grading rules

Each term has four assessments:

| Code | Weight |
|---|:-:|
| `PI` | 2 |
| `ST` | 3 |
| `BQ` | 1 |
| `SP` | 1 |

```text
average = (2 × PI + 3 × ST + 1 × BQ + 1 × SP) / 7
```

A missing assessment counts as **0**, and if an assessment appears more than
once for the same student and subject, the last score in the file is used.
The average is then converted to a letter grade:

| Average | Grade | | Average | Grade |
|---|:-:|---|---|:-:|
| below 0.50 | F | | 2.25 – 2.49 | C+ |
| 0.50 – 0.74 | D- | | 2.50 – 2.74 | B- |
| 0.75 – 1.24 | D | | 2.75 – 3.19 | B |
| 1.25 – 1.49 | D+ | | 3.20 – 3.39 | B+ |
| 1.50 – 1.74 | C- | | 3.40 – 3.59 | A- |
| 1.75 – 2.24 | C | | 3.60 – 3.74 | A |
| | | | 3.75 and above | A+ |

Weights and grade boundaries are defined in
[`src/school_grades/core.py`](src/school_grades/core.py)
(`ASSESSMENT_WEIGHTS` and `GRADE_SCALE`) and are easy to adapt to another
school's rules.

## Python API

```python
from school_grades import compute_term_averages, load_report_card, write_report

data = load_report_card("Boletim.xlsx")  # clean pandas DataFrame
averages = compute_term_averages(data)  # one row per term, student and subject
write_report(averages, "term_averages.xlsx", terms=["1º BIM"])
```

## Try it with sample data

```bash
git clone https://github.com/LucasCarreiro/school-grades.git
cd school-grades
pip install .
python examples/generate_sample.py
school-grades examples/sample_report_card.xlsx
```

## Privacy

Report cards contain students' personal data. Spreadsheet files are listed in
`.gitignore` so real exports are never committed by accident; use
`examples/generate_sample.py` whenever you need data to share or demo.

## Development

```bash
pip install -e ".[dev]"
pre-commit install

ruff check . && ruff format --check .   # lint and formatting
mypy                                    # strict type checking
pytest --cov                            # tests with coverage
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

### Project structure

```
school-grades/
├── src/school_grades/
│   ├── __init__.py          # public API and version
│   ├── __main__.py          # python -m school_grades
│   ├── cli.py               # command-line interface
│   └── core.py              # loading, grading rules and report writing
├── tests/                   # pytest suite
├── examples/
│   └── generate_sample.py   # creates a fake export to try the tool
├── .github/workflows/ci.yml # lint, type check, tests (Linux/Windows/macOS), build
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
└── pyproject.toml
```

## License

[MIT](LICENSE) © Lucas Carreiro
