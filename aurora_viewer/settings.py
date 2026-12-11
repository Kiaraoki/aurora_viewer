"""
Persistencia de la configuración del usuario (config.json).

Este módulo solo sabe leer y escribir un diccionario en disco; no conoce la
interfaz gráfica. La ventana de configuración decide qué guardar y cómo
aplicar lo que se carga.

Formato del archivo:
    {
      "video": str, "audio": str, "monitor": str,
      "resolution": str, "fps": str, "sync_mode": str,
      "fullscreen": bool, "volume": float
    }
"""

import json
import os
import sys

from aurora_viewer.constants import CONFIG_FILENAME


def get_base_dir():
    """Devuelve la carpeta del ejecutable (si está compilado) o la raíz del proyecto."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    # aurora_viewer/settings.py -> carpeta padre del paquete (donde está main.py).
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_config_path():
    """Devuelve la ruta completa del archivo config.json."""
    return os.path.join(get_base_dir(), CONFIG_FILENAME)


def save_settings(config):
    """
    Guarda el diccionario de configuración en config.json.

    Lanza OSError si no se puede escribir el archivo (lo gestiona quien llama).
    """
    with open(get_config_path(), "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def load_settings():
    """
    Lee config.json y devuelve su contenido como diccionario.

    Devuelve None si el archivo no existe o está dañado.
    """
    config_path = get_config_path()
    if not os.path.exists(config_path):
        return None

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None
