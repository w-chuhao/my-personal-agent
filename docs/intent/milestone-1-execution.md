# Milestone 1 Execution Playbook (Single-Folder Sequential Flow)

> **Spec:** [docs/specs/SPEC-milestone-1.md](../specs/SPEC-milestone-1.md)
> **API Contract:** [docs/api-contract.yaml](../api-contract.yaml)
> **Tasks:** [docs/tasks.md](../tasks.md)

## Step 1: Commit Docs & Create `milestone-1` Branch (PowerShell in `d:\my-personal-agent`)

```powershell
cd d:\my-personal-agent

git add README.md docs/
git commit -m "docs: approve Milestone 1 spec, API contract, and task plan"

git checkout -b milestone-1
```

*(Run **one agent at a time** in `d:\my-personal-agent` so Antigravity and Codex never collide on `git add` / `git commit`.)*

---

## Step 2: Backend & Firebase Tasks (Antigravity — `d:\my-personal-agent`, one session per task)

### 1. `M1-FB-01` — Firestore Security Rules & Indexes
```text
Use the using-agent-skills skill first to select and apply the right skills for this task.

Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Use 1 planner + 1 executor with 0 subagents.

Task M1-FB-01: Create firebase/firestore.rules and firebase/firestore.indexes.json scoping users/{uid} subcollections (transactions, budgets, integrations/telegram) with strict owner-only auth checks. Document rule verification cases.
Follow CONSTRAINTS.md, run gitleaks dir . --redact --no-banner, commit to milestone-1, and write docs/handoffs/backend/M1-FB-01.md using docs/handoffs/TEMPLATE.md.
```

### 2. `M1-BE-01` — Firebase ID Token Auth & Owner Allowlist
```text
Use the using-agent-skills skill first to select and apply the right skills for this task.

Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Use 1 planner + 1 executor with 0 subagents.

Task M1-BE-01: Implement Firebase ID token verification and ALLOWED_OWNER_EMAIL allowlist dependency in backend/ (deriving uid server-side only, supporting both GOOGLE_APPLICATION_CREDENTIALS and FIREBASE_SERVICE_ACCOUNT_JSON behind a clean service boundary). Write pytest tests for missing/invalid/non-owner/valid tokens.
Run pytest, ruff check ., mypy ., and gitleaks dir . --redact --no-banner, commit to milestone-1, and write docs/handoffs/backend/M1-BE-01.md using docs/handoffs/TEMPLATE.md.
```

### 3. `M1-BE-02` — Finance Endpoints, Overall Budget, MoM Summary & Gemini Chat
```text
Use the using-agent-skills skill first to select and apply the right skills for this task.

Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Use 1 planner + 1 executor with 0 subagents.

Task M1-BE-02: Implement FastAPI /api/transactions (GET/POST/PATCH/DELETE), /api/budgets/{month} (GET/PUT overall monthly budget), /api/summary (total, budget progress, category breakdown, MoM history), and /api/chat/message (Gemini using GEMINI_MODEL env var, tool calling for immediate single-expense logging, PII minimization, and graceful 429 fallback) matching docs/api-contract.yaml.
Use integer cents, UTC timestamps, and Asia/Singapore month bucketing. Write pytest tests for finance math, CRUD, and mocked Gemini/Firestore.
Run pytest, ruff check ., mypy ., and gitleaks dir . --redact --no-banner, commit to milestone-1, and write docs/handoffs/backend/M1-BE-02.md using docs/handoffs/TEMPLATE.md.
```

### 4. `M1-BE-03` — Telegram Webhook & Single-Use Linking
```text
Use the using-agent-skills skill first to select and apply the right skills for this task.

Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Use 1 planner + 1 executor with 0 subagents.

Task M1-BE-03: Implement POST /api/telegram/link-token and POST /api/telegram/webhook in backend/ with X-Telegram-Bot-Api-Secret-Token validation, update_id deduplication, rate limiting, single-use linking tokens, unlinked chat rejection (never call Gemini for unlinked chats), optional ALLOWED_TELEGRAM_USER_ID check, and natural-language expense logging via the existing finance/Gemini services.
Write pytest tests for secret header validation, duplicate update_id idempotency, unlinked/unauthorized user rejection, and linking flow.
Run pytest, ruff check ., mypy ., and gitleaks dir . --redact --no-banner, commit to milestone-1, and write docs/handoffs/backend/M1-BE-03.md using docs/handoffs/TEMPLATE.md.
```

---

## Step 3: Frontend Tasks (Codex — `d:\my-personal-agent`, one session per task)

### 1. `M1-FE-01` — Google Sign-In & Authenticated API Client
```text
Use the using-agent-skills skill first to select and apply the right skills for this task.

Own frontend/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Run as 1 primary session with 0 subagents.

Task M1-FE-01: Implement Firebase Google Sign-In/session state (using VITE_FIREBASE_* env vars) and a typed API client in frontend/ that attaches Authorization: Bearer <idToken>.
Follow CONSTRAINTS.md (0 tsc/eslint errors, no @ts-ignore or stubs). Write Vitest tests for auth state and Authorization header injection.
Run vitest run, npx tsc --noEmit, npm run lint, and gitleaks dir . --redact --no-banner, commit to milestone-1, and write docs/handoffs/frontend/M1-FE-01.md using docs/handoffs/TEMPLATE.md.
```

### 2. `M1-FE-02` — Chat-First Finance Tracker Dashboard
```text
Use the using-agent-skills skill first to select and apply the right skills for this task.

Own frontend/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/specs/SPEC-milestone-1.md at startup; read docs/context.md, docs/tasks.md, and docs/api-contract.yaml for daily work. Run as 1 primary session with 0 subagents.

Task M1-FE-02: Build the chat-first Finance Tracker UI in frontend/ matching docs/api-contract.yaml:
- Natural-language chat panel calling POST /api/chat/message (showing graceful fallback notices)
- Overall monthly budget progress card + simple budget editor (S$ display, integer cents sent)
- Category breakdown chart & month-over-month comparison chart (Recharts)
- Recent transactions list formatted in Asia/Singapore with inline Edit and Delete buttons
Write Vitest tests for S$/cents conversion, Asia/Singapore formatting, edit/delete actions, and error states.
Run vitest run, npx tsc --noEmit, npm run lint, and gitleaks dir . --redact --no-banner, commit to milestone-1, and write docs/handoffs/frontend/M1-FE-02.md using docs/handoffs/TEMPLATE.md.
```

---

## Step 4: Local End-to-End Verification & Merge to `main`
1. Run backend (`uvicorn app.main:app --reload --port 8000` inside `backend/`) and frontend (`npm run dev` inside `frontend/`).
2. Sign in with Google at `http://localhost:5173`, log `"spent $12.50 on lunch"`, verify charts + edit/delete + monthly budget, and test `/api/telegram/webhook` locally via HTTP.
3. Merge `milestone-1` into `main` and check off Milestone 1 tasks in `docs/tasks.md`:
   ```powershell
   git checkout main
   git merge milestone-1
   ```
