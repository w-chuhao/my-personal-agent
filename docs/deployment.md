# Lumi — Deployment

## Target Platforms ($0 Runtime)
- **Frontend & Backend (2 Vercel Hobby Projects):**
  - Project 1 (`frontend/`): Vite static build; set `VITE_API_BASE_URL` to the backend Vercel URL.
  - Project 2 (`backend/`): Python FastAPI serverless functions; configure strict CORS `allow_origins` for the frontend Vercel URL and local dev (`http://localhost:5173`).
- **Database & Auth:** Firebase Spark (`firebase/`)
- **Scheduled Reminders:** Cloudflare Workers Free Cron Triggers (`cloudflare/reminder-cron/`) — configured as a daily start-of-day trigger (e.g., `0 0 * * *` UTC = 08:00 `Asia/Singapore`) to minimize Vercel/Firestore quota usage.

## Pre-Deployment Checklist
- Verify provider free-tier quotas and limits before deploying.
- Ensure no paid billing / Blaze plan is enabled.
- Ensure `firebase/firestore.indexes.json` defines the `reminders` Collection Group composite index (`status`, `due_at`).
- Update `firebase/firestore.rules` (`REPLACE_WITH_ALLOWED_OWNER_EMAIL` or custom claim `owner: true`) before running `firebase deploy --only firestore:rules,firestore:indexes`.
- Add the deployed Vercel frontend domain to **Firebase Authentication → Settings → Authorized domains** (and disable new user sign-ups under **Authentication → Settings → User actions** once the owner account exists).

## CI/CD & Environment Strategy (Prod vs. Non-Prod)
- **CI (GitHub Actions on PRs to `main`):** Automatically run `CONSTRAINTS.md` checks (`pytest`, `ruff check .`, `mypy .`, `tsc --noEmit`, `eslint .`, `vitest run`, and `gitleaks`).
- **CD (Vercel Git Integration):**
  - PRs automatically build **Preview** deployments.
  - Merging to `main` automatically deploys **Production**.
- **Environment Isolation ($0 Spark):**
  - **Non-Prod (`lumi-dev`, Firebase Spark):** Used by local `.env` / `.env.local` and Vercel **Preview** environment variables so feature testing never writes into real personal data. *(Can be deferred until before Milestone 2 if starting with a single Firebase project for Milestone 1.)*
  - **Prod (`lumi-prod`, Firebase Spark):** Used only by Vercel **Production** environment variables (`main` branch), using `FIREBASE_SERVICE_ACCOUNT_JSON` for the backend.

## Post-Deploy Telegram Setup
- Connect Telegram **after** the backend is deployed to a permanent `https://` Vercel URL (no local tunnel needed):
  1. Register the webhook with Telegram's `setWebhook` API pointing to `https://<backend-vercel-url>/api/telegram/webhook` with `secret_token` (`TELEGRAM_WEBHOOK_SECRET`).
  2. Call `POST /api/telegram/link-token` (authenticated with your Firebase ID token) and send `/link <token>` to the bot in Telegram.
