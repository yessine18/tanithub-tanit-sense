from fastapi import APIRouter

from tanit_sense.api.v1.approval import router as approval_router
from tanit_sense.api.v1.automation import router as automation_router
from tanit_sense.api.v1.demo_auth import router as demo_auth_router
from tanit_sense.api.v1.health import router as health_router
from tanit_sense.api.v1.store_agent import router as store_agent_router
from tanit_sense.api.v1.store_profile import router as store_profile_router
from tanit_sense.api.v1.workflow_execution import router as workflow_execution_router
from tanit_sense.api.v1.workflow_results import router as workflow_results_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(approval_router)
api_v1_router.include_router(automation_router)
api_v1_router.include_router(store_profile_router)
api_v1_router.include_router(store_agent_router)
api_v1_router.include_router(workflow_results_router)
api_v1_router.include_router(workflow_execution_router)
api_v1_router.include_router(demo_auth_router)
