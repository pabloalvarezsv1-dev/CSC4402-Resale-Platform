# Resale Platform Database — CSC 4402 Project (Fall 2026)

A relational database for an online **resale platform** (similar to Facebook Marketplace or eBay): sellers post used items, buyers purchase them, and the platform tracks payments, shipments and reviews.

**Course:** CSC 4402 — Introduction to Database Management Systems (Prof. Mahmood Jasim), LSU
**Deadline:** Monday, December 1, 2026, 11:59 PM CT — submitted on Gradescope
**Team deadline (internal):** Sunday, November 30, 2026 (one day of buffer)

---

## Quick links

| What | Where |
|---|---|
| **New on the team? Set up your computer and start a branch** | [Team setup](#team-setup-start-here) (below) |
| **How to run the project** | [How to run](#how-to-run) (below) |
| Test accounts | [Test accounts](#test-accounts) |
| Who does what, step by step | [TASKS.md](TASKS.md) |
| How we work with Git (branches, PRs) | [CONTRIBUTING.md](CONTRIBUTING.md) |
| E-R diagram | [docs/ER_Diagram.png](docs/ER_Diagram.png) ([PDF](docs/ER_Diagram.pdf)) |
| Relational schemas | [docs/relational_schemas.md](docs/relational_schemas.md) · [diagram](docs/Relational_Schema.png) |
| Task board | the **Issues** tab of this repo |

---

## Team setup (start here)

Simple steps for teammates. **Part A** is done **once** per computer. **Part B** is done **every time** you start a new task.

Commands are for **macOS (Terminal)**. On **Windows**, use **Command Prompt** and the Windows lines where they are different.

### Part A — Set up your computer (one time)

**A1. Install these programs**

| Program | Where | Check it worked |
|---|---|---|
| MySQL Server 8 | [dev.mysql.com/downloads/mysql](https://dev.mysql.com/downloads/mysql/) — **write down the root password you choose** | `mysql --version` |
| Python 3.10 or newer | [python.org/downloads](https://www.python.org/downloads/) — on Windows, tick **"Add python.exe to PATH"** | macOS: `python3 --version` · Windows: `py --version` |
| Git | macOS: comes with Xcode tools (`xcode-select --install`) · Windows: [git-scm.com](https://git-scm.com/download/win) | `git --version` |
| GitHub CLI | macOS: `brew install gh` · Windows: `winget install GitHub.cli` | `gh --version` |
| VS Code (editor) | [code.visualstudio.com](https://code.visualstudio.com/) | — |

> MySQL must be **running**: macOS → System Settings → **MySQL** → *Start MySQL Server* (turn on *start automatically*). Windows → it runs as the service **MySQL80**.

**A2. Sign in to GitHub and download the project**

```bash
gh auth login                                   # GitHub.com → HTTPS → Login with a web browser
gh repo clone pabloalvarezsv1-dev/CSC4402-Resale-Platform
cd CSC4402-Resale-Platform
```

(The repository is private, so the normal GitHub password does not work in the Terminal — `gh auth login` takes care of that.)

**A3. Install the Python packages**

```bash
python3 -m pip install -r requirements.txt      # Windows: py -m pip install -r requirements.txt
```

**A4. Create your own `app/config.py`**

```bash
cp app/config.example.py app/config.py          # Windows: copy app\config.example.py app\config.py
```

Open `app/config.py` and write **your** MySQL password where it says `your_mysql_password_here`. This file stays on your computer — it is never uploaded.

**A5. Create the database and check that the app runs**

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p resale_platform < database/data.sql
python3 app/main.py                             # Windows: py app\main.py
```

The browser opens the home page. Sign in as seller **11** / `password-11`. Stop the app with **Ctrl + C**. ✅ You're ready.

### Part B — Work on a task (every time)

```
main ──●──────────────●── (after your PR is merged)
        \            /
         ●──●──●────●   your branch: issue-<number>-<name>
```

**B1. Start from the newest `main`**

```bash
git checkout main
git pull
```

**B2. Create your branch** (one branch per task; use the issue number)

```bash
git checkout -b issue-6-admin-interface         # example name
git branch                                      # the * must be on your new branch
```

**B3. Make your changes and test them**

```bash
python3 app/main.py                             # check your pages; Ctrl + C to stop
```

If you changed data or want a clean start, reload the database (the two `mysql` commands in A5).

**B4. Save your work (commit)** — as many times as you want

```bash
git status                                      # see what changed
git add app/buyer_gui.py app/templates/buyer    # add the files you changed (never app/config.py)
git commit -m "Short description of the change (#6)"
```

**B5. Upload your branch**

```bash
git push -u origin issue-6-admin-interface      # first time for this branch
git push                                        # every time after that
```

**B6. Open a Pull Request**

On GitHub, click **Compare & pull request** → base: **`main`** → in the description write **`Closes #<issue number>`** → **Create pull request**. Ask a teammate to review and merge it.

> ⚠️ After the PR is merged, **don't keep adding commits to that branch** — they won't reach `main`. Start again at **B1** with a new branch.

### Common problems

| You see | Fix |
|---|---|
| `Can't connect to local MySQL server` | MySQL is off → start it (A1 note) |
| Nothing appears when typing the MySQL password | Normal — the Terminal hides it. Type it and press Enter |
| `Access denied for user 'root'` | Wrong password → it's the same one you put in `app/config.py` |
| `Address already in use` / `Port 5001 is in use` | An old copy of the app is still running → macOS: `lsof -ti :5001 \| xargs kill -9` · Windows: close the other Command Prompt |
| `has no upstream branch` when pushing | First push of a branch → use `git push -u origin <branch-name>` |
| `Your local changes would be overwritten` | You have unsaved changes → commit them (B4) before switching branches |
| `No module named 'config'` | Do step A4 |

---

## What we must submit (from the project description)

The project is worth **25 points**: 12.5 for the report and 12.5 for the code.

### 1. Report — one PDF (12.5 pts)

**Format rules:** single column, single-spaced, **Arial 11 pt**, **8 pages maximum**.

| # | Section | Points | Status |
|---|---|---|---|
| 1 | Description of the enterprise: background, how it operates, why it needs a database | 2 | ✅ `report/Project_Report.docx` / `.pdf` |
| 2 | E-R diagram (can be split into sub-diagrams; clear names) | 2.5 | ✅ `docs/ER_Diagram.*` (11 entities, matches schema.sql) |
| 3 | Relational schemas, with a brief explanation of each | 2 | ✅ `docs/Relational_Schema.*` + one explanation per table |
| 4 | Test queries (up to 5) **with sample output** | 2 | ✅ copied from `queries/sample_output.txt` (MySQL 8.4) |
| 5 | Application user interfaces **with illustrations (screenshots)** and what the user can do | 2 | ✅ 8 screenshots in the report; all in `report/screenshots/` |
| 6 | Participation: each member and their tasks (**graded individually**) | 2 | ✅ written from the Git history; each member checks their own row |

### 2. Code — one ZIP (12.5 pts)

| # | Item | Points | Status |
|---|---|---|---|
| 1 | Database relations **with constraints** (PK, FK, NOT NULL, CHECK) | 3 | ✅ `database/schema.sql` |
| 2 | Data in the database (synthetic is fine) **+ the script that generated it** | 3 | ✅ `data/generate_data.py` → `database/data.sql` |
| 3 | 5 test queries in an **executable file** | 2 | ✅ `queries/test_queries.sql` + `sample_output.txt` |
| 4 | Application user interface code (CLI is accepted) — input, update, delete | 2.5 | ✅ Seller (web + CLI), Buyer and Admin |
| 5 | README with **detailed instructions** to run everything | 2 | ✅ followed from zero on a clean Linux/MySQL 8.4 setup (Dec 1): every step works |

> ⚠️ "If we are unable to run your code, you will only be partially graded." Everything must run on a clean computer with **only MySQL and Python installed**, following the README.

---

## Technical decisions (rules for everyone)

- **Database:** MySQL 8.0 or newer (one of the two systems the professor recommends). Database name: `resale_platform`. Engine: InnoDB (needed for foreign keys). MySQL 8.0.16+ is required so `CHECK` constraints are enforced.
- **Database files we submit:** `database/schema.sql` (tables) and `database/data.sql` (all the data as `INSERT`s). The grader can load both with only MySQL — no Python needed for that part.
- **Language:** Python 3.10 or newer. Allowed packages: the standard library + **`mysql-connector-python`** + **`Flask`** (both listed in `requirements.txt`). Nothing else.
- **Connection settings:** each person copies `app/config.example.py` to `app/config.py` and puts their own MySQL user and password there. `config.py` is in `.gitignore` — **never commit your password**.
- **Interfaces:** web pages made with **Flask** (Python serves HTML/CSS pages that open in the browser). Everything starts from `app/main.py`. Each type of user is a Flask *Blueprint* in its own file: `seller_gui.py`, `buyer_gui.py`, `admin_gui.py`. A command-line version of the seller interface (`app/seller_ui.py`) is kept as a backup.
- **Code layers:** SQL lives only in the `*_db.py` files (`seller_db.py`, …): functions receive values and `return` results, with no `input()`/`print()`. The `*_gui.py` files only read forms, call those functions and choose which page/message to show. HTML goes in `app/templates/<role>/`, styles in `app/static/style.css`.
- **Passwords:** stored only as a SHA-256 hash (`password_hash`). Test password of every user: `password-<their ID>` (see [Test accounts](#test-accounts)).
- **Names:** `snake_case` for tables, columns, files and functions. The order table is `orders` (because `ORDER` is a reserved SQL word).
- **Design is frozen:** the 11 tables in [docs/relational_schemas.md](docs/relational_schemas.md): the original 8, `listing_photo` (item photos), and `admin` + `admin_action` (who the administrators are and every change they make). Any change must be agreed by the team first, and then the E-R diagram, the schemas doc and `schema.sql` are updated together. The diagrams are in `docs/ER_Diagram.*` and `docs/Relational_Schema.*` (SVG source, PNG, PDF).
- **Photos:** image files go in `app/static/uploads/` (ignored by Git; created when the app starts). The sample data gives every listing one photo from `data/sample_photos/` (70 free Unsplash photos, one per kind of product; credits in `data/sample_photos/CREDITS.md`); the app copies them into `uploads/` the first time it runs. Only JPG, PNG, GIF and WebP, up to 5 MB each and 8 per listing; each file gets a random name. If your database was created before photos existed, the app creates the `listing_photo` table by itself when it starts.

---

## Repository structure

```
.
├── README.md              ← this file: what to submit + how to run
├── TASKS.md               ← step-by-step tasks and who owns each one
├── CONTRIBUTING.md        ← Git workflow
├── requirements.txt       ← mysql-connector-python, flask
├── docs/                  ← E-R diagram, relational schemas
├── database/              ← schema.sql (CREATE TABLE) + data.sql (INSERTs)
├── data/                  ← generate_data.py (writes database/data.sql) + sample_photos/ (70 product photos)
├── queries/               ← test_queries.sql + sample_output.txt
├── app/                   ← the application (see app/README.md)
│   ├── main.py            ← START HERE: web app + home page
│   ├── config.example.py  ← copy to config.py and add your MySQL password
│   ├── db.py              ← get_connection()
│   ├── seller_db.py       ← seller SQL (data layer)
│   ├── seller_gui.py      ← seller web pages (Flask Blueprint)
│   ├── seller_ui.py       ← seller command-line version (backup)
│   ├── buyer_db.py, buyer_gui.py, admin_db.py, admin_gui.py  ← buyer and admin pages
│   ├── photo_db.py        ← listing photo SQL (listing_photo table)
│   ├── photos.py          ← checks and saves uploaded photo files (static/uploads/)
│   ├── templates/         ← HTML: base.html, home.html, seller/…
│   └── static/            ← style.css (design) and fonts/ (Geist, works offline)
└── report/                ← report drafts, screenshots, final PDF
```

---

## How to run

These steps start from a computer that has never run the project. Commands are shown for **macOS (Terminal)** and **Windows (Command Prompt)**. Run them from the **project folder** (the folder that contains this README).

### 0. What you need installed

| Program | Version | Check it with |
|---|---|---|
| MySQL Server | 8.0.16 or newer | `mysql --version` |
| Python | 3.10 or newer | macOS: `python3 --version` · Windows: `py --version` |

Don't have them yet?

- **MySQL:** download **MySQL Community Server** from https://dev.mysql.com/downloads/mysql/ and install it. During the installation it asks you to choose a **root password**: write it down, you need it in steps 3 and 4.
- **Python:** download it from https://www.python.org/downloads/. On Windows, check **"Add python.exe to PATH"** on the first screen of the installer.

**The MySQL server must be running** before steps 4–7:
macOS: **System Settings → MySQL → Start MySQL Server**. Windows: it starts by itself after installing (if not: **Services → MySQL80 → Start**).

> If `mysql` is "not found", add MySQL's `bin` folder to your PATH (macOS: `/usr/local/mysql/bin`; Windows: `C:\Program Files\MySQL\MySQL Server 8.x\bin`). On macOS you can do it for the current Terminal with `export PATH="/usr/local/mysql/bin:$PATH"`.

### 1. Get the code

Unzip the submitted ZIP (or `git clone` the repository) and open a terminal **inside that folder**:

```bash
cd path/to/CSC4402-Resale-Platform
```

Easy way to get there: **macOS** — type `cd ` (with a space) in Terminal, drag the project folder onto the Terminal window and press Enter. **Windows** — open the folder in File Explorer, click the address bar, type `cmd` and press Enter.

To check you're in the right place, `ls` (macOS) or `dir` (Windows) should list `README.md`, `app`, `database`, `data` and `queries`.

### 2. Install the Python packages (one time)

```bash
# macOS
python3 -m pip install -r requirements.txt

# Windows
py -m pip install -r requirements.txt
```

This installs `mysql-connector-python` (talks to MySQL) and `flask` (serves the web pages).

### 3. Tell the app your MySQL password (one time)

```bash
# macOS
cp app/config.example.py app/config.py

# Windows
copy app\config.example.py app\config.py
```

Open the new file to edit it:

```bash
# macOS (opens it in TextEdit)
open -e app/config.py

# Windows (opens it in Notepad)
notepad app\config.py
```

Replace `your_mysql_password_here` with **your** MySQL `root` password (keep the quotes), change `USER` too if you don't use `root`, and **save**. Leave `ADMIN_PASSWORD = "admin-4402"` as it is. This file is ignored by Git, so the password is never uploaded.

### 4. Create the database and load the data

Each command asks for your MySQL password.

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p resale_platform < database/data.sql
```

- `schema.sql` deletes any old `resale_platform` database and creates the 11 tables with all their constraints.
- `data.sql` inserts the synthetic data: 30 sellers, 50 buyers, 10 categories, 300 listings, 150 orders, 165 payments, 92 shipments, 51 reviews, 3 admins, 17 admin actions and 300 listing photos (one sample photo per listing, from `data/sample_photos/`).

> **Windows PowerShell** does not support `<`. Use **Command Prompt (cmd)**, or in PowerShell write: `Get-Content database/schema.sql | mysql -u root -p`

**Run these two commands again any time you want to reset the data** (for example, after testing deletes or a password change).

### 5. Run the 5 test queries

```bash
mysql -u root -p -t resale_platform < queries/test_queries.sql
```

`-t` prints the results as tables. You should see 5 results; they match `queries/sample_output.txt`.

### 6. Start the application

```bash
# macOS
python3 app/main.py

# Windows
py app\main.py
```

The Terminal shows `Running on http://127.0.0.1:5001` and your **browser opens by itself** on the home page. If it doesn't, open **http://127.0.0.1:5001** yourself.

**Leave the Terminal open** while you use the site: it is the server. To stop it, press **Ctrl + C** in the Terminal.

### 7. Use it

1. On the home page, choose **Sell → Continue as seller**. The next page asks whether you **already have an account** or are **new**.
2. **Sign in** with seller ID **11** (or its username) and password **password-11** — any account from the table below works.
   Or choose **Create account** to register a new seller (name, date of birth (18+), SSN, username, email, password, address and bank account). The new seller is signed in right away and can start adding listings.
3. Use the side menu on the left:

| Page | What the seller can do | Database actions |
|---|---|---|
| **Listings** | See all their items (with a thumbnail of each one's cover photo); **add** a new listing, optionally with up to 8 **photos**; **change the price** of an active item; **delete** an item | `SELECT`, `INSERT`, `UPDATE`, `DELETE` on `listing`; `INSERT listing_photo` |
| **Item page** (click a title) | See every detail (photos, description, date posted, category); **edit** the listing; **upload or delete photos**; read the **reviews** of that item; see its **sales** | `SELECT` with `JOIN`s; `UPDATE listing`; `INSERT` / `DELETE listing_photo` |
| **Orders** | See paid orders waiting to ship and **ship them** (carrier + tracking number); **mark shipped orders delivered**; order history with payment status | `INSERT shipment` + `UPDATE orders` in one transaction |
| **Profile** | See and **update** their information (name, username, email, phone, address, payout account); **change password**. SSN and bank account are shown masked | `UPDATE seller` |

The app protects the data with the same rules as the database: you can only see and change **your own** items and orders, sold or removed items can't be edited, paid orders are the only ones that can be shipped, and an item that already has orders can't be deleted (foreign key) — you'll see a red message instead of an error.

**Buyer:** on the home page choose **Shop → Continue as buyer**, then **Sign in** (buyer ID or username, e.g. **38** / **password-38**) or **Create a buyer account** (name, date of birth (18+), username, email, password and shipping address). The side menu has the shop with search and categories, orders (pay, cancel, track), reviews and the profile.

**Admin:** choose **Admin → Continue as admin**, pick **who you are** (one of the 3 rows of the `admin` table: Laura Bennett, Marcus Hill or Sofia Ramirez) and enter the shared password **admin-4402** (it comes from `ADMIN_PASSWORD` in `app/config.example.py`; if you made your `config.py` before this line existed, add `ADMIN_PASSWORD = "admin-4402"` to it and restart the app). Every change an admin makes (cancel an order, remove or restore a listing, add/rename/delete a category, delete an account) is saved in the `admin_action` table under that admin, in the same transaction as the change. The side menu has one page per job:

| Admin page | What it shows and does |
|---|---|
| **Dashboard** | Revenue (last 30 days and all time), open orders, people, a *Needs attention* list (paid orders not shipped after 3 days, unpaid orders, shipments not delivered after 14 days, removed listings), orders by status, sales by category, latest orders and top sellers |
| **Orders** | Every order, filtered by status or searched by order #, item, buyer or seller. Each order has its own page with the item, the buyer, the seller, every payment, the shipment and the review, and a **Cancel and refund** button for orders that haven't shipped |
| **Listings** | Every listing as buyers see it, filtered by status or category. Each listing page shows its orders and reviews, with **Remove from the shop** or **Put back in the shop** |
| **Categories** | Listings, active listings and revenue per category; add, rename, and delete categories nobody uses |
| **Accounts** | Buyers and sellers with their orders and money; each account page shows their orders, listings and reviews, and lets you delete accounts without orders |
| **Activity** | The `admin_action` log: every change, which admin made it and when, filtered by admin or by orders / listings / categories. Each order and listing page also shows its own admin history |

### Test accounts

Every user's password is `password-` followed by their ID. Buyers and sellers can sign in with their **ID or their username**.

| Role | IDs | Password example | Good account to try |
|---|---|---|---|
| Seller | 1 – 30 | seller 8 → `password-8` | **11** (has Paid, Shipped, Pending and Delivered orders, and reviews) |
| Buyer | 1 – 50 | buyer 12 → `password-12` | **38** (has delivered orders and reviews) |
| Admin | 1 – 3 | `admin-4402` (shared) | pick **Marcus Hill** (Moderator) or anyone from the list; the password is `ADMIN_PASSWORD` in `app/config.py` |

### Optional: command-line version (no browser)

```bash
# macOS
python3 app/seller_ui.py

# Windows
py app\seller_ui.py
```

Sign in with a seller ID (or username) and password (e.g. **11** / `password-11`), then use the menu: 1) Add listing 2) View my listings 3) Update price 4) Delete listing 5) Exit.

### If something goes wrong

| Message | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'flask'` (or `'mysql'`) | Packages not installed for this Python | Repeat step 2 with the same `python3`/`py` you use to run the app |
| `error: externally-managed-environment` in step 2 (macOS with Homebrew Python) | That Python blocks global installs | Run `python3 -m pip install --user -r requirements.txt`; if it still refuses, add `--break-system-packages` to that command |
| `No module named 'config'` | `app/config.py` doesn't exist | Do step 3 |
| `Access denied for user 'root'` | Wrong password in `app/config.py` | Fix the password in `app/config.py` |
| `Can't connect to MySQL server on 'localhost:3306'`, or `ERROR 2002 ... '/tmp/mysql.sock'` | MySQL server is not running | Start it (macOS: System Settings → MySQL; Windows: Services → MySQL80) |
| `Unknown database 'resale_platform'` | Step 4 was skipped | Run step 4 |
| `Address already in use` / port 5001 | The app is already running in another Terminal | Stop it there with Ctrl + C, or close that Terminal |
| Browser says "This site can't be reached" | The server isn't running | Start it again (step 6) and keep the Terminal open |
| "Wrong seller ID / username or password" (or buyer) | Typo, or the password was changed during testing | Use `password-<ID>`, or reset the data (step 4) |
| "Set ADMIN_PASSWORD in app/config.py first." | Your `config.py` is older than the admin page | Add the line `ADMIN_PASSWORD = "admin-4402"` to `app/config.py` and restart the app |
| `Table 'resale_platform.admin' doesn't exist` (or `admin_action`) | Your database was created before these two tables were added | Reload the database (step 4): `schema.sql` then `data.sql` |
| "Choose who you are." on the admin sign-in | No admin account was picked in the list | Pick Laura Bennett, Marcus Hill or Sofia Ramirez, then enter the password |
| Old colors/design after an update | The browser cached the old CSS | Reload with Cmd + Shift + R (macOS) or Ctrl + F5 (Windows) |

### Regenerating the data (only if `data/generate_data.py` changes)

```bash
python3 data/generate_data.py          # rewrites database/data.sql
mysql -u root -p < database/schema.sql
mysql -u root -p resale_platform < database/data.sql
mysql -u root -p -t resale_platform < queries/test_queries.sql > queries/sample_output.txt
```
