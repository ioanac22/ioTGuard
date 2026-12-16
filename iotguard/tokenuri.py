"""Semnarea și verificarea comenzilor: JWT cu HMAC-SHA256, expirare și nonce."""

import secrets
import time

import jwt

ALGORITM = "HS256"
DURATA_S = 10                      # cât e valabil un token, în secunde
CAMPURI = ["aud", "act", "iat", "exp", "jti"]

# Motivele de respingere (câte unul pentru fiecare verificare)
SEMNATURA_INVALIDA = "semnatura_invalida"
ALT_DESTINATAR = "alt_destinatar"
EXPIRAT = "expirat"
NONCE_FOLOSIT = "nonce_folosit"
FORMAT_INVALID = "format_invalid"


class TokenRespins(Exception):
    """Ridicată când o comandă nu trece verificarea; `motiv` spune de ce."""

    def __init__(self, motiv):
        super().__init__(motiv)
        self.motiv = motiv


def semneaza(cheie, destinatar, actiune, acum=None, durata=DURATA_S):
    """Creează un token semnat pentru un singur dispozitiv și o singură acțiune."""
    acum = int(time.time()) if acum is None else int(acum)
    continut = {
        "aud": destinatar,
        "act": actiune,
        "iat": acum,
        "exp": acum + durata,
        "jti": secrets.token_hex(16),  # 16 octeți = 128 de biți aleatori
    }
    return jwt.encode(continut, cheie, algorithm=ALGORITM)


def verifica(token, cheie, destinatar, registru, acum=None):
    """Verifică tokenul și întoarce conținutul lui sau ridică TokenRespins.

    Ordinea: semnătură -> destinatar -> expirare -> nonce.
    Conținutul nu e folosit deloc înainte ca semnătura să fie validă.
    """
    acum = time.time() if acum is None else acum

    # 1. Semnătura (și formatul). Algoritmul e fixat: un token cu alg "none"
    #    sau cu alt algoritm e respins, nu „crezut pe cuvânt”.
    try:
        continut = jwt.decode(
            token,
            cheie,
            algorithms=[ALGORITM],
            options={"verify_aud": False, "verify_exp": False,
                     "verify_iat": False, "require": CAMPURI},
        )
    except (jwt.InvalidSignatureError, jwt.InvalidAlgorithmError):
        raise TokenRespins(SEMNATURA_INVALIDA)
    except jwt.InvalidTokenError:
        raise TokenRespins(FORMAT_INVALID)

    if not isinstance(continut["exp"], int) or not isinstance(continut["jti"], str):
        raise TokenRespins(FORMAT_INVALID)

    # 2. Destinatarul: o comandă validă pentru alt dispozitiv nu e pentru mine.
    if continut["aud"] != destinatar:
        raise TokenRespins(ALT_DESTINATAR)

    # 3. Prospețimea.
    if acum >= continut["exp"]:
        raise TokenRespins(EXPIRAT)

    # 4. Unicitatea: nonce-ul se reține doar după ce toate celelalte au trecut.
    if not registru.inregistreaza(continut["jti"], continut["exp"], acum):
        raise TokenRespins(NONCE_FOLOSIT)

    return continut
