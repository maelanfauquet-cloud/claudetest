"""Connecteurs CRM.

Chaque CRM implémente :code:`CRMConnector` pour lire des comptes et écrire
des résultats de validation (champ SIRET, champ statut).
"""

from app.services.crm.base import AccountRecord, CRMConnector, ValidationUpdate

__all__ = ["AccountRecord", "CRMConnector", "ValidationUpdate"]
