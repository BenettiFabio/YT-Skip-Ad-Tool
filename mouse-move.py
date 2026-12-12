import mss
import pyautogui


def main() -> None:
    print("=== TEST MOVIMENTO MOUSE ===")

    with mss.mss() as sct:
        monitor = sct.monitors[0]

        print(
            f"Monitor 1: origine ({monitor['left']}, {monitor['top']}), "
            f"dimensioni {monitor['width']}x{monitor['height']}"
        )

    try:
        # Coordinate assolute, come quelle restituite da pyautogui.position()
        x = int(input("X assoluta: "))
        y = int(input("Y assoluta: "))
        duration = float(input("Durata in secondi (default 3): ") or "3")

        print(f"\nDestinazione: ({x}, {y})")
        input("Premi INVIO per iniziare...")

        pyautogui.moveTo(
            x,
            y,
            duration=duration,
            tween=pyautogui.easeInOutQuad,
        )

        print(f"Posizione finale: {pyautogui.position()}")

    except (ValueError, KeyboardInterrupt):
        print("\nOperazione annullata o valore non valido.")


if __name__ == "__main__":
    main()
