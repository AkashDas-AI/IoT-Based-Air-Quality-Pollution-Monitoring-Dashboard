# Git Workflow and Version Control

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Repository Mode:** Local Only (No Remote Configured Yet)
- **Primary Branch:** `main`
- **Status:** Active
- **Last Updated:** 2026-12-31

---

## Overview

This document defines the Git version control workflow, commit message convention, repository hygiene rules, and future Phase 10 GitHub publishing procedure for the **IoT-Based Air Quality & Pollution Monitoring Dashboard**.

---

## Repository Scope & Branching

- The repository is currently maintained **locally** on branch `main`.
- No GitHub remote URL is configured, and no files may be pushed until **Phase 10 – GitHub Upload** is explicitly authorized by **Akash Das**.
- Preserve existing commits and never rewrite, amend, or delete commit history without explicit authorization.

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

## Future GitHub Remote Setup & Phase 10 Publishing

> **Not yet executed.** Perform only after Phase 10 is explicitly authorized.

1. Confirm all ten phases and documentation are complete and tested with a clean working tree.
2. Verify no secrets, credentials, or unintended database/log files are tracked.
3. Create the GitHub repository under the project owner's account.
4. Add the remote URL: `git remote add origin <repository-url>`
5. Push the `main` branch: `git push -u origin main`
6. Verify repository README, diagrams, screenshots, and commit history on GitHub.
