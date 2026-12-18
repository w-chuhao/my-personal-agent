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
