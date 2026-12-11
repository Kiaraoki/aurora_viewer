"""
Llamadas nativas a la API de Windows mediante ctypes.

Incluye:
    - Activación del escalado DPI por monitor.
    - Enumeración de monitores con sus coordenadas físicas reales.
    - Control de la resolución del temporizador del sistema (timeBeginPeriod).
"""

import ctypes


# ---------------------------------------------------------------------------
# Estructuras de la API de Windows
# ---------------------------------------------------------------------------
class RECT(ctypes.Structure):
    """Estructura de coordenadas de pantalla para la API de Windows."""
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class MONITORINFO(ctypes.Structure):
    """Estructura de información de monitor para GetMonitorInfoW."""
    _fields_ = [
        ("cbSize", ctypes.c_ulong),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", ctypes.c_ulong),
    ]


# Firma del callback que recibe EnumDisplayMonitors.
MONITORENUMPROC = ctypes.WINFUNCTYPE(
    ctypes.c_int,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.POINTER(RECT),
    ctypes.c_longlong,
)

# Bandera de MONITORINFO.dwFlags que indica el monitor principal.
MONITORINFOF_PRIMARY = 1
# DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
# Resolución del temporizador del sistema en milisegundos.
TIMER_RESOLUTION_MS = 1


# ---------------------------------------------------------------------------
# DPI
# ---------------------------------------------------------------------------
def enable_dpi_awareness():
    """Activa el escalado DPI por monitor en Windows para coordenadas físicas exactas."""
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(
            ctypes.c_void_p(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)
        )
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()


# ---------------------------------------------------------------------------
# Monitores
# ---------------------------------------------------------------------------
def list_monitors():
    """
    Obtiene la lista de monitores activos con sus coordenadas y dimensiones reales.

    Devuelve una lista de diccionarios:
        {"label": str, "left": int, "top": int, "width": int, "height": int}
    """
    detected = []

    def callback(h_monitor, hdc_monitor, lprc_monitor, dw_data):
        """Recopila dimensiones y bandera principal de cada monitor enumerado."""
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(h_monitor, ctypes.byref(info)):
            rect = info.rcMonitor
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            is_primary = bool(info.dwFlags & MONITORINFOF_PRIMARY)
            index = len(detected) + 1
            suffix = " [Principal]" if is_primary else ""
            detected.append({
                "label": f"Monitor {index} ({width}x{height}){suffix}",
                "left": rect.left,
                "top": rect.top,
                "width": width,
                "height": height,
            })
        return 1

    ctypes.windll.user32.EnumDisplayMonitors(0, 0, MONITORENUMPROC(callback), 0)
    return detected


# ---------------------------------------------------------------------------
# Temporizador de alta resolución
# ---------------------------------------------------------------------------
def begin_high_resolution_timer():
    """Sube la resolución del temporizador del sistema a 1 ms (esperas más precisas)."""
    ctypes.windll.winmm.timeBeginPeriod(TIMER_RESOLUTION_MS)


def end_high_resolution_timer():
    """Restaura la resolución del temporizador del sistema."""
    ctypes.windll.winmm.timeEndPeriod(TIMER_RESOLUTION_MS)
