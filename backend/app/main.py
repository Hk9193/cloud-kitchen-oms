"""
FastAPI app entrypoint.

WHY create_app() as a factory function instead of a bare module-level `app`:
Makes it trivial to spin up a fresh app instance for tests (tests/conftest.py
can call create_app() with test overrides) without import-time side effects
leaking between test runs.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.websocket.routes import router as websocket_router


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        # WHY docs are always enabled (even hinting production-safe defaults
        # could disable them): spec section 34 explicitly requires Swagger
        # docs to be available. If you want to lock this down later, gate it
        # with `docs_url=None if settings.ENVIRONMENT == "production" else "/docs"`.
        description="Multi-platform Cloud Kitchen Order Management System API",
        version="0.1.0",
    )

    # WHY CORS_ORIGINS from settings, never "*": using "*" with
    # allow_credentials=True is both rejected by browsers and a security risk
    # (any website could call the authenticated API on a user's behalf).
    # Explicit origins from an env var keep this provider/domain independent.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    # WHY the websocket router is included WITHOUT the /api prefix: it lives
    # at /ws/orders to match the top-level Nginx reverse proxy's dedicated
    # /ws/ location block (see nginx/default.conf), which forwards the
    # Upgrade/Connection headers a WebSocket handshake needs — mixing it
    # into the plain-HTTP /api/ block would require Nginx to special-case
    # upgrade headers for only some paths under that prefix.
    app.include_router(websocket_router)

    @app.get("/health", tags=["system"])
    def health_check():
        # WHY a dedicated /health route outside /api: Docker healthchecks,
        # Nginx upstream checks, and most cloud load balancers expect a
        # lightweight, unauthenticated endpoint that doesn't hit the database.
        return {"status": "ok", "environment": settings.ENVIRONMENT}

    return app


app = create_app()
