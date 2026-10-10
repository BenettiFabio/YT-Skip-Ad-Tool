WAIT_TIME = 2

SCREENSHOT_DIR = "screenshot"
SCREENSHOT_NAME = "screenshot.png"
SPLITS_DIR = "splits"
SPLIT_NAME_S = "small.png"  # porzione di schermo del video in modalitá small
SPLIT_NAME_M = "medium.png"  # porzione di schermo in modalitá landscape
SPLIT_NAME_L = "large.png"  # porzione di schermo in modalitá fullscreen

LIST_NAMES = [
    SPLIT_NAME_S,
    SPLIT_NAME_M,
    SPLIT_NAME_L,
]

# Coordinate relative: (left, top, right, bottom)
# Valori dimostrativi da calibrare sul layout YouTube.
SPLIT_REGIONS = {
    SPLIT_NAME_S: (0.60, 0.70, 0.75, 0.80),
    SPLIT_NAME_M: (0.85, 0.75, 1.00, 0.85),
    SPLIT_NAME_L: (0.85, 0.90, 1.00, 1.00),
}

TARGET_STRINGS = [
    "Salta",
    "Ignora sondaggio",
]

# Coordinate assolute sullo schermo: (x, y)
CLICK_POSITIONS = {
    SPLIT_NAME_S: (1300, 7900),  # Modalità piccola
    SPLIT_NAME_M: (1830, 8345),  # Modalità teatro
    SPLIT_NAME_L: (1830, 10375),  # Schermo intero
}
