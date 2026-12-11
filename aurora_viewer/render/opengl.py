"""
Acceso a OpenGL (pipeline fijo) directamente desde opengl32.dll con ctypes.

    - Constantes GL usadas por el programa.
    - load_opengl(): declara las firmas de las funciones nativas.
    - VideoTexture: textura 2D donde se sube cada fotograma BGRA.
"""

import ctypes

# ---------------------------------------------------------------------------
# Constantes OpenGL
# ---------------------------------------------------------------------------
GL_COLOR_BUFFER_BIT = 0x00004000
GL_TEXTURE_2D = 0x0DE1
GL_TEXTURE_MIN_FILTER = 0x2801
GL_TEXTURE_MAG_FILTER = 0x2800
GL_TEXTURE_WRAP_S = 0x2802
GL_TEXTURE_WRAP_T = 0x2803
GL_LINEAR = 0x2601
GL_CLAMP_TO_EDGE = 0x812F
GL_UNPACK_ALIGNMENT = 0x0CF5
GL_RGBA8 = 0x8058
GL_BGRA = 0x80E1
GL_UNSIGNED_BYTE = 0x1401
GL_LINES = 0x0001
GL_LINE_STRIP = 0x0003
GL_TRIANGLE_FAN = 0x0006
GL_QUADS = 0x0007
GL_BLEND = 0x0BE2
GL_SRC_ALPHA = 0x0302
GL_ONE_MINUS_SRC_ALPHA = 0x0303


def load_opengl():
    """Configura las firmas de las funciones nativas de opengl32.dll y devuelve la librería."""
    gl = ctypes.windll.opengl32
    gl.glViewport.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    gl.glClearColor.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    gl.glClear.argtypes = [ctypes.c_uint]
    gl.glEnable.argtypes = [ctypes.c_uint]
    gl.glDisable.argtypes = [ctypes.c_uint]
    gl.glBlendFunc.argtypes = [ctypes.c_uint, ctypes.c_uint]
    gl.glColor4f.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    gl.glLineWidth.argtypes = [ctypes.c_float]
    gl.glGenTextures.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_uint)]
    gl.glDeleteTextures.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_uint)]
    gl.glBindTexture.argtypes = [ctypes.c_uint, ctypes.c_uint]
    gl.glTexParameteri.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_int]
    gl.glPixelStorei.argtypes = [ctypes.c_uint, ctypes.c_int]
    gl.glTexImage2D.argtypes = [
        ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p,
    ]
    gl.glTexSubImage2D.argtypes = [
        ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p,
    ]
    gl.glBegin.argtypes = [ctypes.c_uint]
    gl.glEnd.argtypes = []
    gl.glTexCoord2f.argtypes = [ctypes.c_float, ctypes.c_float]
    gl.glVertex2f.argtypes = [ctypes.c_float, ctypes.c_float]
    return gl


def init_gl_state(gl):
    """Aplica el estado inicial de OpenGL: fondo negro, texturas activas y alineación de 4 bytes."""
    gl.glClearColor(0.0, 0.0, 0.0, 1.0)
    gl.glEnable(GL_TEXTURE_2D)
    gl.glPixelStorei(GL_UNPACK_ALIGNMENT, 4)


class VideoTexture:
    """
    Textura 2D que contiene el último fotograma de video (BGRA).

    La primera vez (o si cambia la resolución) se reserva la textura con
    glTexImage2D; después solo se actualiza su contenido con glTexSubImage2D.
    """

    def __init__(self, gl):
        """Crea la textura con filtrado lineal y bordes ajustados."""
        self.gl = gl
        self.width = 0
        self.height = 0
        self.tex_id = ctypes.c_uint(0)
        gl.glGenTextures(1, ctypes.byref(self.tex_id))
        gl.glBindTexture(GL_TEXTURE_2D, self.tex_id.value)
        gl.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        gl.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        gl.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)

    def upload(self, frame):
        """Sube un fotograma BGRA (numpy uint8, alto x ancho x 4) a la textura."""
        fh, fw = frame.shape[:2]
        data_ptr = ctypes.c_void_p(frame.ctypes.data)
        if fw != self.width or fh != self.height:
            self.width, self.height = fw, fh
            self.gl.glTexImage2D(
                GL_TEXTURE_2D, 0, GL_RGBA8, self.width, self.height, 0,
                GL_BGRA, GL_UNSIGNED_BYTE, data_ptr,
            )
        else:
            self.gl.glTexSubImage2D(
                GL_TEXTURE_2D, 0, 0, 0, self.width, self.height,
                GL_BGRA, GL_UNSIGNED_BYTE, data_ptr,
            )

    def delete(self):
        """Libera la textura de la GPU."""
        self.gl.glDeleteTextures(1, ctypes.byref(self.tex_id))
