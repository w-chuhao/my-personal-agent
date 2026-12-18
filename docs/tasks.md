# Lumi — Tasks

## Milestone 0: Dry Run
- [ ] Scaffold `backend/` (FastAPI) with one mocked endpoint (no Auth, Firestore, or Telegram).
- [ ] **M0-FRONTEND:** Scaffold `frontend/` (React + TypeScript + Vite) with a message form calling the mocked endpoint. Show loading, the returned reply on success, and an error with a retry option on failure; test successful and failed submissions.
- [ ] Add initial `pytest` and `Vitest` smoke tests and write handoffs in `docs/handoffs/`.

## Milestone 0.5: Vercel Deploy Smoke Test
- [ ] Deploy a minimal FastAPI endpoint importing `firebase-admin` + `google-genai` to Vercel Hobby to verify bundle size and cold-start latency (switch to `google-auth` / `PyJWT` + Firestore REST if needed).

## Milestone 1: Finance Tracker MVP
- [ ] Firebase Auth + Firestore Security Rules (`firebase/`).
- [ ] Verified FastAPI expense & finance tracker endpoints (`backend/`).
- [ ] Telegram webhook with secure single-use linking (`backend/`).
- [ ] Frontend Auth + finance tracker dashboard (`frontend/`).

## Milestone 2: Daily Start-of-Day Reminders
- [ ] Add `reminders` Collection Group composite index in `firebase/firestore.indexes.json`.
- [ ] Implement FastAPI atomic claim/lease reminder endpoint (`backend/`).
- [ ] Configure Cloudflare Workers Free daily cron trigger (`cloudflare/reminder-cron/`).

## Milestone 3+: Post-MVP Extensions
- [ ] Optional features: receipt extraction, Google Calendar OAuth, embeddings, LangGraph.
