"""Emițătorul legitim: deține cheile și trimite comenzi valide.

În sistemul de la licență, acest rol îl are serverul aplicației,
după ce a decis că persoana identificată are voie să folosească dispozitivul.
"""

from iotguard.configurare import topic_comanda
from iotguard.mqtt_comun import client_pregatit
from iotguard.tokenuri import semneaza


class Emitator:
    def __init__(self, chei, **conexiune):
        self._chei = chei                       # cheile tuturor dispozitivelor
        self.client = client_pregatit("iotguard-emitator", **conexiune)

    def trimite(self, id_dispozitiv, actiune):
        token = semneaza(self._chei[id_dispozitiv], id_dispozitiv, actiune)
        self.client.publish(topic_comanda(id_dispozitiv), token)
        return token

    def opreste(self):
        self.client.loop_stop()
        self.client.disconnect()
