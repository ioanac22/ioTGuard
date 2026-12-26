"""Fereastra principală: planul clădirii, panoul lateral și jurnalul."""

from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QTextEdit, QVBoxLayout, QWidget

from iotguard.atacator import Atacator
from iotguard.configurare import incarca_chei, incarca_dispozitive
from iotguard.dispozitiv import Dispozitiv
from iotguard.emitator import Emitator
from iotguard.gui.panou import Panou
from iotguard.gui.plan import PlanCladire
from iotguard.jurnal import Jurnal
from iotguard.gui.stil import (
    CALD, HARTIE, LINIE, MOTIVE, NUME_SCURT, ROSU, STARI, VERDE,
)
from iotguard.serviciu_mqtt import ServiciuDispozitive
from iotguard.tokenuri import DURATA_S


class Punte(QObject):
    """Mută evenimentele din firul MQTT în firul interfeței (Qt cere asta)."""
    raport = Signal(dict)


class Fereastra(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IoTGuard")
        self.resize(1400, 860)

        # Cele trei roluri, fiecare cu propria conexiune la broker
        chei = incarca_chei()
        self.db = Jurnal()
        self.dispozitive = [Dispozitiv(d, chei[d["id"]]) for d in incarca_dispozitive()]
        self.punte = Punte()
        self.punte.raport.connect(self._la_raport)
        self.serviciu = ServiciuDispozitive(
            self.dispozitive, la_eveniment=lambda d, r: self.punte.raport.emit(r))
        self.serviciu.porneste()
        self.emitator = Emitator(chei)
        self.atacator = Atacator()

        self.plan = PlanCladire(self.dispozitive)
        self.panou = Panou(self.dispozitive, self.atacator)
        self.jurnal = QTextEdit(readOnly=True, objectName="jurnal")
        self.jurnal.setFixedHeight(170)

        self.plan.dispozitiv_ales.connect(self.panou.alege)
        self.panou.comanda_legitima.connect(self._comanda_legitima)
        self.panou.atac.connect(self._atac)
        self.panou.verificare_jurnal.connect(self._verifica_jurnal)
        self.panou.alege(self.plan.ales)

        stanga = QVBoxLayout()
        stanga.setContentsMargins(0, 0, 0, 0)
        stanga.setSpacing(0)
        stanga.addWidget(self.plan, 1)
        stanga.addWidget(self.jurnal)
        strat = QHBoxLayout()
        strat.setContentsMargins(0, 0, 0, 0)
        strat.setSpacing(0)
        strat.addLayout(stanga, 1)
        strat.addWidget(self.panou)
        radacina = QWidget(objectName="radacina")
        radacina.setLayout(strat)
        self.setCentralWidget(radacina)

        self._scrie(LINIE, "Sistem", "Dispozitivele ascultă. Atacatorul ascultă și el.")
        self._verifica_jurnal()

    # --- Acțiuni ---

    def _comanda_legitima(self, id_, actiune):
        self.emitator.trimite(id_, actiune)
        self.plan.trimite_pachet(id_, ostil=False)
        self.db.scrie("server", id_, "comanda", actiune)
        self._scrie(HARTIE, "Server", f"trimite „{actiune}” către {self._nume(id_)}, semnat")

    def _atac(self, tip, tinta):
        a = self.atacator
        actiune = next(iter(self._dispozitiv(tinta).actiuni))
        if tip == "intarziata":
            capturat = a.ultimul_capturat(tinta)
            if capturat is None:
                return self._nimic_interceptat(tinta)
            QTimer.singleShot((DURATA_S + 1) * 1000,
                              lambda: self._reluare_intarziata(tinta, capturat[0]))
            return self._scrie(ROSU, "Atacator", f"a copiat comanda pentru {self._nume(tinta)} "
                                                 f"și o retrimite peste {DURATA_S + 1} s")
        if tip == "reluare":
            ok = a.reluare(tinta)
            text = f"reia ultima comandă interceptată pentru {self._nume(tinta)}"
        elif tip == "modificare":
            sursa = self._ultima_sursa(alta_decat=tinta)
            ok = sursa and a.modificare(sursa, tinta, actiune)
            text = (f"ia comanda pentru {self._nume(sursa)} și o trimite la "
                    f"{self._nume(tinta)} ca „{actiune}”") if sursa else ""
        elif tip == "cheie":
            ok = a.cheie_gresita(tinta, actiune)
            text = f"trimite „{actiune}” la {self._nume(tinta)}, semnat cu o cheie inventată"
        else:
            ok = a.alg_none(tinta, actiune)
            text = f"trimite „{actiune}” la {self._nume(tinta)} fără semnătură (alg none)"
        if not ok:
            return self._nimic_interceptat(tinta)
        self.plan.trimite_pachet(tinta, ostil=True)
        self.db.scrie("atacator", tinta, "atac", tip)
        self._scrie(ROSU, "Atacator", text)

    def _reluare_intarziata(self, tinta, token):
        self.atacator.retrimite(tinta, token)
        self.plan.trimite_pachet(tinta, ostil=True)
        self.db.scrie("atacator", tinta, "atac", "intarziata")
        self._scrie(ROSU, "Atacator", f"retrimite comanda copiată pentru {self._nume(tinta)}")

    def _nimic_interceptat(self, tinta):
        self._scrie(CALD, "Atacator", f"nu are nicio comandă interceptată pentru "
                                      f"{self._nume(tinta)}. Trimite întâi una legitimă.")

    def _dispozitiv(self, id_):
        return next(d for d in self.dispozitive if d.id == id_)

    def _nume(self, id_):
        return NUME_SCURT.get(id_, id_)

    def _ultima_sursa(self, alta_decat):
        """Cea mai recentă comandă interceptată, de preferat pentru alt dispozitiv."""
        capturate = dict(self.atacator.capturate)
        alte = {k: v for k, v in capturate.items() if k != alta_decat} or capturate
        return max(alte, key=lambda k: alte[k][1]) if alte else None

    # --- Răspunsurile dispozitivelor ---

    def _la_raport(self, raport):
        self.plan.primeste_raport(raport)
        self.panou.retine_rezultat(raport)
        nume, rez = self._nume(raport["dispozitiv"]), raport["rezultat"]
        self.db.scrie(raport["dispozitiv"], raport["dispozitiv"], rez,
                      raport["actiune"], raport["motiv"])
        stare = STARI.get(raport["stare"], raport["stare"])
        if rez == "acceptat":
            self._scrie(VERDE, nume, f"a acceptat „{raport['actiune']}”, acum e {stare}")
        elif rez == "respins":
            self._scrie(ROSU, nume, f"a respins comanda: {MOTIVE.get(raport['motiv'], raport['motiv'])}")
        else:
            self._scrie(LINIE, nume, f"a revenit singură: {stare}")

    def _verifica_jurnal(self):
        total, stricat = self.db.verifica_integritatea()
        if stricat is None:
            self._scrie(VERDE, "Jurnal", f"{total} evenimente salvate, lanțul de hash-uri e intact")
        else:
            self._scrie(ROSU, "Jurnal", f"modificat! Lanțul se rupe la evenimentul #{stricat} "
                                        f"din {total}")

    def _scrie(self, culoare, cine, text):
        ora = datetime.now().strftime("%H:%M:%S")
        sigur = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
        self.jurnal.append(
            f'<span style="color:{LINIE}">{ora}</span>&nbsp;&nbsp;&nbsp;'
            f'<b style="color:{culoare}">{sigur(cine)}</b>&nbsp; '
            f'<span style="color:{HARTIE}">{sigur(text)}</span>')

    def closeEvent(self, eveniment):
        for x in (self.serviciu, self.emitator, self.atacator):
            x.opreste()
        self.db.inchide()
        super().closeEvent(eveniment)
