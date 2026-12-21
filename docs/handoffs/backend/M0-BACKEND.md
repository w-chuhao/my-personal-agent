# Handoff: M0-BACKEND

## Changes

- Scaffolded `backend/` with FastAPI (`backend/pyproject.toml`, `backend/requirements.txt`, `backend/app/main.py`, `backend/app/schemas.py`, `backend/tests/test_dry_run.py`).
- Implemented `GET /api/health` returning `{"status": "ok"}` and `POST /api/dry-run/message` validating `message` (`minLength: 1`, `maxLength: 500`) and returning `{"reply": "Received: <message>"}` per `docs/api-contract.yaml`.
- Enabled `CORSMiddleware` for `http://localhost:5173` (with `allow_methods=["*"]` and `allow_headers=["*"]`).
- Added root `.gitignore` for Python virtual environments, caches, and `.env` files.
- Local run entrypoint from `backend/`: `uvicorn app.main:app --reload --port 8000` (using `backend\.venv\Scripts\uvicorn.exe`).

## Verification

- `.\.venv\Scripts\pytest.exe -v` (in `backend/`): **7 passed** in 1.96s (covers `/api/health`, valid `/api/dry-run/message`, min/max length boundaries 1 and 500, empty/overlong/missing `message` 422 cases, and CORS preflight for `http://localhost:5173`).
- `.\.venv\Scripts\ruff.exe check .` (in `backend/`): **All checks passed!** (0 lint errors).
- `.\.venv\Scripts\mypy.exe .` (in `backend/`): **Success: no issues found in 4 source files** (0 type errors, strict mode).
- `gitleaks dir . --redact --no-banner` (in repo root): **Not run** — `gitleaks` executable is not installed on `PATH` in this Windows environment. No secrets or credentials were added.

## Integration issues

- None. Ready for `M0-SMOKE` with `VITE_API_BASE_URL=http://localhost:8000` from `http://localhost:5173`.

## Learnings / Gotchas

- The global Anaconda Python environment (`D:\Anaconda`) has a `fastapi 0.128.0` / `starlette 1.2.1` mismatch (`TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'`). Creating and using an isolated `backend/.venv` (`pip install -e ".[dev]"`) avoids this and provides clean `fastapi 0.168.3` + `starlette 1.11.2`.
