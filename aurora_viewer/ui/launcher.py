"""
Ventana de configuración de Aurora's Viewer (Tkinter).

Permite elegir dispositivo de video, audio, monitor, resolución, FPS, modo
de sincronización y pantalla completa; guardar estas opciones en
config.json y abrir el visor.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from aurora_viewer import settings
from aurora_viewer.constants import (
    COLOR_MATRIX_OPTIONS,
    COLOR_RANGE_OPTIONS,
    DEFAULT_COLOR_MATRIX,
    DEFAULT_COLOR_RANGE,
    DEFAULT_FPS,
    DEFAULT_RESOLUTION,
    DEFAULT_SYNC,
    FALLBACK_MONITOR,
    FPS_OPTIONS,
    LAUNCHER_GEOMETRY,
    LAUNCHER_TITLE,
    NO_AUDIO_LABEL,
    RESOLUTION_OPTIONS,
    SYNC_OPTIONS,
)
from aurora_viewer.core.audio import AudioState
from aurora_viewer.core.devices import list_audio_devices, list_video_devices
from aurora_viewer.system.win32 import list_monitors
from aurora_viewer.ui.advanced_dialog import AdvancedOptionsDialog
from aurora_viewer.viewer.session import LauncherHooks, ViewerOptions, ViewerSession

# Ancho (en caracteres) de los menús de dispositivos.
DEVICE_COMBO_WIDTH = 45
SYNC_COMBO_WIDTH = 30
BUTTON_WIDTH = 18


class LauncherApp:
    """Ventana principal de configuración."""

    def __init__(self):
        """Crea la ventana, sus controles, detecta dispositivos y carga la configuración guardada."""
        self.audio_state = AudioState()
        self.video_devices = []
        self.audio_devices = []
        self.monitors = []

        self.root = tk.Tk()
        self.root.title(LAUNCHER_TITLE)
        self.root.geometry(LAUNCHER_GEOMETRY)
        self.root.resizable(False, False)

        # Variables de opciones avanzadas (editables en un diálogo aparte).
        self.color_range_var = tk.StringVar(value=DEFAULT_COLOR_RANGE)
        self.color_matrix_var = tk.StringVar(value=DEFAULT_COLOR_MATRIX)
        self._advanced_dialog = None

        self._build_widgets()
        self.refresh_devices(reinit_audio=False)
        self.load_config()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _build_widgets(self):
        """Crea y coloca todos los controles de la ventana (de arriba a abajo)."""
        root = self.root

        # --- Dispositivos -------------------------------------------------
        tk.Label(root, text="Dispositivo de Video:").pack(pady=(10, 0))
        self.video_combo = ttk.Combobox(root, width=DEVICE_COMBO_WIDTH, state="readonly")
        self.video_combo.pack()

        tk.Label(root, text="Dispositivo de Audio (WASAPI):").pack(pady=(8, 0))
        self.audio_combo = ttk.Combobox(root, width=DEVICE_COMBO_WIDTH, state="readonly")
        self.audio_combo.pack()

        tk.Label(root, text="Monitor de salida:").pack(pady=(8, 0))
        self.monitor_combo = ttk.Combobox(root, width=DEVICE_COMBO_WIDTH, state="readonly")
        self.monitor_combo.pack()

        tk.Button(
            root, text="Recargar dispositivos y monitores", command=self.refresh_devices
        ).pack(pady=(8, 4))

        # --- Formato de captura -------------------------------------------
        tk.Label(root, text="Resolución:").pack(pady=(4, 0))
        self.res_combo = ttk.Combobox(root, values=RESOLUTION_OPTIONS, state="readonly")
        self.res_combo.set(DEFAULT_RESOLUTION)
        self.res_combo.pack()

        tk.Label(root, text="Framerate (FPS):").pack(pady=(8, 0))
        self.fps_combo = ttk.Combobox(root, values=FPS_OPTIONS, state="readonly")
        self.fps_combo.set(DEFAULT_FPS)
        self.fps_combo.pack()

        # --- Presentación -------------------------------------------------
        tk.Label(root, text="Sincronización:").pack(pady=(8, 0))
        self.sync_combo = ttk.Combobox(root, values=SYNC_OPTIONS, state="readonly", width=SYNC_COMBO_WIDTH)
        self.sync_combo.set(DEFAULT_SYNC)
        self.sync_combo.pack()

        self.fs_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            root, text="Iniciar en pantalla completa (F, doble clic o Esc)", variable=self.fs_var
        ).pack(pady=8)

        # --- Acciones -----------------------------------------------------
        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=4)

        tk.Button(
            btn_frame, text="Guardar opciones", command=self.save_config, width=BUTTON_WIDTH
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(
            btn_frame, text="Abrir Capturadora", command=self.launch_viewer, width=BUTTON_WIDTH
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            root,
            text="Opciones avanzadas...",
            command=self.open_advanced_options,
            relief=tk.FLAT,
            bd=0,
            fg="#0066cc",
            activeforeground="#004c99",
            cursor="hand2",
        ).pack(pady=(4, 8))

    def open_advanced_options(self):
        """Abre (o enfoca si ya está abierto) el diálogo de opciones avanzadas."""
        if self._advanced_dialog is not None and self._advanced_dialog.winfo_exists():
            self._advanced_dialog.lift()
            self._advanced_dialog.focus_force()
            return
        self._advanced_dialog = AdvancedOptionsDialog(
            self.root, self.color_range_var, self.color_matrix_var
        )

    # ------------------------------------------------------------------
    # Dispositivos
    # ------------------------------------------------------------------
    def refresh_devices(self, reinit_audio=True):
        """Actualiza los menús desplegables de video, audio y monitores detectados."""
        self.video_devices = list_video_devices()
        video_names = [d["name"] for d in self.video_devices]
        self.video_combo["values"] = video_names
        self.video_combo.set(video_names[0] if video_names else "")

        self.audio_devices = list_audio_devices(reinit=reinit_audio)
        audio_names = [NO_AUDIO_LABEL] + [d["name"] for d in self.audio_devices]
        self.audio_combo["values"] = audio_names
        self.audio_combo.set(audio_names[1] if len(audio_names) > 1 else NO_AUDIO_LABEL)

        self.monitors = list_monitors()
        monitor_labels = [m["label"] for m in self.monitors]
        self.monitor_combo["values"] = monitor_labels
        self.monitor_combo.set(monitor_labels[0] if monitor_labels else "")

    # ------------------------------------------------------------------
    # Configuración persistente
    # ------------------------------------------------------------------
    def save_config(self):
        """Guarda las opciones seleccionadas y el nivel de volumen en config.json."""
        config = {
            "video": self.video_combo.get(),
            "audio": self.audio_combo.get(),
            "monitor": self.monitor_combo.get(),
            "resolution": self.res_combo.get(),
            "fps": self.fps_combo.get(),
            "sync_mode": self.sync_combo.get(),
            "fullscreen": self.fs_var.get(),
            "volume": round(self.audio_state.volume, 3),
            "color_range": self.color_range_var.get(),
            "color_matrix": self.color_matrix_var.get(),
        }
        try:
            settings.save_settings(config)
            messagebox.showinfo("Configuración", "Opciones guardadas correctamente.")
        except OSError as exc:
            messagebox.showerror("Error", f"No se pudo guardar la configuración: {exc}")

    def load_config(self):
        """Carga las opciones guardadas desde config.json si el archivo existe."""
        config = settings.load_settings()
        if config is None:
            return

        # Solo se aplican valores que sigan existiendo en los menús actuales.
        combos = (
            ("video", self.video_combo),
            ("audio", self.audio_combo),
            ("monitor", self.monitor_combo),
            ("resolution", self.res_combo),
            ("fps", self.fps_combo),
            ("sync_mode", self.sync_combo),
        )
        for key, combo in combos:
            if config.get(key) in combo["values"]:
                combo.set(config[key])

        if isinstance(config.get("fullscreen"), bool):
            self.fs_var.set(config["fullscreen"])
        if isinstance(config.get("volume"), (int, float)):
            self.audio_state.set_volume(config["volume"])
        if config.get("color_range") in COLOR_RANGE_OPTIONS:
            self.color_range_var.set(config["color_range"])
        if config.get("color_matrix") in COLOR_MATRIX_OPTIONS:
            self.color_matrix_var.set(config["color_matrix"])

    # ------------------------------------------------------------------
    # Visor
    # ------------------------------------------------------------------
    def _collect_viewer_options(self):
        """
        Reúne las opciones elegidas en un ViewerOptions.

        Devuelve None (y muestra un error) si no hay dispositivo de video válido.
        """
        vid_idx = self.video_combo.current()
        if vid_idx < 0 or vid_idx >= len(self.video_devices):
            messagebox.showerror("Error", "Selecciona un dispositivo de video.")
            return None

        width, height = map(int, self.res_combo.get().split("x"))

        mon_idx = self.monitor_combo.current()
        if 0 <= mon_idx < len(self.monitors):
            monitor = self.monitors[mon_idx]
        else:
            monitor = dict(FALLBACK_MONITOR)

        # El índice 0 del menú de audio es "(Sin audio)".
        aud_sel = self.audio_combo.current()
        audio_device_index = None
        if aud_sel > 0 and (aud_sel - 1) < len(self.audio_devices):
            audio_device_index = self.audio_devices[aud_sel - 1]["index"]

        return ViewerOptions(
            cam_info=self.video_devices[vid_idx],
            width=width,
            height=height,
            fps=int(self.fps_combo.get()),
            sync_mode=self.sync_combo.get(),
            monitor=monitor,
            fullscreen=self.fs_var.get(),
            audio_device_index=audio_device_index,
            color_range=self.color_range_var.get(),
            color_matrix=self.color_matrix_var.get(),
        )

    def _make_hooks(self):
        """Crea las funciones con las que el visor interactúa con esta ventana."""

        def hide_launcher():
            """Oculta la ventana de configuración mientras el visor está abierto."""
            self.root.withdraw()
            self.root.update()

        return LauncherHooks(
            show_error=messagebox.showerror,
            show_warning=messagebox.showwarning,
            hide_launcher=hide_launcher,
            restore_launcher=self.root.deiconify,
        )

    def launch_viewer(self):
        """Abre el visor con las opciones actuales (bloquea hasta cerrarlo)."""
        options = self._collect_viewer_options()
        if options is None:
            return
        ViewerSession(options, self.audio_state, self._make_hooks()).run()

    # ------------------------------------------------------------------
    # Ciclo de vida
    # ------------------------------------------------------------------
    def run(self):
        """Inicia el bucle de eventos de Tkinter."""
        self.root.mainloop()
