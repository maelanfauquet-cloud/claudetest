"""Tests du client INSEE avec respx (mock HTTP)."""

import httpx
import pytest
import respx

from app.services.insee import InseeClient, InseeNotFound

BASE = "https://api.insee.fr/api-sirene/3.11"


@pytest.mark.asyncio
async def test_get_siret_happy_path():
    payload = {
        "etablissement": {
            "siret": "73282932000074",
            "etablissementSiege": True,
            "uniteLegale": {"denominationUniteLegale": "LES ETS EXEMPLE"},
            "adresseEtablissement": {},
            "periodesEtablissement": [
                {
                    "etatAdministratifEtablissement": "A",
                    "activitePrincipaleEtablissement": "62.01Z",
                }
            ],
        }
    }
    async with respx.mock(base_url=BASE) as mock:
        mock.get("/siret/73282932000074").mock(return_value=httpx.Response(200, json=payload))
        client = InseeClient(client=httpx.AsyncClient())
        est = await client.get_siret("73282932000074")
        assert est.legal_name == "LES ETS EXEMPLE"
        assert est.active is True
        assert est.naf_code == "62.01Z"


@pytest.mark.asyncio
async def test_get_siret_not_found_raises():
    async with respx.mock(base_url=BASE) as mock:
        mock.get("/siret/99999999999999").mock(return_value=httpx.Response(404, json={}))
        client = InseeClient(client=httpx.AsyncClient())
        with pytest.raises(InseeNotFound):
            await client.get_siret("99999999999999")
