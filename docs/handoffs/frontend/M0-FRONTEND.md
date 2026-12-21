# Handoff: M0-FRONTEND

## Changes

- Scaffolded the React, TypeScript, and Vite frontend with a message form for `POST /api/dry-run/message`. The API base defaults to `http://localhost:8000` and can be overridden by `VITE_API_BASE_URL`.
- Added loading, success, error, and retry states, with a 500-character input limit. No API contract changes are proposed.
- Install using `cd frontend; npm ci`, then start with `npm run dev`.

## Verification

- In `frontend/`: `npm test` (runs `vitest run`) passed: 2 tests covering success, loading, network failure, and retry.
- In `frontend/`: `npx tsc --noEmit` passed; `npm run lint` (runs `eslint .`) passed; `npm run build` passed.
- At repository root: `ruff check .` passed with a warning that no Python files were found. `mypy .` exited 1 because no Python files exist. `pytest` exited 1 because no tests were collected; the backend has not been scaffolded in this worktree.
- At repository root: `gitleaks dir . --redact --no-banner` could not run because gitleaks is not installed. Run it before committing.
- Browser, keyboard, responsive, and live backend integration checks were not run. The owner performs the cross-worktree integration in M0-SMOKE.
- Dependency audits are required at milestone merge, not this task.

## Integration issues

- The Git common directory is `D:/my-personal-agent/.git`; the owner authorized writing Git metadata there for the commit.
- Run the required secret scan when gitleaks is available. Backend integration remains M0-SMOKE.

## Learnings / Gotchas

- The local sandbox could not start Windows processes (`CreateProcessWithLogonW failed: 3`); verification used approved unsandboxed commands.
- The Vite base URL is captured at build time. Set `VITE_API_BASE_URL` before starting or building the frontend.
