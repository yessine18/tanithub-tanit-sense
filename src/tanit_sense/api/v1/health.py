from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["Health"])


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """Liveness probe returning current service health status."""
    return HealthResponse(status="healthy", version="0.1.0", environment="development")


@router.get("/health/ready")
async def get_readiness() -> dict:
    """Expose unchecked dependencies honestly until active probes are implemented."""
    return {"status": "contract_ready", "database": "unchecked", "redis": "unchecked"}
