"""Worker ARQ : exécute les jobs de synchro CRM <-> INSEE.

Lancement :
    arq app.worker.WorkerSettings
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import UUID

import structlog
from arq.connections import RedisSettings

from app.config import get_settings
from app.db import SessionLocal
from app.models import CRMConnection, CRMKind, SyncJob, SyncJobStatus, ValidationStatus
from app.security import decrypt_credentials
from app.services.crm import CRMConnector, ValidationUpdate
from app.services.crm.dynamics import DynamicsConnector, DynamicsCredentials
from app.services.crm.salesforce import SalesforceConnector, SalesforceCredentials
from app.services.insee import InseeClient
from app.services.validator import Validator

log = structlog.get_logger()


def _build_connector(conn: CRMConnection) -> CRMConnector:
    creds = decrypt_credentials(conn.credentials_encrypted)
    if conn.kind is CRMKind.salesforce:
        return SalesforceConnector(SalesforceCredentials(**creds))
    if conn.kind is CRMKind.dynamics365:
        return DynamicsConnector(DynamicsCredentials(**creds))
    raise ValueError(f"CRM inconnu: {conn.kind}")


async def run_sync_job(ctx: dict, job_id: str) -> dict:
    """Exécute un job de synchro.

    1. Marque le job ``running``.
    2. Itère les comptes du CRM (via le connecteur).
    3. Valide chaque SIRET via INSEE (+ cache DB).
    4. Écrit le résultat dans le CRM.
    5. Met à jour les compteurs du job à chaque lot.
    """
    job_uuid = UUID(job_id)
    settings = get_settings()
    rate_delay = 60.0 / max(settings.sync_rate_limit_per_min, 1)

    async with SessionLocal() as session:
        job = await session.get(SyncJob, job_uuid)
        if job is None:
            log.warning("sync.job_missing", job_id=job_id)
            return {"status": "missing"}

        conn = await session.get(CRMConnection, job.connection_id)
        if conn is None:
            job.status = SyncJobStatus.failed
            job.last_error = "CRM connection introuvable"
            await session.commit()
            return {"status": "failed"}

        job.status = SyncJobStatus.running
        job.started_at = datetime.now(UTC)
        await session.commit()

        connector = _build_connector(conn)
        counters = {"valid": 0, "invalid": 0, "not_found": 0, "closed": 0, "errors": 0, "total": 0}

        try:
            async with InseeClient() as insee:
                validator = Validator(session, insee=insee)
                async for account in connector.iter_accounts(
                    batch_size=settings.sync_batch_size
                ):
                    counters["total"] += 1
                    if not account.siret:
                        continue

                    try:
                        result = await validator.validate(job.tenant_id, account.siret)
                    except Exception as exc:  # on isole les erreurs par compte
                        counters["errors"] += 1
                        log.warning(
                            "sync.validate_failed",
                            account=account.external_id,
                            error=str(exc),
                        )
                        continue

                    _tally(counters, result.status)

                    # Écriture CRM (best-effort ; un échec n'arrête pas le job).
                    try:
                        await connector.push_validation(
                            ValidationUpdate(
                                external_id=account.external_id,
                                siret=result.siret,
                                status=result.status.value,
                                checked_at=datetime.now(UTC).isoformat(),
                                legal_name=(
                                    result.establishment.legal_name
                                    if result.establishment
                                    else None
                                ),
                                naf_code=(
                                    result.establishment.naf_code
                                    if result.establishment
                                    else None
                                ),
                                message=result.message,
                            )
                        )
                    except Exception as exc:
                        counters["errors"] += 1
                        log.warning(
                            "sync.push_failed",
                            account=account.external_id,
                            error=str(exc),
                        )

                    # Checkpoint toutes les 50 opérations : visibilité live.
                    if counters["total"] % 50 == 0:
                        _apply_counters(job, counters)
                        await session.commit()

                    await asyncio.sleep(rate_delay)

            _apply_counters(job, counters)
            job.status = SyncJobStatus.success
            job.finished_at = datetime.now(UTC)
            await session.commit()
            return {"status": "success", **counters}

        except Exception as exc:
            job.status = SyncJobStatus.failed
            job.last_error = str(exc)[:2000]
            job.finished_at = datetime.now(UTC)
            _apply_counters(job, counters)
            await session.commit()
            log.exception("sync.job_failed", job_id=job_id)
            return {"status": "failed", "error": str(exc)}
        finally:
            await connector.close()


def _tally(counters: dict, status: ValidationStatus) -> None:
    key = status.value
    if key in counters:
        counters[key] += 1


def _apply_counters(job: SyncJob, counters: dict) -> None:
    job.total = counters["total"]
    job.valid = counters["valid"]
    job.invalid = counters["invalid"]
    job.not_found = counters["not_found"]
    job.closed = counters["closed"]
    job.errors = counters["errors"]


class WorkerSettings:
    functions = [run_sync_job]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    max_jobs = 4
