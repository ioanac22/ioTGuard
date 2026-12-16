"""Pornește dispozitivele simulate în terminal (etapa 3, fără interfață)."""

import time
from datetime import datetime

from iotguard.configurare import incarca_chei, incarca_dispozitive
from iotguard.dispozitiv import Dispozitiv
from iotguard.serviciu_mqtt import ServiciuDispozitive

VERDE, ROSU, GALBEN, NORMAL = "\033[32m", "\033[31m", "\033[33m", "\033[0m"


def afiseaza(dispozitiv, raport):
    ora = datetime.fromtimestamp(raport["moment"]).strftime("%H:%M:%S")
    rezultat = raport["rezultat"]
    if rezultat == "acceptat":
        text = f"{VERDE}ACCEPTAT{NORMAL} {raport['actiune']} -> {raport['stare']}"
    elif rezultat == "respins":
        text = f"{ROSU}RESPINS{NORMAL}  motiv: {raport['motiv']}"
    else:
        text = f"{GALBEN}REVENIRE{NORMAL} -> {raport['stare']}"
    print(f"[{ora}] {dispozitiv.id:<18} {text}", flush=True)


def main():
    chei = incarca_chei()
    dispozitive = [Dispozitiv(d, chei[d["id"]]) for d in incarca_dispozitive()]
    serviciu = ServiciuDispozitive(dispozitive, la_eveniment=afiseaza)
    serviciu.porneste()
    print("Dispozitive pornite:", ", ".join(d.id for d in dispozitive))
    print("Aștept comenzi pe iotguard/<dispozitiv>/comanda (Ctrl+C pentru oprire)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        serviciu.opreste()


if __name__ == "__main__":
    main()
