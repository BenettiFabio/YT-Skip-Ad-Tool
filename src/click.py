"""Clic sullo schermo."""

import contextlib
import ctypes
import sys


def _set_per_monitor_dpi_awareness() -> None:
    """
    Usa coordinate in pixel reali su ogni monitor, anche con scale diverse
    (es. portatile al 125% ed esterno al 100%). Va fatto prima di importare
    pyautogui, che altrimenti imposta la modalità "di sistema": in quel caso
    Windows riscala le coordinate dei monitor con un'altra scala e il clic
    finisce spostato rispetto al punto catturato da mss.
    """
    if sys.platform != "win32":
        return
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 (Windows 10 1703+)
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except (AttributeError, OSError):
        pass
    with contextlib.suppress(AttributeError, OSError):
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE


_set_per_monitor_dpi_awareness()

import pyautogui  # noqa: E402  pylint: disable=wrong-import-position


def click_at(x: int, y: int, restore_position: bool = True) -> None:
    """Clicca in (x, y) e, se richiesto, riporta il mouse dov'era."""
    previous = pyautogui.position()
    pyautogui.click(x, y)
    if restore_position:
        pyautogui.moveTo(previous.x, previous.y)
