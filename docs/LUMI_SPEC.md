# Lumi — AI Personal Life & Finance Assistant

Status: Approved initial plan (Aligned with Multi-Agent Playbook) | Updated: 2026-12-18

Primary requirement: **Keep the hosted app / production runtime at $0 in recurring service charges, with no pay-as-you-go billing enabled.** Development tooling (Codex, Antigravity) is governed by the Owner's existing plans/quotas and is separate from Lumi's runtime budget.

## 1. Mission & Principles
Build **Lumi**, a personal AI assistant accessible through a **React web application and a Telegram bot** sharing the same backend, user identity, and Firestore data source.
1. **$0-first runtime:** Firebase Spark, Vercel Hobby, Cloudflare Workers Free, Telegram Bot API, and eligible free-tier Gemini API only. No Firebase Blaze or paid billing.
2. **Two interfaces, one system:** Web dashboard and Telegram bot stay synchronized via authorized Firestore/API state.
3. **Reliable calculations:** Backend Python computes money totals, budgets, and valid schedule slots; Gemini interprets intent and explains results.
4. **Human approval:** Require explicit confirmation before consequential or multi-record changes.
5. **Secure by default:** Verify Firebase ID tokens, enforce Firestore Security Rules, use single-use Telegram linking tokens, and keep secrets server-side.
6. **Incremental delivery:** Complete **Milestone 0** (dry run) before **Milestone 1** (MVP vertical slice).
7. **Resume-worthy engineering:** Clear architecture, tests, observability, deployment docs, and measurable quality.

## 2. Locked-In V1 Stack
- **Repo & CI:** Git + GitHub Free
- **Frontend:** React + TypeScript + Vite, Tailwind CSS + shadcn/ui, Recharts, hosted on Vercel Hobby
- **Backend:** Python + FastAPI on Vercel Functions (Hobby; serverless, no background loops/polling)
- **Database & Auth:** Firebase Cloud Firestore (Spark) + Firebase Authentication (Spark). If `firebase-admin` + `grpcio` exceeds Vercel Python serverless bundle/cold-start limits, fall back to `google-auth` / `PyJWT` token verification + Firestore REST API.
- **AI:** Gemini API free-tier eligible model + tool calling (LangGraph out of scope for V1); handle `429` / quota errors gracefully with fallback responses so deterministic endpoints remain unaffected.
- **Bot & Scheduling:** Telegram Bot API webhook + Cloudflare Workers Free Cron Triggers
- **Tests:** `pytest` (backend), `Vitest` (frontend)

## 3. Data Model, Money & Security Rules
- Firestore per-user subcollections under `users/{uid}`: `profile`, `transactions`, `budgets`, `financial_goals`, `tasks`, `reminders`, `conversations/{conversationId}/messages`, `memories`, `integrations/telegram`.
- Store money in **integer cents**, display `S$` when currency is SGD, store timestamps in UTC, and format in configured timezone (default `Asia/Singapore`).
- Derive `uid` from verified Firebase ID tokens or linked Telegram mappings; never trust client/chat UIDs.
- Validate Telegram webhook secret headers, deduplicate inbound updates by `update_id` for idempotency, rate-limit inbound traffic, minimize/strip PII (real names, emails, bank/account numbers) before sending prompts to free-tier Gemini, and treat external/receipt text as untrusted input.

## 4. Reminders & Architecture Flow
- Flow: `React Web` -> `FastAPI (Vercel)` -> `Firestore (Spark)` / `Gemini API`; `Telegram Bot API` -> `FastAPI webhook`; `Cloudflare Cron` (once daily at start of day, e.g., `0 0 * * *` UTC / 08:00 `Asia/Singapore`) -> authenticated FastAPI reminder endpoint -> `collectionGroup("reminders")` query (indexed in `firebase/`) + atomic claim/lease -> Telegram delivery with bounded retries.
- Do not use Firebase Scheduled Functions (Blaze) or in-memory Vercel schedulers.

## 5. Canonical Monorepo & Docs Structure
- `frontend/` (Codex), `backend/` (Antigravity), `cloudflare/reminder-cron/` (Antigravity), `firebase/` (Antigravity with Coordinator review), `.env.example` & per-project Vercel settings (Owner / Integration Coordinator).
- `docs/`: `LUMI_SPEC.md`, `MULTI_AGENT_DEVELOPMENT_PLAN.md`, `context.md`, `architecture.md`, `security.md`, `deployment.md`, `tasks.md`, `decisions.md`, `api-contract.yaml` (single API source of truth), and `handoffs/{frontend,backend}/`.

## 6. Milestones & Agent Instructions
1. **Authority & reading order:** Read `docs/LUMI_SPEC.md` and `docs/MULTI_AGENT_DEVELOPMENT_PLAN.md` at startup or for substantial features; read companion docs (`context.md`, `architecture.md`, `tasks.md`, `api-contract.yaml`) for day-to-day work.
2. **Milestone 0:** One React form calling one FastAPI endpoint with a mocked response (no Auth, Firestore, or Telegram yet).
3. **Milestone 0.5 (Vercel Deploy Smoke Test):** Deploy a minimal FastAPI endpoint importing `firebase-admin` + `google-genai` to Vercel Hobby to verify bundle size and cold-start latency before Milestone 1.
4. **Milestone 1 (Finance Tracker MVP):** Firebase Auth, Firestore Security Rules, verified FastAPI expense/finance endpoints, frontend finance tracker UI, and Telegram webhook with secure linking.
5. **Milestone 2 (Daily Reminders):** Cloudflare Workers Free daily start-of-day cron, `collectionGroup("reminders")` index, atomic claim/lease endpoint, and Telegram delivery.
6. **Milestone 3+ (Post-MVP):** Optional features (receipt extraction, Google Calendar OAuth, embeddings, LangGraph).
7. **Quality gates:** Add `pytest` / `Vitest` tests for finance math, auth checks, scheduling constraints, and reminder transitions; verify provider quotas/limits before deployment.