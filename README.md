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
| 1 | Database relations **with constraints** (PK, FK, NOT NULL, CHECK) | 3 | ✅ `database/schema.sql` |
| 2 | Data in the database (synthetic is fine) **+ the script that generated it** | 3 | ✅ `data/generate_data.py` → `database/data.sql` |
| 3 | 5 test queries in an **executable file** | 2 | ⬜ |
| 4 | Application user interface code (CLI is accepted) — input, update, delete | 2.5 | ⬜ |
| 5 | README with **detailed instructions** to run everything | 2 | ⬜ |

> ⚠️ "If we are unable to run your code, you will only be partially graded." Everything must run on a clean computer with **only MySQL and Python installed**, following the README.

---

## Technical decisions (rules for everyone)

- **Database:** MySQL 8.0 or newer (one of the two systems the professor recommends). Database name: `resale_platform`. Engine: InnoDB (needed for foreign keys). MySQL 8.0.16+ is required so `CHECK` constraints are enforced.
- **Database files we submit:** `database/schema.sql` (tables) and `database/data.sql` (all the data as `INSERT`s). The grader can load both with only MySQL — no Python needed for that part.
- **Language:** Python 3.10 or newer. Allowed packages: the standard library + **`mysql-connector-python`** only (listed in `requirements.txt`). Nothing else.
- **Connection settings:** each person copies `app/config.example.py` to `app/config.py` and puts their own MySQL user and password there. `config.py` is in `.gitignore` — **never commit your password**.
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
├── requirements.txt       ← mysql-connector-python
├── database/              ← schema.sql (CREATE TABLE) + data.sql (INSERTs)
├── data/                  ← generate_data.py (writes database/data.sql)
├── queries/               ← test_queries.sql + sample_output.txt
├── app/                   ← CLI user interfaces + config.example.py
└── report/                ← report drafts, screenshots, final PDF
```

---

## How to run (final instructions — will be completed in Task 7)

```bash
# 0. One time: install the MySQL connector for Python
pip install -r requirements.txt

# 1. Create the database and the 8 tables
mysql -u root -p < database/schema.sql

# 2. Load the synthetic data
mysql -u root -p resale_platform < database/data.sql

# 3. Run the 5 test queries
mysql -u root -p resale_platform < queries/test_queries.sql

# 4. Open the user interface (after creating app/config.py)
python app/main.py
```

To regenerate the data (only if the data script changes): `python data/generate_data.py` → rewrites `database/data.sql`.
