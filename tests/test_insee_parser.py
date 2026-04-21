"""Tests du parsing des payloads INSEE Sirene."""

from app.services.insee import parse_establishment


SAMPLE_ETABLISSEMENT = {
    "siret": "73282932000074",
    "etablissementSiege": True,
    "dateCreationEtablissement": "1987-07-01",
    "trancheEffectifsEtablissement": "22",
    "uniteLegale": {
        "denominationUniteLegale": "LES ETS EXEMPLE",
        "categorieJuridiqueUniteLegale": "5499",
    },
    "adresseEtablissement": {
        "numeroVoieEtablissement": "24",
        "typeVoieEtablissement": "RUE",
        "libelleVoieEtablissement": "DE LA PAIX",
        "codePostalEtablissement": "75002",
        "libelleCommuneEtablissement": "PARIS",
    },
    "periodesEtablissement": [
        {
            "etatAdministratifEtablissement": "A",
            "activitePrincipaleEtablissement": "62.01Z",
            "denominationUsuelleEtablissement": "Les Ets",
            "dateFin": None,
        }
    ],
}


def test_parse_active_establishment():
    est = parse_establishment(SAMPLE_ETABLISSEMENT)
    assert est.siret == "73282932000074"
    assert est.siren == "732829320"
    assert est.nic == "00074"
    assert est.active is True
    assert est.legal_name == "LES ETS EXEMPLE"
    assert est.trade_name == "Les Ets"
    assert est.naf_code == "62.01Z"
    assert est.postal_code == "75002"
    assert est.city == "PARIS"
    assert est.address == "24 RUE DE LA PAIX"
    assert est.is_headquarters is True


def test_parse_closed_establishment():
    payload = {
        **SAMPLE_ETABLISSEMENT,
        "periodesEtablissement": [
            {
                "etatAdministratifEtablissement": "F",
                "activitePrincipaleEtablissement": "62.01Z",
                "dateFin": "2024-01-31",
            }
        ],
    }
    est = parse_establishment(payload)
    assert est.active is False
    assert est.closure_date.isoformat() == "2024-01-31"


def test_missing_optional_fields():
    payload = {"siret": "73282932000074", "uniteLegale": {}, "periodesEtablissement": []}
    est = parse_establishment(payload)
    assert est.siren == "732829320"
    assert est.legal_name is None
    assert est.address is None
    assert est.active is False
