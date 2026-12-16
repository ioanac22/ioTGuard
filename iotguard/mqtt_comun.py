"""Crearea unui client MQTT care așteaptă să fie conectat și abonat."""

import threading

import paho.mqtt.client as mqtt


def client_pregatit(id_client, abonari=(), la_mesaj=None,
                    gazda="localhost", port=1883, asteptare_s=5):
    """Conectează un client, îl abonează și întoarce abia când e gata."""
    gata = threading.Event()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=id_client)

    def conectat(c, userdata, flags, reason_code, properties):
        if abonari:
            c.subscribe([(t, 0) for t in abonari])
        else:
            gata.set()

    def abonat(c, userdata, mid, reason_codes, properties):
        gata.set()

    client.on_connect = conectat
    client.on_subscribe = abonat
    if la_mesaj:
        client.on_message = la_mesaj
    client.connect(gazda, port)
    client.loop_start()
    if not gata.wait(asteptare_s):
        raise SystemExit(f"Nu mă pot conecta la brokerul MQTT de pe {gazda}:{port}")
    return client
