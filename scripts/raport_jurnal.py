"""Raportul jurnalului: integritatea lanțului și ce s-a întâmplat.

Rulare: python -m scripts.raport_jurnal
"""

from iotguard.gui.stil import MOTIVE
from iotguard.jurnal import CALE_IMPLICITA, Jurnal


def main():
    if not CALE_IMPLICITA.exists():
        raise SystemExit("Jurnalul nu există încă. Pornește interfața: python main.py")
    jurnal = Jurnal()
    total, stricat = jurnal.verifica_integritatea()
    if stricat is None:
        print(f"Integritate: în regulă ({total} evenimente, lanțul de hash-uri e complet)")
    else:
        print(f"Integritate: COMPROMISĂ începând cu evenimentul #{stricat} din {total}")

    pe_tip, pe_motiv = jurnal.statistici()
    print(f"\nComenzi legitime trimise: {pe_tip.get('comanda', 0)}")
    print(f"Atacuri trimise:          {pe_tip.get('atac', 0)}")
    print(f"Comenzi acceptate:        {pe_tip.get('acceptat', 0)}")
    print(f"Comenzi respinse:         {pe_tip.get('respins', 0)}")
    for motiv, n in pe_motiv.items():
        print(f"  {MOTIVE.get(motiv, motiv):<36} {n}")


if __name__ == "__main__":
    main()
