# Git Workflow and Version Control

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Repository Mode:** Public GitHub Repository (`origin` configured)
- **GitHub URL:** https://github.com/AkashDas-AI/IoT-Based-Air-Quality-Pollution-Monitoring-Dashboard
- **Primary Branch:** `main` (tracks `origin/main`)
- **Status:** Active (Published)
- **Last Updated:** 2027-01-01

---

## Overview

This document defines the Git version control workflow, commit message convention, repository hygiene rules, and future Phase 10 GitHub publishing procedure for the **IoT-Based Air Quality & Pollution Monitoring Dashboard**.

---

## Repository Scope & Branching

- The repository is published publicly on GitHub at https://github.com/AkashDas-AI/IoT-Based-Air-Quality-Pollution-Monitoring-Dashboard.
- Local branch `main` tracks `origin/main`.
- Preserve existing commits and never rewrite, amend, force-push, or delete commit history without explicit authorization.

---

## Mandatory Commit Message Convention

Every commit must follow the format:

```text
type(scope): concise description of the change
```

- Use **lowercase** for both `type` and `scope`.
- Write a concise, imperative, technically descriptive summary.

### Approved Commit Types

| Type | Purpose |
| --- | --- |
| `feat` | New functionality or feature implementation |
| `fix` | Bug fixes and corrections |
| `test` | Unit, integration, and validation tests |
| `docs` | Documentation additions, corrections, and updates |
| `refactor` | Code restructuring without changing intended behavior |
| `chore` | General maintenance and repository configuration |
| `build` | Build configuration and dependency management |
| `ci` | Continuous integration configuration |

### Approved Project Scopes

`setup`, `hardware`, `circuit`, `sensors`, `simulator`, `api`, `aqi`, `alerts`, `dashboard`, `database`, `logging`, `reports`, `analysis`, `docs`, `git`, `roadmap`, `architecture`, `project`, `config`, `testing`.

---

## Phase-Wise Granular Commit Strategy

Keep unrelated changes in separate, meaningful commits wherever appropriate:

1. Feature implementation (`feat(...)`)
2. Unit or integration tests (`test(...)`)
3. Bug fixes (`fix(...)`)
4. Refactoring (`refactor(...)`)
5. Documentation updates (`docs(...)`)

Do not create meaningless commits, commit broken/incomplete work, or force-add ignored files.

---

## Standard Staging & Commit Workflow

For every meaningful change across all ten development phases:

1. Check repository state: `git status`
2. Review diffs: `git diff`
3. Stage logically related files only: `git add <files>`
4. Commit using the mandatory convention: `git commit -m "type(scope): description"`
5. Verify commit hash and message: `git log --oneline -n 10`
6. Confirm a clean working tree: `git status`

A **clean Git working tree** is required at the end of every completed implementation task. Never use destructive Git commands to force a clean status.

---

## Repository Hygiene (`.gitignore`)

The root `.gitignore` excludes Python virtual environments, caches, `.env` secrets, SQLite database files and journals, `data/runtime/*`, `outputs/logs/*`, `outputs/reports/*` (while preserving `.gitkeep` placeholders), temporary directories, firmware build artifacts, and IDE/OS temporary files—while keeping source code, `docs/`, `data/samples/`, `requirements.txt`, and intentional project evidence tracked.

---

## GitHub Remote Setup & Publishing Status (Phase 10)

Published on **2027-01-01**:
- **Remote `origin`:** `https://github.com/AkashDas-AI/IoT-Based-Air-Quality-Pollution-Monitoring-Dashboard.git`
- **License:** MIT (`LICENSE`)
- **CI Workflow:** `.github/workflows/python-tests.yml` (runs `python -m pytest tests -q` on Python 3.11)

---

## Beginner-Friendly GitHub Web UI Guide

### A. Opening the Repository
1. Go to https://github.com/AkashDas-AI/IoT-Based-Air-Quality-Pollution-Monitoring-Dashboard in any web browser.
2. The main tabs at the top are:
   - **Code:** All project folders, files, README, and commit history.
   - **Issues:** Place to track bugs, tasks, or ideas.
   - **Pull requests:** Proposed code changes awaiting review.
   - **Actions:** Automated test runs (GitHub Actions).
   - **Settings:** Repository name, visibility, and permissions (visible only when signed in as the owner).

### B. Understanding Repository Files
- **`backend/`, `dashboard/`, `simulator/`, `tests/`:** Application source code and automated tests.
- **`docs/`:** Technical documentation (`docs/README.md` is the hub; `docs/archive/` holds historical audits and snapshots).
- **`assets/`:** Screenshots (`assets/images/`), architecture diagram, and planned reference circuit diagram (`assets/circuit_diagrams/`).
- **`README.md` & `LICENSE`:** Shown directly on the repository home page below the file list.

### C. Understanding Repository Topics
- Topics appear on the right-hand **About** panel and help recruiters and developers discover the repository by technology or subject.
- To edit topics later: click the **gear icon** next to **About**, update the **Topics** box, and click **Save changes**.

### D. Understanding GitHub Actions
1. Click the **Actions** tab at the top of the repository.
2. Select **Python Tests** in the left sidebar.
3. Click any run in the list to view its status:
   - **Green checkmark:** All automated tests passed.
   - **Red cross:** One or more tests or setup steps failed.
4. Click the job name (`Run pytest suite (Python 3.11)`) and expand any step to read the detailed logs.

### E. Adding Screenshots Later
1. Navigate to `assets/images/` in the **Code** tab.
2. Click **Add file** > **Upload files**, drag in your PNG image, write a short commit message, and click **Commit changes**.
3. Open `README.md`, click the **pencil (Edit)** icon, add `![Description](assets/images/your-file.png)`, and commit.
4. Run `git pull` locally afterwards so your computer stays in sync with GitHub.

### F. Editing Repository Metadata
- Click the **gear icon** beside **About** (right side of the **Code** page) to edit the **Description**, optional **Website/Homepage**, and **Topics**.
- For repository name or visibility, use **Settings** (bottom of the Settings page holds Danger Zone actions—leave those untouched unless needed).

### G. Making Future Project Updates
1. **Edit locally:** Change files on your computer in VS Code.
2. **Stage and commit:** `git add <files>` then `git commit -m "type(scope): short description"`. A commit is a saved snapshot on your computer.
3. **Push:** `git push` uploads your new local commits to GitHub.
4. **Automatic checks:** GitHub Actions runs **Python Tests** automatically after every push to `main` or pull request targeting `main`.
5. **Never** share passwords, personal access tokens, or `.env` files publicly.
