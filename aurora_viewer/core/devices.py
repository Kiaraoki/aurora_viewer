"""
Enumeración de dispositivos de captura.

    - Video: dispositivos DirectShow (vía cv2_enumerate_cameras).
    - Audio: entradas disponibles bajo la API WASAPI de Windows.
"""

import cv2
import sounddevice as sd
from cv2_enumerate_cameras import enumerate_cameras


def get_wasapi_hostapi_index():
    """Devuelve el índice de la API Windows WASAPI o la API predeterminada."""
    for idx, api in enumerate(sd.query_hostapis()):
        if "WASAPI" in api["name"].upper():
            return idx
    return sd.default.hostapi


def list_video_devices():
    """
    Enumera los dispositivos de captura de video disponibles en DirectShow.

    Devuelve una lista de diccionarios: {"index": int, "backend": int, "name": str}
    """
    devices = []
    for cam in enumerate_cameras(cv2.CAP_DSHOW):
        devices.append({
            "index": cam.index,
            "backend": cam.backend,
            "name": cam.name,
        })
    return devices


def list_audio_devices(reinit=False):
    """
    Enumera los dispositivos de entrada de audio disponibles bajo WASAPI.

    Si reinit es True se reinicia PortAudio para detectar dispositivos
    conectados después de abrir el programa.

    Devuelve una lista de diccionarios: {"index": int, "name": str}
    """
    if reinit:
        sd._terminate()
        sd._initialize()

    hostapi_idx = get_wasapi_hostapi_index()
    devices = []
    for idx, dev in enumerate(sd.query_devices()):
        if dev["hostapi"] == hostapi_idx and dev["max_input_channels"] > 0:
            devices.append({"index": idx, "name": dev["name"]})
    return devices
