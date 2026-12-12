"""Percorsi dell'applicazione, validi sia da sorgente sia come eseguibile PyInstaller."""

import os
import shutil
import sys
from pathlib import Path

import pytesseract

FROZEN = getattr(sys, "frozen", False)

# Cartella dei file utente (config.ini, output.txt, splits/):
# accanto all'.exe se compilato, altrimenti la cartella di lavoro.
APP_DIR = Path(sys.executable).parent if FROZEN else Path.cwd()

# Installazione standard di Tesseract su Windows, usata se non è nel PATH.
_DEFAULT_TESSERACT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def configure_tesseract() -> None:
    """Indica a pytesseract quale tesseract.exe usare."""
    if FROZEN:
        # Tesseract incluso nell'eseguibile (vedi build.py).
        bundled = Path(sys._MEIPASS) / "tesseract"  # pylint: disable=protected-access
        pytesseract.pytesseract.tesseract_cmd = str(bundled / "tesseract.exe")
        os.environ["TESSDATA_PREFIX"] = str(bundled / "tessdata")
    elif shutil.which("tesseract") is None and _DEFAULT_TESSERACT.is_file():
        pytesseract.pytesseract.tesseract_cmd = str(_DEFAULT_TESSERACT)
