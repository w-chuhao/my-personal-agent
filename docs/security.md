# Lumi — Security

See `docs/LUMI_SPEC.md` Section 3 for baseline security rules:
- Verify Firebase ID tokens on all authenticated API routes; derive `uid` server-side only.
- Enforce Firestore Security Rules scoped to `users/{uid}`.
- Use single-use linking tokens for Telegram integration.
- Validate Telegram webhook secret headers, deduplicate updates by `update_id` (idempotency), and rate-limit inbound traffic.
- Treat external/receipt text as untrusted input and keep secrets server-side.
- Minimize/strip unnecessary PII (names, emails, account/card numbers) from prompts sent to the Gemini free tier, and handle `429` quota/rate-limit errors gracefully.
