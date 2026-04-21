"""Connecteur Salesforce.

Le mapping par défaut cible l'objet standard ``Account`` avec deux champs
custom attendus côté org (à créer par l'admin Salesforce) :

- ``SIRET_Status__c`` (Picklist : valid / invalid / not_found / closed)
- ``SIRET_Checked_At__c`` (Datetime)

Le SIRET est lu dans ``SIRET__c`` par défaut. Les noms sont configurables
par instance, ce qui évite de contraindre les clients existants.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, AsyncIterator

from simple_salesforce import Salesforce, SalesforceLogin

from app.services.crm.base import AccountRecord, ValidationUpdate


@dataclass(frozen=True)
class SalesforceFieldMapping:
    siret: str = "SIRET__c"
    status: str = "SIRET_Status__c"
    checked_at: str = "SIRET_Checked_At__c"
    naf_code: str = "SIRET_NAF__c"
    legal_name: str = "Name"


@dataclass
class SalesforceCredentials:
    instance_url: str  # https://mycorp.my.salesforce.com
    access_token: str


class SalesforceConnector:
    name = "salesforce"

    def __init__(
        self,
        credentials: SalesforceCredentials,
        mapping: SalesforceFieldMapping | None = None,
    ) -> None:
        self._credentials = credentials
        self._mapping = mapping or SalesforceFieldMapping()
        # simple_salesforce est synchrone : on l'exécutera via to_thread.
        self._sf = Salesforce(
            instance_url=credentials.instance_url,
            session_id=credentials.access_token,
        )

    @classmethod
    def login_with_password(
        cls,
        *,
        username: str,
        password: str,
        security_token: str,
        sandbox: bool = False,
        mapping: SalesforceFieldMapping | None = None,
    ) -> "SalesforceConnector":
        """Login "username/password+token" (utile pour les tests/POC)."""
        domain = "test" if sandbox else "login"
        session_id, instance = SalesforceLogin(
            username=username,
            password=password,
            security_token=security_token,
            domain=domain,
        )
        return cls(
            SalesforceCredentials(
                instance_url=f"https://{instance}",
                access_token=session_id,
            ),
            mapping=mapping,
        )

    async def iter_accounts(
        self, *, batch_size: int = 200
    ) -> AsyncIterator[AccountRecord]:
        m = self._mapping
        soql = (
            f"SELECT Id, {m.legal_name}, {m.siret}, BillingCountry, BillingCity, "
            f"BillingPostalCode FROM Account WHERE {m.siret} != NULL"
        )
        # query_all_iter pagine côté serveur ; on le consomme dans un thread.
        iterator = await asyncio.to_thread(self._sf.query_all_iter, soql)
        for record in iterator:
            yield _to_account(record, self._mapping)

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
        await asyncio.to_thread(
            self._sf.Account.update,  # type: ignore[attr-defined]
            update.external_id,
            payload,
        )

    async def close(self) -> None:
        # simple_salesforce utilise requests.Session, on la ferme.
        await asyncio.to_thread(self._sf.session.close)


def _to_account(record: dict[str, Any], m: SalesforceFieldMapping) -> AccountRecord:
    return AccountRecord(
        external_id=record["Id"],
        name=record.get(m.legal_name),
        siret=record.get(m.siret),
        country=record.get("BillingCountry"),
        city=record.get("BillingCity"),
        postal_code=record.get("BillingPostalCode"),
    )
