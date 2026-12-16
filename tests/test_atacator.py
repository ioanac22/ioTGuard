"""Fiecare token construit de atacator trebuie respins de verificare."""

import secrets

import pytest

from iotguard.atacator import token_alg_none, token_cheie_gresita, token_modificat
from iotguard.nonce import RegistruNonce
from iotguard.tokenuri import SEMNATURA_INVALIDA, TokenRespins, semneaza, verifica


@pytest.fixture
def cheie_usa():
    return secrets.token_bytes(32)


def motiv(token, cheie, destinatar):
    with pytest.raises(TokenRespins) as e:
        verifica(token, cheie, destinatar, RegistruNonce())
    return e.value.motiv


def test_modificare(cheie_usa):
    # Atacatorul a interceptat o comandă pentru lumină (semnată cu cheia luminii).
    cheie_lumina = secrets.token_bytes(32)
    interceptat = semneaza(cheie_lumina, "lumina-birou", "aprinde")
    falsificat = token_modificat(interceptat, "usa-server", "deschide")
    assert motiv(falsificat, cheie_usa, "usa-server") == SEMNATURA_INVALIDA


def test_modificare_chiar_cu_aceeasi_cheie(cheie_usa):
    # Chiar dacă tokenul original era pentru același dispozitiv, orice
    # schimbare a conținutului strică semnătura.
    interceptat = semneaza(cheie_usa, "usa-server", "inchide")
    falsificat = token_modificat(interceptat, "usa-server", "deschide")
    assert motiv(falsificat, cheie_usa, "usa-server") == SEMNATURA_INVALIDA


def test_cheie_gresita(cheie_usa):
    assert motiv(token_cheie_gresita("usa-server", "deschide"),
                 cheie_usa, "usa-server") == SEMNATURA_INVALIDA


def test_alg_none(cheie_usa):
    assert motiv(token_alg_none("usa-server", "deschide"),
                 cheie_usa, "usa-server") == SEMNATURA_INVALIDA
