"""Pornește interfața IoTGuard.  Rulare: python main.py"""

import sys

from PySide6.QtWidgets import QApplication

from iotguard.gui.fereastra import Fereastra
from iotguard.gui.stil import FOAIE_DE_STIL, incarca_fonturi


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    incarca_fonturi()
    app.setStyleSheet(FOAIE_DE_STIL)
    fereastra = Fereastra()
    fereastra.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
