from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import DryRunMessageRequest, DryRunMessageResponse, HealthResponse

ALLOWED_ORIGINS = ["http://localhost:5173"]

app = FastAPI(title="Lumi API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return service health status."""
    return HealthResponse(status="ok")


@app.post("/api/dry-run/message", response_model=DryRunMessageResponse)
def dry_run_message(payload: DryRunMessageRequest) -> DryRunMessageResponse:
    """Echo the submitted message through the mocked dry-run endpoint."""
    return DryRunMessageResponse(reply=f"Received: {payload.message}")
