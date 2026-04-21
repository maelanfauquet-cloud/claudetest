"""Client de l'API Sirene de l'INSEE.

Documentation : https://portail-api.insee.fr/catalog/api/<id>/documentation

L'API Sirene expose les établissements (endpoint `/siret/{siret}`) et les
unités légales (`/siren/{siren}`). Elle nécessite une clé (gratuite) passée
en en-tête `X-INSEE-Api-Key-Integration` sur la nouvelle plateforme, ou
`Authorization: Bearer ...` sur l'ancienne. Le client ci-dessous utilise
la plateforme 2024+ par défaut, avec fallback possible.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import get_settings


class InseeError(Exception):
    pass


class InseeNotFound(InseeError):
    pass


class InseeRateLimited(InseeError):
    pass


@dataclass(frozen=True)
class Establishment:
    """Vue normalisée d'un établissement INSEE."""

    siret: str
    siren: str
    nic: str
    active: bool
    legal_name: str | None
    trade_name: str | None
    naf_code: str | None
    naf_label: str | None
    legal_form: str | None
    employee_range: str | None
    address: str | None
    postal_code: str | None
    city: str | None
    country: str | None
    creation_date: date | None
    closure_date: date | None
    is_headquarters: bool
    raw: dict[str, Any]


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _as_bool(value: Any) -> bool:
    return str(value).upper() in {"A", "O", "TRUE", "1"}


def parse_establishment(payload: dict[str, Any]) -> Establishment:
    """Convertit un `etablissement` renvoyé par l'API Sirene."""
    ul = payload.get("uniteLegale", {}) or {}
    periods = payload.get("periodesEtablissement") or [{}]
    latest = periods[0] if periods else {}
    address = payload.get("adresseEtablissement", {}) or {}

    parts = [
        address.get("numeroVoieEtablissement"),
        address.get("typeVoieEtablissement"),
        address.get("libelleVoieEtablissement"),
    ]
    full_address = " ".join(p for p in parts if p) or None

    legal_name = (
        ul.get("denominationUniteLegale")
        or " ".join(
            p
            for p in (
                ul.get("prenom1UniteLegale"),
                ul.get("nomUniteLegale"),
            )
            if p
        )
        or None
    )

    siret = payload.get("siret") or ""
    return Establishment(
        siret=siret,
        siren=siret[:9],
        nic=siret[9:],
        active=_as_bool(latest.get("etatAdministratifEtablissement")),
        legal_name=legal_name,
        trade_name=latest.get("denominationUsuelleEtablissement"),
        naf_code=latest.get("activitePrincipaleEtablissement"),
        naf_label=None,  # libellé non fourni par défaut par l'API
        legal_form=ul.get("categorieJuridiqueUniteLegale"),
        employee_range=payload.get("trancheEffectifsEtablissement"),
        address=full_address,
        postal_code=address.get("codePostalEtablissement"),
        city=address.get("libelleCommuneEtablissement"),
        country=address.get("libellePaysEtrangerEtablissement") or "France",
        creation_date=_parse_date(payload.get("dateCreationEtablissement")),
        closure_date=_parse_date(latest.get("dateFin")),
        is_headquarters=bool(payload.get("etablissementSiege")),
        raw=payload,
    )


class InseeClient:
    """Client asynchrone, réutilisable.

    Utilisation :

        async with InseeClient() as client:
            est = await client.get_siret("73282932000074")
    """

    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        settings = get_settings()
        self._base_url = settings.insee_api_base_url.rstrip("/")
        self._api_key = settings.insee_api_key
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=httpx.Timeout(15.0))

    async def __aenter__(self) -> InseeClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._owns_client:
            await self._client.aclose()

    def _headers(self) -> dict[str, str]:
        if not self._api_key:
            raise InseeError("INSEE_API_KEY manquante dans la configuration")
        return {
            "X-INSEE-Api-Key-Integration": self._api_key,
            "Accept": "application/json",
        }

    async def _request(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(4),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            retry=retry_if_exception_type((httpx.TransportError, InseeRateLimited)),
            reraise=True,
        ):
            with attempt:
                resp = await self._client.get(
                    f"{self._base_url}{path}",
                    headers=self._headers(),
                    params=params,
                )
                if resp.status_code == 404:
                    raise InseeNotFound(path)
                if resp.status_code == 429:
                    raise InseeRateLimited(resp.headers.get("Retry-After", "?"))
                if resp.status_code >= 400:
                    raise InseeError(f"{resp.status_code}: {resp.text[:200]}")
                return resp.json()
        raise InseeError("Retry budget exhausted")  # unreachable, satisfait le type

    async def get_siret(self, siret: str) -> Establishment:
        data = await self._request(f"/siret/{siret}")
        return parse_establishment(data["etablissement"])

    async def search(
        self,
        *,
        legal_name: str | None = None,
        postal_code: str | None = None,
        limit: int = 20,
    ) -> list[Establishment]:
        clauses: list[str] = []
        if legal_name:
            safe = legal_name.replace('"', " ").strip()
            clauses.append(f'denominationUniteLegale:"{safe}"')
        if postal_code:
            clauses.append(f"codePostalEtablissement:{postal_code}")
        if not clauses:
            return []

        data = await self._request(
            "/siret",
            params={"q": " AND ".join(clauses), "nombre": limit},
        )
        return [parse_establishment(e) for e in data.get("etablissements", [])]
