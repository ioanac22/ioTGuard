"""Jurnalul păstrează evenimentele și detectează modificarea lor."""

import sqlite3

import pytest

from iotguard.jurnal import Jurnal


@pytest.fixture
def cale(tmp_path):
    return tmp_path / "jurnal.db"


def umple(jurnal):
    jurnal.scrie("server", "usa-server", "comanda", "deschide")
    jurnal.scrie("usa-server", "usa-server", "acceptat", "deschide")
    jurnal.scrie("atacator", "usa-server", "atac", "reluare")
    jurnal.scrie("usa-server", "usa-server", "respins", motiv="nonce_folosit")


def test_jurnal_intact(cale):
    j = Jurnal(cale)
    umple(j)
    assert j.verifica_integritatea() == (4, None)


def test_modificarea_unui_rand_e_detectata(cale):
    j = Jurnal(cale)
    umple(j)
    # Cineva „șterge urmele”: transformă respingerea într-o acceptare.
    with sqlite3.connect(cale) as db:
        db.execute("UPDATE evenimente SET tip = 'acceptat', motiv = NULL WHERE id = 4")
    assert j.verifica_integritatea() == (4, 4)


def test_stergerea_unui_rand_din_mijloc_e_detectata(cale):
    j = Jurnal(cale)
    umple(j)
    with sqlite3.connect(cale) as db:
        db.execute("DELETE FROM evenimente WHERE id = 3")   # dispare atacul
    assert j.verifica_integritatea() == (3, 4)


def test_statistici(cale):
    j = Jurnal(cale)
    umple(j)
    pe_tip, pe_motiv = j.statistici()
    assert pe_tip["atac"] == 1 and pe_tip["respins"] == 1
    assert pe_motiv == {"nonce_folosit": 1}


def test_datele_raman_dupa_repornire(cale):
    umple(Jurnal(cale))
    assert Jurnal(cale).verifica_integritatea() == (4, None)
