"""
Audio: estado de volumen compartido y puente WASAPI de baja latencia.

El puente copia la entrada de audio de la capturadora hacia la salida
predeterminada de Windows, multiplicada por el volumen actual.
"""

import numpy as np
import sounddevice as sd

from aurora_viewer.constants import (
    AUDIO_CHANNELS,
    AUDIO_DTYPE,
    AUDIO_LATENCY,
    AUDIO_SAMPLERATE,
    UNMUTE_FALLBACK_VOLUME,
)
from aurora_viewer.core.devices import get_wasapi_hostapi_index


class AudioState:
    """
    Estado de volumen compartido entre la interfaz y el hilo de audio.

    Atributos:
        volume      -> Nivel de volumen entre 0.0 y 1.0.
        muted       -> True si el audio está silenciado.
        prev_volume -> Último volumen distinto de cero (para restaurar al quitar el silencio).
    """

    def __init__(self):
        """Inicializa el estado con volumen máximo y sin silencio."""
        self.volume = 1.0
        self.muted = False
        self.prev_volume = 1.0

    @property
    def effective_volume(self):
        """Volumen realmente aplicado (0.0 si está silenciado)."""
        return 0.0 if self.muted else self.volume

    def set_volume(self, vol):
        """
        Fija el volumen (limitado a 0.0-1.0).

        Un volumen 0 equivale a silencio; cualquier valor mayor se recuerda
        como último volumen válido.
        """
        vol = max(0.0, min(1.0, float(vol)))
        self.volume = vol
        self.muted = vol == 0.0
        if vol > 0.0:
            self.prev_volume = vol

    def toggle_mute(self):
        """Alterna el silencio; al quitarlo restaura el volumen previo si estaba en 0."""
        if self.muted or self.volume == 0.0:
            self.muted = False
            if self.volume == 0.0:
                self.volume = self.prev_volume or UNMUTE_FALLBACK_VOLUME
        else:
            self.muted = True


def start_audio_stream(audio_idx, audio_state):
    """
    Inicia el puente de audio WASAPI de baja latencia aplicando la ganancia actual.

    audio_idx   -> Índice del dispositivo de entrada (sounddevice).
    audio_state -> Instancia de AudioState consultada en cada bloque de audio.

    Devuelve el sd.Stream ya iniciado.
    """
    hostapi_idx = get_wasapi_hostapi_index()
    out_idx = sd.query_hostapis(hostapi_idx)["default_output_device"]

    def audio_callback(indata, outdata, frames, time_info, status):
        """Copia el flujo de entrada multiplicado por el volumen configurado hacia la salida."""
        gain = 0.0 if audio_state.muted else audio_state.volume
        np.multiply(indata, gain, out=outdata)

    stream = sd.Stream(
        device=(audio_idx, out_idx),
        samplerate=AUDIO_SAMPLERATE,
        channels=AUDIO_CHANNELS,
        dtype=AUDIO_DTYPE,
        latency=AUDIO_LATENCY,
        blocksize=0,
        extra_settings=sd.WasapiSettings(auto_convert=True),
        callback=audio_callback,
    )
    stream.start()
    return stream


def stop_audio_stream(stream):
    """Detiene y cierra el puente de audio si existe."""
    if stream is not None:
        stream.stop()
        stream.close()
