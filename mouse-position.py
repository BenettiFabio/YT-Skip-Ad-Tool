import time

import pyautogui

try:
    print("Sposta il mouse per leggere le coordinate.")
    print("Premi CTRL+C per uscire.\n")

    while True:
        x, y = pyautogui.position()
        print(f"\rX: {x:4} | Y: {y:4}", end="", flush=True)
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\nProgramma terminato.")
