"""Gestion tenants + clés d'API (endpoints d'administration)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import ApiKey, Tenant
from app.security import generate_api_key

router = APIRouter(prefix="/tenants", tags=["tenants"])


class TenantIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")


class TenantOut(BaseModel):
    id: UUID
    name: str
    slug: str


class ApiKeyIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ApiKeyCreatedOut(BaseModel):
    id: UUID
    name: str
    prefix: str
    # Affiché une seule fois, à la création. Jamais relisible ensuite.
    plaintext: str


# NOTE : ces endpoints sont volontairement non authentifiés car ils servent au
# bootstrap initial. Dans un vrai déploiement, les protéger par un IP allow-list
# ou par un admin token séparé (env ADMIN_TOKEN).


@router.post("", response_model=TenantOut, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    payload: TenantIn, session: AsyncSession = Depends(get_session)
) -> TenantOut:
    existing = await session.execute(select(Tenant).where(Tenant.slug == payload.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, "Slug déjà utilisé")

    tenant = Tenant(name=payload.name, slug=payload.slug)
    session.add(tenant)
    await session.commit()
    await session.refresh(tenant)
    return TenantOut(id=tenant.id, name=tenant.name, slug=tenant.slug)


@router.post(
    "/{tenant_id}/api-keys",
    response_model=ApiKeyCreatedOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_api_key(
    tenant_id: UUID,
    payload: ApiKeyIn,
    session: AsyncSession = Depends(get_session),
) -> ApiKeyCreatedOut:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tenant introuvable")

    generated = generate_api_key()
    key = ApiKey(
        tenant_id=tenant.id,
        name=payload.name,
        key_hash=generated.hash,
        prefix=generated.prefix,
    )
    session.add(key)
    await session.commit()
    await session.refresh(key)

    return ApiKeyCreatedOut(
        id=key.id,
        name=key.name,
        prefix=key.prefix,
        plaintext=generated.plaintext,
    )
