"""Validation algorithmique SIREN / SIRET.

La règle officielle (INSEE) :

- Un SIREN fait 9 chiffres et doit satisfaire la formule de Luhn.
- Un SIRET fait 14 chiffres (SIREN + NIC sur 5 chiffres) et doit satisfaire
  la formule de Luhn.
- Exception historique : La Poste (SIREN 356000000). Les SIRET commençant
  par ce SIREN ne satisfont pas Luhn. À la place, la somme des chiffres
  du SIRET doit être un multiple de 5.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

LA_POSTE_SIREN = "356000000"

_DIGITS_ONLY = re.compile(r"\D+")


def normalize(value: str) -> str:
    """Retire espaces, tirets et tout caractère non numérique."""
    return _DIGITS_ONLY.sub("", value or "")


def _luhn_ok(number: str) -> bool:
    total = 0
    # La formule de Luhn double un chiffre sur deux en partant de la droite.
    for i, ch in enumerate(reversed(number)):
        d = ord(ch) - 48
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def is_valid_siren(value: str) -> bool:
    n = normalize(value)
    if len(n) != 9 or not n.isdigit():
        return False
    return _luhn_ok(n)


def is_valid_siret(value: str) -> bool:
    n = normalize(value)
    if len(n) != 14 or not n.isdigit():
        return False
    if n.startswith(LA_POSTE_SIREN):
        return sum(ord(c) - 48 for c in n) % 5 == 0
    return _luhn_ok(n)


@dataclass(frozen=True)
class SiretCheck:
    input: str
    normalized: str
    is_siret: bool
    is_siren: bool
    valid_checksum: bool
    siren: str | None
    nic: str | None

    @property
    def ok(self) -> bool:
        return self.valid_checksum and (self.is_siret or self.is_siren)


def inspect(value: str) -> SiretCheck:
    """Analyse structurelle d'une valeur saisie (avant lookup INSEE)."""
    n = normalize(value)
    is_siren_len = len(n) == 9
    is_siret_len = len(n) == 14
    valid = False
    siren: str | None = None
    nic: str | None = None

    if is_siret_len and n.isdigit():
        valid = is_valid_siret(n)
        siren = n[:9]
        nic = n[9:]
    elif is_siren_len and n.isdigit():
        valid = is_valid_siren(n)
        siren = n

    return SiretCheck(
        input=value,
        normalized=n,
        is_siret=is_siret_len,
        is_siren=is_siren_len,
        valid_checksum=valid,
        siren=siren,
        nic=nic,
    )
