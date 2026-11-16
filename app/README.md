# app/ — the application

Run it from the project folder: `python3 app/main.py` (Windows: `py app\main.py`). Full instructions are in the main [README](../README.md#how-to-run).

Before the first run: copy `config.example.py` to `config.py` and write your own MySQL user/password there (`config.py` is ignored by Git — never commit it).

## How the pieces fit

```
Browser ──▶ main.py ──▶ seller_gui.py ──▶ seller_db.py ──▶ db.py ──▶ config.py
            (home page,  (pages: read      (SQL only:        (opens the   (your MySQL
             plugs in     forms, choose     SELECT/INSERT/    connection)  password)
             Blueprints)  page + message)   UPDATE/DELETE,
                │                           returns results)
                ▼
            templates/  (HTML)   static/style.css  (design)
```

| File | Job |
|---|---|
| `main.py` | Creates the Flask app, shows the home page, plugs in one Blueprint per role. **The file you run.** |
| `db.py` | `get_connection()` — opens a MySQL connection using `config.py`. |
| `config.example.py` | Template for `config.py`. |
| `seller_db.py` | Every SQL statement the seller pages need. No `input()` / `print()`: functions get values as parameters and `return` the result. |
| `seller_gui.py` | The seller pages (a Flask **Blueprint** called `seller`, URLs under `/seller/...`). |
| `seller_ui.py` | Command-line version of the seller interface (backup, runs on its own). |
| `templates/base.html` | Top bar + flash messages; every page extends it. |
| `templates/home.html` | Home page with the Seller / Buyer / Admin cards. |
| `templates/seller/` | `login`, `listings`, `listing` (item page), `orders`, `profile`, `nav` (tabs). |
| `static/style.css` | All the design. Colors are variables at the top (`--blue`, `--green`, …). |

## Adding the Buyer (Task 5) or Admin (Task 6) pages

Follow the seller as the example. For the buyer (admin is the same with `admin`):

1. **`buyer_db.py`** — the SQL. One function per action, e.g.
   ```python
   def get_active_listings(keyword, category_id): ...   # SELECT ... WHERE status = 'Active'
   def place_order(buyer_id, product_id, quantity, method): ...  # INSERT orders + payment, UPDATE listing quantity, one commit
   ```
   Always use `%s` placeholders, `conn.commit()` after changes, and `conn.rollback()` if one of several related changes fails.

2. **`buyer_gui.py`** — the pages:
   ```python
   from flask import Blueprint, render_template, request, redirect, url_for, flash, session
   buyer_bp = Blueprint("buyer", __name__)

   @buyer_bp.route("/buyer/login")
   def login(): ...                      # the home card links to "buyer.login"

   @buyer_bp.route("/buyer/logout")
   def logout(): ...                     # session.clear(); redirect(url_for("home"))
   ```
   Save the logged-in buyer as `session["buyer_id"]` (the home page uses that key to show "Signed in as …"). Check the password with SHA-256 like `check_login` in `seller_db.py` (buyer test password: `password-<buyer_ID>`). Every page must check the session first and only show/change **that buyer's** rows.

3. **`templates/buyer/`** — the HTML. Start each file with `{% extends "base.html" %}` and reuse the CSS classes that already exist (`card`, `btn primary`, `badge active`, `grid`, `flash`, …). Links: `url_for('buyer.<function name>')`.

4. **Plug it in** — two lines in `main.py`:
   ```python
   from buyer_gui import buyer_bp
   app.register_blueprint(buyer_bp)
   ```
   The Buyer card on the home page turns on automatically.

5. **Test** from a fresh database (`schema.sql` → `data.sql`), then open a Pull Request to `main`.
