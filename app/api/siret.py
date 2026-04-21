"""Endpoints temps-réel de validation SIRET."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas import (
    BatchValidationOut,
    EstablishmentOut,
    SiretBatchIn,
    SiretValidateIn,
    ValidationOut,
)
from app.security import AuthContext, require_api_key
from app.services.insee import InseeClient
from app.services.validator import ValidationResult, Validator

router = APIRouter(prefix="/siret", tags=["siret"])


def _to_out(result: ValidationResult) -> ValidationOut:
    est = result.establishment
    return ValidationOut(
        siret=result.siret,
        status=result.status,
        checksum_ok=result.checksum_ok,
        message=result.message,
        establishment=(
            EstablishmentOut(
                siret=est.siret,
                siren=est.siren,
                nic=est.nic,
                active=est.active,
                legal_name=est.legal_name,
                trade_name=est.trade_name,
                naf_code=est.naf_code,
                legal_form=est.legal_form,
                address=est.address,
                postal_code=est.postal_code,
                city=est.city,
                country=est.country,
                creation_date=est.creation_date,
                closure_date=est.closure_date,
                is_headquarters=est.is_headquarters,
            )
            if est
            else None
        ),
    )


@router.post("/validate", response_model=ValidationOut)
async def validate_one(
    payload: SiretValidateIn,
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> ValidationOut:
    async with InseeClient() as insee:
        validator = Validator(session, insee=insee)
        result = await validator.validate(
            ctx.tenant.id, payload.siret, skip_cache=payload.skip_cache
        )
    await session.commit()
    return _to_out(result)


@router.post("/batch", response_model=BatchValidationOut)
async def validate_batch(
    payload: SiretBatchIn,
    ctx: AuthContext = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
) -> BatchValidationOut:
    results: list[ValidationOut] = []
    async with InseeClient() as insee:
        validator = Validator(session, insee=insee)
        for raw in payload.sirets:
            r = await validator.validate(ctx.tenant.id, raw, skip_cache=payload.skip_cache)
            results.append(_to_out(r))
    await session.commit()
    return BatchValidationOut(count=len(results), results=results)
