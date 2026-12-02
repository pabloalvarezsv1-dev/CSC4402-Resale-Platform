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
| `config.example.py` | Template for `config.py` (MySQL user/password and `ADMIN_PASSWORD`). |
| `seller_db.py`, `buyer_db.py`, `admin_db.py` | Every SQL statement each role needs. No `input()` / `print()`: functions get values as parameters and `return` the result. |
| `seller_gui.py`, `buyer_gui.py`, `admin_gui.py` | The pages of each role (Flask **Blueprints** `seller`, `buyer`, `admin`; URLs under `/seller`, `/buyer`, `/admin`). |
| `photo_db.py` | SQL for the `listing_photo` table (add, list and delete a listing's photos; creates the table if an old database doesn't have it). |
| `photos.py` | Checks uploaded image files (JPG, PNG, GIF or WebP, up to 5 MB, 8 per listing), saves them with a random name in `static/uploads/` and deletes them; copies the sample photos from `data/sample_photos/` on startup. |
| `seller_ui.py` | Command-line version of the seller interface (backup, runs on its own). |
| `templates/base.html` | Side menu + flash messages; every page extends it. |
| `templates/home.html` | Home page with the Shop / Sell / Admin cards. |
| `templates/icons.html` | The small line icons used in the menus (`{{ icon("tag") }}`). |
| `templates/photos.html` | The photo gallery and upload form shared by the seller, buyer and admin item pages. |
| `templates/seller/`, `templates/buyer/`, `templates/admin/` | The HTML of each role. `nav.html` in each folder is its side menu. |
| `static/style.css` | All the design. Colors and sizes are variables at the top (`--green`, `--card`, …). |
| `static/fonts/` | Geist fonts (OFL license), stored here so the pages look right without internet. |
| `static/uploads/` | Listing photos: the sample photos the app copies from `data/sample_photos/` when it starts, plus the ones sellers upload (ignored by Git). |

## Adding a page

1. **`<role>_db.py`** — a function with the SQL. Use `%s` placeholders, `conn.commit()` after changes, and `conn.rollback()` if one of several related changes fails.
2. **`<role>_gui.py`** — a route that reads the form, calls that function, `flash()`es a message and renders or redirects.
3. **`templates/<role>/`** — the HTML. Start with `{% extends "base.html" %}`, put `{% block nav %}{% include "<role>/nav.html" %}{% endblock %}` for the side menu, and reuse the CSS classes that exist (`panel`, `stats`, `btn primary`, `badge`, …).
4. Test from a fresh database (`schema.sql` → `data.sql`), then open a Pull Request to `main`.
