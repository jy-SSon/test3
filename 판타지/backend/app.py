import re
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from pathlib import Path

from backend.database import init_db
from backend.ai.usage_logger import set_project_context
from backend.routers import projects, world, characters, plot, chapters, export, dashboard, images, system, telemetry

_PROJECT_PATH_RE = re.compile(r"^/api/projects/(\d+)(?:/|$)")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    Path("data/exports").mkdir(parents=True, exist_ok=True)
    Path("output/images").mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="판타지 소설 자동화 시스템", version="1.0.0", lifespan=lifespan)

    @app.middleware("http")
    async def _project_context_mw(request: Request, call_next):
        m = _PROJECT_PATH_RE.match(request.url.path)
        if m:
            try:
                set_project_context(int(m.group(1)))
            except Exception:
                pass
        return await call_next(request)

    app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
    app.include_router(world.router, prefix="/api/projects/{project_id}/world", tags=["world"])
    app.include_router(characters.router, prefix="/api/projects/{project_id}/characters", tags=["characters"])
    app.include_router(plot.router, prefix="/api/projects/{project_id}/plot", tags=["plot"])
    app.include_router(chapters.router, prefix="/api/projects/{project_id}/chapters", tags=["chapters"])
    app.include_router(export.router, prefix="/api/projects/{project_id}/export", tags=["export"])
    app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
    app.include_router(images.router, prefix="/api/images", tags=["images"])
    app.include_router(system.router, prefix="/api/system", tags=["system"])
    app.include_router(telemetry.router, prefix="/api/telemetry", tags=["telemetry"])

    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "images").mkdir(parents=True, exist_ok=True)
    app.mount("/output", StaticFiles(directory=str(output_dir)), name="output")

    frontend_dir = Path(__file__).parent.parent / "frontend"
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    dashboard_dir = Path(__file__).parent.parent / "dashboard"
    if dashboard_dir.exists():
        app.mount("/dashboard", StaticFiles(directory=str(dashboard_dir), html=True), name="dashboard")

    @app.get("/")
    async def serve_index():
        return FileResponse(str(frontend_dir / "index.html"))

    return app
