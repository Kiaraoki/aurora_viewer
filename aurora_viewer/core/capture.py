"""
Captura de video.

    - open_capture_device(): abre la capturadora por DirectShow en formato YUY2 crudo.
    - convert_yuy2_full_range_bgra(): convierte YUY2 a BGRA en rango completo.
    - FrameGrabber: hilo dedicado que lee y convierte fotogramas con doble búfer.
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
)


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


def convert_yuy2_full_range_bgra(raw_frame, width, height, ycrcb_buf, bgr_buf, bgra_buf):
    """
    Convierte un fotograma YUY2 crudo a BGRA en rango completo reutilizando búferes.

    YUY2 empaqueta 2 píxeles en 4 bytes: Y0 U Y1 V. Se reconstruye una imagen
    YCrCb a resolución completa duplicando la crominancia y se convierte con OpenCV.
    """
    yuy2 = raw_frame.reshape(height, width, 2)
    # Luminancia (Y) de cada píxel.
    ycrcb_buf[:, :, 0] = yuy2[:, :, 0]
    # Cr (V) se encuentra en los píxeles impares; se replica en ambos píxeles del par.
    ycrcb_buf[:, 0::2, 1] = yuy2[:, 1::2, 1]
    ycrcb_buf[:, 1::2, 1] = yuy2[:, 1::2, 1]
    # Cb (U) se encuentra en los píxeles pares; se replica en ambos píxeles del par.
    ycrcb_buf[:, 0::2, 2] = yuy2[:, 0::2, 1]
    ycrcb_buf[:, 1::2, 2] = yuy2[:, 0::2, 1]
    cv2.cvtColor(ycrcb_buf, cv2.COLOR_YCrCb2BGR, dst=bgr_buf)
    cv2.cvtColor(bgr_buf, cv2.COLOR_BGR2BGRA, dst=bgra_buf)


class FrameGrabber:
    """
    Lee fotogramas de DirectShow en un hilo dedicado con doble búfer BGRA.

    Uso desde el hilo de render:
        with grabber.lock:
            frame = grabber.latest_frame   # último fotograma BGRA
            fid = grabber.frame_id         # contador incremental
    new_frame_event se activa cada vez que hay un fotograma nuevo.
    """

    def __init__(self, cap, width, height):
        """Inicializa los búferes preasignados y primitivas de sincronización de captura."""
        self.cap = cap
        self.width = width
        self.height = height
        self.running = True
        self.lock = threading.Lock()
        self.new_frame_event = threading.Event()
        self.latest_frame = None
        self.frame_id = 0
        self.write_idx = 0
        self.ycrcb_buf = np.empty((height, width, 3), dtype=np.uint8)
        self.bgr_buf = np.empty((height, width, 3), dtype=np.uint8)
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
                # Caso normal: YUY2 crudo -> conversión propia en rango completo.
                dst = self.bgra_buffers[self.write_idx]
                convert_yuy2_full_range_bgra(
                    frame, self.width, self.height, self.ycrcb_buf, self.bgr_buf, dst
                )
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
