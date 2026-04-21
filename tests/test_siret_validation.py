"""Tests du validateur SIRET/SIREN."""

from app.services.siret import (
    inspect,
    is_valid_siren,
    is_valid_siret,
    normalize,
)

# SIREN/SIRET de test vérifiés manuellement par Luhn.
SIREN_OK_1 = "732829320"   # Pathé (historique)
SIREN_OK_2 = "855200507"   # Michelin
SIRET_OK_1 = "73282932000074"


class TestNormalize:
    def test_strips_spaces_and_dashes(self):
        assert normalize("732 829 320 00074") == "73282932000074"
        assert normalize("732-829-320") == "732829320"

    def test_empty_input(self):
        assert normalize("") == ""
        assert normalize(None) == ""  # type: ignore[arg-type]


class TestSiren:
    def test_valid(self):
        assert is_valid_siren(SIREN_OK_1) is True
        assert is_valid_siren(SIREN_OK_2) is True

    def test_accepts_formatted_input(self):
        assert is_valid_siren("732 829 320") is True

    def test_wrong_length(self):
        assert is_valid_siren("12345678") is False
        assert is_valid_siren("1234567890") is False

    def test_bad_checksum(self):
        # Dernier chiffre modifié
        assert is_valid_siren("732829321") is False

    def test_non_numeric(self):
        assert is_valid_siren("ABCDEFGHI") is False


class TestSiret:
    def test_valid(self):
        assert is_valid_siret(SIRET_OK_1) is True

    def test_bad_checksum(self):
        assert is_valid_siret("73282932000075") is False

    def test_wrong_length(self):
        assert is_valid_siret(SIREN_OK_1) is False

    def test_with_spaces(self):
        assert is_valid_siret("732 829 320 000 74") is True

    def test_la_poste_uses_sum_rule(self):
        """La Poste ne suit pas Luhn : la somme des chiffres doit être un multiple de 5."""
        # 3+5+6+0+0+0+0+0+0+0+0+0+0+6 = 20 -> multiple de 5 -> valide
        assert is_valid_siret("35600000000006") is True
        # 3+5+6+0+0+0+0+0+0+0+0+0+4+8 = 26 -> non multiple de 5 -> invalide
        assert is_valid_siret("35600000000048") is False


class TestInspect:
    def test_recognizes_siret(self):
        check = inspect(SIRET_OK_1)
        assert check.is_siret is True
        assert check.is_siren is False
        assert check.siren == SIRET_OK_1[:9]
        assert check.nic == SIRET_OK_1[9:]
        assert check.valid_checksum is True
        assert check.ok is True

    def test_recognizes_siren(self):
        check = inspect(SIREN_OK_1)
        assert check.is_siren is True
        assert check.is_siret is False
        assert check.siren == SIREN_OK_1
        assert check.nic is None
        assert check.ok is True

    def test_garbage_input(self):
        check = inspect("not a siret")
        assert check.is_siret is False
        assert check.is_siren is False
        assert check.valid_checksum is False
        assert check.ok is False

    def test_invalid_checksum_siret(self):
        check = inspect("73282932000075")
        assert check.is_siret is True
        assert check.valid_checksum is False
        assert check.ok is False
