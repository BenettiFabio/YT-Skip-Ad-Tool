"""Skip-Add Tool: trova pulsanti come "Salta" sullo schermo e li clicca."""

import argparse
import configparser
import math
import time
from datetime import datetime
from pathlib import Path

from src import defines
from src.click import click_at
from src.paths import APP_DIR, FROZEN, configure_tesseract
from src.screen import find_target

DEFAULT_CONFIG = """# Configurazione per Skip-Add Tool
# Questo file definisce le impostazioni del tool

[general]
# Intervallo tra un controllo e il successivo, in secondi
interval_seconds = 2
# Pausa dopo un clic, per non cliccare più volte lo stesso pulsante
cooldown_seconds = 5
# Monitor da controllare: "all" oppure numeri separati da virgola (es. 1, 2)
monitors = all

[screen_sizes]
# Aree dello schermo da controllare (se nessuna è attiva, le controlla tutte)
small = true
medium = true
large = true

[search_strings]
# Testi da cercare, separati da virgola
default = Salta, Ignora sondaggio
"""


def parse_args() -> argparse.Namespace:
    """Legge gli argomenti da riga di comando."""
    parser = argparse.ArgumentParser(
        description="Skip-Add Tool - Identifica e clicca pulsanti sullo schermo"
    )
    parser.add_argument(
        "-c", "--config", default="config.ini",
        help="File di configurazione (default: config.ini)",
    )

    size_group = parser.add_argument_group("Aree dello schermo")
    for size in defines.SPLIT_REGIONS:
        size_group.add_argument(
            f"--{size}", action="store_true", help=f"Controlla l'area {size}"
        )

    parser.add_argument(
        "--strings", nargs="+",
        help='Testi da cercare (es. Salta "Ignora sondaggio")',
    )
    parser.add_argument(
        "--output", default="output.txt",
        help="File in cui registrare i clic (default: output.txt)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Cerca e segnala i pulsanti senza cliccare",
    )
    parser.add_argument(
        "--debug", action="store_true",
        help=f"Salva i ritagli analizzati in {defines.DEBUG_DIR}/ e stampa ogni ciclo",
    )
    return parser.parse_args()


def _positive(config: configparser.ConfigParser, key: str, fallback: float) -> float:
    value = config.getfloat("general", key, fallback=fallback)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"general.{key} deve essere un numero positivo.")
    return value


def load_config(config_file: str | Path) -> dict:
    """Carica la configurazione, creando il file predefinito se manca."""
    config_path = Path(config_file)
    if not config_path.exists():
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(DEFAULT_CONFIG, encoding="utf-8")
        print(f"Creato file di configurazione: {config_path}")

    config = configparser.ConfigParser()
    config.read_string(config_path.read_text(encoding="utf-8"))

    monitors_value = config.get("general", "monitors", fallback="all").strip()
    if monitors_value.lower() == "all":
        monitors = None
    else:
        monitors = [int(m) for m in monitors_value.split(",") if m.strip()]

    raw_strings = config.get(
        "search_strings", "default", fallback=", ".join(defines.DEFAULT_TARGET_STRINGS)
    )
    targets = [s.strip() for s in raw_strings.split(",") if s.strip()]

    regions = [
        size for size in defines.SPLIT_REGIONS
        if config.getboolean("screen_sizes", size, fallback=True)
    ]

    return {
        "interval_seconds": _positive(config, "interval_seconds",
                                      defines.DEFAULT_INTERVAL_SECONDS),
        "cooldown_seconds": _positive(config, "cooldown_seconds",
                                      defines.DEFAULT_COOLDOWN_SECONDS),
        "monitors": monitors,
        "regions": regions or list(defines.SPLIT_REGIONS),
        "targets": targets or defines.DEFAULT_TARGET_STRINGS,
    }


def main() -> None:
    """Ciclo principale: cerca il pulsante a intervalli regolari e lo clicca."""
    args = parse_args()
    configure_tesseract()
    try:
        config = load_config(APP_DIR / args.config)

        cli_regions = [size for size in defines.SPLIT_REGIONS if getattr(args, size)]
        if cli_regions:
            config["regions"] = cli_regions
        if args.strings:
            config["targets"] = args.strings

        output_path = APP_DIR / args.output
        print(
            f"Esecuzione avviata. Cerco {config['targets']} "
            f"nelle aree {config['regions']} ogni {config['interval_seconds']:g} s."
            + (" [DRY-RUN: nessun clic]" if args.dry_run else "")
            + "\nPremi CTRL+C per terminare."
        )

        while True:
            cycle_started = time.monotonic()
            match = find_target(
                config["targets"], config["regions"], config["monitors"], args.debug
            )

            if match is None:
                if args.debug:
                    print("Nessuna corrispondenza trovata.")
                wait = config["interval_seconds"] - (time.monotonic() - cycle_started)
            else:
                message = (
                    f"'{match.target}' trovato (monitor {match.monitor}, "
                    f"area {match.region}) -> clic in ({match.x}, {match.y})"
                )
                if args.dry_run:
                    message += " [dry-run]"
                else:
                    click_at(match.x, match.y)
                stamped = f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}"
                print(stamped)
                with output_path.open("a", encoding="utf-8") as output:
                    output.write(stamped + "\n")
                wait = config["cooldown_seconds"]

            if wait > 0:
                time.sleep(wait)

    except KeyboardInterrupt:
        print("\nProgramma terminato.")
    except (configparser.Error, OSError, ValueError, RuntimeError) as error:
        print(f"Errore durante l'esecuzione: {error}")
        if FROZEN:
            # Avviato con doppio clic: lascia leggere l'errore prima che la finestra si chiuda.
            input("Premi INVIO per chiudere...")
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
