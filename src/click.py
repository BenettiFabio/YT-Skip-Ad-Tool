"""Clic sullo schermo."""

import pyautogui


def click_at(x: int, y: int, restore_position: bool = True) -> None:
    """Clicca in (x, y) e, se richiesto, riporta il mouse dov'era."""
    previous = pyautogui.position()
    pyautogui.click(x, y)
    if restore_position:
        pyautogui.moveTo(previous.x, previous.y)
