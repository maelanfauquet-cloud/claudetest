"""CRUD des connexions CRM (Salesforce / Dynamics 365)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import CRMConnection, CRMKind
from app.schemas import CRMConnectionIn, CRMConnectionOut
from app.security import AuthContext, encrypt_credentials, require_api_key

router = APIRouter(prefix="/connections", tags=["connections"])


@router.post("", response_model=CRMConnectionOut, status_code=status.HTTP_201_CREATED)
async def create_connection(
    payload: CRMConnectionIn,
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> CRMConnectionOut:
    if payload.kind is CRMKind.salesforce and not payload.salesforce:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "salesforce credentials requis")
    if payload.kind is CRMKind.dynamics365 and not payload.dynamics:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "dynamics credentials requis")

    creds = (
        payload.salesforce.model_dump()
        if payload.kind is CRMKind.salesforce and payload.salesforce
        else payload.dynamics.model_dump() if payload.dynamics else {}
    )

    conn = CRMConnection(
        tenant_id=ctx.tenant.id,
        kind=payload.kind,
        label=payload.label,
        credentials_encrypted=encrypt_credentials(creds),
        field_mapping=payload.field_mapping,
    )
    session.add(conn)
    try:
        await session.commit()
    except Exception as exc:  # unique constraint (tenant, kind, label)
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Connexion déjà existante") from exc
    await session.refresh(conn)
    return CRMConnectionOut.model_validate(conn)


@router.get("", response_model=list[CRMConnectionOut])
async def list_connections(
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> list[CRMConnectionOut]:
    stmt = select(CRMConnection).where(CRMConnection.tenant_id == ctx.tenant.id)
    rows = (await session.execute(stmt)).scalars().all()
    return [CRMConnectionOut.model_validate(r) for r in rows]


@router.delete("/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_connection(
    connection_id: UUID,
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> None:
    conn = await session.get(CRMConnection, connection_id)
    if conn is None or conn.tenant_id != ctx.tenant.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    await session.delete(conn)
    await session.commit()
