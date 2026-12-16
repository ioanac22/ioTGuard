"""Planul clădirii: încăperile, dispozitivele și comenzile care circulă prin rețea.

Desenul folosește un sistem de coordonate fix (1000 x 620), scalat la mărimea
ferestrei. Fiecare comandă trimisă e un „pachet” care merge pe cablu de la
server sau de la atacator până la dispozitiv; rezultatul apare când ajunge.
"""

import math
import time
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QFont, QPainter, QPen, QRadialGradient, QTransform
from PySide6.QtWidgets import QWidget

from iotguard.gui.stil import (
    CALD, CERNEALA, HARTIE, LINIE, MOTIVE, NUME_SCURT, PLANSA, ROSU, STARI,
    STARI_ACTIVE, TEXT, TITLU, VERDE, culoare, font,
)

LATIME, INALTIME = 1000, 620
CORIDOR_Y = 400                       # pe aici trec cablurile, prin hol
SERVER = QPointF(500, 520)
ATACATOR = QPointF(860, 520)

# Unde se află fiecare dispozitiv pe plan și unde îi scriem numele
POZITII = {
    "lumina-birou": (QPointF(220, 190), QPointF(220, 228)),
    "climatizare-birou": (QPointF(220, 41), QPointF(220, 76)),
    "imprimanta": (QPointF(560, 168), QPointF(560, 222)),
    "usa-server": (QPointF(820, 300), QPointF(820, 350)),
}
# Unde apare eticheta cu rezultatul, față de dispozitiv (să nu acopere alte texte)
DEPLASARE_EFECT = {
    "lumina-birou": QPointF(0, 92), "climatizare-birou": QPointF(130, 0),
    "imprimanta": QPointF(0, -82), "usa-server": QPointF(0, -82),
}
BIROU = QRectF(20, 20, 400, 300)
BALAMA_USA, LATIME_USA = QPointF(790, 320), 60

PERETI = [
    ((20, 20), (980, 20)), ((20, 20), (20, 600)), ((980, 20), (980, 600)),
    ((20, 600), (100, 600)), ((180, 600), (980, 600)),            # intrarea
    ((20, 320), (120, 320)), ((180, 320), (470, 320)),            # ușa biroului
    ((650, 320), (790, 320)), ((850, 320), (980, 320)),           # ușa serverului
    ((420, 20), (420, 320)), ((700, 20), (700, 320)),
]
INCAPERI = [("Birou privat", 36, 52), ("Zona de imprimare", 436, 52),
            ("Camera serverului", 716, 52), ("Hol", 36, 352)]


@dataclass
class Pachet:
    id_dispozitiv: str
    ostil: bool
    traseu: list
    start: float = field(default_factory=time.monotonic)
    durata: float = 0.7
    raport: dict | None = None


@dataclass
class Efect:
    pozitie: QPointF
    deplasare: QPointF
    acceptat: bool
    text: str
    start: float = field(default_factory=time.monotonic)
    durata: float = 2.8


class PlanCladire(QWidget):
    dispozitiv_ales = Signal(str)

    def __init__(self, dispozitive):
        super().__init__()
        self.setMinimumSize(640, 400)
        self.setMouseTracking(True)
        self.stari = {d.id: d.stare for d in dispozitive}
        self.ales = dispozitive[0].id
        self.pachete, self.efecte = [], []
        self.unghi_usa = 0.0
        self._transformare = QTransform()
        self._ceas = QTimer(self, interval=16)
        self._ceas.timeout.connect(self._pas)
        self._ceas.start()

    # --- Ce primește planul de la fereastră ---

    def alege(self, id_dispozitiv):
        self.ales = id_dispozitiv
        self.update()

    def trimite_pachet(self, id_dispozitiv, ostil):
        tinta, _ = POZITII[id_dispozitiv]
        tinta = BALAMA_USA + QPointF(30, 0) if id_dispozitiv == "usa-server" else tinta
        start = ATACATOR if ostil else SERVER
        traseu = [QPointF(start.x(), start.y() - 30), QPointF(start.x(), CORIDOR_Y),
                  QPointF(tinta.x(), CORIDOR_Y), tinta]
        self.pachete.append(Pachet(id_dispozitiv, ostil, traseu))

    def primeste_raport(self, raport):
        """Rezultatul apare când pachetul ajunge; revenirile apar imediat."""
        if raport["rezultat"] != "revenire":
            for p in self.pachete:
                if p.id_dispozitiv == raport["dispozitiv"] and p.raport is None:
                    p.raport = raport
                    return
        self._aplica(raport)

    def _aplica(self, raport):
        self.stari[raport["dispozitiv"]] = raport["stare"]
        if raport["rezultat"] == "revenire":
            return
        acceptat = raport["rezultat"] == "acceptat"
        text = "acceptat" if acceptat else MOTIVE.get(raport["motiv"], raport["motiv"])
        id_ = raport["dispozitiv"]
        self.efecte.append(Efect(POZITII[id_][0], DEPLASARE_EFECT[id_], acceptat, text))

    # --- Animația ---

    def _pas(self):
        acum = time.monotonic()
        for p in list(self.pachete):
            if acum - p.start >= p.durata:
                self.pachete.remove(p)
                if p.raport:
                    self._aplica(p.raport)
        self.efecte = [e for e in self.efecte if acum - e.start < e.durata]
        tinta_usa = 90.0 if self.stari.get("usa-server") == "deschis" else 0.0
        self.unghi_usa += (tinta_usa - self.unghi_usa) * 0.15
        if self.pachete or self.efecte or abs(tinta_usa - self.unghi_usa) > 0.3:
            self.update()

    # --- Mouse: clic pe un dispozitiv îl alege ---

    def _dispozitiv_la(self, punct_ecran):
        inversa, _ = self._transformare.inverted()
        p = inversa.map(QPointF(punct_ecran))
        for id_, (poz, _) in POZITII.items():
            if math.hypot(p.x() - poz.x(), p.y() - poz.y()) < 42:
                return id_
        return None

    def mouseMoveEvent(self, ev):
        sub = self._dispozitiv_la(ev.position())
        self.setCursor(Qt.PointingHandCursor if sub else Qt.ArrowCursor)

    def mousePressEvent(self, ev):
        id_ = self._dispozitiv_la(ev.position())
        if id_:
            self.alege(id_)
            self.dispozitiv_ales.emit(id_)

    # --- Desenul ---

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), culoare(PLANSA))
        scara = min(self.width() / LATIME, self.height() / INALTIME)
        t = QTransform()
        t.translate((self.width() - LATIME * scara) / 2, (self.height() - INALTIME * scara) / 2)
        t.scale(scara, scara)
        self._transformare = t
        p.setTransform(t)

        self._grila(p)
        self._lumina_aprinsa(p)
        self._cabluri(p)
        self._pereti(p)
        self._usa_birou(p)
        self._rafturi_server(p)
        self._noduri(p)
        self._lumina(p)
        self._climatizare(p)
        self._imprimanta(p)
        self._usa_server(p)
        self._etichete(p)
        self._selectie(p)
        self._pachete(p)
        self._efecte(p)

    def _grila(self, p):
        p.setPen(QPen(culoare(LINIE, 14), 1))
        for x in range(0, LATIME + 1, 20):
            p.drawLine(x, 0, x, INALTIME)
        for y in range(0, INALTIME + 1, 20):
            p.drawLine(0, y, LATIME, y)

    def _pereti(self, p):
        p.setPen(QPen(culoare(LINIE), 6, Qt.SolidLine, Qt.SquareCap))
        for (x1, y1), (x2, y2) in PERETI:
            p.drawLine(x1, y1, x2, y2)
        p.setFont(font(TITLU, 20, QFont.Weight(500)))
        p.setPen(culoare(LINIE, 200))
        for nume, x, y in INCAPERI:
            p.drawText(QPointF(x, y), nume)
        p.setFont(font(TEXT, 13))
        p.drawText(QPointF(112, 590), "Intrare")

    def _usa_birou(self, p):
        p.setPen(QPen(culoare(LINIE, 200), 2))
        p.drawLine(QPointF(120, 320), QPointF(120, 260))
        p.setPen(QPen(culoare(LINIE, 90), 1, Qt.DashLine))
        p.drawArc(QRectF(60, 260, 120, 120), 0, 90 * 16)

    def _cabluri(self, p):
        p.setPen(QPen(culoare(LINIE, 60), 1.5, Qt.DotLine))
        for id_, (poz, _) in POZITII.items():
            tinta = BALAMA_USA + QPointF(30, 0) if id_ == "usa-server" else poz
            p.drawLine(QPointF(tinta.x(), CORIDOR_Y), tinta)
        p.drawLine(QPointF(220, CORIDOR_Y), QPointF(860, CORIDOR_Y))
        p.drawLine(QPointF(SERVER.x(), CORIDOR_Y), QPointF(SERVER.x(), SERVER.y() - 30))
        p.setPen(QPen(culoare(ROSU, 110), 1.5, Qt.DashLine))
        p.drawLine(QPointF(ATACATOR.x(), CORIDOR_Y), QPointF(ATACATOR.x(), ATACATOR.y() - 30))

    def _rafturi_server(self, p):
        for x in (735, 805, 875):
            p.setPen(QPen(culoare(LINIE, 150), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(x, 100, 50, 110))
            for y in range(112, 205, 14):
                p.drawLine(QPointF(x + 6, y), QPointF(x + 36, y))
                p.setPen(Qt.NoPen)
                p.setBrush(culoare(VERDE, 170))
                p.drawEllipse(QPointF(x + 43, y), 2, 2)
                p.setPen(QPen(culoare(LINIE, 150), 1.5))
                p.setBrush(Qt.NoBrush)

    def _noduri(self, p):
        server = QRectF(SERVER.x() - 80, SERVER.y() - 30, 160, 60)
        p.setPen(QPen(culoare(HARTIE), 2))
        p.setBrush(culoare(CERNEALA))
        p.drawRect(server)
        p.setFont(font(TITLU, 20, QFont.Weight(600)))
        p.drawText(server.adjusted(0, 6, 0, -26), Qt.AlignCenter, "Server")
        p.setFont(font(TEXT, 13))
        p.setPen(culoare(LINIE))
        p.drawText(server.adjusted(0, 30, 0, -6), Qt.AlignCenter, "deține cheile")

        atacator = QRectF(ATACATOR.x() - 85, ATACATOR.y() - 30, 170, 60)
        p.setPen(QPen(culoare(ROSU), 2, Qt.DashLine))
        p.setBrush(culoare(CERNEALA))
        p.drawRect(atacator)
        p.setFont(font(TITLU, 20, QFont.Weight(600)))
        p.setPen(culoare(ROSU))
        p.drawText(atacator.adjusted(0, 6, 0, -26), Qt.AlignCenter, "Atacator")
        p.setFont(font(TEXT, 13))
        p.setPen(culoare("#FFD3D6"))
        p.drawText(atacator.adjusted(0, 30, 0, -6), Qt.AlignCenter, "ascultă rețeaua, fără chei")

    def _lumina_aprinsa(self, p):
        if self.stari.get("lumina-birou") not in STARI_ACTIVE:
            return
        centru = POZITII["lumina-birou"][0]
        g = QRadialGradient(centru, 210)
        g.setColorAt(0, culoare(CALD, 95))
        g.setColorAt(1, culoare(CALD, 0))
        p.fillRect(BIROU, QBrush(g))

    def _lumina(self, p):
        c = POZITII["lumina-birou"][0]
        activ = self.stari.get("lumina-birou") in STARI_ACTIVE
        p.setPen(QPen(culoare(CERNEALA if activ else LINIE), 2))
        p.setBrush(culoare(CALD) if activ else culoare(PLANSA))
        p.drawEllipse(c, 16, 16)
        d = 16 / math.sqrt(2)
        p.drawLine(c + QPointF(-d, -d), c + QPointF(d, d))
        p.drawLine(c + QPointF(-d, d), c + QPointF(d, -d))

    def _climatizare(self, p):
        c = POZITII["climatizare-birou"][0]
        activ = self.stari.get("climatizare-birou") in STARI_ACTIVE
        p.setPen(QPen(culoare(CALD if activ else LINIE), 2))
        p.setBrush(culoare(PLANSA))
        p.drawRect(QRectF(c.x() - 40, c.y() - 9, 80, 18))
        for i in range(1, 5):
            x = c.x() - 40 + i * 16
            p.drawLine(QPointF(x, c.y() - 5), QPointF(x, c.y() + 5))
        if activ:
            p.setPen(QPen(culoare(CALD, 160), 1.5))
            p.setBrush(Qt.NoBrush)
            for i, dy in enumerate((16, 26, 36)):
                p.drawArc(QRectF(c.x() - 30 + i * 4, c.y() + dy - 6, 60 - i * 8, 12), 200 * 16, 140 * 16)

    def _imprimanta(self, p):
        c = POZITII["imprimanta"][0]
        activ = self.stari.get("imprimanta") in STARI_ACTIVE
        if activ:
            hartie = QRectF(c.x() - 18, c.y() - 58, 36, 40)
            p.setPen(QPen(culoare(CERNEALA), 1))
            p.setBrush(culoare(HARTIE))
            p.drawRect(hartie)
            for y in (10, 18, 26):
                p.drawLine(QPointF(hartie.x() + 6, hartie.y() + y),
                           QPointF(hartie.right() - 6, hartie.y() + y))
        p.setPen(QPen(culoare(CALD if activ else LINIE), 2))
        p.setBrush(culoare(PLANSA))
        p.drawRect(QRectF(c.x() - 20, c.y() - 26, 40, 8))
        p.drawRect(QRectF(c.x() - 32, c.y() - 18, 64, 40))
        p.drawLine(QPointF(c.x() - 20, c.y() + 10), QPointF(c.x() + 20, c.y() + 10))

    def _usa_server(self, p):
        activ = self.unghi_usa > 2
        p.setPen(QPen(culoare(LINIE, 90), 1, Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        r = LATIME_USA
        p.drawArc(QRectF(BALAMA_USA.x() - r, BALAMA_USA.y() - r, 2 * r, 2 * r), 0, 90 * 16)
        a = math.radians(self.unghi_usa)
        capat = BALAMA_USA + QPointF(r * math.cos(a), -r * math.sin(a))
        p.setPen(QPen(culoare(CALD if activ else HARTIE), 4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(BALAMA_USA, capat)

    def _etichete(self, p):
        for id_, (_, loc) in POZITII.items():
            stare = self.stari.get(id_, "")
            activ = stare in STARI_ACTIVE
            p.setFont(font(TITLU, 18, QFont.Weight(500)))
            p.setPen(culoare(HARTIE))
            p.drawText(QRectF(loc.x() - 90, loc.y() - 4, 180, 22), Qt.AlignCenter, NUME_SCURT[id_])
            p.setFont(font(TEXT, 13))
            p.setPen(culoare(CALD if activ else LINIE))
            p.drawText(QRectF(loc.x() - 90, loc.y() + 16, 180, 18), Qt.AlignCenter,
                       STARI.get(stare, stare))

    def _selectie(self, p):
        c = POZITII[self.ales][0]
        p.setPen(QPen(culoare(HARTIE), 2))
        l, b = 40, 12               # colțuri de vizor, ca pe o planșă tehnică
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            colt = c + QPointF(sx * l, sy * l)
            p.drawLine(colt, colt - QPointF(sx * b, 0))
            p.drawLine(colt, colt - QPointF(0, sy * b))

    def _pachete(self, p):
        acum = time.monotonic()
        for pk in self.pachete:
            poz = punct_pe_traseu(pk.traseu, min(1.0, (acum - pk.start) / pk.durata))
            if pk.ostil:
                p.setPen(QPen(culoare(ROSU), 2.5))
                p.setBrush(culoare(CERNEALA))
                p.drawEllipse(poz, 8, 8)
            else:
                p.setPen(QPen(culoare(CERNEALA), 2))
                p.setBrush(culoare(HARTIE))
                p.drawEllipse(poz, 7, 7)

    def _efecte(self, p):
        acum = time.monotonic()
        for e in self.efecte:
            f = (acum - e.start) / e.durata
            baza = VERDE if e.acceptat else ROSU
            if f < 0.3:                                     # undă de șoc
                u = f / 0.3
                p.setPen(QPen(culoare(baza, int(255 * (1 - u))), 3))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(e.pozitie, 18 + 50 * u, 18 + 50 * u)
            alfa = 255 if f < 0.75 else int(255 * (1 - (f - 0.75) / 0.25))
            p.setFont(font(TEXT, 14, QFont.Weight(600)))
            latime = p.fontMetrics().horizontalAdvance(e.text) + 20
            centru = e.pozitie + e.deplasare
            eticheta = QRectF(centru.x() - latime / 2, centru.y() - 13, latime, 26)
            p.setPen(QPen(culoare(baza, alfa), 1.5))
            p.setBrush(culoare(CERNEALA, int(alfa * 0.92)))
            p.drawRoundedRect(eticheta, 4, 4)
            p.setPen(culoare(baza, alfa))
            p.drawText(eticheta, Qt.AlignCenter, e.text)


def punct_pe_traseu(puncte, f):
    """Punctul aflat la fracțiunea f (0..1) din lungimea unei linii frânte."""
    segmente = list(zip(puncte, puncte[1:]))
    lungimi = [math.hypot(b.x() - a.x(), b.y() - a.y()) for a, b in segmente]
    ramas = f * sum(lungimi)
    for (a, b), l in zip(segmente, lungimi):
        if ramas <= l and l > 0:
            return a + (b - a) * (ramas / l)
        ramas -= l
    return puncte[-1]
