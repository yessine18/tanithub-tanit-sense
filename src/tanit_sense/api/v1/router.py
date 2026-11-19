from fastapi import APIRouter

from tanit_sense.api.v1.approval import router as approval_router
from tanit_sense.api.v1.automation import router as automation_router
from tanit_sense.api.v1.health import router as health_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(approval_router)
api_v1_router.include_router(automation_router)
