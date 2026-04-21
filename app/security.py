"""Auth API-Key + chiffrement des credentials CRM.

- Les clés d'API sont stockées en SHA-256 ; on ne conserve jamais la valeur
  en clair. Le prefix permet d'identifier visuellement une clé sans l'exposer.
- Les credentials CRM sont chiffrés via Fernet avec une clé dérivée du
  ``APP_SECRET_KEY``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass

from cryptography.fernet import Fernet
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import ApiKey, Tenant

API_KEY_PREFIX = "sc"  # "SIRET Check"


# --- Clés d'API -------------------------------------------------------


@dataclass(frozen=True)
class GeneratedApiKey:
    plaintext: str  # à afficher UNE seule fois au user
    hash: str
    prefix: str


def generate_api_key() -> GeneratedApiKey:
    token = secrets.token_urlsafe(32)
    plaintext = f"{API_KEY_PREFIX}_{token}"
    return GeneratedApiKey(
        plaintext=plaintext,
        hash=hash_api_key(plaintext),
        prefix=plaintext[:10],
    )


def hash_api_key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass
class AuthContext:
    tenant: Tenant
    api_key: ApiKey


async def require_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    session: AsyncSession = Depends(get_session),
) -> AuthContext:
    if not x_api_key:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing X-API-Key header")

    hashed = hash_api_key(x_api_key)
    stmt = select(ApiKey).where(ApiKey.key_hash == hashed)
    api_key = (await session.execute(stmt)).scalar_one_or_none()

    if api_key is None or api_key.revoked_at is not None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")

    # Comparaison en temps constant (paranoïa) – le hash match déjà, mais on
    # garde la pratique pour de futures comparaisons.
    if not hmac.compare_digest(api_key.key_hash, hashed):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")

    tenant = await session.get(Tenant, api_key.tenant_id)
    if tenant is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tenant not found")

    return AuthContext(tenant=tenant, api_key=api_key)


# --- Chiffrement Fernet des credentials CRM --------------------------


def _fernet() -> Fernet:
    secret = get_settings().app_secret_key.encode("utf-8")
    key = base64.urlsafe_b64encode(hashlib.sha256(secret).digest())
    return Fernet(key)


def encrypt_credentials(payload: dict) -> bytes:
    return _fernet().encrypt(json.dumps(payload).encode("utf-8"))


def decrypt_credentials(blob: bytes) -> dict:
    return json.loads(_fernet().decrypt(blob).decode("utf-8"))
