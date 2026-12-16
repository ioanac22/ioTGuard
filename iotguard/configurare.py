"""Încărcarea configurației: lista dispozitivelor și cheile lor secrete."""

import json
from pathlib import Path

RADACINA = Path(__file__).resolve().parent.parent
FISIER_DISPOZITIVE = RADACINA / "config" / "dispozitive.json"
FISIER_CHEI = RADACINA / "config" / "chei.json"


def topic_comanda(id_dispozitiv):
    return f"iotguard/{id_dispozitiv}/comanda"


def topic_stare(id_dispozitiv):
    return f"iotguard/{id_dispozitiv}/stare"


def incarca_dispozitive():
    with open(FISIER_DISPOZITIVE, encoding="utf-8") as f:
        return json.load(f)


def incarca_chei():
    """Întoarce {id_dispozitiv: cheie (bytes)}."""
    if not FISIER_CHEI.exists():
        raise SystemExit("Lipsește config/chei.json – rulează întâi: "
                         "python -m scripts.genereaza_chei")
    with open(FISIER_CHEI, encoding="utf-8") as f:
        return {id_: bytes.fromhex(h) for id_, h in json.load(f).items()}
