from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import get_config
from .db import Base, get_engine
from .services import get_storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Register all model classes so create_all sees them.
    from . import models  # noqa: F401
    Base.metadata.create_all(bind=get_engine())
    try:
        get_storage().ensure_ready()
    except Exception as e:
        import sys
        print(f"warning: storage ensure_ready failed: {e}", file=sys.stderr)
    yield


def create_app() -> FastAPI:
    cfg = get_config()
    app = FastAPI(lifespan=lifespan, title="moshe")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from .routes.auth import router as auth_r
    from .routes.catalog import router as catalog_r
    from .routes.demo import router as demo_r
    from .routes.exports import router as exports_r
    from .routes.jobs import router as jobs_r
    from .routes.layouts import router as layouts_r
    from .routes.operator import router as operator_r
    from .routes.photos import router as photos_r
    from .routes.proofs import router as proofs_r
    from .routes.uploads import router as uploads_r

    for r in (auth_r, jobs_r, photos_r, layouts_r, catalog_r,
              proofs_r, exports_r, operator_r, demo_r, uploads_r):
        app.include_router(r)

    @app.get("/api/health")
    def health():
        return {"ok": True}

    # Serve the built frontend (if present) at the root.
    dist = Path(cfg.static_root)
    if dist.is_dir():
        assets = dist / "assets"
        if assets.is_dir():
            app.mount("/assets", StaticFiles(directory=assets), name="assets")
        index = dist / "index.html"

        @app.get("/{full_path:path}")
        def spa(full_path: str):
            # 404 unknown /api routes instead of returning index.html.
            if full_path.startswith("api/") or full_path == "api":
                raise HTTPException(404, "not found")
            target = dist / full_path
            if full_path and target.is_file():
                return FileResponse(target)
            if index.is_file():
                return FileResponse(index)
            raise HTTPException(404, "frontend not built")

    return app


app = create_app()
