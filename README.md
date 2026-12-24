# Lumi — AI Personal Life & Finance Assistant

A personal AI assistant accessible through a **React web application** and a **Telegram bot**, sharing a single FastAPI backend, user identity, and Firestore data source—built to run at **$0/month** in recurring hosting charges.

## Current Status

- **Milestone 0 (Dry Run):** Completed (`backend/` FastAPI dry-run API, `frontend/` React+Vite form, and local end-to-end smoke test merged to `main`).
- **Milestone 1 (Finance Tracker MVP):** Up next — building locally first (Milestone 0.5 Vercel deployment test deferred until ready to deploy).

## Tech Stack (V1)

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Recharts (Vercel Hobby)
- **Backend:** Python, FastAPI (Vercel Functions)
- **Database & Auth:** Firebase Cloud Firestore & Firebase Authentication (Spark)
- **AI:** Google Gemini API (free tier) with tool calling
- **Bot & Scheduling:** Telegram Bot API webhook + Cloudflare Workers Free Cron Triggers
- **Testing:** `pytest` (backend), `Vitest` (frontend)

## Planned Repository Structure

- `frontend/` — React + TypeScript web dashboard
- `backend/` — FastAPI API, Gemini orchestration, and Telegram webhook
- `firebase/` — Firestore security rules and indexes
- `cloudflare/reminder-cron/` — Daily reminder cron trigger
- `docs/` — Specifications, architecture, API contract, and task tracking
- `CONSTRAINTS.md` — Enforced quality, security, and `$0` runtime guardrails

## Documentation

- [Project Spec](docs/LUMI_SPEC.md)
- [Architecture](docs/architecture.md)
- [Tasks & Milestones](docs/tasks.md)
- [Workflow Guide](docs/workflow-guide.md)
- [Constraints](CONSTRAINTS.md)
