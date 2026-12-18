# Lumi — Architecture

See `docs/LUMI_SPEC.md` for the canonical V1 stack and data model.

## High-Level Flow
- `React Web (Vercel Hobby)` -> `FastAPI (Vercel Functions)` -> `Firestore (Spark)` / `Gemini API`
- `Telegram Bot API` -> `FastAPI webhook`
- `Cloudflare Workers Free Cron` -> authenticated `FastAPI` reminder endpoint -> atomic claim/lease -> Telegram delivery
