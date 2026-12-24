# Lumi — Tasks

> **Harness Rule:** One fresh-context agent session = **one** `<TASK-ID>`. Do not mark a task `[x]` until its **Done when** checks pass and a handoff is written in `docs/handoffs/{backend,frontend}/<TASK-ID>.md`.

## Milestone 0: Dry Run
- [x] **M0-BACKEND** *(Antigravity)* — Scaffold `backend/` (FastAPI) with `/api/health` and mocked `POST /api/dry-run/message` per `docs/api-contract.yaml` (CORS enabled for `http://localhost:5173`, no Auth/Firestore/Telegram).
  - *Done when:* `pytest` passes for 200 and 422 cases; handoff written.
- [x] **M0-FRONTEND** *(Codex)* — Scaffold `frontend/` (React + TypeScript + Vite) with a message form calling `POST /api/dry-run/message`. Show loading, returned reply on success, and error + retry on failure.
  - *Done when:* `Vitest` passes for successful and failed submissions; handoff written.
- [x] **M0-SMOKE** *(Owner)* — Wire `frontend/` (`VITE_API_BASE_URL=http://localhost:8000`) to `backend/` locally and merge `feature/backend` + `feature/frontend` into `integration` -> `main`.
  - *Done when:* End-to-end form submission works locally and both handoffs are reviewed.

## Milestone 0.5: Vercel Deploy Smoke Test *(Deferred until ready to deploy)*
- [ ] **M05-DEPLOY** *(Antigravity / Owner)* — Deploy minimal FastAPI endpoint importing `firebase-admin` + `google-genai` to Vercel Hobby to verify bundle size and cold-start latency (fall back to `google-auth` / `PyJWT` + Firestore REST if needed).
  - *Done when:* Vercel Hobby deployment succeeds within size/latency limits and decision is recorded in `docs/decisions.md`.

## Milestone 1: Finance Tracker MVP *(Spec: `docs/specs/SPEC-milestone-1.md`)*
- [ ] **M1-FB-01** *(Antigravity)* — Add Firebase Auth setup notes and Firestore Security Rules (`firebase/firestore.rules`, `firebase/firestore.indexes.json`) scoping `users/{uid}` subcollections (`transactions`, `budgets`, `integrations/telegram`) + owner allowlist check.
  - *Done when:* Rules reject cross-user/unauthenticated reads & writes; handoff written.
- [ ] **M1-BE-01** *(Antigravity)* — Implement Firebase ID token verification + `ALLOWED_OWNER_EMAIL` allowlist dependency in `backend/` (derive `uid` server-side only, supporting `GOOGLE_APPLICATION_CREDENTIALS` and `FIREBASE_SERVICE_ACCOUNT_JSON`) + `pytest` auth tests (missing/invalid/non-owner/valid token).
  - *Done when:* `pytest` passes with mocked token verification; handoff written.
- [ ] **M1-BE-02** *(Antigravity)* — Implement FastAPI `/api/transactions` (list/create/patch/delete), `/api/budgets/{month}` (overall monthly budget), `/api/summary` (category breakdown + MoM history), and `/api/chat/message` (Gemini `gemini-3.5-flash-lite` tool calling, immediate single-expense logging, PII minimization, graceful `429` fallback) per `docs/api-contract.yaml`.
  - *Done when:* `pytest` passes for finance math, cents/UTC/`Asia/Singapore` bucketing, CRUD, and mocked Gemini/Firestore; handoff written.
- [ ] **M1-BE-03** *(Antigravity)* — Implement `/api/telegram/link-token` and `/api/telegram/webhook` (`backend/`) with secret-header validation, `update_id` deduplication, rate limiting, single-use linking tokens, and natural-language expense logging.
  - *Done when:* `pytest` passes for signature check, duplicate `update_id` idempotency, and linking flow; handoff written.
- [ ] **M1-FE-01** *(Codex)* — Implement Firebase Google Sign-In/session state and typed API client attaching `Authorization: Bearer <idToken>` in `frontend/`.
  - *Done when:* `Vitest` passes for auth state and `Authorization` header injection; handoff written.
- [ ] **M1-FE-02** *(Codex)* — Build chat-first Finance Tracker UI (`frontend/`) matching `docs/api-contract.yaml`: natural-language chat panel, overall monthly budget progress (`S$`), category breakdown chart, month-over-month comparison chart (Recharts), and recent transactions with Edit/Delete buttons.
  - *Done when:* `Vitest` passes for cents/`S$` conversion, `Asia/Singapore` formatting, edit/delete flows, and error states; handoff written.

## Milestone 2: Daily Start-of-Day Reminders
- [ ] **M2-FB-01** *(Antigravity)* — Add `reminders` Collection Group composite index in `firebase/firestore.indexes.json`.
  - *Done when:* Index definition matches query fields and is documented in handoff.
- [ ] **M2-BE-01** *(Antigravity)* — Implement authenticated FastAPI atomic claim/lease reminder endpoint (`backend/`) with bounded Telegram delivery retries.
  - *Done when:* `pytest` passes for atomic lease contention, idempotency, and retry bounds; handoff written.
- [ ] **M2-CF-01** *(Antigravity)* — Configure Cloudflare Workers Free daily cron trigger (`cloudflare/reminder-cron/`, e.g., `0 0 * * *` UTC) calling the FastAPI reminder endpoint.
  - *Done when:* Cron config + auth header handling verified and handoff written.

## Milestone 3+: Post-MVP Extensions
- [ ] **M3-EXT-01** *(Backlog)* — Google Calendar OAuth integration.
- [ ] **M3-EXT-02** *(Backlog)* — Embeddings / semantic memory retrieval.
- [ ] **M3-EXT-03** *(Backlog)* — LangGraph orchestration (only if V1 tool-calling loop proves insufficient).
