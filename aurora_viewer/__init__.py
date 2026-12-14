"""
Aurora's Viewer
===============

Visor de capturadora de video de baja latencia acelerado por GPU (OpenGL)
con puente de audio WASAPI y barra flotante de volumen.

Estructura del paquete
----------------------
    aurora_viewer/
    ├── app.py              -> Punto de arranque de la aplicación.
    ├── constants.py        -> Constantes y opciones configurables (textos, tiempos, valores).
    ├── settings.py         -> Lectura/escritura de config.json.
    ├── system/
    │   └── win32.py        -> Llamadas nativas de Windows (DPI, monitores, temporizador).
    ├── core/
    │   ├── audio.py        -> Estado de volumen y puente de audio WASAPI.
    │   ├── capture.py      -> Apertura del dispositivo de video y hilo de captura.
    │   ├── color.py        -> Conversión de color YUY2 a BGRA (rango y matriz).
    │   └── devices.py      -> Enumeración de dispositivos de video y audio.
    ├── render/
    │   ├── opengl.py       -> Carga de opengl32.dll, constantes GL y textura de video.
    │   ├── primitives.py   -> Figuras 2D (rectángulos, círculos, íconos, texto bitmap).
    │   ├── overlay.py      -> Barra flotante de volumen (geometría, dibujo, desvanecido).
    │   └── video.py        -> Dibujo del fotograma con relación de aspecto preservada.
    ├── viewer/
    │   └── session.py      -> Ventana GLFW del visor, eventos y bucle principal.
    └── ui/
        ├── advanced_dialog.py -> Diálogo modal de opciones avanzadas de color.
        └── launcher.py        -> Ventana de configuración (Tkinter).
"""

import os

# La captura usa Media Foundation (MSMF). Sin esta variable, OpenCV activa las
# transformaciones por hardware de MSMF y abrir la capturadora tarda más de
# 10 segundos. Tiene que definirse antes de que cualquier módulo importe cv2.
os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")

from aurora_viewer.constants import APP_NAME, APP_VERSION  # noqa: E402

__all__ = ["APP_NAME", "APP_VERSION"]
__version__ = APP_VERSION
