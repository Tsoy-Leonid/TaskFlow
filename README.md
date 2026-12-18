# TaskFlow — study assignment manager

A local educational website built with Python 3.10+ standard library and SQLite. No external runtime dependencies.

## Run

```bash
cd TaskFlow_Project
python main.py
```

Open http://127.0.0.1:8000 and use the demo account. The database `taskflow.db` is created automatically from `schema.sql` and `seed.sql`.

## Tests and coverage

```bash
python -m unittest discover -s tests -v
python -m coverage run --source=taskflow -m unittest discover -s tests
python -m coverage report -m
```

Coverage is optional and requires `coverage` (it is not an application dependency).

## SAST (limited educational baseline)

```bash
python tools/sast_check.py taskflow main.py
```

`reports/sast_scan1.txt` and `reports/sast_scan2.txt` contain two actual runs of a small local AST checker, and the exact pre-fix file is retained under `reports/snapshots/`. This scanner checks only explicitly documented anti-patterns: it is **not** equivalent to Bandit, Semgrep or a full security audit. Use an established SAST tool for production.

## Features

Create standard or urgent tasks, manage deadlines, view tasks by status, sort by priority/deadline, mark completed, delete, and read an event history and notifications. Three demo projects are preloaded.

## Design patterns

1. Factory Method (`taskflow/domain.py`)
2. Singleton (`taskflow/database.py`)
3. Adapter (`taskflow/patterns.py`)
4. Observer (`taskflow/patterns.py`)
5. Strategy (`taskflow/patterns.py`)

Database access also uses a Repository / DAO (`taskflow/database.py`).

## Limits and security

This is a **local single-user demo**, with no authentication, account switching, CSRF tokens, true email delivery, or cloud synchronization. Keep it on `127.0.0.1`; do not expose the server to the internet or use it with sensitive data. All SQL values are bound using `?` placeholders; user HTML content is escaped.

## Repository layout

- `main.py`: entry point and object wiring
- `taskflow/`: domain, database, patterns, service, HTTP interface
- `schema.sql`: database schema (5 tables)
- `seed.sql`: demo user and projects
- `tests/`: unittest tests
- `diagrams/`: UML-like architecture and ER figures
- `reports/`: coverage and SAST evidence
- `tools/`: limited AST security checker

## Final submission documents

- `TaskFlow_Полная_работа_по_шаблону_РУ.docx`: fully populated Russian technical specification, with four use cases, five patterns with class diagrams, SQL schema/data dictionary, test evidence, risk analysis, team placeholders, and an AI usage disclosure.
- `TaskFlow_Complete_Technical_Specification_EN.docx`: English version suitable for the source-language course template.
- `TaskFlow_Защита_и_словарь_терминов.docx`: defence speech, glossary and likely questions.
- `diagrams/10_browser_desktop.png` and `diagrams/11_browser_mobile.png`: screenshots of *actual generated HTML rendered in Chromium* with temporary example records, not screenshots of a remote deployed server.
- `diagrams/12_tests_and_coverage.png`: visually rendered true test logs (original text under `reports/`).

**Before submission:** enter real group, student names/IDs, date and team contributions, and verify instructor's rules about AI assistance and SAST checkpoints.

## Final submission documents

- `TaskFlow_Полная_работа_по_шаблону_РУ.docx`: fully populated Russian technical specification, with four use cases, five patterns with class diagrams, SQL schema/data dictionary, test evidence, risk analysis, team placeholders, and an AI usage disclosure.
- `TaskFlow_Complete_Technical_Specification_EN.docx`: English version suitable for the source-language course template.
- `TaskFlow_Защита_и_словарь_терминов.docx`: defence speech, glossary and likely questions.
- `diagrams/10_browser_desktop.png` and `diagrams/11_browser_mobile.png`: screenshots of *actual generated HTML rendered in Chromium* with temporary example records, not screenshots of a remote deployed server.
- `diagrams/12_tests_and_coverage.png`: visually rendered true test logs (original text under `reports/`).

**Before submission:** enter real group, student names/IDs, date and team contributions, and verify instructor's rules about AI assistance and SAST checkpoints.
