# TaskFlow — study assignment manager

A local educational website built with Python 3.10+ standard library and SQLite. No external runtime dependencies.

## 🎥 Project Defense Video

The final project defense demonstrates the application architecture, five design patterns, SQLite database integration, automated testing and live application functionality.

**Student:** Leonid Tsoy  
**Group:** SIS2411 CS  
**University:** IITU  
**Duration:** 6:57

[▶ Download Project Defense Video (MP4)](./TaskFlow_Defense.mp4?raw=true)

## Run

```bash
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

The original educational project used a small local AST checker. Its source and raw scan reports are not included in this repository, so the original scans cannot be reproduced from this checkout alone. The checker is not equivalent to Bandit, Semgrep or a full security audit.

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
- `documents/`: Russian and English technical specifications

## Final submission documents

- [TaskFlow_RU.docx](documents/TaskFlow_RU.docx): fully populated Russian technical specification, with four use cases, five patterns with class diagrams, SQL schema/data dictionary, test evidence, risk analysis, team placeholders, and an AI usage disclosure.
- [TaskFlow_Technical_Specification_EN.docx](documents/TaskFlow_Technical_Specification_EN.docx): English version suitable for the source-language course template.
- `diagrams/10_browser_desktop.png` and `diagrams/11_browser_mobile.png`: screenshots of *actual generated HTML rendered in Chromium* with temporary example records, not screenshots of a remote deployed server.
- `diagrams/12_tests_and_coverage.png`: rendered test and coverage evidence (raw logs are not included in this repository).

**Before submission:** enter real group, student names/IDs, date and team contributions, and verify instructor's rules about AI assistance and SAST checkpoints.
