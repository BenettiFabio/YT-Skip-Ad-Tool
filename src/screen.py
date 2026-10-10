import mss
from PIL import Image
from pathlib import Path
import pytesseract
from src.click import mouseact
from src import defines


def take_screenshot(interval: float = 2.0) -> None:
    """
    Cattura screenshot dello schermo principale.
    """
    output_dir = Path(defines.SCREENSHOT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / defines.SCREENSHOT_NAME

    with mss.mss() as sct:
        # Monitor 0 = schermo virtuale completo
        monitor = sct.monitors[1]

        # Cattura lo schermo
        screenshot = sct.grab(monitor)

        # Converte e salva in PNG
        image = Image.frombytes(
            "RGB",
            screenshot.size,
            screenshot.rgb
        )
        image.save(output_file, format="PNG")

        # print(f"Screenshot aggiornato: {output_file.resolve()}")


def split_screenshot() -> None:
    """
    Suddivide lo screenshot nelle tre aree configurate:
    small (finestra normale), medium (modalità teatro)
    e large (fullscreen).
    """

    # Crea la cartella splits se non esiste.
    output_dir = Path(defines.SPLITS_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    input_dir = Path(defines.SCREENSHOT_DIR)
    if input_dir.exists():
        input_file = input_dir / defines.SCREENSHOT_NAME

        if not input_file.is_file():
            raise FileNotFoundError(
                f"Screenshot non trovato: {input_file}"
            )
    else:
        raise FileNotFoundError(
            f"Screenshot dir non trovata: {input_dir}"
        )

    screenshot_path = Path(input_file)

    with Image.open(screenshot_path) as screenshot:
        width, height = screenshot.size

        for filename, region in defines.SPLIT_REGIONS.items():
            left, top, right, bottom = region

            # Converte le coordinate relative in pixel.
            box = (
                round(left * width),
                round(top * height),
                round(right * width),
                round(bottom * height),
            )

            x1, y1, x2, y2 = box

            # Verifica che il ritaglio sia valido.
            if not (
                0 <= x1 < x2 <= width
                and 0 <= y1 < y2 <= height
            ):
                raise ValueError(
                    f"Coordinate non valide per {filename}: {box}"
                )

            # Ritaglia e salva l'immagine.
            crop = screenshot.crop(box)
            output_file = output_dir / filename
            crop.save(output_file)

            # print(
            #     f"Salvato: {output_file} "
            #     f"({crop.width}x{crop.height})"
            # )


def analyze_screenshot() -> None:
    """
    Analizza i tre frammenti dello screenshot tramite OCR
    e cerca le stringhe di testo desiderate.
    """

    input_dir = Path(defines.SPLITS_DIR)

    # Crea la lista dei percorsi delle immagini
    input_files = [input_dir / filename for filename in defines.LIST_NAMES]

    clicked = False

    for input_file in input_files:

        if clicked:
            break

        if not input_file.is_file():
            print(f"[ERRORE] Immagine non trovata: {input_file}")
            continue

        with Image.open(input_file) as image:
            # Estrae il testo dall'immagine.
            text = pytesseract.image_to_string(
                image,
                lang="ita"
            )

        # Ignora maiuscole/minuscole e spazi superflui.
        normalized_text = " ".join(text.casefold().split())

        # print(f"file: {input_file} - text: {normalized_text}")

        for target in defines.TARGET_STRINGS:
            if target.casefold() in normalized_text:
                print(
                    f"[TROVATO] '{target}' "
                    f"nell'immagine {input_file.name}"
                )

                # clicca il punto giusto dello schermo
                mouseact(input_file.name)

                clicked = True
    # print("\n")
