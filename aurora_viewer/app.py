"""
Arranque de Aurora's Viewer.

Orden de inicio:
    1. Activar el escalado DPI por monitor (antes de crear cualquier ventana).
    2. Crear la ventana de configuración y entrar en su bucle de eventos.
"""

from aurora_viewer.system.win32 import enable_dpi_awareness
from aurora_viewer.ui.launcher import LauncherApp


def main():
    """Función principal de la aplicación."""
    enable_dpi_awareness()
    app = LauncherApp()
    app.run()
