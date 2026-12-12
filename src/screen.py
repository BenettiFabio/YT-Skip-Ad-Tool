"""Cattura dello schermo e ricerca del testo tramite OCR."""

import re
from dataclasses import dataclass

import mss
import pytesseract
from PIL import Image, ImageOps

from src import defines
from src.paths import APP_DIR


@dataclass
class Match:
    """Testo trovato sullo schermo, con il punto (assoluto) su cui cliccare."""

    target: str
    region: str
    monitor: int
    x: int
    y: int


def _tokens(text: str) -> list[str]:
    """Normalizza un testo in parole minuscole senza punteggiatura."""
    return re.findall(r"\w+", text.casefold())


def capture_monitors(monitor_indexes: list[int] | None) -> list[tuple[int, dict, Image.Image]]:
    """Cattura i monitor richiesti (tutti se None). Restituisce (indice, geometria, immagine)."""
    captures = []
    with mss.MSS() as sct:
        available = range(1, len(sct.monitors))
        indexes = monitor_indexes or list(available)
        for index in indexes:
            if index not in available:
                raise ValueError(
                    f"Monitor {index} non esistente (disponibili: {list(available)})."
                )
            monitor = sct.monitors[index]
            shot = sct.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.rgb)
            captures.append((index, monitor, image))
    return captures


def _prepare_for_ocr(crop: Image.Image) -> Image.Image:
    """Ingrandisce, converte in grigio e rende il testo scuro su sfondo chiaro."""
    gray = ImageOps.grayscale(crop)
    gray = gray.resize(
        (gray.width * defines.OCR_SCALE, gray.height * defines.OCR_SCALE),
        Image.Resampling.LANCZOS,
    )
    # Il pulsante "Salta" ha testo chiaro su sfondo scuro: Tesseract preferisce
    # il contrario, quindi se l'immagine è prevalentemente scura la invertiamo.
    mean = sum(i * n for i, n in enumerate(gray.histogram())) / (gray.width * gray.height)
    if mean < 128:
        gray = ImageOps.invert(gray)
    return ImageOps.autocontrast(gray)


def _find_in_crop(image: Image.Image, targets: list[str]) -> tuple[str, int, int] | None:
    """
    Cerca un target in un ritaglio già preparato. Per ridurre i falsi positivi
    (es. la parola "Salta" dentro un testo qualsiasi) la riga letta deve
    contenere solo il target. Restituisce (target, x, y) del centro, in pixel
    del ritaglio preparato.
    """
    data = pytesseract.image_to_data(
        image,
        lang=defines.OCR_LANG,
        config=defines.OCR_CONFIG,
        output_type=pytesseract.Output.DICT,
    )

    lines: dict[tuple[int, int, int], list[int]] = {}
    for i, word in enumerate(data["text"]):
        if not word.strip() or float(data["conf"][i]) < defines.OCR_MIN_CONFIDENCE:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append(i)

    for indexes in lines.values():
        # Ignora simboli isolati (es. l'icona ▶| letta come "|" o ">").
        words = [i for i in indexes if len("".join(_tokens(data["text"][i]))) > 1]
        line_tokens = [t for i in words for t in _tokens(data["text"][i])]
        for target in targets:
            if line_tokens == _tokens(target):
                left = min(data["left"][i] for i in words)
                top = min(data["top"][i] for i in words)
                right = max(data["left"][i] + data["width"][i] for i in words)
                bottom = max(data["top"][i] + data["height"][i] for i in words)
                return target, (left + right) // 2, (top + bottom) // 2
    return None


def find_target(
    targets: list[str],
    regions: list[str],
    monitor_indexes: list[int] | None = None,
    debug: bool = False,
) -> Match | None:
    """Cattura lo schermo e cerca i target nelle aree indicate."""
    if debug:
        (APP_DIR / defines.DEBUG_DIR).mkdir(parents=True, exist_ok=True)

    for index, monitor, screenshot in capture_monitors(monitor_indexes):
        width, height = screenshot.size
        for region in regions:
            left, top, right, bottom = defines.SPLIT_REGIONS[region]
            box = (
                round(left * width),
                round(top * height),
                round(right * width),
                round(bottom * height),
            )
            prepared = _prepare_for_ocr(screenshot.crop(box))
            if debug:
                prepared.save((APP_DIR / defines.DEBUG_DIR) / f"monitor{index}_{region}.png")

            found = _find_in_crop(prepared, targets)
            if found is None:
                continue

            target, cx, cy = found
            # Da pixel del ritaglio ingrandito a coordinate assolute del desktop.
            x = monitor["left"] + box[0] + cx // defines.OCR_SCALE
            y = monitor["top"] + box[1] + cy // defines.OCR_SCALE
            return Match(target=target, region=region, monitor=index, x=x, y=y)
    return None
