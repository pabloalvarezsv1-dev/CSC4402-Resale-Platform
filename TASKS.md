# Tasks — step by step

Each task below is also an **Issue** in this repo. Assign yourself to the issue, then follow [CONTRIBUTING.md](CONTRIBUTING.md).

## Already done

- [x] Choose the enterprise: online resale platform
- [x] E-R diagram → [docs/ER_Diagram.pdf](docs/ER_Diagram.pdf)
- [x] Relational schemas → [docs/relational_schemas.md](docs/relational_schemas.md)

## Order of work

```
Task 1: Database schema   ← everything else depends on this, do it first
   ├── Task 2: Data generation
   │      └── Task 3: Test queries
   ├── Task 4: Seller interface (+ main menu, shared db helper)
   ├── Task 5: Buyer interface
   └── Task 6: Admin interface
            └── Task 7: README + final test + ZIP
Task 8: Report part A (can start now)
Task 9: Report part B (after Tasks 3–6)
```

## Schedule

| Task | Owner | Due | Depends on |
|---|---|---|---|
| 1. Database schema ✅ | Pablo | Thu Nov 13 | — |
| 2. Data generation ✅ | Pablo | Mon Nov 17 | 1 |
| 3. Test queries ✅ | Pablo | Wed Nov 19 | 2 |
| 4. Seller interface + main menu ✅ (PR #16) | Pablo | Fri Nov 21 | 1 |
| 5. Buyer interface ✅ (PR #18, sign-up added later) | Minh | Fri Nov 21 | 1, 4 (helper) |
| 6. Admin interface ✅ (PR #23, multi-page admin added later) | Truong | Fri Nov 21 | 1, 4 (helper) |
| 7. README + final test + ZIP 🟡 (ZIP built in `submission/`, tested from zero) | _ | Wed Nov 26 | 1–6 |
| 8. Report part A 🟡 (draft in `report/Project_Report.txt`) | _ | Mon Nov 24 | — |
| 9. Report part B + final PDF 🟡 (draft + screenshots; PDF still to build) | _ | Sat Nov 29 | 3–8 |
| Extra: listing photos + updated diagrams ✅ | _ | Dec 1 | 1, 4 |
| **Submit on Gradescope** | everyone checks | **Sun Nov 30** | all |

Thanksgiving is Thu Nov 27: try to have the code finished before it.

---

## Task 1 — Database schema (`database/`)

**Goal:** create the 10 tables in MySQL with all their constraints. Worth 3 points.

Steps:
1. Create `database/schema.sql`. It starts with:
   ```sql
   DROP DATABASE IF EXISTS resale_platform;
   CREATE DATABASE resale_platform;
   USE resale_platform;
   ```
2. Then one `CREATE TABLE` per table in [docs/relational_schemas.md](docs/relational_schemas.md), in this order (a table must exist before another points to it): `seller`, `buyer`, `category`, `listing`, `orders`, `payment`, `shipment`, `review`, `admin`, `admin_action`. End each one with `ENGINE=InnoDB`.
3. For every table add:
   - `PRIMARY KEY` — IDs as `INT AUTO_INCREMENT PRIMARY KEY`.
   - `FOREIGN KEY (...) REFERENCES ...` for every FK.
   - `NOT NULL` on columns that must always have a value (names, prices, dates, every FK where participation is total). The three optional FKs of `admin_action` (order_ID, product_ID, category_ID) allow NULL and use `ON DELETE SET NULL`.
   - `UNIQUE` on `username` and `email` in `seller` and `buyer`.
   - `CHECK` rules, for example: `price > 0`, `quantity >= 0`, `rating BETWEEN 1 AND 5`, `status IN (...)`.
   - Good types: `DECIMAL(10,2)` for money, `DATE` for dates, `VARCHAR(n)` for text, `CHAR(2)` for state.
   - `condition` is a reserved word in MySQL: write it as `` `condition` `` (with backticks) or rename it `item_condition` (then update the docs too).
4. Create `app/config.example.py` with `HOST`, `USER`, `PASSWORD`, `DATABASE = "resale_platform"`, and make sure `app/config.py` is in `.gitignore`.
5. Run `mysql -u root -p < database/schema.sql` and check with `SHOW TABLES;`.

Done when:
- [ ] `mysql -u root -p < database/schema.sql` creates `resale_platform` with 8 empty tables, without errors
- [ ] Inserting a listing with a `seller_ID` that does not exist **fails** (proves the FK works)
- [ ] Inserting a review with `rating = 7` **fails** (proves the CHECK works)

## Task 2 — Data generation (`data/`)

**Goal:** fill every table with realistic fake data using a script. Worth 3 points (the script must be submitted).

Steps:
1. Create `data/generate_data.py` using only `random` and `datetime` (no Faker). It **writes `database/data.sql`** (one `INSERT` per row, starting with `USE resale_platform;`), so the grader can load the data with MySQL alone.
2. Use lists of sample first names, last names, cities, item titles, carriers, etc.
3. Suggested amounts: 10 categories, 30 sellers, 50 buyers, 150 listings, 200 orders, ~220 payments, ~180 shipments, ~120 reviews.
4. Keep the data consistent:
   - `orders.quantity` ≤ that listing's `quantity`
   - `payment.amount` = listing `price` × order `quantity`
   - `ship_date` ≥ `order_date`, `delivery_date` ≥ `ship_date`
   - only buyers who ordered an item review it
5. Use `random.seed(4402)` so everyone gets the same data.
6. Insert in the same order as the tables are created (parents before children), so no FK fails.

Done when:
- [ ] `python data/generate_data.py` writes `database/data.sql`
- [ ] `mysql -u root -p resale_platform < database/data.sql` loads it without errors
- [ ] Every table has rows (`SELECT COUNT(*)` for each table)
- [ ] `database/data.sql` is committed

## Task 3 — Test queries (`queries/`)

**Goal:** 5 queries that show the database works. Worth 2 (code) + 2 (report) points.

Steps:
1. Create `queries/test_queries.sql` (starts with `USE resale_platform;`) with 5 queries, each with a comment explaining what it answers. Use different SQL features. Ideas:
   1. Number of active listings and average price per category (`JOIN` + `GROUP BY`)
   2. Top 5 sellers by total sales revenue (`JOIN` across orders, listing, seller + `ORDER BY` + `LIMIT`)
   3. Buyers who have never written a review (`NOT IN` / `NOT EXISTS`)
   4. Orders paid but not shipped yet (`LEFT JOIN` … `IS NULL`)
   5. Listings with an average rating ≥ 4 and at least 3 reviews (`GROUP BY` + `HAVING`)
2. Run them: `mysql -u root -p -t resale_platform < queries/test_queries.sql` (`-t` prints the results as tables).
3. Save the output in `queries/sample_output.txt` (the report needs sample outcomes): add `> queries/sample_output.txt` to the command above.

Done when:
- [ ] The command prints 5 results, none empty
- [ ] `queries/sample_output.txt` is committed

## Task 4 — Seller interface + main menu (`app/`) ✅

**Done in PR #16.** The interfaces are **web pages made with Flask** (decided by the team; the CLI is kept as a backup).

What was built:
- `app/db.py` — `get_connection()` (uses `app/config.py`).
- `app/main.py` — starts the website, opens the browser, home page with Seller / Buyer / Admin cards.
- `app/seller_db.py` — all seller SQL (no input/print; functions return results).
- `app/seller_gui.py` + `app/templates/seller/` — seller pages: login (ID + password), listings (insert / update price / delete), item page (details, edit, reviews, sales), orders (ship, mark delivered), profile (update info, change password).
- `app/seller_ui.py` — command-line version (insert / view / update price / delete).
- Input is validated in Python and errors show as red messages instead of crashing.

**How to add Tasks 5 and 6:** follow [app/README.md](app/README.md#adding-the-buyer-task-5-or-admin-task-6-pages) — same pattern as the seller: `<role>_db.py` + `<role>_gui.py` + `templates/<role>/`, then two lines in `main.py`.

## Task 5 — Buyer interface (`app/buyer_db.py`, `app/buyer_gui.py`, `app/templates/buyer/`)

Steps — the buyer signs in with `buyer_ID` + password (`password-<ID>`), then can:
1. Browse/search **active** listings by category or keyword, and open an item page (details + reviews)
2. **Insert** an order and its payment; lower the listing's quantity (and set it to `Sold` at 0) — all in one transaction
3. **Insert / update / delete** their own review (only for items they received: order `Delivered`)
4. **Update** their profile (phone, email, address) and password
5. View their orders with payment status and shipment tracking

Done when:
- [x] Insert, update and delete all work and the change is visible in the database
- [x] Wrong input shows a message, it does not crash
- [x] The Buyer card on the home page works (Blueprint registered in `main.py`)
- [x] Screenshots of each page saved in `report/screenshots/`

Added later: buyers can create an account and sign in with their ID or username.

## Task 6 — Admin interface (`app/admin_db.py`, `app/admin_gui.py`, `app/templates/admin/`)

Note: sellers now ship their own orders and mark them delivered (Task 4), so the admin focuses on overseeing the platform.

Steps — the platform administrator can:
1. **Insert / update / delete** categories (deleting a category that still has listings must show an error)
2. **Update** a payment's status (e.g. refund: `Completed` → `Refunded`, and cancel the order)
3. **Update** a listing's status to `Removed` (take down an item)
4. **Delete** a buyer or seller account that has no orders (show a message if it does)
5. Reports: e.g. sales per category, top sellers (can reuse the test queries)

Done when: same checklist as Task 5 (Admin card on the home page). Insert/update/delete and messages work; screenshots still to save in `report/screenshots/`.

Added later: one page per job (Dashboard, Orders + order page with cancel/refund, Listings + listing page with remove/restore, Categories, Accounts + account page).

## Task 7 — README, final test, ZIP

Steps:
1. Review the "How to run" part of `README.md` (already written in Task 4) and update it with the buyer and admin pages: detailed steps for someone who has never seen the project: install MySQL 8 and Python, download, `pip install -r requirements.txt`, create `app/config.py`, each command (Windows and Mac), and what they should see.
2. On a computer that never ran the project, follow the README exactly from zero. Fix anything that fails.
3. Build the ZIP: `database/` (schema.sql + data.sql), `data/`, `queries/`, `app/` (with `templates/`, `static/` and `config.example.py`, **without** your `config.py`, `practica.py` or `__pycache__/`), `requirements.txt`, `README.md`.

Done when:
- [ ] A teammate who did not write the code runs everything only by reading the README
- [ ] ZIP uploaded to the team folder for submission

## Task 8 — Report part A (`report/`)

Steps:
1. **Enterprise description** (2 pts): background of the resale platform, how it operates (sellers post, buyers order, payments, shipping, reviews), and why it needs a database (many users, thousands of items, keeping orders/payments consistent).
2. **E-R diagram** (2.5 pts): insert `docs/ER_Diagram.pdf` (split into sub-diagrams if it is too small to read on the page) + one paragraph on the main relationships.
3. **Relational schemas** (2 pts): the 10 schemas with a one-sentence explanation each (from `docs/relational_schemas.md`).

## Task 9 — Report part B + final PDF

Steps:
1. **Test queries** (2 pts): each query, what it answers, and its sample output (from `queries/sample_output.txt`).
2. **Interfaces** (2 pts): screenshot of each page (home, seller login, listings, item page, orders, profile, buyer…, admin…) + what the user can do on it (the table in README → "Use it" is a good start).
3. **Participation** (2 pts, individual): table below.
4. Format check: Arial 11, single-spaced, single column, **≤ 8 pages**. Export to PDF.

## Participation (fill in your own row)

| Member | GitHub | Tasks | What I did |
|---|---|---|---|
| | | | |
| | | | |
| | | | |
| | | | |
