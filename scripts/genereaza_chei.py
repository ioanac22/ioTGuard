"""Generează câte o cheie secretă de 256 de biți pentru fiecare dispozitiv."""

import json
import os
import secrets
import sys

from iotguard.configurare import FISIER_CHEI, incarca_dispozitive


def main():
    if FISIER_CHEI.exists() and "--forteaza" not in sys.argv:
        sys.exit(f"{FISIER_CHEI} există deja. Pentru chei noi: "
                 "python -m scripts.genereaza_chei --forteaza")
    chei = {d["id"]: secrets.token_hex(32) for d in incarca_dispozitive()}
    # Fișierul se creează direct cu drepturi 600 (doar proprietarul îl citește).
    fd = os.open(FISIER_CHEI, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(chei, f, indent=2)
    print(f"Am generat {len(chei)} chei în {FISIER_CHEI}")


if __name__ == "__main__":
    main()
