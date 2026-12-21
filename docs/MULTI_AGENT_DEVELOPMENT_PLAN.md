# Multi-Agent Development Playbook (Lumi — Lean Mode)

Status: Updated (Lean 0-Subagent Default) | Target Audience: Codex & Antigravity

## 1. Authority & Reading Order
1. System/platform instructions & security controls
2. Explicit directions from the Project Owner
3. `CONSTRAINTS.md` (quality bar, design/simplicity rules, enforced checks—do not weaken to make a change pass)
4. `docs/LUMI_SPEC.md` (V1 stack, Spark-only $0 runtime, security rules, scope)
5. `docs/api-contract.yaml` & `docs/decisions.md`
6. `docs/MULTI_AGENT_DEVELOPMENT_PLAN.md` (collaboration & handoff rules)
7. `docs/handoffs/`

- **Startup / new substantial feature:** Read `docs/LUMI_SPEC.md` and this file.
- **Day-to-day work:** Read only relevant companion files (`context.md`, `architecture.md`, `tasks.md`, `api-contract.yaml`).

## 2. Billing Boundary
- **Production / Runtime ($0 hard rule):** Firebase Spark, Vercel Hobby, Cloudflare Workers Free + Cron, Telegram Bot API, and free-tier runtime Gemini calls only. No Blaze or paid billing.
- **Dev Tooling (owner-managed):** Codex and Antigravity quotas/plans are separate from Lumi's runtime budget.

## 3. Lean Team Structure (No Subagents Needed for V1)
- **Project Owner (human):** Final authority over merges/pushes; default Integration Coordinator; single writer for `context.md`, `tasks.md`, and `decisions.md` after approved milestones.
- **Antigravity (`backend/`, `firebase/`, `cloudflare/`):** **1 Planner/Orchestrator** + **1 Executor** (models chosen manually in chat), **0 subagents** by default. Runs targeted `pytest` with mocked Gemini calls.
- **Codex (`frontend/`):** **1 Primary Session** (coordinator/executor), **0 subagents** by default. Runs targeted `Vitest` tests.
- **Optional fallback (only if explicitly needed later):** Up to 1–2 subagents (reviewer included) for isolated parallel work; never spawn just to plan or summarize.

## 4. Branches, Contracts & Handoffs
- **Single-folder sequential default:** Work in `D:\my-personal-agent` on a working branch (e.g., `dev` or sequential `feature/backend` -> `feature/frontend` -> `main`). Only spin up temporary `git worktree` folders if you explicitly want two agents editing simultaneously.
- **Directory ownership (prevents double changes):** Antigravity owns `backend/`, `firebase/`, `cloudflare/`; Codex owns `frontend/`. Neither edits the other's directories.
- Single API source of truth: `docs/api-contract.yaml` (propose changes via handoffs; no concurrent edits to shared docs).
- Write handoffs in `docs/handoffs/{frontend,backend}/<TASK-ID>.md` using `docs/handoffs/TEMPLATE.md`, with exact commands and observed test results. Never claim tests passed unless run.

## 5. Milestones
- **Milestone 0 (Dry Run):** 1 React form -> 1 mocked FastAPI endpoint (no Auth, Firestore, or Telegram). Wire locally via `VITE_API_BASE_URL` (`http://localhost:8000`) and FastAPI CORS (`http://localhost:5173`). Validate worktrees, tests, and handoffs with 0 subagents.
- **Milestone 0.5 (Vercel Smoke Test):** Deploy `frontend/` and `backend/` as two separate Vercel Hobby projects with minimal `firebase-admin` + `google-genai` imports to verify bundle size and cold starts.
- **Milestone 1 (Finance Tracker MVP):** Firebase Auth, Firestore Security Rules, verified FastAPI expense/finance endpoints, frontend finance tracker UI, and Telegram webhook with secure linking.
- **Milestone 2 (Daily Reminders):** Cloudflare Workers Free daily start-of-day cron, `collectionGroup("reminders")` index, atomic claim/lease endpoint, and Telegram delivery.

## 6. Startup Prompts
### Antigravity
```text
Own backend/, firebase/, cloudflare/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/MULTI_AGENT_DEVELOPMENT_PLAN.md
at startup; read context.md, tasks.md, and api-contract.yaml for daily work. Use 1 planner
+ 1 executor with 0 subagents (model chosen manually in chat). Respect $0
Spark-only rules, run targeted pytest with mocked Gemini calls, commit locally, and write a handoff.
```

### Codex
```text
Own frontend/. Read CONSTRAINTS.md, docs/LUMI_SPEC.md, and docs/MULTI_AGENT_DEVELOPMENT_PLAN.md at startup; read
context.md, tasks.md, and api-contract.yaml for daily work. Run as 1 primary session
with 0 subagents. Respect $0 Spark-only rules, propose contract changes via handoffs, run targeted
Vitest tests, commit locally, and write a handoff.
```
