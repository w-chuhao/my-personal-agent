# Lumi — Architecture

See `docs/LUMI_SPEC.md` for the canonical V1 stack and data model.

## High-Level Flow
- `React Web (Vercel Hobby)` -> `FastAPI (Vercel Functions)` -> `Firestore (Spark)` / `Gemini API`
- `Telegram Bot API` -> `FastAPI webhook`
- `Cloudflare Workers Free Cron` -> authenticated `FastAPI` reminder endpoint -> atomic claim/lease -> Telegram delivery

## Context & Data Access Strategy (V1)
- **Tool Calling over RAG:** Finance data is structured (`amount_cents`, `category`, `timestamp`), so Gemini queries Firestore on demand via focused read tools rather than using embeddings/RAG or pre-loading full history.
- **Monthly Summary Document:** Maintain a per-month summary in `users/{uid}/budgets/{YYYY-MM}` (`total_spent_cents`, `by_category`, updated on transaction writes) so monthly spending questions cost **1 Firestore read** and minimal Gemini tokens, keeping well within Firebase Spark and Gemini free-tier limits.
- **Stateless Harness Loops:**
  - *Daily Reminders (M2):* Python drives the outer loop (atomic claim/lease per reminder, bounded retries, mark `sent` only on Telegram `200 OK`); any Gemini formatting runs in a fresh, stateless context with only today's data.
  - *Multi-Action Chat Inputs (M1):* FastAPI validates all Gemini-proposed expense/budget writes (integer cents, UTC timestamps, confirmation gate for multi-record changes) before committing to Firestore.

## 3-Layer Backend Separation (`backend/`)
- **Prompt Layer (`app/ai/prompts.py`):** Lumi's persona, `S$` / `Asia/Singapore` formatting rules, and confirmation/safety instructions.
- **Context Layer (`app/ai/tools.py`):** Focused Firestore read/write tool declarations (`get_monthly_summary`, `get_transactions`, `get_reminders`) and PII stripping before Gemini calls.
- **Harness Layer (`app/services/orchestrator.py` + FastAPI routers):** Auth/uid verification, bounded Gemini tool-calling loop (max-step cap), Python integer-cent & schema validation, `429` fallback handling, and Firestore commits.
