"""Registrul nonce-urilor (jti) deja folosite – protecția împotriva reluării."""

import threading


class RegistruNonce:
    """Ține minte nonce-urile acceptate până la expirarea tokenului lor.

    După expirare un nonce poate fi uitat: tokenul respectiv ar fi oricum
    respins la verificarea expirării. Astfel registrul nu crește la infinit.
    """

    def __init__(self):
        self._vazute = {}              # jti -> momentul expirării tokenului
        self._lacat = threading.Lock() # MQTT apelează din alt fir de execuție

    def inregistreaza(self, jti, exp, acum):
        """Întoarce True dacă nonce-ul e nou (și îl reține), False dacă e reluat."""
        with self._lacat:
            self._curata(acum)
            if jti in self._vazute:
                return False
            self._vazute[jti] = exp
            return True

    def _curata(self, acum):
        expirate = [j for j, e in self._vazute.items() if e <= acum]
        for j in expirate:
            del self._vazute[j]

    def __len__(self):
        return len(self._vazute)
