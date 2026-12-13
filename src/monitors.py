"""
Rilevamento dei monitor e selezione per numero o per ruolo.

Risoluzione e posizione di ogni monitor si leggono da Windows a ogni ciclo,
quindi non vanno configurate: il tool funziona su qualsiasi PC e si adatta
se un monitor viene collegato o scollegato mentre è in esecuzione.
"""

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass

import mss

# Ruoli utilizzabili al posto del numero del monitor, che può cambiare
# collegando o scollegando uno schermo.
ROLES = {
    "all": "tutti i monitor",
    "primary": "monitor principale di Windows",
    "secondary": "tutti tranne il principale",
    "internal": "schermo integrato del portatile",
    "external": "monitor esterni (HDMI, DisplayPort, VGA...)",
    "left": "monitor più a sinistra",
    "right": "monitor più a destra",
}


@dataclass(frozen=True)
class Monitor:  # pylint: disable=too-many-instance-attributes
    """Un monitor fisico con la sua geometria nel desktop virtuale."""

    index: int  # numero assegnato da mss (1, 2, ...)
    left: int
    top: int
    width: int
    height: int
    primary: bool
    internal: bool | None  # None se il tipo di collegamento non è noto
    name: str

    @property
    def geometry(self) -> dict:
        """Area da catturare con mss."""
        return {"left": self.left, "top": self.top, "width": self.width, "height": self.height}

    @property
    def kind(self) -> str:
        """Tipo di monitor, per i messaggi."""
        if self.internal is None:
            return "sconosciuto"
        return "integrato" if self.internal else "esterno"


def validate_selector(selector: str) -> str:
    """Normalizza un selettore (numero o ruolo) o solleva ValueError."""
    value = selector.strip().lower()
    if value.isdigit() and int(value) > 0:
        return value
    if value in ROLES:
        return value
    raise ValueError(
        f"Monitor '{selector.strip()}' non valido: usa un numero (1, 2, ...) "
        f"oppure uno tra {', '.join(ROLES)}."
    )


def matches(monitor: Monitor, selector: str, monitors: list[Monitor]) -> bool:
    """Indica se il monitor corrisponde al selettore (già validato)."""
    if selector.isdigit():
        return monitor.index == int(selector)
    rules = {
        "all": lambda: True,
        "primary": lambda: monitor.primary,
        "secondary": lambda: not monitor.primary,
        "internal": lambda: monitor.internal is True,
        "external": lambda: monitor.internal is False,
        "left": lambda: monitor.left == min(m.left for m in monitors),
        "right": lambda: (
            monitor.left + monitor.width == max(m.left + m.width for m in monitors)
        ),
    }
    return rules[selector]()


def select(monitors: list[Monitor], selectors: list[str]) -> list[Monitor]:
    """Monitor che corrispondono ad almeno un selettore, nell'ordine di rilevamento."""
    return [m for m in monitors if any(matches(m, s, monitors) for s in selectors)]


def detect(sct: mss.base.MSSBase) -> list[Monitor]:
    """Elenca i monitor collegati."""
    connections = _windows_connections()
    result = []
    for index, info in enumerate(sct.monitors[1:], start=1):
        device = (info.get("unique_id") or "").lower()
        internal, friendly = connections.get(device, (None, ""))
        if not friendly and internal:
            friendly = "Schermo integrato"
        result.append(Monitor(
            index=index,
            left=info["left"],
            top=info["top"],
            width=info["width"],
            height=info["height"],
            primary=bool(info.get("is_primary", False)),
            internal=internal,
            name=friendly or info.get("name") or f"Monitor {index}",
        ))
    return result


def describe(monitors: list[Monitor]) -> list[str]:
    """Una riga leggibile per ogni monitor, con i ruoli che gli corrispondono."""
    lines = []
    for monitor in monitors:
        roles = [
            role for role in ROLES
            if role != "all" and matches(monitor, role, monitors)
        ]
        lines.append(
            f"  {monitor.index}: {monitor.name} - {monitor.width}x{monitor.height} "
            f"in ({monitor.left}, {monitor.top}), {monitor.kind}"
            + (f" [{', '.join(roles)}]" if roles else "")
        )
    return lines


# --- Tipo di collegamento (integrato o esterno) tramite l'API Display Config ---

_QDC_ONLY_ACTIVE_PATHS = 0x2
_GET_TARGET_NAME = 2
_INTERNAL_TECHNOLOGIES = {
    0x80000000,  # DISPLAYCONFIG_OUTPUT_TECHNOLOGY_INTERNAL
    11,  # DISPLAYPORT_EMBEDDED (eDP, tipico dei portatili)
    13,  # UDI_EMBEDDED
}


class _LUID(ctypes.Structure):
    _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]


class _PathSourceInfo(ctypes.Structure):
    _fields_ = [
        ("adapterId", _LUID), ("id", ctypes.c_uint32),
        ("modeInfoIdx", ctypes.c_uint32), ("statusFlags", ctypes.c_uint32),
    ]


class _PathTargetInfo(ctypes.Structure):
    _fields_ = [
        ("adapterId", _LUID), ("id", ctypes.c_uint32), ("modeInfoIdx", ctypes.c_uint32),
        ("outputTechnology", ctypes.c_uint32), ("rotation", ctypes.c_uint32),
        ("scaling", ctypes.c_uint32), ("refreshNumerator", ctypes.c_uint32),
        ("refreshDenominator", ctypes.c_uint32), ("scanLineOrdering", ctypes.c_uint32),
        ("targetAvailable", wintypes.BOOL), ("statusFlags", ctypes.c_uint32),
    ]


class _PathInfo(ctypes.Structure):
    _fields_ = [
        ("sourceInfo", _PathSourceInfo), ("targetInfo", _PathTargetInfo),
        ("flags", ctypes.c_uint32),
    ]


class _ModeInfo(ctypes.Structure):
    # L'unione con i dettagli della modalità non serve: basta che la dimensione sia giusta.
    _fields_ = [
        ("infoType", ctypes.c_uint32), ("id", ctypes.c_uint32),
        ("adapterId", _LUID), ("mode", ctypes.c_uint64 * 6),
    ]


class _DeviceInfoHeader(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32), ("size", ctypes.c_uint32),
        ("adapterId", _LUID), ("id", ctypes.c_uint32),
    ]


class _TargetDeviceName(ctypes.Structure):
    _fields_ = [
        ("header", _DeviceInfoHeader), ("flags", ctypes.c_uint32),
        ("outputTechnology", ctypes.c_uint32), ("edidManufactureId", ctypes.c_uint16),
        ("edidProductCodeId", ctypes.c_uint16), ("connectorInstance", ctypes.c_uint32),
        ("monitorFriendlyDeviceName", ctypes.c_wchar * 64),
        ("monitorDevicePath", ctypes.c_wchar * 128),
    ]


def _windows_connections() -> dict[str, tuple[bool, str]]:
    """
    Associa il percorso del dispositivo di ogni monitor attivo a (integrato, nome).
    Il percorso coincide con lo unique_id fornito da mss. In caso di errore
    restituisce un dizionario vuoto e i ruoli internal/external non corrispondono.
    """
    if sys.platform != "win32":
        return {}
    try:
        user32 = ctypes.windll.user32
        path_count, mode_count = ctypes.c_uint32(), ctypes.c_uint32()
        if user32.GetDisplayConfigBufferSizes(
            _QDC_ONLY_ACTIVE_PATHS, ctypes.byref(path_count), ctypes.byref(mode_count)
        ):
            return {}
        paths = (_PathInfo * path_count.value)()
        modes = (_ModeInfo * mode_count.value)()
        if user32.QueryDisplayConfig(
            _QDC_ONLY_ACTIVE_PATHS, ctypes.byref(path_count), paths,
            ctypes.byref(mode_count), modes, None,
        ):
            return {}

        result = {}
        for path in paths[:path_count.value]:
            target = _TargetDeviceName()
            target.header.type = _GET_TARGET_NAME
            target.header.size = ctypes.sizeof(_TargetDeviceName)
            target.header.adapterId = path.targetInfo.adapterId
            target.header.id = path.targetInfo.id
            if user32.DisplayConfigGetDeviceInfo(ctypes.byref(target)):
                continue
            internal = path.targetInfo.outputTechnology in _INTERNAL_TECHNOLOGIES
            result[target.monitorDevicePath.lower()] = (
                internal, target.monitorFriendlyDeviceName
            )
        return result
    except (AttributeError, OSError):
        return {}
