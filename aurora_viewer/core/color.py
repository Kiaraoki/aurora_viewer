"""
Conversión de color YUY2 -> BGRA configurable por rango y matriz.

Cada fotograma entregado por la capturadora en formato YUY2 empaqueta 2 píxeles
en 4 bytes: [Y0, U(Cb), Y1, V(Cr)]. Este módulo:
    1. Desempaqueta Y, Cb y Cr a planos de resolución completa replicando la
       crominancia horizontalmente.
    2. Aplica el escalado de rango de entrada:
         - Limitado (16-235): Y en [16, 235] y Cb/Cr en [16, 240].
         - Completo (0-255):  Y y Cb/Cr en [0, 255].
    3. Convierte a BGR usando los coeficientes de la matriz elegida:
         - BT.709 (HD): Kr = 0.2126, Kb = 0.0722.
         - BT.601 (SD): Kr = 0.2990, Kb = 0.1140.
    4. Combina B, G, R y un canal alfa opaco (255) en un búfer BGRA preasignado.
"""

import cv2
import numpy as np

from aurora_viewer.constants import (
    COLOR_MATRIX_BT601,
    COLOR_MATRIX_BT709,
    COLOR_RANGE_FULL,
    COLOR_RANGE_LIMITED,
    DEFAULT_COLOR_MATRIX,
    DEFAULT_COLOR_RANGE,
)

# Pesos de luminancia (Kr, Kb) por estándar; Kg se deduce como 1 - Kr - Kb.
MATRIX_COEFFICIENTS = {
    COLOR_MATRIX_BT709: (0.2126, 0.0722),
    COLOR_MATRIX_BT601: (0.299, 0.114),
}


def compute_coefficients(color_range, color_matrix):
    """
    Calcula los factores y desplazamientos lineales para YUY2 -> BGR.

    Si recibe un valor desconocido de rango o matriz, recurre al valor
    predeterminado para evitar fallos con configuraciones antiguas o dañadas.
    """
    if color_range not in (COLOR_RANGE_LIMITED, COLOR_RANGE_FULL):
        color_range = DEFAULT_COLOR_RANGE
    if color_matrix not in MATRIX_COEFFICIENTS:
        color_matrix = DEFAULT_COLOR_MATRIX

    kr, kb = MATRIX_COEFFICIENTS[color_matrix]
    kg = 1.0 - kr - kb

    if color_range == COLOR_RANGE_LIMITED:
        y_scale = 255.0 / 219.0
        c_scale = 255.0 / 224.0
        y_offset = 16.0
    else:
        y_scale = 1.0
        c_scale = 1.0
        y_offset = 0.0

    # Pesos de crominancia ya multiplicados por el escalado de rango.
    b_cb = 2.0 * (1.0 - kb) * c_scale
    r_cr = 2.0 * (1.0 - kr) * c_scale
    g_cr = -2.0 * kr * (1.0 - kr) / kg * c_scale
    g_cb = -2.0 * kb * (1.0 - kb) / kg * c_scale

    # Desplazamientos constantes (restan el nivel negro de Y y el centro 128 de Cb/Cr).
    off_b = -y_scale * y_offset - b_cb * 128.0
    off_r = -y_scale * y_offset - r_cr * 128.0
    off_gc = -(g_cr + g_cb) * 128.0
    off_gy = -y_scale * y_offset

    return {
        "y_scale": y_scale,
        "y_offset": y_offset,
        "b_cb": b_cb,
        "r_cr": r_cr,
        "g_cr": g_cr,
        "g_cb": g_cb,
        "off_b": off_b,
        "off_r": off_r,
        "off_gc": off_gc,
        "off_gy": off_gy,
    }


class YUY2Converter:
    """
    Conversor YUY2 -> BGRA con búferes preasignados para cero asignaciones por fotograma.
    """

    def __init__(
        self,
        width,
        height,
        color_range=DEFAULT_COLOR_RANGE,
        color_matrix=DEFAULT_COLOR_MATRIX,
    ):
        """Preasigna los planos intermedios y calcula los coeficientes de color."""
        self.width = width
        self.height = height
        self.coeffs = compute_coefficients(color_range, color_matrix)

        # Planos de entrada Y, Cr, Cb y planos de salida B, G, R, A.
        self.y_buf = np.empty((height, width), dtype=np.uint8)
        self.cr_buf = np.empty((height, width), dtype=np.uint8)
        self.cb_buf = np.empty((height, width), dtype=np.uint8)
        self.b_buf = np.empty((height, width), dtype=np.uint8)
        self.g_buf = np.empty((height, width), dtype=np.uint8)
        self.r_buf = np.empty((height, width), dtype=np.uint8)
        self.alpha_buf = np.full((height, width), 255, dtype=np.uint8)

        # Búfer con signo de 16 bits para combinar las contribuciones de Cr y Cb en el canal G.
        self.chroma_g_buf = np.empty((height, width), dtype=np.int16)

    def convert(self, raw_frame, bgra_dst):
        """
        Convierte un fotograma YUY2 crudo al formato BGRA escribiendo en bgra_dst.
        """
        c = self.coeffs
        yuy2 = raw_frame.reshape(self.height, self.width, 2)

        # 1. Separar luminancia (Y) y duplicar crominancia (U en pares, V en impares).
        self.y_buf[:] = yuy2[:, :, 0]
        self.cr_buf[:, 0::2] = yuy2[:, 1::2, 1]
        self.cr_buf[:, 1::2] = yuy2[:, 1::2, 1]
        self.cb_buf[:, 0::2] = yuy2[:, 0::2, 1]
        self.cb_buf[:, 1::2] = yuy2[:, 0::2, 1]

        # 2. Calcular cada canal RGB con aritmética saturada de OpenCV (uint8).
        ys = c["y_scale"]
        cv2.addWeighted(self.y_buf, ys, self.cb_buf, c["b_cb"], c["off_b"], dst=self.b_buf)
        cv2.addWeighted(self.y_buf, ys, self.cr_buf, c["r_cr"], c["off_r"], dst=self.r_buf)

        # G necesita Y + Cr + Cb: primero combinamos Cr y Cb en int16 y luego sumamos Y.
        cv2.addWeighted(
            self.cr_buf,
            c["g_cr"],
            self.cb_buf,
            c["g_cb"],
            c["off_gc"],
            dst=self.chroma_g_buf,
            dtype=cv2.CV_16S,
        )
        cv2.addWeighted(
            self.y_buf,
            ys,
            self.chroma_g_buf,
            1.0,
            c["off_gy"],
            dst=self.g_buf,
            dtype=cv2.CV_8U,
        )

        # 3. Empaquetar los 4 planos en BGRA directamente en el búfer destino.
        cv2.merge([self.b_buf, self.g_buf, self.r_buf, self.alpha_buf], dst=bgra_dst)
