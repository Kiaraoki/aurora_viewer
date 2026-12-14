"""
Captura de video.

    - open_capture_device(): abre la capturadora por Media Foundation en formato YUY2 crudo.
    - FrameGrabber: hilo dedicado que lee y convierte fotogramas con doble búfer.
      La conversión YUY2 -> BGRA la realiza core/color.py según el rango y matriz elegidos.
"""

import threading
import time

import cv2
import numpy as np

from aurora_viewer.constants import (
    CAPTURE_BUFFER_SIZE,
    CAPTURE_FOURCC,
    CAPTURE_RETRY_SLEEP,
    CAPTURE_STOP_TIMEOUT,
    DEFAULT_COLOR_MATRIX,
    DEFAULT_COLOR_RANGE,
)
from aurora_viewer.core.color import YUY2Converter


def open_capture_device(cam_info, width, height, fps):
    """
    Abre el dispositivo de video y lo configura para entregar YUY2 crudo.

    cam_info -> Diccionario de list_video_devices() ({"index", "backend", "name"}).

    Devuelve el cv2.VideoCapture abierto, o None si no se pudo abrir.
    """
    cap = cv2.VideoCapture(cam_info["index"], cam_info["backend"])
    if not cap.isOpened():
        return None

    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*CAPTURE_FOURCC))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, fps)
    # Sin conversión RGB: recibimos el YUY2 crudo y lo convertimos nosotros.
    cap.set(cv2.CAP_PROP_CONVERT_RGB, 0)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, CAPTURE_BUFFER_SIZE)
    return cap


class FrameGrabber:
    """
    Lee fotogramas de la capturadora en un hilo dedicado con doble búfer BGRA.

    Uso desde el hilo de render:
        with grabber.lock:
            frame = grabber.latest_frame   # último fotograma BGRA
            fid = grabber.frame_id         # contador incremental
    new_frame_event se activa cada vez que hay un fotograma nuevo.
    """

    def __init__(
        self,
        cap,
        width,
        height,
        color_range=DEFAULT_COLOR_RANGE,
        color_matrix=DEFAULT_COLOR_MATRIX,
    ):
        """Inicializa el conversor de color, los búferes preasignados y la sincronización."""
        self.cap = cap
        self.width = width
        self.height = height
        self.running = True
        self.lock = threading.Lock()
        self.new_frame_event = threading.Event()
        self.latest_frame = None
        self.frame_id = 0
        self.write_idx = 0
        self.converter = YUY2Converter(width, height, color_range, color_matrix)
        self.bgra_buffers = [
            np.empty((height, width, 4), dtype=np.uint8),
            np.empty((height, width, 4), dtype=np.uint8),
        ]
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        """Arranca el hilo de lectura continua."""
        self.thread.start()

    def _run(self):
        """Captura y convierte cada fotograma a BGRA alternando entre dos búferes fijos."""
        expected_yuy2_size = self.width * self.height * 2
        while self.running:
            ret, frame = self.cap.read()
            if not ret or frame is None:
                time.sleep(CAPTURE_RETRY_SLEEP)
                continue

            if frame.size == expected_yuy2_size:
                # Caso normal: YUY2 crudo -> conversión propia según rango y matriz.
                dst = self.bgra_buffers[self.write_idx]
                self.converter.convert(frame, dst)
            elif frame.ndim == 3 and frame.shape[2] == 3:
                # El driver ya entregó BGR.
                dst = cv2.cvtColor(frame, cv2.COLOR_BGR2BGRA)
            elif frame.ndim == 3 and frame.shape[2] == 4:
                # El driver ya entregó BGRA.
                dst = np.ascontiguousarray(frame)
            else:
                # Escala de grises.
                dst = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGRA)

            with self.lock:
                self.latest_frame = dst
                self.frame_id += 1
                self.write_idx ^= 1
            self.new_frame_event.set()

    def stop(self):
        """Detiene el hilo de captura de forma ordenada."""
        self.running = False
        self.thread.join(timeout=CAPTURE_STOP_TIMEOUT)
