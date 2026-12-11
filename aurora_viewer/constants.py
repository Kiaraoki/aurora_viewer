"""
Constantes globales de Aurora's Viewer.

Todos los valores "ajustables" del programa viven aquí para que cualquier
cambio (textos, tiempos de animación, opciones de los menús, parámetros de
audio...) se haga en un único lugar sin tocar la lógica.
"""

# ---------------------------------------------------------------------------
# Identidad de la aplicación
# ---------------------------------------------------------------------------
APP_NAME = "Aurora's Viewer"
APP_VERSION = "1.0.0"

# Título de la ventana de configuración (Tkinter).
LAUNCHER_TITLE = APP_NAME
# Tamaño fijo de la ventana de configuración.
LAUNCHER_GEOMETRY = "380x430"
# Título de la ventana del visor (GLFW).
VIEWER_WINDOW_TITLE = "Aurora's Viewer"

# ---------------------------------------------------------------------------
# Archivo de configuración
# ---------------------------------------------------------------------------
CONFIG_FILENAME = "config.json"

# ---------------------------------------------------------------------------
# Opciones de los menús desplegables
# ---------------------------------------------------------------------------
RESOLUTION_OPTIONS = ["1920x1080", "1280x720", "2560x1440"]
DEFAULT_RESOLUTION = "1920x1080"

FPS_OPTIONS = ["60", "30", "120"]
DEFAULT_FPS = "60"

# Modos de sincronización de presentación.
SYNC_DWM_FAST = "DWM Rápido (Sin tearing)"
SYNC_OFF = "Desactivado (Latencia mínima)"
SYNC_VSYNC = "VSync clásico"
SYNC_OPTIONS = [SYNC_DWM_FAST, SYNC_OFF, SYNC_VSYNC]
DEFAULT_SYNC = SYNC_DWM_FAST

# Texto de la opción "sin audio" en el menú de audio.
NO_AUDIO_LABEL = "(Sin audio)"

# ---------------------------------------------------------------------------
# Ventana del visor
# ---------------------------------------------------------------------------
# Fracción del monitor que ocupa la ventana en modo ventana.
WINDOWED_SCALE = 0.75
# Monitor por defecto si no se detecta ninguno.
FALLBACK_MONITOR = {"left": 0, "top": 0, "width": 1920, "height": 1080}
# Tiempo máximo entre dos clics para considerarlo doble clic (segundos).
DOUBLE_CLICK_SECONDS = 0.35
# Tiempo máximo de espera por un fotograma nuevo en el bucle principal (segundos).
FRAME_WAIT_TIMEOUT = 0.016

# ---------------------------------------------------------------------------
# Barra flotante de volumen (overlay)
# ---------------------------------------------------------------------------
# Tiempo que la barra permanece totalmente visible tras mover el ratón.
OVERLAY_HOLD_SECONDS = 1.4
# Duración del desvanecido de la barra.
OVERLAY_FADE_SECONDS = 0.6
# Momento en que se oculta el cursor (al terminar el desvanecido).
CURSOR_HIDE_SECONDS = OVERLAY_HOLD_SECONDS + OVERLAY_FADE_SECONDS
# Incremento de volumen por cada paso de la rueda del ratón.
SCROLL_VOLUME_STEP = 0.05

# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------
AUDIO_SAMPLERATE = 48000
AUDIO_CHANNELS = 2
AUDIO_DTYPE = "float32"
AUDIO_LATENCY = "low"
# Volumen al que se vuelve al quitar el silencio si no había un volumen previo.
UNMUTE_FALLBACK_VOLUME = 0.5

# ---------------------------------------------------------------------------
# Captura de video
# ---------------------------------------------------------------------------
CAPTURE_FOURCC = "YUY2"
CAPTURE_BUFFER_SIZE = 1
# Pausa del hilo de captura cuando la lectura falla (segundos).
CAPTURE_RETRY_SLEEP = 0.002
# Tiempo máximo para esperar el cierre del hilo de captura (segundos).
CAPTURE_STOP_TIMEOUT = 1.0
