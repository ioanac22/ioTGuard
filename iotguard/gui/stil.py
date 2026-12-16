"""Identitatea vizuală: planul clădirii desenat ca o planșă albastră.

Limbajul vizual: alb = legitim, roșu întrerupt = ostil, galben cald = activ,
verde = acceptat. Fonturile Barlow sunt inspirate din indicatoarele rutiere
și de orientare din clădiri.
"""

from pathlib import Path

from PySide6.QtGui import QColor, QFont, QFontDatabase

PLANSA = "#14365A"        # albastrul planșei
CERNEALA = "#0C2238"      # panoul lateral și jurnalul
LINIE = "#CADCEB"         # pereți, cabluri, contururi
HARTIE = "#F4F7FA"        # text principal, pachete legitime
VERDE = "#33D69F"         # comandă acceptată
ROSU = "#FF5964"          # atacator și comandă respinsă
CALD = "#FFC44D"          # dispozitiv activ (lumină aprinsă, ușă deschisă)

CULOARE_RISC = {"mic": VERDE, "mediu": CALD, "ridicat": ROSU}
STARI_ACTIVE = {"aprins", "pornit", "deschis", "tipareste"}

NUME_SCURT = {
    "lumina-birou": "Lumina",
    "climatizare-birou": "Climatizarea",
    "imprimanta": "Imprimanta",
    "usa-server": "Ușa serverului",
}

STARI = {
    "aprins": "aprinsă", "stins": "stinsă", "pornit": "pornită", "oprit": "oprită",
    "tipareste": "tipărește", "in_asteptare": "în așteptare",
    "deschis": "deschisă", "inchis": "încuiată",
}

MOTIVE = {
    "semnatura_invalida": "semnătură invalidă",
    "alt_destinatar": "comanda era pentru alt dispozitiv",
    "expirat": "token expirat",
    "nonce_folosit": "nonce deja folosit",
    "format_invalid": "format invalid",
    "actiune_necunoscuta": "acțiune necunoscută",
}

DOSAR_FONTURI = Path(__file__).resolve().parents[2] / "assets" / "fonturi"
TEXT, TITLU = "Barlow", "Barlow Condensed"


def incarca_fonturi():
    """Încarcă Barlow din assets/fonturi; dacă lipsesc, rămâne fontul sistemului."""
    gasite = 0
    for f in DOSAR_FONTURI.glob("*.ttf"):
        if QFontDatabase.addApplicationFont(str(f)) != -1:
            gasite += 1
    if not gasite:
        print("Atenție: lipsesc fonturile din assets/fonturi – folosesc fontul sistemului.")


def font(familie, marime, greutate=QFont.Weight.Normal):
    f = QFont(familie)
    f.setPixelSize(marime)
    f.setWeight(greutate)
    return f


def culoare(hex_, alfa=255):
    c = QColor(hex_)
    c.setAlpha(alfa)
    return c


FOAIE_DE_STIL = f"""
QWidget {{ color: {HARTIE}; font-family: "{TEXT}"; font-size: 14px; }}
QMainWindow, QWidget#radacina {{ background: {PLANSA}; }}
QWidget#panou, QTextEdit#jurnal {{ background: {CERNEALA}; border: none; }}
QLabel {{ background: transparent; }}
QLabel#marca {{ font-family: "{TITLU}"; font-size: 40px; font-weight: 600; }}
QLabel#nume {{ font-family: "{TITLU}"; font-size: 28px; font-weight: 600; }}
QLabel#sectiune {{ font-family: "{TITLU}"; font-size: 18px; font-weight: 500;
                   color: {LINIE}; padding-top: 10px; }}
QLabel#discret {{ color: {LINIE}; }}
QPushButton {{
    background: transparent; color: {HARTIE}; text-align: left;
    border: 1px solid {LINIE}; border-radius: 3px; padding: 8px 12px;
}}
QPushButton:hover {{ background: rgba(244, 247, 250, 0.10); }}
QPushButton:pressed {{ background: rgba(244, 247, 250, 0.22); }}
QPushButton:focus {{ border: 2px solid {HARTIE}; }}
QPushButton#atac {{ border: 1px dashed {ROSU}; color: #FFD3D6; }}
QPushButton#atac:hover {{ background: rgba(255, 89, 100, 0.14); }}
QPushButton#atac:focus {{ border: 2px dashed {ROSU}; }}
QTextEdit#jurnal {{ padding: 8px 14px; font-size: 13px; }}
QScrollBar:vertical {{ background: {CERNEALA}; width: 8px; }}
QScrollBar::handle:vertical {{ background: #2A4766; border-radius: 4px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {CERNEALA}; color: {HARTIE}; border: 1px solid {LINIE}; }}
"""
