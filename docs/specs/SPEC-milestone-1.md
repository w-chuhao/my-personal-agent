# Spec: Lumi Milestone 1 — Finance Tracker MVP (V1)

> **Status:** Approved
> **Intent:** [docs/intent/milestone-1-finance-mvp.md](../intent/milestone-1-finance-mvp.md)
> **Constraints:** [CONSTRAINTS.md](../../CONSTRAINTS.md)

## Assumptions Surfaced
1. **Local-first build:** Milestone 0.5 (Vercel deployment smoke test) is deferred; all Milestone 1 features are built and verified locally first.
2. **Auth:** Google Sign-In via Firebase Auth, restricted to a single owner allowlist (`ALLOWED_OWNER_EMAIL` or `ALLOWED_OWNER_UID` on the backend, plus matching Firestore Security Rules).
3. **Currency & Timezone:** Default currency is `SGD` (displayed as `S$`), stored in **integer cents**; timestamps are stored in **UTC** and formatted in `Asia/Singapore` (`UTC+8`).
4. **AI Model:** Free-tier Google Gemini API via `google-genai` SDK with function/tool calling; deterministic finance endpoints remain functional even if Gemini returns `429` / quota errors.
5. **Firebase layer abstraction:** Backend Firebase auth/Firestore access lives behind a clean service interface so it can later swap to `google-auth` / `PyJWT` + Firestore REST API if Vercel bundle limits require it (ADR-004).

---

## 1. Objective
Build the Milestone 1 vertical slice of **Lumi**: a chat-first personal finance tracker accessible via **React web app** and **Telegram bot**, sharing a single **FastAPI** backend and **Firestore** database.

### Core User Flows
1. **One-Click Personal Login:** Owner signs in with Google on the web app. Unauthenticated or non-allowlisted users are rejected (`401` / `403`) by both FastAPI and Firestore Security Rules.
2. **Chat-First Expense Logging (Web & Telegram):**
   - Owner types natural language (e.g., `"spent $12.50 on lunch"` or `"grab to office 18.40"`).
   - Gemini extracts amount (converted to integer cents), category, merchant/note, and timestamp, and calls the backend transaction tool to **save immediately** (no extra "are you sure?" prompt for single expenses).
   - Lumi replies with what was logged and current monthly spending vs. the overall monthly budget.
   - If Gemini hits rate limits (`429`), Lumi returns a graceful fallback message while all dashboard/CRUD endpoints continue working.
3. **Summary Dashboard & Monthly Comparison:**
   - Displays **this month's total spent** against **one overall monthly budget** (editable via chat or a simple budget input).
   - Shows a **category breakdown** chart (Recharts) for the selected month.
   - Shows a **month-over-month comparison** chart/summary across current and past months.
   - Lists **recent transactions** with **Edit** and **Delete** buttons so mistakes are easy to fix.
4. **Telegram Account Linking & Privacy:**
   - Web dashboard generates a short-lived, single-use linking token.
   - Owner sends `/link <token>` to the Telegram bot; webhook validates `X-Telegram-Bot-Api-Secret-Token`, deduplicates by `update_id`, binds `telegram_chat_id` -> `uid` in `users/{uid}/integrations/telegram`, and invalidates the token.
   - Any message from an unlinked `telegram_chat_id` (or non-matching `ALLOWED_TELEGRAM_USER_ID`, if configured) is rejected immediately without calling Gemini or writing to Firestore.

---

## 2. Tech Stack
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Recharts, Firebase JS SDK (`firebase/auth`)
- **Backend:** Python 3.11+, FastAPI, Pydantic v2, `firebase-admin` (behind service boundary), `google-genai`
- **Database & Auth:** Firebase Authentication (Google Sign-In) + Cloud Firestore (Spark)
- **Bot:** Telegram Bot API (webhook with secret-header validation & `update_id` idempotency)
- **Testing & Quality:** `pytest`, `mypy`, `ruff`, `vitest`, `tsc`, `eslint`, `gitleaks`

---

## 3. Commands
```powershell
# Backend (run inside backend/)
pytest
ruff check .
mypy .
uvicorn app.main:app --reload --port 8000

# Frontend (run inside frontend/)
vitest run
npx tsc --noEmit
npm run lint
npm run dev

# Security / Secrets (run at repo root)
gitleaks dir . --redact --no-banner
```

---

## 4. Project Structure
```text
backend/
  app/
    main.py                 # FastAPI app, CORS, router registration
    config.py               # Env settings (allowed owner, Gemini key & model, Telegram secret)
    auth.py                 # Firebase ID token verification + owner allowlist dependency
    routers/
      health.py             # GET /api/health
      chat.py               # POST /api/chat/message (Gemini tool-calling orchestration)
      transactions.py       # GET/POST/PATCH/DELETE /api/transactions
      budgets.py            # GET/PUT /api/budgets/{month} & summary/comparison endpoints
      telegram.py           # POST /api/telegram/webhook & POST /api/telegram/link-token
    services/
      firestore_service.py  # Firestore CRUD (transactions, budgets, telegram integration)
      finance_service.py    # Deterministic cents math, monthly totals, MoM comparison
      gemini_service.py     # Tool calling + PII stripping + 429 fallback
  tests/                    # pytest unit & integration tests (mocked Firebase/Gemini)

frontend/
  src/
    lib/
      firebase.ts           # Firebase app & GoogleAuthProvider setup
      api.ts                # Typed API client attaching Authorization: Bearer <idToken>
      format.ts             # Cents -> S$ formatting & Asia/Singapore date formatting
    components/
      AuthGate.tsx          # Google Sign-In screen + signed-in session wrapper
      ChatPanel.tsx         # Natural-language expense chat UI
      DashboardSummary.tsx  # Total spent vs. monthly budget, category chart, MoM chart
      TransactionsList.tsx  # Recent transactions with inline Edit / Delete actions

firebase/
  firestore.rules           # Strict uid-scoped rules + owner check
  firestore.indexes.json    # Composite indexes if needed for month/date queries

docs/
  api-contract.yaml         # Single API source of truth (updated before implementation)
  tasks.md                  # Milestone 1 task breakdown
```

---

## 5. Code Style & Data Conventions
- **Money:** Always integer cents (`amount_cents: int`, e.g., `1250` for `S$12.50`). Never store or compute floats for money.
- **Time:** Store ISO-8601 UTC (`2026-12-23T13:45:00Z`); format in `Asia/Singapore` on display.
- **Separation of Concerns:** Routers handle HTTP/validation only; `finance_service.py` owns deterministic calculations; `gemini_service.py` handles NL parsing and tool calls; `firestore_service.py` owns persistence.

```python
def calculate_monthly_summary(transactions: list[Transaction], budget_cents: int | None) -> MonthlySummary:
    """Compute deterministic monthly totals in integer cents."""
    total_cents = sum(tx.amount_cents for tx in transactions)
    remaining_cents = (budget_cents - total_cents) if budget_cents is not None else None
    return MonthlySummary(
        total_cents=total_cents,
        budget_cents=budget_cents,
        remaining_cents=remaining_cents,
    )
```

---

## 6. Testing Strategy
- **Backend (`pytest`):**
  - Auth dependency tests: missing token (`401`), invalid token (`401`), non-owner email/uid (`403`), valid owner (`200`).
  - Finance math tests: integer cents arithmetic, UTC-to-`Asia/Singapore` month bucketing, monthly summary & MoM comparison.
  - CRUD & Chat tests: create/edit/delete transaction, overall monthly budget update, Gemini tool-calling mock, and graceful `429` fallback.
  - Telegram webhook tests: invalid secret header (`403`), duplicate `update_id` idempotency, single-use link token consumption & expiry.
- **Frontend (`Vitest`):**
  - Auth state & `Authorization` header injection.
  - `S$` cents conversion & `Asia/Singapore` formatting.
  - Dashboard rendering (monthly total, budget progress, charts, edit/delete transaction flows, error states).
- **Rules (`firebase/`):**
  - Documented test cases verifying unauthenticated and cross-user reads/writes are denied.

---

## 7. Boundaries
- **Always:**
  - Keep `docs/api-contract.yaml` as the single source of truth before implementing endpoints/UI.
  - Enforce 0 errors on `tsc --noEmit`, `eslint .`, `mypy .`, `ruff check .`, and `gitleaks dir . --redact --no-banner`.
  - Strip/minimize PII before sending user text to Gemini.
- **Ask first:**
  - Changing Firestore collection paths or `docs/api-contract.yaml` breaking schemas.
  - Adding new third-party dependencies or changing `CONSTRAINTS.md`.
- **Never:**
  - Commit `.env`, Firebase service-account JSONs, API keys, or Telegram tokens.
  - Enable Firebase Blaze / pay-as-you-go billing.
  - Add `@ts-ignore`, `@ts-expect-error`, `eslint-disable`, `# noqa`, `# type: ignore`, or unimplemented stubs.

---

## 8. Success Criteria
1. Owner signs in via Google Sign-In; non-owner accounts are blocked.
2. Submitting `"spent $12.50 on lunch"` in web chat (or Telegram) immediately logs a `1250`-cent transaction and updates the monthly total.
3. Dashboard displays: current month total vs. overall monthly budget, category breakdown chart, multi-month comparison chart, and recent transactions with working Edit and Delete actions.
4. All `pytest`, `vitest run`, type-check, lint, and `gitleaks` checks pass with 0 errors.

---

## 9. Out of Scope (Deferred)
- **Per-category budgets:** Deferred to V2; Milestone 1 uses one overall monthly budget.
- **Financial goals (`financial_goals`):** Deferred to V2; not needed for daily expense tracking.
- **Confirmation prompts for single expenses:** Omitted to keep daily logging frictionless (edit/delete handles corrections).
- **Deployment & M0.5:** Deferred until local Milestone 1 build is complete.
- **Daily reminders & Cloudflare Cron:** Milestone 2.

---

## 10. Resolved Decisions
1. **Default expense categories:** `Food`, `Transport`, `Shopping`, `Bills`, `Entertainment`, and `Other`.
2. **Local Telegram testing:** Verified via `pytest` and local HTTP requests for now (no tunnel/deployment required during Milestone 1 build).
