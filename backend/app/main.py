"""FastAPI application entry point for KNOWVERSE SCIENCE ENGINE."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.health import router as health_router
from backend.app.api.router import api_router
from backend.app.core.config import Settings, get_settings
from backend.app.core.exceptions import register_exception_handlers
from backend.app.core.logging import configure_logging, get_logger
from backend.app.schemas.common import AppInfoResponse


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory enabling clean configuration injection in tests."""
    active_settings = settings or get_settings()
    configure_logging(
        level=active_settings.log_level,
        log_format=active_settings.log_format,
    )
    logger = get_logger("app")

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting %s v%s (environment=%s)",
            active_settings.app_name,
            active_settings.app_version,
            active_settings.environment,
        )
        yield
        logger.info("Shutting down %s", active_settings.app_name)

    app = FastAPI(
        title=active_settings.app_name,
        description=(
            f"{active_settings.brand} — {active_settings.tagline}\n\n"
            "Independent scientific animation and cinematic educational video production platform."
        ),
        version=active_settings.app_version,
        debug=active_settings.debug,
        lifespan=lifespan,
    )

    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: active_settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid4().hex
        request.state.request_id = req_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        logger.info(
            "HTTP %s %s -> %s (request_id=%s)",
            request.method,
            request.url.path,
            response.status_code,
            req_id,
        )
        return response

    register_exception_handlers(app)

    @app.get(
        "/",
        response_model=AppInfoResponse,
        tags=["service"],
        summary="Service metadata",
    )
    async def get_root(
        cfg: Settings = Depends(get_settings),
    ) -> AppInfoResponse:
        return AppInfoResponse(
            app_name=cfg.app_name,
            brand=cfg.brand,
            tagline=cfg.tagline,
            version=cfg.app_version,
            environment=cfg.environment,
            api_prefix=cfg.api_prefix,
            health_endpoint="/health",
        )

    # Expose /health at root level and also under versioned API prefix (e.g. /api/v1/health)
    app.include_router(health_router)
    app.include_router(api_router, prefix=active_settings.api_prefix)

    return app


app = create_app()
