from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response payload for the health check endpoint."""

    status: str


class DryRunMessageRequest(BaseModel):
    """Request payload for the mocked dry-run message endpoint."""

    message: str = Field(..., min_length=1, max_length=500)


class DryRunMessageResponse(BaseModel):
    """Response payload for the mocked dry-run message endpoint."""

    reply: str


class AuthMeResponse(BaseModel):
    """Response payload for the authenticated owner smoke endpoint."""

    uid: str
    email: str
