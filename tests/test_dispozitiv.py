"""Testele dispozitivului simulat (fără MQTT)."""

import secrets
import time

import pytest

from iotguard.dispozitiv import ACTIUNE_NECUNOSCUTA, Dispozitiv
from iotguard.tokenuri import NONCE_FOLOSIT, semneaza

LUMINA = {"id": "lumina-birou", "nume": "Lumina", "risc": "mic",
          "stare_initiala": "stins",
          "actiuni": {"aprinde": "aprins", "stinge": "stins"}}
USA = {"id": "usa-server", "nume": "Ușa", "risc": "ridicat",
       "stare_initiala": "inchis", "actiuni": {"deschide": "deschis"},
       "revine_dupa_s": 0.2}


@pytest.fixture
def cheie():
    return secrets.token_bytes(32)


def test_comanda_valida_schimba_starea(cheie):
    lumina = Dispozitiv(LUMINA, cheie)
    rez = lumina.proceseaza(semneaza(cheie, "lumina-birou", "aprinde"))
    assert rez.acceptat and lumina.stare == "aprins"


def test_reluarea_nu_schimba_starea(cheie):
    lumina = Dispozitiv(LUMINA, cheie)
    aprinde = semneaza(cheie, "lumina-birou", "aprinde")
    lumina.proceseaza(aprinde)
    lumina.proceseaza(semneaza(cheie, "lumina-birou", "stinge"))
    rez = lumina.proceseaza(aprinde)          # atacatorul reia comanda veche
    assert not rez.acceptat and rez.motiv == NONCE_FOLOSIT
    assert lumina.stare == "stins"


def test_actiune_necunoscuta_respinsa(cheie):
    lumina = Dispozitiv(LUMINA, cheie)
    rez = lumina.proceseaza(semneaza(cheie, "lumina-birou", "explodeaza"))
    assert rez.motiv == ACTIUNE_NECUNOSCUTA and lumina.stare == "stins"


def test_usa_se_reincuie_singura(cheie):
    revenit = []
    usa = Dispozitiv(USA, cheie, la_revenire=revenit.append)
    usa.proceseaza(semneaza(cheie, "usa-server", "deschide"))
    assert usa.stare == "deschis"
    time.sleep(0.4)
    assert usa.stare == "inchis" and revenit == [usa]
