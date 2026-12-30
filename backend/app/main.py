"""FastAPI application entrypoint for Ad Copy Brainstorm Panel."""

from contextlib import asynccontextmanager
import logging
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.config import get_settings
from app.database import get_session_factory, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _run_seed_if_enabled() -> None:
    settings = get_settings()
    if not settings.seed_on_startup:
        return
    try:
        repo_root = Path(__file__).resolve().parent.parent.parent
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
        from seed.seed_data import seed_briefs

        session_factory = get_session_factory()
        db = session_factory()
        try:
            inserted = seed_briefs(db)
            logger.info("Seed check complete: inserted %s new brief(s).", inserted)
        finally:
            db.close()
    except Exception as exc:
        logger.warning("Startup seed skipped or failed: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize PostgreSQL tables and idempotent seed briefs on startup."""
    settings = get_settings()
    if settings.get_normalized_database_url():
        init_db()
        _run_seed_if_enabled()
    else:
        logger.warning(
            "DATABASE_URL is not set. Configure your Neon PostgreSQL URL before calling DB endpoints."
        )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Ad Copy Brainstorm Panel API",
        description=(
            "Multi-agent Google Ads copy brainstorming platform with Copywriter, "
            "Customer Persona, Brand Manager, and Moderator agents backed by Neon PostgreSQL."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.get("/", tags=["Root"])
    def root() -> dict[str, str]:
        return {
            "app": "Ad Copy Brainstorm Panel API",
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()
