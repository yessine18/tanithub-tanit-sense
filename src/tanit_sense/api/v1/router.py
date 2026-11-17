from fastapi import APIRouter

from tanit_sense.api.v1.approval import router as approval_router
from tanit_sense.api.v1.automation import router as automation_router
from tanit_sense.api.v1.b2b_ops import router as b2b_ops_router
from tanit_sense.api.v1.health import router as health_router
from tanit_sense.api.v1.monitor import router as monitor_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(b2b_ops_router)
api_v1_router.include_router(approval_router)
api_v1_router.include_router(monitor_router)
api_v1_router.include_router(automation_router)
