# Constraints

Last reviewed: 2026-12-18 by Project Owner
Scope: `frontend/` (React/TS/Vite), `backend/` (Python/FastAPI), `firebase/`, `cloudflare/`

## 1. Floor (Always Enforced — Blocking)
- **No new suppression comments:** `@ts-ignore`, `@ts-expect-error`, `eslint-disable`, `# noqa`, `# type: ignore`
- **No unimplemented stubs:** `throw new Error("Not implemented")`, `raise NotImplementedError`, empty `catch {}` / `except: pass`
- **No skipped or deleted tests** without an explicit reason in the commit message
- **No secrets in source:** Never commit API keys, tokens, or service-account JSONs
- **No weakening this file:** Do not lower thresholds or remove checks in `CONSTRAINTS.md` to make a change pass

## 2. Code Design, Simplicity & Efficiency Rules
- **OOP where it clarifies boundaries:** Use classes/OOP when they provide clear state encapsulation, behavior boundaries, or easier testing (e.g., repository/service classes); prefer small functions, plain data structures, or React components when clearer—do not force inheritance or over-engineered patterns.
- **SRP & Separation of Concerns:** Keep routing/webhooks, AI/Gemini orchestration, deterministic finance/schedule logic, and Firestore persistence separated into focused modules with clear interfaces.
- **Simple, readable code:** Use shallow nesting (early returns/guard clauses), descriptive names, and explicit logic over dense clever one-liners. Do not duplicate non-trivial logic, and do not add premature abstractions for hypothetical future features.
- **Runtime efficiency:** Avoid N+1 Firestore reads, redundant network calls, or heavy dependencies that bloat Vercel serverless bundles/cold starts. Do not sacrifice measurable efficiency for cosmetic "simplicity."

## 3. Enforced with Numbers (Blocking Locally — No CI Required)
| Dimension | Rule | Checked by | Runs at | Budget |
| :--- | :--- | :--- | :--- | :--- |
| **TS Types** | 0 type errors | `tsc --noEmit` | every edit / task end | ≤ 5s |
| **TS Lint** | 0 lint errors | `eslint .` | every edit / task end | ≤ 5s |
| **Python Types** | 0 type errors | `mypy .` | every edit / task end | ≤ 5s |
| **Python Lint** | 0 lint errors | `ruff check .` | every edit / task end | ≤ 5s |
| **Secrets** | 0 findings | `gitleaks dir . --redact --no-banner` | task end / pre-commit | ≤ 5s |
| **Frontend Behavior** | Test meaningful changed behavior, including relevant success and failure cases | `vitest run` | task end | ≤ 90s |
| **Backend Behavior** | Test meaningful changed behavior, including relevant success and failure cases | `pytest` | task end | ≤ 90s |
| **JS Dependencies** | 0 high/critical vulns | `npm audit --audit-level=high` | milestone merge | — |
| **Python Dependencies** | 0 high/critical vulns | `pip-audit` | milestone merge | — |

> [!NOTE]
> Tools for `frontend/` and `backend/` will be wired up as those directories are scaffolded in **Milestone 0**. Always pass `--redact` to `gitleaks` so matched values never appear in logs or handoffs.

## 4. $0 Runtime Budget Guardrails
- Production runtime must stay at **$0/month**: Firebase Spark, Vercel Hobby, Cloudflare Workers Free, Telegram Bot API, and Gemini Free Tier only. No Blaze or pay-as-you-go billing.

## 5. Measured, Not Yet Enforced (Ratchets)
| Metric | Today | Direction |
| :--- | :--- | :--- |
| `frontend/` bundle size | TBD (Milestone 0.5) | must not grow unexpectedly |
| `backend/` Vercel function size | TBD (Milestone 0.5) | must stay within Vercel Hobby limit |

## 6. Exceptions
| ID | Rule | Path | Reason | Owner | Expires |
| :--- | :--- | :--- | :--- | :--- | :--- |
| — | — | — | None | — | — |
