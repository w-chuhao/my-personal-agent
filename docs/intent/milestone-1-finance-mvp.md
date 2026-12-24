# Milestone 1: Finance Tracker MVP — Statement of Intent

## Confirmed Statement of Intent
- **Outcome:** A chat-first personal finance tracker (via web chat and Telegram) that logs expenses immediately from natural language, paired with a summary dashboard showing monthly total against one overall monthly budget, category breakdown, month-over-month comparison, and recent transactions with edit/delete buttons.
- **User:** Personal-only (single owner), authenticated via one-click Google Sign-In locked to the owner's account.
- **Why now:** Milestone 0 (dry run) is complete, and the owner wants to build the core Finance Tracker MVP locally before deploying.
- **Success:** The owner can sign in with Google, log expenses naturally in web chat or Telegram (stored in integer cents, UTC timestamps, `S$` / `Asia/Singapore` display), see where money goes across current and past months, and edit or delete mistakes on the dashboard.
- **Constraint:** `$0/month` runtime stack (Firebase Spark, Gemini free tier, no Blaze/PAYG); build and verify locally first with no deployment yet (Milestone 0.5 deferred).
- **Out of scope:** Per-category budgets, `financial_goals`, extra "are you sure?" confirmation prompts on single expenses, and Vercel/Cloudflare deployment or daily reminders (Milestone 2).
