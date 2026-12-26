"""Jurnalul evenimentelor în SQLite, cu lanț de hash-uri pentru integritate.

Fiecare rând păstrează hash-ul SHA-256 al rândului anterior plus al
conținutului propriu. Dacă cineva modifică sau șterge un rând din mijloc,
lanțul se rupe și verificarea arată exact unde.
"""

import hashlib
import json
import os
import sqlite3
import threading
import time

from iotguard.configurare import RADACINA

CALE_IMPLICITA = RADACINA / "jurnal.db"
HASH_INITIAL = "0" * 64

SCHEMA = """
CREATE TABLE IF NOT EXISTS evenimente (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    moment      REAL NOT NULL,
    actor       TEXT NOT NULL,      -- server, atacator sau id-ul dispozitivului
    dispozitiv  TEXT NOT NULL,
    tip         TEXT NOT NULL,      -- comanda, atac, acceptat, respins, revenire
    detalii     TEXT,               -- acțiunea sau tipul atacului
    motiv       TEXT,               -- motivul respingerii
    hash        TEXT NOT NULL
)
"""
CAMPURI = ("moment", "actor", "dispozitiv", "tip", "detalii", "motiv")


def calculeaza_hash(hash_anterior, rand):
    continut = json.dumps([hash_anterior] + [rand[c] for c in CAMPURI], ensure_ascii=False)
    return hashlib.sha256(continut.encode("utf-8")).hexdigest()


class Jurnal:
    def __init__(self, cale=CALE_IMPLICITA):
        nou = not os.path.exists(cale)
        self._db = sqlite3.connect(cale, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute(SCHEMA)
        self._db.commit()
        if nou:
            os.chmod(cale, 0o600)            # doar proprietarul îl citește
        self._lacat = threading.Lock()

    def scrie(self, actor, dispozitiv, tip, detalii=None, motiv=None):
        with self._lacat:
            ultimul = self._db.execute(
                "SELECT hash FROM evenimente ORDER BY id DESC LIMIT 1").fetchone()
            rand = {"moment": round(time.time(), 3), "actor": actor,
                    "dispozitiv": dispozitiv, "tip": tip,
                    "detalii": detalii, "motiv": motiv}
            rand["hash"] = calculeaza_hash(ultimul["hash"] if ultimul else HASH_INITIAL, rand)
            self._db.execute(
                "INSERT INTO evenimente (moment, actor, dispozitiv, tip, detalii, motiv, hash) "
                "VALUES (:moment, :actor, :dispozitiv, :tip, :detalii, :motiv, :hash)", rand)
            self._db.commit()

    def verifica_integritatea(self):
        """Întoarce (numar_randuri, id_primul_rand_stricat sau None)."""
        with self._lacat:
            randuri = self._db.execute("SELECT * FROM evenimente ORDER BY id").fetchall()
        anterior = HASH_INITIAL
        for r in randuri:
            if calculeaza_hash(anterior, r) != r["hash"]:
                return len(randuri), r["id"]
            anterior = r["hash"]
        return len(randuri), None

    def statistici(self):
        """Câte comenzi, atacuri, acceptări și respingeri (pe motive) există."""
        with self._lacat:
            pe_tip = dict(self._db.execute(
                "SELECT tip, COUNT(*) FROM evenimente GROUP BY tip").fetchall())
            pe_motiv = dict(self._db.execute(
                "SELECT motiv, COUNT(*) FROM evenimente WHERE tip = 'respins' "
                "GROUP BY motiv ORDER BY COUNT(*) DESC").fetchall())
        return pe_tip, pe_motiv

    def inchide(self):
        with self._lacat:
            self._db.close()
