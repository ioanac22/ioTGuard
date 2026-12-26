"""Panoul lateral: dispozitivul ales, comenzile legitime și atacurile asupra lui."""

import time

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from iotguard.gui.stil import (
    CULOARE_RISC, LINIE, MOTIVE, NUME_SCURT, ROSU, STARI, VERDE,
)
from iotguard.tokenuri import DURATA_S

ATACURI = [
    ("reluare", "Reia ultima comandă interceptată",
     "Retrimite exact comanda copiată din rețea pentru acest dispozitiv."),
    ("modificare", "Redirecționează o comandă interceptată",
     "Ia o comandă copiată pentru alt dispozitiv și îi schimbă destinatarul și acțiunea."),
    ("cheie", "Semnează cu o cheie inventată",
     "Atacatorul nu are cheia dispozitivului, așa că semnează cu una a lui."),
    ("none", "Trimite un token fără semnătură",
     "Antetul declară alg = none, adică „nu am nevoie de semnătură”."),
    ("intarziata", f"Reia comanda după {DURATA_S + 1} s",
     "Copiază comanda acum și o retrimite după ce a expirat."),
]


class Panou(QWidget):
    comanda_legitima = Signal(str, str)     # (id_dispozitiv, actiune)
    atac = Signal(str, str)                 # (tip_atac, id_dispozitiv)
    verificare_jurnal = Signal()

    def __init__(self, dispozitive, atacator):
        super().__init__()
        self.setObjectName("panou")
        self.setFixedWidth(370)
        self.dupa_id = {d.id: d for d in dispozitive}
        self.atacator = atacator
        self.ales = None
        self.ultimul_rezultat = {}

        marca = QLabel("IoTGuard", objectName="marca")
        descriere = QLabel(f"Dispozitivele acceptă doar comenzi semnate, valabile "
                           f"{DURATA_S} secunde și folosite o singură dată. "
                           "Alege un dispozitiv pe plan.", objectName="discret")
        descriere.setWordWrap(True)

        self.nume = QLabel(objectName="nume")
        self.risc = QLabel()
        self.stare = QLabel()
        self.rezultat = QLabel()
        self.rezultat.setWordWrap(True)

        self.butoane_legitime = QVBoxLayout()
        self.butoane_legitime.setSpacing(6)

        self.interceptate = QLabel(objectName="discret")
        self.interceptate.setWordWrap(True)

        strat = QVBoxLayout(self)
        strat.setContentsMargins(26, 24, 26, 24)
        strat.setSpacing(6)
        strat.addWidget(marca)
        strat.addWidget(descriere)
        strat.addSpacing(18)
        strat.addWidget(self.nume)
        strat.addWidget(self.risc)
        strat.addWidget(self.stare)
        strat.addWidget(self.rezultat)
        strat.addWidget(QLabel("Comandă legitimă, de la server", objectName="sectiune"))
        strat.addLayout(self.butoane_legitime)
        strat.addWidget(QLabel("Atacuri asupra acestui dispozitiv", objectName="sectiune"))
        for tip, text, explicatie in ATACURI:
            b = QPushButton(text, objectName="atac")
            b.setToolTip(explicatie)
            b.clicked.connect(lambda _=False, t=tip: self.atac.emit(t, self.ales))
            strat.addWidget(b)
        strat.addSpacing(8)
        strat.addWidget(self.interceptate)
        strat.addStretch()
        verifica = QPushButton("Verifică integritatea jurnalului")
        verifica.setToolTip("Recalculează lanțul de hash-uri din baza de date.")
        verifica.clicked.connect(self.verificare_jurnal.emit)
        strat.addWidget(verifica)

        self._ceas = QTimer(self, interval=500)
        self._ceas.timeout.connect(self._actualizeaza_interceptate)
        self._ceas.start()

    def alege(self, id_dispozitiv):
        self.ales = id_dispozitiv
        d = self.dupa_id[id_dispozitiv]
        self.nume.setText(NUME_SCURT[d.id])
        c = CULOARE_RISC[d.risc]
        self.risc.setText(f'<span style="color:{c}">■</span>&nbsp; Risc {d.risc}')
        while self.butoane_legitime.count():
            self.butoane_legitime.takeAt(0).widget().deleteLater()
        for actiune in d.actiuni:
            b = QPushButton(actiune.capitalize())
            b.clicked.connect(lambda _=False, a=actiune: self.comanda_legitima.emit(self.ales, a))
            self.butoane_legitime.addWidget(b)
        self.actualizeaza()
        self._actualizeaza_interceptate()

    def retine_rezultat(self, raport):
        if raport["rezultat"] != "revenire":
            self.ultimul_rezultat[raport["dispozitiv"]] = raport
        self.actualizeaza()

    def actualizeaza(self):
        d = self.dupa_id[self.ales]
        self.stare.setText(f"Acum: {STARI.get(d.stare, d.stare)}")
        r = self.ultimul_rezultat.get(d.id)
        if r is None:
            self.rezultat.setText("")
        elif r["rezultat"] == "acceptat":
            self.rezultat.setText(f'<span style="color:{VERDE}">Ultima comandă: '
                                  f'acceptată ({r["actiune"]})</span>')
        else:
            motiv = MOTIVE.get(r["motiv"], r["motiv"])
            self.rezultat.setText(f'<span style="color:{ROSU}">Ultima comandă: '
                                  f'respinsă, {motiv}</span>')

    def _actualizeaza_interceptate(self):
        capturate = dict(self.atacator.capturate)
        if not capturate:
            self.interceptate.setText("Atacatorul nu a interceptat încă nimic. "
                                      "Trimite întâi o comandă legitimă.")
            return
        acum = time.time()
        randuri = ["Atacatorul a copiat din rețea:"]
        for id_, (_, moment) in sorted(capturate.items(), key=lambda x: -x[1][1]):
            varsta = acum - moment
            stare = "încă valabilă" if varsta < DURATA_S else "expirată"
            randuri.append(f"{NUME_SCURT[id_]}, acum {varsta:.0f} s, {stare}")
        self.interceptate.setText("<br>".join(randuri))
        self.interceptate.setStyleSheet(f"color: {LINIE};")
