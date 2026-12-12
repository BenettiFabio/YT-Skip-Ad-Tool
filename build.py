"""
Crea dist/SkipAddTool.exe: un unico eseguibile con Python, le librerie e Tesseract
(solo eseguibile, DLL e dati della lingua italiana).

Uso:
    pip install -r requirements-dev.txt
    python build.py [--tesseract-dir "C:\\Program Files\\Tesseract-OCR"]
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent
DEFAULT_TESSERACT_DIR = Path(r"C:\Program Files\Tesseract-OCR")
# File di tessdata necessari: lingua italiana e configurazioni (servono per l'output TSV).
TESSDATA_ITEMS = ["ita.traineddata", "configs", "tessconfigs"]


def find_tesseract_dir(explicit: str | None) -> Path:
    """Trova la cartella di installazione di Tesseract."""
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    on_path = shutil.which("tesseract")
    if on_path:
        candidates.append(Path(on_path).parent)
    candidates.append(DEFAULT_TESSERACT_DIR)

    for candidate in candidates:
        if (candidate / "tesseract.exe").is_file():
            return candidate
    sys.exit("Tesseract non trovato: installalo o usa --tesseract-dir.")


def main() -> None:
    """Esegue PyInstaller con Tesseract incluso."""
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--tesseract-dir", help="Cartella di installazione di Tesseract")
    args = parser.parse_args()

    tesseract_dir = find_tesseract_dir(args.tesseract_dir)
    tessdata = tesseract_dir / "tessdata"
    print(f"Tesseract: {tesseract_dir}")

    missing = [item for item in TESSDATA_ITEMS if not (tessdata / item).exists()]
    if missing:
        sys.exit(f"Mancano in {tessdata}: {', '.join(missing)} (installa la lingua italiana).")

    sep = os.pathsep
    options = [
        str(ROOT / "main.py"),
        "--name", "SkipAddTool",
        "--onefile",
        "--console",
        "--clean",
        "--noconfirm",
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        "--add-binary", f"{tesseract_dir / 'tesseract.exe'}{sep}tesseract",
    ]
    for dll in sorted(tesseract_dir.glob("*.dll")):
        options += ["--add-binary", f"{dll}{sep}tesseract"]
    for item in TESSDATA_ITEMS:
        options += ["--add-data", f"{tessdata / item}{sep}tesseract/tessdata/{item}"
                    if (tessdata / item).is_dir()
                    else f"{tessdata / item}{sep}tesseract/tessdata"]

    PyInstaller.__main__.run(options)
    print(f"\nFatto: {ROOT / 'dist' / 'SkipAddTool.exe'}")


if __name__ == "__main__":
    main()
