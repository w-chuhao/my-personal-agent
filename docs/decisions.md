# Lumi — Architecture Decisions (ADR Log)

## ADR-001: $0-First Runtime Stack
- **Status:** Accepted
- **Decision:** Use Firebase Spark (Auth + Firestore), Vercel Hobby (React + FastAPI), Cloudflare Workers Free (Cron Triggers), Telegram Bot API, and Gemini API Free Tier. No Blaze or pay-as-you-go billing.

## ADR-002: Integer Cents & UTC Timestamps
- **Status:** Accepted
- **Decision:** Store monetary values in integer cents (display `S$` for SGD) and timestamps in UTC (format in `Asia/Singapore` by default).

## ADR-003: Lean 0-Subagent Development Workflow
- **Status:** Accepted
- **Decision:** Run 1 Codex session for `frontend/` and 1 Antigravity planner/executor pair for `backend/`, `firebase/`, and `cloudflare/`, coordinated via `docs/api-contract.yaml` and `docs/handoffs/`.

## ADR-004: Lightweight Firebase Fallback for Vercel Python
- **Status:** Accepted (Validated 2026-12-26)
- **Decision:** Validate `firebase-admin` + `google-genai` on Vercel Hobby in Milestone 0.5. If `grpcio` / `firebase-admin` hits serverless bundle-size or cold-start limits, use `google-auth` / `PyJWT` for ID token verification and the Firestore REST API instead.
- **Outcome:** Deployed `backend/` (`firebase-admin` + `google-genai`) to Vercel Hobby (`lumi-backend-peach.vercel.app`) cleanly within Hobby bundle-size and latency limits; no REST fallback needed.

## ADR-005: Daily Start-of-Day Reminder Cron
- **Status:** Accepted
- **Decision:** Run the Cloudflare Cron Trigger once daily at the start of the day (e.g., `0 0 * * *` UTC = 08:00 `Asia/Singapore`) instead of minute-by-minute polling, querying `collectionGroup("reminders")` with a composite index in `firebase/`.

## ADR-006: Two Separate Vercel Hobby Projects (Option B)
- **Status:** Accepted
- **Decision:** Deploy `frontend/` (Vite) and `backend/` (FastAPI) as two separate Vercel Hobby projects from the same repository for isolated builds. Configure explicit CORS origins in FastAPI and `VITE_API_BASE_URL` in the frontend.

## ADR-007: Lean CI/CD & Separate Prod/Non-Prod Firebase Spark Projects
- **Status:** Proposed
- **Decision:** Use GitHub Actions on PRs to `main` for automated `CONSTRAINTS.md` checks, Vercel Preview/Production environments for CD, and separate $0 Firebase Spark projects (`lumi-dev` for local + Preview, `lumi-prod` for Production) so future feature development does not pollute live personal data. Connect Telegram webhook after backend deployment.
