"""Connecteur Microsoft Dynamics 365 (Dataverse Web API).

On utilise l'authentification ``client_credentials`` (Azure AD app
registration) et la Web API ``/api/data/v9.2``.

Le mapping par défaut cible l'entité ``account`` avec des champs custom :

- ``new_siret``
- ``new_siret_status``
- ``new_siret_checked_at``
- ``new_siret_naf``

Les noms sont configurables par tenant.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, AsyncIterator

import httpx
import msal

from app.services.crm.base import AccountRecord, ValidationUpdate


@dataclass(frozen=True)
class DynamicsFieldMapping:
    siret: str = "new_siret"
    status: str = "new_siret_status"
    checked_at: str = "new_siret_checked_at"
    naf_code: str = "new_siret_naf"
    legal_name: str = "name"


@dataclass
class DynamicsCredentials:
    tenant_id: str
    client_id: str
    client_secret: str
    resource_url: str  # https://yourorg.crm4.dynamics.com


class DynamicsConnector:
    name = "dynamics365"

    def __init__(
        self,
        credentials: DynamicsCredentials,
        mapping: DynamicsFieldMapping | None = None,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        self._creds = credentials
        self._mapping = mapping or DynamicsFieldMapping()
        self._owns_http = http is None
        self._http = http or httpx.AsyncClient(timeout=httpx.Timeout(30.0))
        self._token: str | None = None
        self._token_expiry: float = 0.0
        self._msal = msal.ConfidentialClientApplication(
            client_id=credentials.client_id,
            client_credential=credentials.client_secret,
            authority=f"https://login.microsoftonline.com/{credentials.tenant_id}",
        )

    # --- Auth -----------------------------------------------------------

    def _access_token(self) -> str:
        # On garde le token en cache jusqu'à expiration.
        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        result = self._msal.acquire_token_for_client(
            scopes=[f"{self._creds.resource_url}/.default"],
        )
        if "access_token" not in result:
            raise RuntimeError(
                f"Dynamics auth failed: {result.get('error_description') or result}"
            )
        self._token = result["access_token"]
        self._token_expiry = time.time() + int(result.get("expires_in", 3600))
        return self._token

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._access_token()}",
            "Accept": "application/json",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0",
            "If-Match": "*",
        }

    # --- Lecture --------------------------------------------------------

    async def iter_accounts(
        self, *, batch_size: int = 200
    ) -> AsyncIterator[AccountRecord]:
        m = self._mapping
        select = ",".join(
            [
                "accountid",
                m.legal_name,
                m.siret,
                "address1_country",
                "address1_city",
                "address1_postalcode",
            ]
        )
        # $filter : on ne prend que les comptes renseignés ; pagination via @odata.nextLink.
        url = (
            f"{self._creds.resource_url}/api/data/v9.2/accounts"
            f"?$select={select}&$filter={m.siret} ne null"
        )
        headers = {**self._headers(), "Prefer": f"odata.maxpagesize={batch_size}"}
        while url:
            resp = await self._http.get(url, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            for rec in data.get("value", []):
                yield AccountRecord(
                    external_id=rec["accountid"],
                    name=rec.get(m.legal_name),
                    siret=rec.get(m.siret),
                    country=rec.get("address1_country"),
                    city=rec.get("address1_city"),
                    postal_code=rec.get("address1_postalcode"),
                )
            url = data.get("@odata.nextLink")

    # --- Écriture -------------------------------------------------------

    async def push_validation(self, update: ValidationUpdate) -> None:
        m = self._mapping
        payload: dict[str, Any] = {
            m.status: update.status,
            m.checked_at: update.checked_at,
        }
        if update.siret:
            payload[m.siret] = update.siret
        if update.naf_code:
            payload[m.naf_code] = update.naf_code

        url = f"{self._creds.resource_url}/api/data/v9.2/accounts({update.external_id})"
        resp = await self._http.patch(url, json=payload, headers=self._headers())
        resp.raise_for_status()

    async def close(self) -> None:
        if self._owns_http:
            await self._http.aclose()
