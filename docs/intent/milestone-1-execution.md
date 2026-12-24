# Milestone 1 Execution Playbook

> **Spec:** [docs/specs/SPEC-milestone-1.md](../specs/SPEC-milestone-1.md)
> **API Contract:** [docs/api-contract.yaml](../api-contract.yaml)
> **Tasks:** [docs/tasks.md](../tasks.md)

## Step 1: Commit Updated Docs & Prepare Worktrees (PowerShell in `d:\my-personal-agent`)

```powershell
cd d:\my-personal-agent

git add README.md docs/
git commit -m "docs: approve Milestone 1 spec, API contract, and task plan"

# Ensure feature/backend and feature/frontend worktrees are up to date with main
# (If worktrees already exist from Milestone 0, rebase/merge main into them)
cd ..\lumi-ai-ag-backend
git merge main

cd ..\lumi-ai-codex-ui
git merge main
```

*(If you removed the Milestone 0 worktrees, recreate them from `d:\my-personal-agent`:)*
```powershell
git worktree add -b feature/backend ..\lumi-ai-ag-backend main
git worktree add -b feature/frontend ..\lumi-ai-codex-ui main
git worktree add -b integration ..\lumi-ai-integration main
```

---

## Step 2: Run Wave 1 in Parallel (`M1-FB-01` / `M1-BE-01` + `M1-FE-01`)

### A. Fresh Antigravity Chat — `d:\lumi-ai-ag-backend` (`M1-FB-01`)
```text
Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Use 1 planner + 1 executor with 0 subagents.

Task M1-FB-01: Create firebase/firestore.rules and firebase/firestore.indexes.json scoping users/{uid} subcollections (transactions, budgets, integrations/telegram) with strict owner-only auth checks. Document rule verification cases.
Follow CONSTRAINTS.md, run gitleaks dir . --redact --no-banner, commit to feature/backend, and write docs/handoffs/backend/M1-FB-01.md using docs/handoffs/TEMPLATE.md.
```

### B. Fresh Codex Session — `d:\lumi-ai-codex-ui` (`M1-FE-01`)
```text
Own frontend/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Run as 1 primary session with 0 subagents.

Task M1-FE-01: Implement Firebase Google Sign-In/session state (using VITE_FIREBASE_* env vars) and a typed API client in frontend/ that attaches Authorization: Bearer <idToken>.
Follow CONSTRAINTS.md (0 tsc/eslint errors, no @ts-ignore or stubs). Write Vitest tests for auth state and Authorization header injection.
Run vitest run, npx tsc --noEmit, npm run lint, and gitleaks dir . --redact --no-banner, commit to feature/frontend, and write docs/handoffs/frontend/M1-FE-01.md using docs/handoffs/TEMPLATE.md.
```

---

## Step 3: Run Wave 2 in Parallel (`M1-BE-01` -> `M1-BE-02` -> `M1-BE-03` + `M1-FE-02`)

### A. Fresh Antigravity Chat — `d:\lumi-ai-ag-backend` (`M1-BE-01`)
```text
Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml.

Task M1-BE-01: Implement Firebase ID token verification and ALLOWED_OWNER_EMAIL allowlist dependency in backend/ (deriving uid server-side only, supporting both GOOGLE_APPLICATION_CREDENTIALS and FIREBASE_SERVICE_ACCOUNT_JSON behind a clean service boundary). Write pytest tests for missing/invalid/non-owner/valid tokens.
Run pytest, ruff check ., mypy ., and gitleaks dir . --redact --no-banner, commit to feature/backend, and write docs/handoffs/backend/M1-BE-01.md.
```

### B. Fresh Antigravity Chat — `d:\lumi-ai-ag-backend` (`M1-BE-02`)
```text
Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml.

Task M1-BE-02: Implement FastAPI /api/transactions (GET/POST/PATCH/DELETE), /api/budgets/{month} (GET/PUT overall monthly budget), /api/summary (total, budget progress, category breakdown, MoM history), and /api/chat/message (Gemini using GEMINI_MODEL env var, tool calling for immediate single-expense logging, PII minimization, and graceful 429 fallback) matching docs/api-contract.yaml.
Use integer cents, UTC timestamps, and Asia/Singapore month bucketing. Write pytest tests for finance math, CRUD, and mocked Gemini/Firestore.
Run pytest, ruff check ., mypy ., and gitleaks dir . --redact --no-banner, commit to feature/backend, and write docs/handoffs/backend/M1-BE-02.md.
```

### C. Fresh Antigravity Chat — `d:\lumi-ai-ag-backend` (`M1-BE-03`)
```text
Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml.

Task M1-BE-03: Implement POST /api/telegram/link-token and POST /api/telegram/webhook in backend/ with X-Telegram-Bot-Api-Secret-Token validation, update_id deduplication, rate limiting, single-use linking tokens, and natural-language expense logging via the same finance/Gemini services.
Write pytest tests for secret header validation, duplicate update_id idempotency, and linking flow.
Run pytest, ruff check ., mypy ., and gitleaks dir . --redact --no-banner, commit to feature/backend, and write docs/handoffs/backend/M1-BE-03.md.
```

### D. Fresh Codex Session — `d:\lumi-ai-codex-ui` (`M1-FE-02`)
```text
Own frontend/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml.

Task M1-FE-02: Build the chat-first Finance Tracker UI in frontend/ matching docs/api-contract.yaml:
- Natural-language chat panel calling POST /api/chat/message (and showing graceful fallback notices)
- Overall monthly budget progress card + simple budget editor (S$ display, integer cents sent)
- Category breakdown chart & month-over-month comparison chart (Recharts)
- Recent transactions list formatted in Asia/Singapore with inline Edit and Delete buttons
Write Vitest tests for S$/cents conversion, Asia/Singapore formatting, edit/delete actions, and error states.
Run vitest run, npx tsc --noEmit, npm run lint, and gitleaks dir . --redact --no-banner, commit to feature/frontend, and write docs/handoffs/frontend/M1-FE-02.md.
```

---

## Step 4: Local End-to-End Verification (`integration` -> `main`)
1. Copy `backend/.env` and `frontend/.env.local` into `d:\lumi-ai-integration\` (never commit them).
2. Merge `feature/backend` and `feature/frontend` into `integration`.
3. Run backend (`uvicorn app.main:app --reload --port 8000`) and frontend (`npm run dev`), sign in with Google, log `"spent $12.50 on lunch"`, verify charts + edit/delete + monthly budget, and test `/api/telegram/webhook` locally via HTTP.
4. Merge `integration` -> `main` and check off Milestone 1 tasks in `docs/tasks.md`.
