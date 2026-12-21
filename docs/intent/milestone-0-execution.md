# Milestone 0 Execution Playbook & Statement of Intent

## Confirmed Statement of Intent
- **Outcome:** A concrete, step-by-step Milestone 0 execution playbook with exact `git worktree` commands, copy-paste prompts for Antigravity (`M0-BACKEND`) and Codex (`M0-FRONTEND`), and the `M0-SMOKE` local test & merge steps.
- **User:** Project Owner / Integration Coordinator for Lumi.
- **Why now:** Planning and specs are done, and it is time to run the Milestone 0 dry run with the two-agent split in parallel.
- **Success:** Copy-paste commands and prompts allow running `M0-BACKEND` (in a fresh Antigravity chat) and `M0-FRONTEND` (in Codex) simultaneously, verifying them locally together, and merging to `main`.
- **Constraint:** Must follow `docs/tasks.md` (one fresh-context session per `<TASK-ID>`, `feature/backend` + `feature/frontend` -> `integration` -> `main`) and `CONSTRAINTS.md`.
- **Out of scope:** Writing `backend/` or `frontend/` application code in the interview session, or adding Milestone 1+ features (Auth, Firestore, Gemini, Telegram).

---

## Step 1: Commit This Doc & Create Git Worktrees (PowerShell in `d:\my-personal-agent`)

```powershell
cd d:\my-personal-agent

# Commit this playbook to main so worktrees start clean
git add docs/intent/milestone-0-execution.md
git commit -m "docs: add Milestone 0 execution playbook and intent"

# Create sibling worktrees from main (matching docs/MULTI_AGENT_DEVELOPMENT_PLAN.md)
git worktree add -b feature/backend ..\lumi-ai-ag-backend main
git worktree add -b feature/frontend ..\lumi-ai-codex-ui main
git worktree add -b integration ..\lumi-ai-integration main
```

---

## Step 2: Run `M0-BACKEND` & `M0-FRONTEND` in Parallel

### A. Fresh Antigravity Chat — Open `d:\lumi-ai-ag-backend`
Paste this prompt:

```text
Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/MULTI_AGENT_DEVELOPMENT_PLAN.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Use 1 planner + 1 executor with 0 subagents. Respect $0 Spark-only rules.

Task M0-BACKEND: Scaffold backend/ (FastAPI) with GET /api/health and mocked POST /api/dry-run/message per docs/api-contract.yaml (CORS enabled for http://localhost:5173, no Auth/Firestore/Telegram).
Follow CONSTRAINTS.md (0 mypy/ruff errors, no suppression comments or stubs). Use test-driven-development: write pytest unit tests first for 200 and 422 cases, then implement.
Run pytest, ruff check ., mypy ., and gitleaks dir . --redact --no-banner, commit to feature/backend, and write docs/handoffs/backend/M0-BACKEND.md using docs/handoffs/TEMPLATE.md.
```

### B. Fresh Codex Session — Open `d:\lumi-ai-codex-ui`
Paste this prompt:

```text
Own frontend/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/MULTI_AGENT_DEVELOPMENT_PLAN.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Run as 1 primary session with 0 subagents. Respect $0 Spark-only rules and propose any contract changes via handoffs.

Task M0-FRONTEND: Scaffold frontend/ (React + TypeScript + Vite) with a message form calling POST /api/dry-run/message (using VITE_API_BASE_URL, defaulting to http://localhost:8000). Show loading state, returned reply on success, and error + retry on failure.
Follow CONSTRAINTS.md (0 tsc/eslint errors, no @ts-ignore or stubs). Write Vitest tests for successful and failed submissions.
Run vitest run, tsc --noEmit, eslint ., and gitleaks dir . --redact --no-banner, commit to feature/frontend, and write docs/handoffs/frontend/M0-FRONTEND.md using docs/handoffs/TEMPLATE.md.
```

---

## Step 3: `M0-SMOKE` — Integrate, Verify Locally, and Merge to `main`

Once both agents finish and commit their work:

1. **Review both handoffs** in `d:\lumi-ai-ag-backend\docs\handoffs\backend\M0-BACKEND.md` and `d:\lumi-ai-codex-ui\docs\handoffs\frontend\M0-FRONTEND.md`.
2. **Merge both feature branches into `integration`:**

```powershell
cd d:\lumi-ai-integration
git merge feature/backend
git merge feature/frontend
```

3. **Run backend and frontend locally** (two terminals in `d:\lumi-ai-integration`):

Terminal 1 (Backend):
```powershell
cd d:\lumi-ai-integration\backend
# Activate your Python venv if created, then run FastAPI on port 8000:
uvicorn app.main:app --reload --port 8000
```
*(Check `M0-BACKEND.md` for the exact entrypoint module if different from `app.main:app`.)*

Terminal 2 (Frontend):
```powershell
cd d:\lumi-ai-integration\frontend
$env:VITE_API_BASE_URL="http://localhost:8000"
npm run dev
```

4. **Verify in browser:** Open `http://localhost:5173`, submit a message (e.g. `Hello`), and confirm you see `"Received: Hello"`. Also test stopping the backend and clicking retry to confirm error + retry works.
5. **Merge `integration` into `main` & mark Milestone 0 complete:**

```powershell
cd d:\my-personal-agent
git merge integration
```

Then update `docs/tasks.md` to check off `M0-BACKEND`, `M0-FRONTEND`, and `M0-SMOKE`, and commit on `main`.
