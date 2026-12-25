# Lumi — Workflow & Prompting Guide

A quick reference for how you (the Project Owner) run the lean multi-agent workflow and use your installed `agent-skills` without unnecessary back-and-forth.

---

## 1. Roles at a Glance
- **You (Project Owner / Integration Coordinator):** Approve `docs/api-contract.yaml` changes, hand tickets to Antigravity and Codex sequentially in `D:\my-personal-agent` (or via temporary worktrees if parallel), review handoffs, merge working branches into `main`, and update `docs/tasks.md`, `docs/context.md`, and `docs/decisions.md`.
- **Antigravity (`backend/`, `firebase/`, `cloudflare/`):** 1 Planner + 1 Executor (0 subagents). Runs `pytest` (mocking Gemini/Firestore) and writes `docs/handoffs/backend/<TASK-ID>.md`.
- **Codex (`frontend/`):** 1 Primary Session (0 subagents). Runs `Vitest` and writes `docs/handoffs/frontend/<TASK-ID>.md`.
- **Installed `agent-skills`:** Replace the need for a separate AI "coordinator" agent—they give Antigravity and Codex built-in discipline for planning, TDD, UI, and review.

---

## 2. Two-Phase Rhythm (Avoid Constant Interruptions)

### Phase 1: Interactive Setup (With You — Once Upfront or Per Milestone)
Run the **Define** skills *before* coding so requirements and quality rules are locked into files:
- **`constraint-driven-development`** *(run once upfront)*: Sets your quality bar (`CONSTRAINTS.md` — test rules, no `@ts-ignore` / skipped tests, $0 Spark limits).
- **`interview-me`** *(run once per major milestone)*: Nails down ambiguous product details (e.g., Milestone 1 Finance Tracker categories, confirmation UX, budget reset rules) one question at a time, then updates `docs/LUMI_SPEC.md` and `docs/api-contract.yaml`.
- **`idea-refine`** *(when an idea is fuzzy)*: Explores options before committing (e.g., Milestone 3+ Google Calendar sync).
- **`spec-driven-development`** *(for major new modules)*: Writes a focused feature spec before coding (e.g., Milestone 2 Daily Reminders).

### Phase 2: Autonomous Execution (Per Ticket)
Once `docs/LUMI_SPEC.md`, `CONSTRAINTS.md`, and `docs/api-contract.yaml` are committed to `main`, hand scoped tickets to Antigravity and Codex using execution skills—they will implement, test, and write handoffs without interviewing you.

---

## 3. Typical Feature / Function-Change Workflow (Sequential Single-Folder Default)
Example: Adding a new feature (e.g., `POST /api/expenses`):

1. **Contract first:** Update `docs/api-contract.yaml` with the request/response schema (or have Antigravity propose the OpenAPI diff in a handoff for your approval).
2. **Backend (Antigravity in `D:\my-personal-agent`):** Implement endpoint + business logic + `pytest` tests, commit locally, and write `docs/handoffs/backend/<TASK-ID>.md`.
3. **Frontend (Codex in `D:\my-personal-agent`):** Read `docs/api-contract.yaml` and the backend handoff, implement UI + API client + `Vitest` tests, commit locally, and write `docs/handoffs/frontend/<TASK-ID>.md`.
   *(All context-sharing checks—`CONSTRAINTS.md`, `docs/api-contract.yaml`, `docs/handoffs/`, and directory ownership—stay enforced so agents don't overwrite each other's work.)*
4. **Verify & Close (You):** Test end-to-end locally in `D:\my-personal-agent`, merge your working branch into `main` (if using one), and check off the task in `docs/tasks.md`.

---

## 4. How to Prompt

> **Prompt Rule:** Always include `Use the using-agent-skills skill first to select and apply the right skills for this task` in every Antigravity and Codex task prompt (and whenever generating prompts for future milestones).

> **Skill report:** When generating a task prompt, also instruct the executing agent to end its final response with the names of the skills it actually selected and used and a brief reason for each. When presenting generated prompts to the Project Owner, include a short report at the end naming the skills actually used to generate them and why. Do not present suggested skills as already used.

### Session Startup
Use the startup prompts in `docs/MULTI_AGENT_DEVELOPMENT_PLAN.md` (Section 6) when opening a fresh Antigravity or Codex session.

### Function / Feature Change Template (Antigravity — Backend)
```text
Task <TASK-ID>: Implement <endpoint/feature> per docs/api-contract.yaml and docs/LUMI_SPEC.md
(<key constraints, e.g., verify Firebase ID token, integer cents, UTC timestamps>).
Use test-driven-development: write pytest unit tests first (mocking Gemini/Firestore), then implement.
Run pytest, commit to feature/backend, and write docs/handoffs/backend/<TASK-ID>.md.
At the end of your final response, list the skills you selected and used and briefly explain why you used each one.
```

### Function / Feature Change Template (Codex — Frontend)
```text
Task <TASK-ID>: Build <component/page> in frontend/ matching <endpoint> in docs/api-contract.yaml
(<key constraints, e.g., format S$, send integer cents, attach Firebase ID token>).
Run Vitest tests, commit to feature/frontend, and write docs/handoffs/frontend/<TASK-ID>.md.
At the end of your final response, list the skills you selected and used and briefly explain why you used each one.
```

---

## 5. Skill Cheat Sheet (By Stage)
You don't need to run `using-agent-skills` manually every time—Antigravity (and Codex, when installed) auto-detects matching skills, or you can name one directly in your prompt:

| Stage | Skill(s) to Name | When to Use for Lumi |
| :--- | :--- | :--- |
| **Define (Upfront / Milestone)** | `constraint-driven-development`, `interview-me`, `idea-refine`, `spec-driven-development` | Lock quality rules (`CONSTRAINTS.md`), clarify Milestone 1/2 flows, or explore Milestone 3+ ideas. |
| **Planning & Context** | `planning-and-task-breakdown`, `api-and-interface-design`, `context-engineering` | Break milestones into `docs/tasks.md`, design `docs/api-contract.yaml`, or tune project context/rules if output drifts. |
| **Backend & AI Logic** | `test-driven-development`, `incremental-implementation`, `source-driven-development`, `gemini-api-dev` | Write `pytest` first (finance math, auth, idempotency), land thin slices, verify against official SDK docs, and build Gemini tool calling. |
| **Frontend UI** | `frontend-ui-engineering`, `accessibility-engineering` | Build React + Tailwind + shadcn/ui + Recharts views with proper WCAG/keyboard support. |
| **High-Stakes & Cleanup** | `doubt-driven-development`, `code-simplification`, `deprecation-and-migration` | Stress-test Firestore Rules / Telegram auth / atomic leases, simplify working code, or migrate schemas/APIs safely. |
| **Testing & Debugging** | `browser-testing-with-devtools`, `debugging-and-error-recovery`, `performance-optimization` | Inspect live UI/network/CORS in Chrome DevTools, root-cause failing tests/deploys, or tune Vercel cold starts & bundle size. |
| **Git, CI & Pre-Merge** | `git-workflow-and-versioning`, `ci-cd-and-automation`, `security-and-hardening`, `code-review-and-quality` | Split commits / resolve `feature/*` merges, set up GitHub Free CI, audit Auth/Telegram/Rules, and review before merging to `main`. |
| **Docs & Shipping** | `documentation-and-adrs`, `observability-and-instrumentation`, `shipping-and-launch` | Record ADRs in `docs/decisions.md`, add structured logging for FastAPI/Cron, and run pre-deploy checklists. |
