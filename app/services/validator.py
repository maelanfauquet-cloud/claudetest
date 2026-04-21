"""Orchestration de la validation SIRET.

Étapes :
1. Normalisation + contrôle Luhn (offline, instantané).
2. Lookup INSEE (avec cache DB tenant-scoped).
3. Persistance du résultat en base (:class:`Company`).

Ce service est le cœur métier : il est utilisé aussi bien par l'endpoint
temps-réel que par le worker de synchronisation CRM.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Company, ValidationStatus
from app.services import siret as siret_service
from app.services.insee import Establishment, InseeClient, InseeNotFound


@dataclass(frozen=True)
class ValidationResult:
    siret: str | None
    status: ValidationStatus
    checksum_ok: bool
    establishment: Establishment | None
    message: str | None = None


class Validator:
    def __init__(self, session: AsyncSession, insee: InseeClient | None = None) -> None:
        self._session = session
        self._insee = insee or InseeClient()
        self._settings = get_settings()

    async def validate(
        self,
        tenant_id: UUID,
        raw_siret: str,
        *,
        skip_cache: bool = False,
    ) -> ValidationResult:
        check = siret_service.inspect(raw_siret)

        if not check.is_siret:
            return ValidationResult(
                siret=check.normalized or None,
                status=ValidationStatus.invalid,
                checksum_ok=False,
                establishment=None,
                message="Format invalide : 14 chiffres attendus pour un SIRET",
            )

        if not check.valid_checksum:
            await self._upsert_company(
                tenant_id,
                siret=check.normalized,
                status=ValidationStatus.invalid,
                establishment=None,
            )
            return ValidationResult(
                siret=check.normalized,
                status=ValidationStatus.invalid,
                checksum_ok=False,
                establishment=None,
                message="Clé de contrôle invalide",
            )

        if not skip_cache:
            cached = await self._read_cache(tenant_id, check.normalized)
            if cached is not None:
                return cached

        try:
            est = await self._insee.get_siret(check.normalized)
        except InseeNotFound:
            await self._upsert_company(
                tenant_id,
                siret=check.normalized,
                status=ValidationStatus.not_found,
                establishment=None,
            )
            return ValidationResult(
                siret=check.normalized,
                status=ValidationStatus.not_found,
                checksum_ok=True,
                establishment=None,
                message="SIRET introuvable à l'INSEE",
            )

        status = ValidationStatus.valid if est.active else ValidationStatus.closed
        await self._upsert_company(
            tenant_id,
            siret=check.normalized,
            status=status,
            establishment=est,
        )
        return ValidationResult(
            siret=check.normalized,
            status=status,
            checksum_ok=True,
            establishment=est,
        )

    # --- Cache -----------------------------------------------------------

    async def _read_cache(
        self, tenant_id: UUID, siret: str
    ) -> ValidationResult | None:
        stmt = select(Company).where(
            Company.tenant_id == tenant_id, Company.siret == siret
        )
        company = (await self._session.execute(stmt)).scalar_one_or_none()
        if not company or not company.last_checked_at:
            return None
        ttl = timedelta(seconds=self._settings.insee_cache_ttl)
        if datetime.now(UTC) - company.last_checked_at > ttl:
            return None

        return ValidationResult(
            siret=company.siret,
            status=company.status,
            checksum_ok=True,
            establishment=None,  # le payload INSEE brut reste en DB si besoin
            message="cache",
        )

    async def _upsert_company(
        self,
        tenant_id: UUID,
        *,
        siret: str,
        status: ValidationStatus,
        establishment: Establishment | None,
    ) -> Company:
        stmt = select(Company).where(
            Company.tenant_id == tenant_id, Company.siret == siret
        )
        company = (await self._session.execute(stmt)).scalar_one_or_none()
        if company is None:
            company = Company(tenant_id=tenant_id, siret=siret, siren=siret[:9])
            self._session.add(company)

        company.status = status
        company.last_checked_at = datetime.now(UTC)
        if establishment is not None:
            company.legal_name = establishment.legal_name
            company.trade_name = establishment.trade_name
            company.naf_code = establishment.naf_code
            company.naf_label = establishment.naf_label
            company.active = establishment.active
            company.postal_code = establishment.postal_code
            company.city = establishment.city
            company.country = establishment.country
            company.insee_raw = establishment.raw

        await self._session.flush()
        return company
