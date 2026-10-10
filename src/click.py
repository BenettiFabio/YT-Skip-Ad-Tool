import pyautogui
from src import defines


def mouseact(filename: str) -> None:
    """Clicca nella posizione associata al file."""

    position = defines.CLICK_POSITIONS.get(filename)

    if position is None:
        print(f"[ERRORE] Nessuna posizione definita per {filename}")
        return

    x, y = position

    print(f"[CLICK] File: {filename}, coordinate: ({x}, {y})")
    pyautogui.click(x, y)
