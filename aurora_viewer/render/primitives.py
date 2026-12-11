"""
Primitivas de dibujo 2D en OpenGL usando coordenadas de píxel.

Todas las funciones reciben coordenadas con origen en la esquina superior
izquierda del framebuffer (fb_w x fb_h) y las convierten a NDC internamente.
Los colores se expresan como r, g, b, a en el rango 0.0-1.0.
"""

import math

from aurora_viewer.render.opengl import GL_LINE_STRIP, GL_LINES, GL_QUADS, GL_TRIANGLE_FAN

# Fuente bitmap de 3x5 píxeles para dígitos y el símbolo de porcentaje.
DIGIT_BITMAPS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "001", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
    "%": ("101", "001", "010", "100", "101"),
}

# Número de segmentos usados para aproximar curvas.
ROUNDED_CORNER_SEGMENTS = 8
CIRCLE_SEGMENTS = 24


def px_to_ndc(x, y, fb_w, fb_h):
    """Convierte coordenadas de píxel con origen superior izquierdo a coordenadas NDC."""
    return (x / fb_w) * 2.0 - 1.0, 1.0 - (y / fb_h) * 2.0


def draw_rounded_rect(gl, x, y, w, h, radius, fb_w, fb_h, r, g, b, a):
    """Dibuja un rectángulo relleno con esquinas redondeadas en OpenGL."""
    rad = min(radius, w * 0.5, h * 0.5)
    segments = ROUNDED_CORNER_SEGMENTS
    # Centro de cada esquina y su arco (ángulo inicial, ángulo final).
    corners = [
        (x + w - rad, y + rad, -math.pi * 0.5, 0.0),
        (x + w - rad, y + h - rad, 0.0, math.pi * 0.5),
        (x + rad, y + h - rad, math.pi * 0.5, math.pi),
        (x + rad, y + rad, math.pi, math.pi * 1.5),
    ]

    gl.glColor4f(r, g, b, a)
    gl.glBegin(GL_TRIANGLE_FAN)
    cx, cy = px_to_ndc(x + w * 0.5, y + h * 0.5, fb_w, fb_h)
    gl.glVertex2f(cx, cy)

    first_pt = None
    for ccx, ccy, start_ang, end_ang in corners:
        for i in range(segments + 1):
            ang = start_ang + (end_ang - start_ang) * (i / segments)
            vx = ccx + math.cos(ang) * rad
            vy = ccy + math.sin(ang) * rad
            nx, ny = px_to_ndc(vx, vy, fb_w, fb_h)
            if first_pt is None:
                first_pt = (nx, ny)
            gl.glVertex2f(nx, ny)

    # Cierra el abanico volviendo al primer vértice del contorno.
    if first_pt is not None:
        gl.glVertex2f(first_pt[0], first_pt[1])
    gl.glEnd()


def draw_circle(gl, cx, cy, radius, fb_w, fb_h, r, g, b, a):
    """Dibuja un círculo relleno centrado en coordenadas de píxel."""
    segments = CIRCLE_SEGMENTS
    gl.glColor4f(r, g, b, a)
    gl.glBegin(GL_TRIANGLE_FAN)
    ncx, ncy = px_to_ndc(cx, cy, fb_w, fb_h)
    gl.glVertex2f(ncx, ncy)
    for i in range(segments + 1):
        ang = (2.0 * math.pi * i) / segments
        nx, ny = px_to_ndc(cx + math.cos(ang) * radius, cy + math.sin(ang) * radius, fb_w, fb_h)
        gl.glVertex2f(nx, ny)
    gl.glEnd()


def draw_speaker_icon(gl, cx, cy, fb_w, fb_h, volume, muted, alpha):
    """Dibuja un ícono vectorial de altavoz con ondas o marca de silencio."""
    gl.glColor4f(1.0, 1.0, 1.0, 0.92 * alpha)

    gl.glBegin(GL_QUADS)
    # Cuerpo rectangular del altavoz.
    for px, py in (
        (cx - 10, cy - 4),
        (cx - 5, cy - 4),
        (cx - 5, cy + 4),
        (cx - 10, cy + 4),
    ):
        nx, ny = px_to_ndc(px, py, fb_w, fb_h)
        gl.glVertex2f(nx, ny)

    # Bocina (trapecio).
    for px, py in (
        (cx - 5, cy - 4),
        (cx + 1, cy - 9),
        (cx + 1, cy + 9),
        (cx - 5, cy + 4),
    ):
        nx, ny = px_to_ndc(px, py, fb_w, fb_h)
        gl.glVertex2f(nx, ny)
    gl.glEnd()

    gl.glLineWidth(2.0)
    if muted or volume <= 0.0:
        # Marca "X" roja de silencio.
        gl.glColor4f(1.0, 0.42, 0.42, 0.95 * alpha)
        gl.glBegin(GL_LINES)
        for p1, p2 in (
            ((cx + 4, cy - 4), (cx + 11, cy + 4)),
            ((cx + 11, cy - 4), (cx + 4, cy + 4)),
        ):
            nx1, ny1 = px_to_ndc(p1[0], p1[1], fb_w, fb_h)
            nx2, ny2 = px_to_ndc(p2[0], p2[1], fb_w, fb_h)
            gl.glVertex2f(nx1, ny1)
            gl.glVertex2f(nx2, ny2)
        gl.glEnd()
    else:
        # Ondas de sonido: una por debajo del 50 % y dos a partir del 50 %.
        radii = [5.0] if volume < 0.5 else [5.0, 9.0]
        for rad in radii:
            gl.glBegin(GL_LINE_STRIP)
            for i in range(9):
                ang = -0.85 + (1.70 * i) / 8.0
                nx, ny = px_to_ndc(cx + 2 + math.cos(ang) * rad, cy + math.sin(ang) * rad, fb_w, fb_h)
                gl.glVertex2f(nx, ny)
            gl.glEnd()


def draw_bitmap_text(gl, text, x, y, pixel_size, fb_w, fb_h, r, g, b, a):
    """Dibuja dígitos y porcentaje usando una matriz de píxeles 3x5 en OpenGL."""
    gl.glColor4f(r, g, b, a)
    cursor_x = x
    gl.glBegin(GL_QUADS)
    for ch in text:
        rows = DIGIT_BITMAPS.get(ch)
        if rows is None:
            # Carácter no soportado: se deja un espacio.
            cursor_x += pixel_size * 2
            continue
        for row_idx, row in enumerate(rows):
            for col_idx, cell in enumerate(row):
                if cell == "1":
                    px = cursor_x + col_idx * pixel_size
                    py = y + row_idx * pixel_size
                    for vx, vy in (
                        (px, py),
                        (px + pixel_size, py),
                        (px + pixel_size, py + pixel_size),
                        (px, py + pixel_size),
                    ):
                        nx, ny = px_to_ndc(vx, vy, fb_w, fb_h)
                        gl.glVertex2f(nx, ny)
        # Avance: 3 píxeles de carácter + 1 de separación.
        cursor_x += pixel_size * 4
    gl.glEnd()
