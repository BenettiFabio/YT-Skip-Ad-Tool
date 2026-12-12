"""Costanti e valori predefiniti di Skip-Add Tool."""

# Cartella dove salvare i ritagli quando si usa --debug (utile per calibrare).
DEBUG_DIR = "splits"

# Aree in cui può comparire il pulsante, in coordinate relative al monitor:
# (left, top, right, bottom). Il clic avviene sul testo trovato, quindi le
# aree servono solo a limitare la zona letta dall'OCR.
SPLIT_REGIONS = {
    "small": (0.60, 0.70, 0.75, 0.80),  # finestra normale
    "medium": (0.85, 0.75, 1.00, 0.85),  # modalità teatro
    "large": (0.85, 0.90, 1.00, 1.00),  # schermo intero
}

DEFAULT_TARGET_STRINGS = ["Salta", "Ignora sondaggio"]

DEFAULT_INTERVAL_SECONDS = 2.0
DEFAULT_COOLDOWN_SECONDS = 5.0

# Preparazione dell'immagine per l'OCR.
OCR_LANG = "ita"
OCR_SCALE = 3  # ingrandimento dei ritagli prima dell'OCR
OCR_CONFIG = "--psm 11"  # testo sparso: adatto a pulsanti isolati
OCR_MIN_CONFIDENCE = 40
