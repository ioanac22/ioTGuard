"""Câte un test pentru comanda validă și pentru fiecare atac."""

import base64
import json
import secrets

import jwt
import pytest

from iotguard.nonce import RegistruNonce
from iotguard.tokenuri import (
    ALT_DESTINATAR, EXPIRAT, FORMAT_INVALID, NONCE_FOLOSIT, SEMNATURA_INVALIDA,
    TokenRespins, semneaza, verifica,
)

T0 = 1_800_000_000  # un moment fix, ca testele să nu depindă de ceas


@pytest.fixture
def cheie():
    return secrets.token_bytes(32)


@pytest.fixture
def registru():
    return RegistruNonce()


def motiv_respingere(*args, **kwargs):
    with pytest.raises(TokenRespins) as eroare:
        verifica(*args, **kwargs)
    return eroare.value.motiv


def test_comanda_valida_e_acceptata(cheie, registru):
    token = semneaza(cheie, "lumina-birou", "aprinde", acum=T0)
    continut = verifica(token, cheie, "lumina-birou", registru, acum=T0 + 1)
    assert continut["act"] == "aprinde"


def test_reluare_respinsa(cheie, registru):
    token = semneaza(cheie, "lumina-birou", "aprinde", acum=T0)
    verifica(token, cheie, "lumina-birou", registru, acum=T0 + 1)
    assert motiv_respingere(token, cheie, "lumina-birou", registru,
                            acum=T0 + 2) == NONCE_FOLOSIT


def test_continut_modificat_respins(cheie, registru):
    # Atacatorul schimbă destinatarul în „usa-server”, dar păstrează semnătura.
    token = semneaza(cheie, "lumina-birou", "aprinde", acum=T0)
    antet, continut, semnatura = token.split(".")
    date = json.loads(base64.urlsafe_b64decode(continut + "=="))
    date["aud"], date["act"] = "usa-server", "deschide"
    falsificat = base64.urlsafe_b64encode(
        json.dumps(date).encode()).rstrip(b"=").decode()
    token_modificat = f"{antet}.{falsificat}.{semnatura}"
    assert motiv_respingere(token_modificat, cheie, "usa-server", registru,
                            acum=T0 + 1) == SEMNATURA_INVALIDA


def test_cheie_gresita_respinsa(cheie, registru):
    cheie_atacator = secrets.token_bytes(32)
    token = semneaza(cheie_atacator, "lumina-birou", "aprinde", acum=T0)
    assert motiv_respingere(token, cheie, "lumina-birou", registru,
                            acum=T0 + 1) == SEMNATURA_INVALIDA


def test_algoritm_none_respins(cheie, registru):
    # Atac clasic pe JWT: token „nesemnat”, cu alg = none.
    token = jwt.encode({"aud": "lumina-birou", "act": "aprinde", "iat": T0,
                        "exp": T0 + 10, "jti": "a" * 32}, None, algorithm="none")
    assert motiv_respingere(token, cheie, "lumina-birou", registru,
                            acum=T0 + 1) == SEMNATURA_INVALIDA


def test_expirat_respins(cheie, registru):
    token = semneaza(cheie, "lumina-birou", "aprinde", acum=T0)
    assert motiv_respingere(token, cheie, "lumina-birou", registru,
                            acum=T0 + 10) == EXPIRAT


def test_alt_destinatar_respins(cheie, registru):
    token = semneaza(cheie, "lumina-birou", "aprinde", acum=T0)
    assert motiv_respingere(token, cheie, "imprimanta", registru,
                            acum=T0 + 1) == ALT_DESTINATAR


def test_format_invalid_respins(cheie, registru):
    assert motiv_respingere("nu-e-un-token", cheie, "lumina-birou", registru,
                            acum=T0) == FORMAT_INVALID


def test_token_respins_nu_consuma_nonce(cheie, registru):
    # Un token respins pentru alt motiv nu trebuie reținut în registru.
    token = semneaza(cheie, "lumina-birou", "aprinde", acum=T0)
    motiv_respingere(token, cheie, "imprimanta", registru, acum=T0 + 1)
    assert len(registru) == 0


def test_registrul_uita_nonce_urile_expirate(registru):
    assert registru.inregistreaza("x", exp=T0 + 10, acum=T0)
    assert not registru.inregistreaza("x", exp=T0 + 10, acum=T0 + 5)
    registru.inregistreaza("y", exp=T0 + 30, acum=T0 + 11)  # declanșează curățarea
    assert len(registru) == 1
