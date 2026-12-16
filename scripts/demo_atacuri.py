"""Scenariul de demonstrație în terminal (etapa 4).

Necesită dispozitivele pornite în alt terminal:
    python -m scripts.ruleaza_dispozitive
"""

import json
import queue
import time

from iotguard.atacator import Atacator
from iotguard.configurare import incarca_chei
from iotguard.emitator import Emitator
from iotguard.mqtt_comun import client_pregatit
from iotguard.tokenuri import DURATA_S

VERDE, ROSU, GALBEN, NORMAL = "\033[32m", "\033[31m", "\033[33m", "\033[0m"
rapoarte = queue.Queue()


def la_raport(client, userdata, msg):
    rapoarte.put(json.loads(msg.payload))


def asteapta_raport(asteptare_s=3):
    """Așteaptă răspunsul dispozitivului (sărind peste revenirile automate)."""
    limita = time.time() + asteptare_s
    while time.time() < limita:
        try:
            r = rapoarte.get(timeout=limita - time.time())
        except queue.Empty:
            break
        if r["rezultat"] != "revenire":
            return r
    return None


def pas(numar, titlu, actiune, asteptat):
    print(f"\n{GALBEN}Pasul {numar}: {titlu}{NORMAL}")
    if actiune() is None:
        print("  (nimic de trimis – atacatorul n-a interceptat încă o comandă)")
        return
    r = asteapta_raport()
    if r is None:
        print(f"  {ROSU}niciun răspuns – rulează dispozitivele?{NORMAL}")
        return
    if r["rezultat"] == "acceptat":
        text = f"{VERDE}ACCEPTAT{NORMAL} ({r['actiune']} -> {r['stare']})"
    else:
        text = f"{ROSU}RESPINS{NORMAL} ({r['motiv']})"
    corect = "✔" if (r["motiv"] or "acceptat") == asteptat else "✘ neașteptat!"
    print(f"  {r['dispozitiv']}: {text}  {corect}")


def main():
    client_pregatit("iotguard-demo", abonari=["iotguard/+/stare"], la_mesaj=la_raport)
    emitator = Emitator(incarca_chei())
    atacator = Atacator()

    pas(1, "comandă legitimă (emițătorul aprinde lumina)",
        lambda: emitator.trimite("lumina-birou", "aprinde"), "acceptat")
    time.sleep(0.3)  # atacatorul are timp să intercepteze comanda
    pas(2, "atacatorul RELUĂ comanda interceptată",
        lambda: atacator.reluare("lumina-birou"), "nonce_folosit")
    pas(3, "atacatorul MODIFICĂ comanda: lumina -> ușa serverului",
        lambda: atacator.modificare("lumina-birou", "usa-server", "deschide"),
        "semnatura_invalida")
    pas(4, "atacatorul semnează cu o CHEIE INVENTATĂ",
        lambda: atacator.cheie_gresita("usa-server", "deschide"), "semnatura_invalida")
    pas(5, "atacatorul trimite un token cu alg = none",
        lambda: atacator.alg_none("usa-server", "deschide"), "semnatura_invalida")

    print(f"\n{GALBEN}Pasul 6: comandă legitimă către imprimantă, "
          f"capturată și reluată după {DURATA_S + 1} s{NORMAL}")
    emitator.trimite("imprimanta", "elibereaza")
    asteapta_raport()
    print(f"  aștept {DURATA_S + 1} s...")
    time.sleep(DURATA_S + 1)
    pas("6b", "reluare întârziată", lambda: atacator.reluare("imprimanta"), "expirat")

    print("\nGata.")
    atacator.opreste()
    emitator.opreste()


if __name__ == "__main__":
    main()
