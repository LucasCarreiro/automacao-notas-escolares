# School Grade Automation

[![Tests](https://github.com/LucasCarreiro/automacao-notas-escolares/actions/workflows/tests.yml/badge.svg)](https://github.com/LucasCarreiro/automacao-notas-escolares/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

Excel data automation with Python, built for schools.

The school management system exports every assessment score as a separate row,
so working out each student's term average by hand means hours of spreadsheet
work. This script reads that export, computes the **weighted average per
student, subject and term**, converts it to a **letter grade** and writes a
clean Excel workbook with one sheet per term, in seconds.

## Features

- Weighted average per student, subject and term
- Letter grade (F to A+) from a configurable grading scale
- One output workbook with a sheet per term, header row frozen and columns sized to fit
- Handles real-world data: blank scores, text scores with a decimal comma (`2,5`), extra spaces, blank rows and repeated assessments
- Command-line options for input/output files, column layout and which terms to export
- Covered by automated tests that run on every push

## How grades are calculated

Each term has four assessments, weighted as follows:

| Code | Weight |
|------|:------:|
| `PI` | 2 |
| `ST` | 3 |
| `BQ` | 1 |
| `SP` | 1 |

```
average = (2 × PI + 3 × ST + 1 × BQ + 1 × SP) / 7
```

A missing assessment counts as **0**. If the same assessment appears more than
once for a student and subject, the last score in the file is used.

The average (0–4 scale) is then converted to a letter grade:

| Average | Grade | | Average | Grade |
|---|:-:|---|---|:-:|
| below 0.50 | F | | 2.25 – 2.49 | C+ |
| 0.50 – 0.74 | D- | | 2.50 – 2.74 | B- |
| 0.75 – 1.24 | D | | 2.75 – 3.19 | B |
| 1.25 – 1.49 | D+ | | 3.20 – 3.39 | B+ |
| 1.50 – 1.74 | C- | | 3.40 – 3.59 | A- |
| 1.75 – 2.24 | C | | 3.60 – 3.74 | A |
| | | | 3.75 and above | A+ |

Weights and grade boundaries live at the top of
[`school_grades.py`](school_grades.py) (`ASSESSMENT_WEIGHTS` and `GRADE_SCALE`)
and are easy to adapt to another school's rules.

## Input format

The script reads the report-card export (`Boletim.xlsx`) and only uses these
columns; everything else in the sheet is ignored:

| Column | Header in the export | Meaning |
|:-:|---|---|
| E | `RA` | Student ID |
| K | `DESCPROVA` | Assessment code (`PI`, `ST`, `BQ`, `SP`) |
| L | `DISCIPLINA` | Subject |
| N | `ETAPADESCRICAO` | Term (e.g. `1º BIM`) |
| O | `NOTAFINAL` | Score |
| X | `CODTURMA` | Class code |
| AE | `SERIE` | Grade level |

If your export uses different columns, pass them with `--columns`.

## Getting started

Requires Python 3.10 or newer.

```bash
git clone https://github.com/LucasCarreiro/automacao-notas-escolares.git
cd automacao-notas-escolares
pip install -r requirements.txt
```

Try it with fake data (no real student information needed):

```bash
python examples/generate_sample.py
python school_grades.py examples/sample_report_card.xlsx
```

Run it on a real export:

```bash
python school_grades.py Boletim.xlsx -o term_averages.xlsx
```

## Output

`term_averages.xlsx`, with one sheet per term (`1º BIM`, `2º BIM`, ...):

| student_id | subject | average | letter_grade | term | class_code | grade_level |
|---|---|---|:-:|---|---|---|
| 20230001 | Mathematics | 2.8571 | B | 1º BIM | 6A | 6th grade |
| 20230001 | Portuguese | 1.9714 | C | 1º BIM | 6A | 6th grade |

## Command-line options

```
python school_grades.py [input] [-o OUTPUT] [--columns LETTERS] [--terms TERM ...]
```

| Option | Default | Description |
|---|---|---|
| `input` | `Boletim.xlsx` | Report-card export to read |
| `-o`, `--output` | `term_averages.xlsx` | Excel file to create |
| `--columns` | `E,K,L,N,O,X,AE` | Column letters for student ID, assessment, subject, term, score, class code and grade level |
| `--terms` | every term in the file | Only export these terms, e.g. `--terms "1º BIM" "2º BIM"` |

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Project structure

```
├── school_grades.py           # the script: load, calculate, export
├── examples/
│   └── generate_sample.py     # creates a fake export to try the script
├── tests/
│   └── test_school_grades.py  # automated tests (pytest)
├── requirements.txt
├── requirements-dev.txt
└── LICENSE
```

## Privacy

Report cards contain personal data about students. Spreadsheet files are
listed in `.gitignore` so real exports are never committed by accident; use
`examples/generate_sample.py` when you need data to share or demo.

## License

Released under the [MIT License](LICENSE).
