from fastapi import APIRouter

from app.api import connections, siret, sync, tenants

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(siret.router)
api_router.include_router(connections.router)
api_router.include_router(sync.router)
api_router.include_router(tenants.router)
