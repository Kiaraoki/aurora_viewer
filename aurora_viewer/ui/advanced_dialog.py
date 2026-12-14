"""
Diálogo modal de opciones avanzadas de color (Tkinter).

Mantiene la ventana principal simple ocultando las opciones técnicas de
rango y matriz de color hasta que el usuario pulse "Opciones avanzadas...".
"""

import tkinter as tk
from tkinter import ttk

from aurora_viewer.constants import (
    COLOR_MATRIX_OPTIONS,
    COLOR_RANGE_OPTIONS,
    DEFAULT_COLOR_MATRIX,
    DEFAULT_COLOR_RANGE,
)

COMBO_WIDTH = 30


class AdvancedOptionsDialog(tk.Toplevel):
    """Ventana secundaria para ajustar el rango y la matriz de color de entrada."""

    def __init__(self, parent, color_range_var, color_matrix_var):
        """Construye el diálogo modal y lo centra sobre la ventana padre."""
        super().__init__(parent)
        self.color_range_var = color_range_var
        self.color_matrix_var = color_matrix_var

        self.title("Opciones avanzadas")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._build_widgets()
        self._center_on_parent(parent)

    def _build_widgets(self):
        """Crea los selectores de color, el texto de ayuda y los botones."""
        container = tk.Frame(self, padx=12, pady=12)
        container.pack(fill=tk.BOTH, expand=True)

        tk.Label(container, text="Rango de color de entrada:").pack(anchor=tk.W)
        ttk.Combobox(
            container,
            textvariable=self.color_range_var,
            values=COLOR_RANGE_OPTIONS,
            state="readonly",
            width=COMBO_WIDTH,
        ).pack(fill=tk.X, pady=(2, 8))

        tk.Label(container, text="Matriz de color:").pack(anchor=tk.W)
        ttk.Combobox(
            container,
            textvariable=self.color_matrix_var,
            values=COLOR_MATRIX_OPTIONS,
            state="readonly",
            width=COMBO_WIDTH,
        ).pack(fill=tk.X, pady=(2, 10))

        help_text = (
            "Predeterminado: Limitado y BT.709, lo más común en capturadoras. "
            "Si los negros se ven demasiado oscuros o grisáceos, prueba cambiar "
            "el rango. Los cambios se aplican al abrir la capturadora; usa "
            "\"Guardar opciones\" para conservarlos."
        )
        tk.Label(
            container,
            text=help_text,
            fg="gray30",
            wraplength=300,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(0, 12))

        btn_frame = tk.Frame(container)
        btn_frame.pack(fill=tk.X)

        tk.Button(btn_frame, text="Restablecer", command=self._reset_defaults, width=13).pack(
            side=tk.LEFT
        )
        tk.Button(btn_frame, text="Cerrar", command=self.destroy, width=13).pack(side=tk.RIGHT)

    def _reset_defaults(self):
        """Restaura el rango y la matriz de color a los valores predeterminados."""
        self.color_range_var.set(DEFAULT_COLOR_RANGE)
        self.color_matrix_var.set(DEFAULT_COLOR_MATRIX)

    def _center_on_parent(self, parent):
        """Posiciona el diálogo centrado respecto a la ventana principal."""
        self.update_idletasks()
        parent.update_idletasks()
        dlg_w = self.winfo_width()
        dlg_h = self.winfo_height()
        x = parent.winfo_rootx() + (parent.winfo_width() - dlg_w) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - dlg_h) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
