from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from tanit_sense.api.v1.router import api_v1_router
from tanit_sense.core.config import settings

_DASHBOARD_DIR = Path(__file__).resolve().parents[1] / "dashboard"


def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url=f"{settings.API_V1_STR}/docs",
        redoc_url=f"{settings.API_V1_STR}/redoc",
    )

    # Explicit origins are required because credentials and wildcard origins cannot be mixed.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount API routers
    application.include_router(api_v1_router, prefix=settings.API_V1_STR)

    # Mount branded control-tower dashboard web app
    application.mount(
        "/dashboard/static",
        StaticFiles(directory=_DASHBOARD_DIR),
        name="dashboard_static",
    )

    @application.get("/", include_in_schema=False)
    async def root_redirect() -> RedirectResponse:
        return RedirectResponse(url="/dashboard")

    @application.get("/dashboard", include_in_schema=False)
    async def serve_dashboard() -> FileResponse:
        return FileResponse(
            _DASHBOARD_DIR / "index.html",
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    @application.get("/styles.css", include_in_schema=False)
    @application.get("/dashboard/styles.css", include_in_schema=False)
    async def serve_root_styles() -> FileResponse:
        return FileResponse(
            _DASHBOARD_DIR / "styles.css",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

    @application.get("/poc-data.js", include_in_schema=False)
    @application.get("/dashboard/poc-data.js", include_in_schema=False)
    async def serve_root_data() -> FileResponse:
        return FileResponse(
            _DASHBOARD_DIR / "poc-data.js",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

    @application.get("/app.js", include_in_schema=False)
    @application.get("/dashboard/app.js", include_in_schema=False)
    async def serve_root_app() -> FileResponse:
        return FileResponse(
            _DASHBOARD_DIR / "app.js",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

    @application.get("/metrics", include_in_schema=False)
    async def prometheus_metrics() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return application


app = create_application()
