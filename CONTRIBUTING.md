# How we work (Git workflow)

Same workflow as our other team projects: **one issue → one branch → one Pull Request into `dev`**.

## Branches

| Branch | What it is | Who writes to it |
|---|---|---|
| `main` | The final version we submit. Only changes when `dev` is stable. | Merged from `dev` at the end |
| `dev` | Where everyone's work comes together. | Only through Pull Requests |
| `issue-<number>-<short-name>` | Your work on one task. Example: `issue-3-test-queries` | You |

**Never push directly to `main` or `dev`.**

## Step by step for every task

### 1. Pick your task
- Go to the **Issues** tab, open your issue and assign it to yourself (right side → *Assignees*).
- Read the whole issue: it has the steps and the "Done when" checklist.

### 2. Get the latest code

```bash
git clone https://github.com/<owner>/<repo>.git   # only the first time
cd <repo>
git checkout dev
git pull origin dev
```

### 3. Create your branch from `dev`

```bash
git checkout -b issue-3-test-queries
```

### 4. Work and save often

```bash
git add queries/test_queries.sql
git commit -m "Add query 1: listings per category (#3)"
```

- Small commits with clear messages. Put the issue number at the end: `(#3)`.
- Only touch the files your issue talks about. If you need to change something else, say it in the group chat first.

### 5. Push your branch

```bash
git push -u origin issue-3-test-queries
```

### 6. Open a Pull Request
- On GitHub: **Compare & pull request**.
- **Base: `dev`** ← compare: your branch. (Not `main`.)
- Title: same as the issue. In the description write `Closes #3` and how to test it.
- Ask at least **one teammate** to review.

### 7. Review and merge
- The reviewer runs the code on their own computer, then approves or asks for changes.
- After approval, merge into `dev` and delete the branch.

### 8. If `dev` changed while you worked

```bash
git checkout dev
git pull origin dev
git checkout issue-3-test-queries
git merge dev
# fix conflicts if any, then:
git push
```

## Before you open a Pull Request — checklist

- [ ] It runs from a fresh start: `create_db.py` → `generate_data.py` → your part
- [ ] Python standard library only (no `pip install`)
- [ ] Table and column names match [docs/relational_schemas.md](docs/relational_schemas.md)
- [ ] No passwords, personal data or `.db` files from your own testing that don't belong in the repo

## Participation (2 points, graded individually)

The report must list what each person did. The commit history and Pull Requests are our proof, so:
- Work under **your own GitHub account**.
- Assign yourself to your issues.
- At the end, add a line for yourself in the Participation table in [TASKS.md](TASKS.md).
