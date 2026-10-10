import sys
from pathlib import Path
import time
from src import defines

from src.screen import (
    take_screenshot,
    split_screenshot,
    analyze_screenshot,
)

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))


def main() -> None:
    """
    _summary_
    Acquisisce, suddivide e analizza uno screenshot ogni 2 secondi
    """
    try:
        print("Acquisizione screenshot avviata. Premi CTRL+C per terminare.")
        while True:
            take_screenshot()
            split_screenshot()
            analyze_screenshot()

            time.sleep(defines.WAIT_TIME)

    except KeyboardInterrupt:
        print("\nProgramma terminato.")


if __name__ == "__main__":
    main()
