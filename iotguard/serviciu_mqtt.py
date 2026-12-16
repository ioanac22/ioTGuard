"""Legătura dintre dispozitivele simulate și brokerul MQTT.

Pentru simplitate, toate dispozitivele simulate folosesc o singură conexiune
la broker; fiecare are însă propria cheie și propriul registru de nonce-uri.
"""

import json
import time

import paho.mqtt.client as mqtt

from iotguard.configurare import topic_stare


class ServiciuDispozitive:
    def __init__(self, dispozitive, gazda="localhost", port=1883, la_eveniment=None):
        self.dupa_id = {d.id: d for d in dispozitive}
        self.gazda, self.port = gazda, port
        self.la_eveniment = la_eveniment   # funcție(dispozitiv, raport) – afișare
        for d in dispozitive:
            d._la_revenire = self._a_revenit
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id="iotguard-dispozitive")
        self.client.on_connect = self._conectat
        self.client.on_message = self._mesaj

    def porneste(self):
        self.client.connect(self.gazda, self.port)
        self.client.loop_start()           # MQTT rulează într-un fir separat

    def opreste(self):
        self.client.loop_stop()
        self.client.disconnect()

    def _conectat(self, client, userdata, flags, reason_code, properties):
        client.subscribe("iotguard/+/comanda")

    def _mesaj(self, client, userdata, msg):
        id_dispozitiv = msg.topic.split("/")[1]
        dispozitiv = self.dupa_id.get(id_dispozitiv)
        if dispozitiv is None:
            return                         # nu e unul dintre dispozitivele noastre
        token = msg.payload.decode("utf-8", errors="replace").strip()
        rez = dispozitiv.proceseaza(token)
        self._raporteaza(dispozitiv, {
            "rezultat": "acceptat" if rez.acceptat else "respins",
            "motiv": rez.motiv, "actiune": rez.actiune, "stare": rez.stare,
        })

    def _a_revenit(self, dispozitiv):
        self._raporteaza(dispozitiv, {"rezultat": "revenire", "motiv": None,
                                      "actiune": None, "stare": dispozitiv.stare})

    def _raporteaza(self, dispozitiv, raport):
        raport = {"dispozitiv": dispozitiv.id, "moment": round(time.time(), 3), **raport}
        self.client.publish(topic_stare(dispozitiv.id), json.dumps(raport))
        if self.la_eveniment:
            self.la_eveniment(dispozitiv, raport)
