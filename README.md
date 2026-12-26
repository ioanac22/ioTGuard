**IoTGuard**

Banc de test pentru securitatea comenzilor trimise dispozitivelor IoT.  
   
 Dispozitivele simulate ale unei clădiri (lumină, climatizare, imprimantă,  
   
 ușa camerei serverului) acceptă doar comenzi semnate, valabile 10 secunde  
   
 și folosite o singură dată. Un atacator care ascultă rețeaua, dar nu are  
   
 cheile, încearcă să le păcălească.

**Cum funcționează**

Fiecare comandă este un token JWT semnat cu HMAC-SHA256, cu o cheie diferită  
   
 pentru fiecare dispozitiv. Tokenul conține destinatarul (`aud`), acțiunea  
   
 (`act`), momentul emiterii (`iat`), expirarea (`exp`, 10 s) și un nonce  
   
 aleator de 128 de biți (`jti`).

Dispozitivul verifică, în ordine:

1. semnătura, cu algoritmul fixat la HS256 (un token cu `alg: none` e respins);
2. destinatarul;
3. expirarea;
4. unicitatea nonce-ului, reținut doar după ce celelalte verificări au trecut.

Serverul, dispozitivele și atacatorul comunică exclusiv prin brokerul MQTT.

**Atacuri demonstrate**

|  |  |  |
| - | - | - |
| **Atac** | **Ce face atacatorul** | **Rezultat** |
| Reluare | retrimite o comandă interceptată | respins: nonce deja folosit |
| Reluare întârziată | retrimite comanda după 11 s | respins: token expirat |
| Modificare | schimbă destinatarul și acțiunea, păstrează semnătura | respins: semnătură invalidă |
| Cheie inventată | semnează cu o cheie proprie | respins: semnătură invalidă |
| `alg: none` | trimite un token nesemnat | respins: semnătură invalidă |

 

 

Evenimentele se salvează într-un jurnal SQLite legat printr-un lanț de hash-uri SHA-256, care face vizibilă modificarea sau ștergerea unui rând.

**Instalare (Fedora)**

```
sudo dnf install mosquitto
 sudo systemctl enable --now mosquitto
 
 python3 -m venv .venv
 source .venv/bin/activate
 pip install -r requirements.txt
 python -m scripts.genereaza_chei
 
```

**Rulare**

```
python main.py                      # interfața grafică
 pytest -v                           # testele automate
 python -m scripts.raport_jurnal     # integritatea și statisticile jurnalului
 
```

Varianta fără interfață, în două terminale:

```
python -m scripts.ruleaza_dispozitive
 python -m scripts.demo_atacuri
 
```

**Structura**

```
iotguard/
   tokenuri.py       semnarea și verificarea comenzilor
   nonce.py          registrul nonce-urilor folosite
   dispozitiv.py     dispozitivul simulat (fără MQTT, testabil separat)
   serviciu_mqtt.py  legătura dispozitivelor cu brokerul
   emitator.py       serverul, care deține cheile
   atacator.py       atacatorul, care nu le deține
   jurnal.py         jurnalul SQLite cu lanț de hash-uri
   gui/              interfața: planul clădirii și panoul lateral
 config/
   dispozitive.json  dispozitivele, acțiunile și stările lor
   chei.json         cheile secrete (generate local, excluse din Git)
 scripts/            rulare în terminal, demonstrație, raport
 tests/              testele pytest
 
```

**Limite**

- HMAC folosește aceeași cheie pe server și pe dispozitiv; o semnătură  
     
   asimetrică (ECDSA) ar lăsa pe dispozitiv doar cheia publică.
- Comenzile sunt semnate, nu criptate; confidențialitatea ar cere TLS.
- Registrul de nonce-uri e în memorie și se golește la repornire.
- Jurnalul nu detectează ștergerea ultimelor rânduri sau rescrierea  
   întregului lanț.
- Dispozitivele simulate folosesc o singură conexiune MQTT; verificarea  
   rămâne separată pentru fiecare dispozitiv.

**Licențe**

Fonturile Barlow (`assets/fonturi`) sunt distribuite sub SIL Open Font  
   
 License 1.1, inclusă în `assets/fonturi/OFL.txt`.
