"""Skip-Add Tool: trova pulsanti come "Salta" sullo schermo e li clicca."""

import argparse
import configparser
import math
import time
from datetime import datetime
from pathlib import Path

import mss

from src import defines, monitors
from src.click import click_at
from src.paths import APP_DIR, FROZEN, configure_tesseract
from src.screen import Match, find_target

DEFAULT_CONFIG = """# Configurazione per Skip-Add Tool
# Questo file definisce le impostazioni del tool

[general]
# Intervallo tra un controllo e il successivo, in secondi
interval_seconds = 2
# Pausa dopo un clic, per non cliccare più volte lo stesso pulsante
cooldown_seconds = 5
# Monitor da controllare, separati da virgola. Risoluzione e posizione vengono
# rilevate da sole, quindi la stessa configurazione funziona su qualsiasi PC.
#   all        tutti i monitor
#   primary    monitor principale di Windows
#   secondary  tutti tranne il principale
#   internal   schermo integrato del portatile
#   external   monitor esterni (HDMI, DisplayPort, VGA...)
#   left/right monitor più a sinistra / più a destra
#   1, 2, ...  numero del monitor (può cambiare scollegando uno schermo)
# Per vedere i monitor rilevati: SkipAddTool.exe --list-monitors
monitors = all

[screen_sizes]
# Aree dello schermo da controllare (se nessuna è attiva, le controlla tutte)
small = true
medium = true
large = true

# Aree diverse per un monitor: aggiungi una sezione [monitor.<ruolo o numero>]
# con le aree separate da virgola. Vale la prima sezione che corrisponde al
# monitor; i monitor senza sezione usano [screen_sizes]. Esempio:
#
# [monitor.external]
# regions = large
#
# [monitor.internal]
# regions = small, medium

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
        "--monitors", nargs="+", metavar="MONITOR",
        help="Monitor da controllare, per ruolo o numero (es. primary, external, 2)",
    )
    parser.add_argument(
        "--list-monitors", action="store_true",
        help="Mostra i monitor rilevati ed esce",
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


def _parse_selectors(value: str) -> list[str]:
    selectors = [monitors.validate_selector(v) for v in value.split(",") if v.strip()]
    return selectors or ["all"]


def _parse_regions(value: str, where: str) -> list[str]:
    names = [v.strip().lower() for v in value.split(",") if v.strip()]
    unknown = [n for n in names if n not in defines.SPLIT_REGIONS]
    if unknown or not names:
        raise ValueError(
            f"{where}: indica una o più aree tra {', '.join(defines.SPLIT_REGIONS)}."
        )
    return names


def build_plan(
    detected: list[monitors.Monitor], config: dict
) -> list[tuple[monitors.Monitor, list[str]]]:
    """Associa a ogni monitor selezionato le aree da controllare."""
    plan = []
    for monitor in monitors.select(detected, config["monitors"]):
        regions = next(
            (regions for selector, regions in config["monitor_regions"]
             if monitors.matches(monitor, selector, detected)),
            config["regions"],
        )
        plan.append((monitor, regions))
    return plan


def describe_plan(detected: list[monitors.Monitor], plan: list, config: dict) -> str:
    """Riepilogo dei monitor rilevati e di cosa viene controllato."""
    lines = ["Monitor rilevati:", *monitors.describe(detected)]
    if plan:
        checked = ", ".join(f"monitor {m.index} ({', '.join(r)})" for m, r in plan)
        lines.append(f"Controllo: {checked}")
    else:
        lines.append(
            f"Nessun monitor corrisponde a monitors = {', '.join(config['monitors'])}: "
            "in attesa che venga collegato."
        )
    return "\n".join(lines)


def load_config(config_file: str | Path) -> dict:
    """Carica la configurazione, creando il file predefinito se manca."""
    config_path = Path(config_file)
    if not config_path.exists():
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(DEFAULT_CONFIG, encoding="utf-8")
        print(f"Creato file di configurazione: {config_path}")

    config = configparser.ConfigParser()
    config.read_string(config_path.read_text(encoding="utf-8"))

    selectors = _parse_selectors(config.get("general", "monitors", fallback="all"))

    raw_strings = config.get(
        "search_strings", "default", fallback=", ".join(defines.DEFAULT_TARGET_STRINGS)
    )
    targets = [s.strip() for s in raw_strings.split(",") if s.strip()]

    regions = [
        size for size in defines.SPLIT_REGIONS
        if config.getboolean("screen_sizes", size, fallback=True)
    ]

    # Sezioni [monitor.<selettore>], nell'ordine in cui compaiono nel file.
    monitor_regions = []
    for section in config.sections():
        if not section.lower().startswith("monitor."):
            continue
        selector = monitors.validate_selector(section.split(".", 1)[1])
        value = config.get(section, "regions", fallback="")
        monitor_regions.append((selector, _parse_regions(value, f"[{section}] regions")))

    return {
        "interval_seconds": _positive(config, "interval_seconds",
                                      defines.DEFAULT_INTERVAL_SECONDS),
        "cooldown_seconds": _positive(config, "cooldown_seconds",
                                      defines.DEFAULT_COOLDOWN_SECONDS),
        "monitors": selectors,
        "regions": regions or list(defines.SPLIT_REGIONS),
        "monitor_regions": monitor_regions,
        "targets": targets or defines.DEFAULT_TARGET_STRINGS,
    }


def apply_cli_overrides(config: dict, args: argparse.Namespace) -> dict:
    """Le opzioni da riga di comando hanno la precedenza sul file di configurazione."""
    cli_regions = [size for size in defines.SPLIT_REGIONS if getattr(args, size)]
    if cli_regions:
        # Da riga di comando le aree valgono per tutti i monitor.
        config["regions"] = cli_regions
        config["monitor_regions"] = []
    if args.monitors:
        config["monitors"] = _parse_selectors(",".join(args.monitors))
    if args.strings:
        config["targets"] = args.strings
    return config


def handle_match(match: Match, dry_run: bool, output_path: Path) -> None:
    """Clicca sul pulsante trovato (se non in dry-run) e registra l'evento."""
    message = (
        f"'{match.target}' trovato (monitor {match.monitor}, "
        f"area {match.region}) -> clic in ({match.x}, {match.y})"
    )
    if dry_run:
        message += " [dry-run]"
    else:
        click_at(match.x, match.y)
    stamped = f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}"
    print(stamped)
    with output_path.open("a", encoding="utf-8") as output:
        output.write(stamped + "\n")


def main() -> None:
    """Ciclo principale: cerca il pulsante a intervalli regolari e lo clicca."""
    args = parse_args()
    configure_tesseract()
    try:
        config = apply_cli_overrides(load_config(APP_DIR / args.config), args)

        if args.list_monitors:
            with mss.MSS() as sct:
                detected = monitors.detect(sct)
            print(describe_plan(detected, build_plan(detected, config), config))
            return

        output_path = APP_DIR / args.output
        print(
            f"Esecuzione avviata. Cerco {config['targets']} "
            f"ogni {config['interval_seconds']:g} s."
            + (" [DRY-RUN: nessun clic]" if args.dry_run else "")
            + "\nPremi CTRL+C per terminare."
        )

        last_plan = None
        while True:
            cycle_started = time.monotonic()
            # I monitor vengono rilevati a ogni ciclo: collegarne o scollegarne
            # uno non richiede di riavviare il tool.
            with mss.MSS() as sct:
                detected = monitors.detect(sct)
                plan = build_plan(detected, config)
                if plan != last_plan:
                    print(describe_plan(detected, plan, config))
                    last_plan = plan
                match = find_target(sct, plan, config["targets"], args.debug)

            if match is None:
                if args.debug:
                    print("Nessuna corrispondenza trovata.")
                wait = config["interval_seconds"] - (time.monotonic() - cycle_started)
            else:
                handle_match(match, args.dry_run, output_path)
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
