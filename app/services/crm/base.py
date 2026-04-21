"""Interface commune des connecteurs CRM."""

from __future__ import annotations

from dataclasses import dataclass
from typing import AsyncIterator, Protocol


@dataclass(frozen=True)
class AccountRecord:
    """Vue normalisée d'un compte/organisation côté CRM."""

    external_id: str
    name: str | None
    siret: str | None
    country: str | None = None
    city: str | None = None
    postal_code: str | None = None


@dataclass(frozen=True)
class ValidationUpdate:
    """Ce que l'on écrit dans le CRM après vérification INSEE."""

    external_id: str
    siret: str | None
    status: str  # "valid", "invalid", "not_found", "closed"
    checked_at: str  # ISO 8601
    legal_name: str | None = None
    naf_code: str | None = None
    message: str | None = None


class CRMConnector(Protocol):
    """Tous les connecteurs CRM respectent cette interface."""

    name: str

    async def iter_accounts(self, *, batch_size: int = 200) -> AsyncIterator[AccountRecord]:
        """Parcourt tous les comptes exposant un SIRET exploitable."""
        ...

    async def push_validation(self, update: ValidationUpdate) -> None:
        """Met à jour le compte dans le CRM avec le résultat de la vérification."""
        ...

    async def close(self) -> None:  # pragma: no cover - hook de cycle de vie
        ...
