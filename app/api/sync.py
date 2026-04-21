"""Déclenchement et suivi des synchronisations CRM <-> INSEE."""

from __future__ import annotations

from uuid import UUID

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import CRMConnection, SyncJob, SyncJobStatus
from app.schemas import SyncJobOut, SyncJobStartIn
from app.security import AuthContext, require_api_key

router = APIRouter(prefix="/sync", tags=["sync"])


def _redis_settings() -> RedisSettings:
    return RedisSettings.from_dsn(get_settings().redis_url)


@router.post("/jobs", response_model=SyncJobOut, status_code=status.HTTP_202_ACCEPTED)
async def start_sync(
    payload: SyncJobStartIn,
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> SyncJobOut:
    conn = await session.get(CRMConnection, payload.connection_id)
    if conn is None or conn.tenant_id != ctx.tenant.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Connexion introuvable")
    if not conn.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Connexion désactivée")

    job = SyncJob(
        tenant_id=ctx.tenant.id,
        connection_id=conn.id,
        status=SyncJobStatus.queued,
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)

    # Enqueue le job ARQ. Le worker (voir app/worker.py) fait le vrai travail.
    pool = await create_pool(_redis_settings())
    try:
        await pool.enqueue_job("run_sync_job", str(job.id))
    finally:
        await pool.close()

    return SyncJobOut.model_validate(job)


@router.get("/jobs", response_model=list[SyncJobOut])
async def list_jobs(
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
    limit: int = 50,
) -> list[SyncJobOut]:
    stmt = (
        select(SyncJob)
        .where(SyncJob.tenant_id == ctx.tenant.id)
        .order_by(desc(SyncJob.created_at))
        .limit(limit)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return [SyncJobOut.model_validate(r) for r in rows]


@router.get("/jobs/{job_id}", response_model=SyncJobOut)
async def get_job(
    job_id: UUID,
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> SyncJobOut:
    job = await session.get(SyncJob, job_id)
    if job is None or job.tenant_id != ctx.tenant.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return SyncJobOut.model_validate(job)
