"""Dispozitivul simulat: verifică fiecare comandă și își schimbă starea.

Clasa nu știe nimic despre MQTT, ca să poată fi testată separat.
"""

import threading
from dataclasses import dataclass

from iotguard.nonce import RegistruNonce
from iotguard.tokenuri import TokenRespins, verifica

ACTIUNE_NECUNOSCUTA = "actiune_necunoscuta"


@dataclass
class Rezultat:
    acceptat: bool
    motiv: str | None     # de ce a fost respinsă comanda (None dacă e acceptată)
    actiune: str | None
    stare: str            # starea dispozitivului după procesare


class Dispozitiv:
    def __init__(self, descriere, cheie, la_revenire=None):
        self.id = descriere["id"]
        self.nume = descriere["nume"]
        self.risc = descriere["risc"]
        self.stare_initiala = descriere["stare_initiala"]
        self.actiuni = descriere["actiuni"]           # acțiune -> starea nouă
        self.revine_dupa_s = descriere.get("revine_dupa_s")
        self.stare = self.stare_initiala
        self._cheie = cheie                           # doar cheia LUI
        self._registru = RegistruNonce()
        self._la_revenire = la_revenire
        self._cronometru = None
        self._lacat = threading.Lock()

    def proceseaza(self, token, acum=None):
        try:
            continut = verifica(token, self._cheie, self.id, self._registru, acum)
        except TokenRespins as e:
            return Rezultat(False, e.motiv, None, self.stare)

        actiune = continut["act"]
        if actiune not in self.actiuni:
            return Rezultat(False, ACTIUNE_NECUNOSCUTA, actiune, self.stare)

        with self._lacat:
            self.stare = self.actiuni[actiune]
            self._programeaza_revenirea()
        return Rezultat(True, None, actiune, self.stare)

    def _programeaza_revenirea(self):
        # Ușa se reîncuie singură (fail-secure), imprimanta revine în așteptare.
        if self.revine_dupa_s is None or self.stare == self.stare_initiala:
            return
        if self._cronometru:
            self._cronometru.cancel()
        self._cronometru = threading.Timer(self.revine_dupa_s, self._revino)
        self._cronometru.daemon = True
        self._cronometru.start()

    def _revino(self):
        with self._lacat:
            self.stare = self.stare_initiala
        if self._la_revenire:
            self._la_revenire(self)
