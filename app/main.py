"""Point d'entrée FastAPI."""

from __future__ import annotations

import logging

import structlog
from fastapi import FastAPI

from app.api import api_router
from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(message)s")
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "SaaS de validation SIRET via la base INSEE publique, "
            "avec synchronisation automatique depuis Salesforce et Dynamics 365."
        ),
        debug=settings.app_debug,
    )
    app.include_router(api_router)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.app_env}

    return app


app = create_app()
