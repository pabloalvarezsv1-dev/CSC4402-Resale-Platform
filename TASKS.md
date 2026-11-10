# Tasks — step by step

Each task below is also an **Issue** in this repo. Assign yourself to the issue, then follow [CONTRIBUTING.md](CONTRIBUTING.md).

## Already done

- [x] Choose the enterprise: online resale platform
- [x] E-R diagram → [docs/ER_Diagram.png](docs/ER_Diagram.png)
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
| 1. Database schema | _ | Thu Nov 13 | — |
| 2. Data generation | _ | Mon Nov 17 | 1 |
| 3. Test queries | _ | Wed Nov 19 | 2 |
| 4. Seller interface + main menu | _ | Fri Nov 21 | 1 |
| 5. Buyer interface | _ | Fri Nov 21 | 1, 4 (helper) |
| 6. Admin interface | _ | Fri Nov 21 | 1, 4 (helper) |
| 7. README + final test + ZIP | _ | Wed Nov 26 | 1–6 |
| 8. Report part A | _ | Mon Nov 24 | — |
| 9. Report part B + final PDF | _ | Sat Nov 29 | 3–8 |
| **Submit on Gradescope** | everyone checks | **Sun Nov 30** | all |

Thanksgiving is Thu Nov 27: try to have the code finished before it.

---

## Task 1 — Database schema (`database/`)

**Goal:** create the 8 tables in SQLite with all their constraints. Worth 3 points.

Steps:
1. Create `database/schema.sql` with one `CREATE TABLE` per table in [docs/relational_schemas.md](docs/relational_schemas.md), in this order (a table must exist before another points to it): `seller`, `buyer`, `category`, `listing`, `orders`, `payment`, `shipment`, `review`.
2. For every table add:
   - `PRIMARY KEY` (use `INTEGER PRIMARY KEY` for IDs so SQLite numbers them automatically).
   - `FOREIGN KEY (...) REFERENCES ...` for every FK.
   - `NOT NULL` on columns that must always have a value (names, prices, dates, every FK because participation is total).
   - `UNIQUE` on `username` and `email` in `seller` and `buyer`.
   - `CHECK` rules, for example: `price > 0`, `quantity >= 0`, `rating BETWEEN 1 AND 5`, `status IN (...)`.
3. Create `database/create_db.py` that deletes any old `resale.db`, creates a new one, runs `PRAGMA foreign_keys = ON;` and executes `schema.sql`.
4. Run it and open the database to check the 8 tables exist.

Done when:
- [ ] `python database/create_db.py` creates `database/resale.db` with 8 empty tables
- [ ] Inserting a listing with a `seller_ID` that does not exist **fails** (proves the FK works)
- [ ] Inserting a review with `rating = 7` **fails** (proves the CHECK works)

## Task 2 — Data generation (`data/`)

**Goal:** fill every table with realistic fake data using a script. Worth 3 points (the script must be submitted).

Steps:
1. Create `data/generate_data.py` using only `random` and `datetime` (no Faker — it needs pip).
2. Use lists of sample first names, last names, cities, item titles, carriers, etc.
3. Suggested amounts: 10 categories, 30 sellers, 50 buyers, 150 listings, 200 orders, ~220 payments, ~180 shipments, ~120 reviews.
4. Keep the data consistent:
   - `orders.quantity` ≤ that listing's `quantity`
   - `payment.amount` = listing `price` × order `quantity`
   - `ship_date` ≥ `order_date`, `delivery_date` ≥ `ship_date`
   - only buyers who ordered an item review it
5. Use `random.seed(4402)` so everyone gets the same data.

Done when:
- [ ] `python data/generate_data.py` fills `resale.db` without errors
- [ ] Every table has rows (`SELECT COUNT(*)` for each table)

## Task 3 — Test queries (`queries/`)

**Goal:** 5 queries that show the database works. Worth 2 (code) + 2 (report) points.

Steps:
1. Create `queries/test_queries.sql` with 5 queries, each with a comment explaining what it answers. Use different SQL features. Ideas:
   1. Number of active listings and average price per category (`JOIN` + `GROUP BY`)
   2. Top 5 sellers by total sales revenue (`JOIN` across orders, listing, seller + `ORDER BY` + `LIMIT`)
   3. Buyers who have never written a review (`NOT IN` / `NOT EXISTS`)
   4. Orders paid but not shipped yet (`LEFT JOIN` … `IS NULL`)
   5. Listings with an average rating ≥ 4 and at least 3 reviews (`GROUP BY` + `HAVING`)
2. Create `queries/run_queries.py` that runs the 5 queries and prints each result as a table.
3. Save the output in `queries/sample_output.txt` (the report needs sample outcomes).

Done when:
- [ ] `python queries/run_queries.py` prints 5 results, none empty
- [ ] `queries/sample_output.txt` is committed

## Task 4 — Seller interface + main menu (`app/`)

**Goal:** CLI for sellers, plus the pieces the other interfaces share. Part of 2.5 (code) + 2 (report) points.

Steps:
1. `app/db.py`: a `get_connection()` function that opens `database/resale.db` with `PRAGMA foreign_keys = ON`. Push this first so Tasks 5 and 6 can use it.
2. `app/main.py`: main menu → 1) Seller 2) Buyer 3) Admin 0) Exit.
3. `app/seller_ui.py`: the seller enters their `seller_ID`, then can:
   - **Insert** a new listing
   - **Update** price, quantity or status of their listing
   - **Delete** one of their listings
   - View their listings and their sales
4. Validate input (numbers where numbers are expected) and show friendly errors instead of crashing.

Done when:
- [ ] Insert, update and delete all work and the change is visible in the database
- [ ] Wrong input shows a message, it does not crash
- [ ] Screenshots of each action saved in `report/screenshots/`

## Task 5 — Buyer interface (`app/buyer_ui.py`)

Steps — the buyer enters their `buyer_ID`, then can:
1. Browse/search listings by category or keyword
2. **Insert** an order (and its payment); lower the listing's quantity
3. **Insert / update / delete** their own review
4. **Update** their profile (phone, email, address)
5. View their orders with status and shipment tracking

Done when: same checklist as Task 4.

## Task 6 — Admin interface (`app/admin_ui.py`)

Steps — the platform administrator can:
1. **Insert / update / delete** categories (deleting a category that still has listings must show an error)
2. **Insert** a shipment for a paid order; **update** its delivery date
3. **Update** a payment's status (pending → completed / failed)
4. **Delete** a buyer or seller account (handle what happens to their rows)

Done when: same checklist as Task 4.

## Task 7 — README, final test, ZIP

Steps:
1. Rewrite the "How to run" part of `README.md` with **detailed** steps for someone who has never seen the project: install Python, download, each command, what they should see.
2. On a computer that never ran the project, follow the README exactly from zero. Fix anything that fails.
3. Build the ZIP: `database/`, `data/`, `queries/`, `app/`, `README.md`.

Done when:
- [ ] A teammate who did not write the code runs everything only by reading the README
- [ ] ZIP uploaded to the team folder for submission

## Task 8 — Report part A (`report/`)

Steps:
1. **Enterprise description** (2 pts): background of the resale platform, how it operates (sellers post, buyers order, payments, shipping, reviews), and why it needs a database (many users, thousands of items, keeping orders/payments consistent).
2. **E-R diagram** (2.5 pts): insert `docs/ER_Diagram.png` (split into sub-diagrams if it is too small to read on the page) + one paragraph on the main relationships.
3. **Relational schemas** (2 pts): the 8 schemas with a one-sentence explanation each (from `docs/relational_schemas.md`).

## Task 9 — Report part B + final PDF

Steps:
1. **Test queries** (2 pts): each query, what it answers, and its sample output (from `queries/sample_output.txt`).
2. **Interfaces** (2 pts): screenshot of each interface + what the user can do.
3. **Participation** (2 pts, individual): table below.
4. Format check: Arial 11, single-spaced, single column, **≤ 8 pages**. Export to PDF.

## Participation (fill in your own row)

| Member | GitHub | Tasks | What I did |
|---|---|---|---|
| | | | |
| | | | |
| | | | |
| | | | |
