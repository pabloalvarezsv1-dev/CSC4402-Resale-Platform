# Resale Platform Database — CSC 4402 Project (Fall 2026)

A relational database for an online **resale platform** (similar to Facebook Marketplace or eBay): sellers post used items, buyers purchase them, and the platform tracks payments, shipments and reviews.

**Course:** CSC 4402 — Introduction to Database Management Systems (Prof. Mahmood Jasim), LSU
**Deadline:** Monday, December 1, 2026, 11:59 PM CT — submitted on Gradescope
**Team deadline (internal):** Sunday, November 30, 2026 (one day of buffer)

---

## Quick links

| What | Where |
|---|---|
| Who does what, step by step | [TASKS.md](TASKS.md) |
| How we work with Git (branches, PRs) | [CONTRIBUTING.md](CONTRIBUTING.md) |
| E-R diagram | [docs/ER_Diagram.png](docs/ER_Diagram.png) ([PDF](docs/ER_Diagram.pdf)) |
| Relational schemas | [docs/relational_schemas.md](docs/relational_schemas.md) · [diagram](docs/Relational_Schema.png) |
| Task board | the **Issues** tab of this repo |

---

## What we must submit (from the project description)

The project is worth **25 points**: 12.5 for the report and 12.5 for the code.

### 1. Report — one PDF (12.5 pts)

**Format rules:** single column, single-spaced, **Arial 11 pt**, **8 pages maximum**.

| # | Section | Points | Status |
|---|---|---|---|
| 1 | Description of the enterprise: background, how it operates, why it needs a database | 2 | ⬜ |
| 2 | E-R diagram (can be split into sub-diagrams; clear names) | 2.5 | ✅ diagram done |
| 3 | Relational schemas, with a brief explanation of each | 2 | ✅ schemas done |
| 4 | Test queries (up to 5) **with sample output** | 2 | ⬜ |
| 5 | Application user interfaces **with illustrations (screenshots)** and what the user can do | 2 | ⬜ |
| 6 | Participation: each member and their tasks (**graded individually**) | 2 | ⬜ |

### 2. Code — one ZIP (12.5 pts)

| # | Item | Points | Status |
|---|---|---|---|
| 1 | Database relations **with constraints** (PK, FK, NOT NULL, CHECK) | 3 | ⬜ |
| 2 | Data in the database (synthetic is fine) **+ the script that generated it** | 3 | ⬜ |
| 3 | 5 test queries in an **executable file** | 2 | ⬜ |
| 4 | Application user interface code (CLI is accepted) — input, update, delete | 2.5 | ⬜ |
| 5 | README with **detailed instructions** to run everything | 2 | ⬜ |

> ⚠️ "If we are unable to run your code, you will only be partially graded." Everything must run on a clean computer with **only Python installed**.

---

## Technical decisions (rules for everyone)

- **Database:** SQLite (one file, `database/resale.db`, nothing to install — recommended by the professor).
- **Language:** Python 3.10 or newer, **standard library only** (`sqlite3`, `random`, `datetime`). No `pip install` — the grader must be able to run it as is.
- **Interfaces:** command-line (CLI) menus in Python.
- **Names:** `snake_case` for tables, columns, files and functions. The order table is `orders` (because `ORDER` is a reserved SQL word).
- **Design is frozen:** the 8 tables in [docs/relational_schemas.md](docs/relational_schemas.md). Any change must be agreed by the team first, and then the E-R diagram, the schemas doc and `schema.sql` are updated together.

---

## Repository structure

```
.
├── README.md              ← this file (becomes the final run instructions)
├── TASKS.md               ← step-by-step tasks and who owns each one
├── CONTRIBUTING.md        ← Git workflow
├── docs/                  ← E-R diagram, relational schemas
├── database/              ← schema.sql (CREATE TABLE) and resale.db
├── data/                  ← generate_data.py (synthetic data script)
├── queries/               ← test_queries.sql + run_queries.py
├── app/                   ← CLI user interfaces
└── report/                ← report drafts, screenshots, final PDF
```

---

## How to run (final instructions — will be completed in Task 7)

```bash
# 1. Create the database and tables
python database/create_db.py

# 2. Fill it with synthetic data
python data/generate_data.py

# 3. Run the 5 test queries
python queries/run_queries.py

# 4. Open the user interface
python app/main.py
```
