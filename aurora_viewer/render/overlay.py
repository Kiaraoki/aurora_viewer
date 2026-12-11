"""
Barra flotante de volumen (overlay).

    - get_overlay_layout(): geometría del panel y sus zonas interactivas.
    - compute_overlay_alpha(): opacidad según el tiempo sin mover el ratón.
    - render_overlay(): dibuja el panel, el ícono, el slider y el porcentaje.
"""

from aurora_viewer.constants import (
    CURSOR_HIDE_SECONDS,
    OVERLAY_FADE_SECONDS,
    OVERLAY_HOLD_SECONDS,
)
from aurora_viewer.render.opengl import (
    GL_BLEND,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
)
from aurora_viewer.render.primitives import (
    draw_bitmap_text,
    draw_circle,
    draw_rounded_rect,
    draw_speaker_icon,
)

# Opacidad mínima para considerar la barra visible / interactiva.
OVERLAY_MIN_DRAW_ALPHA = 0.005
OVERLAY_MIN_INTERACT_ALPHA = 0.05


# ---------------------------------------------------------------------------
# Geometría
# ---------------------------------------------------------------------------
def get_overlay_layout(fb_w, visible_h):
    """Calcula la geometría en píxeles del panel de volumen y sus zonas interactivas."""
    panel_w = min(360, max(240, int(fb_w * 0.28)))
    panel_h = 52
    panel_x = (fb_w - panel_w) * 0.5
    panel_y = visible_h - panel_h - 28
    center_y = panel_y + panel_h * 0.5

    icon_cx = panel_x + 28
    track_x1 = panel_x + 56
    track_x2 = panel_x + panel_w - 64

    return {
        "panel_x": panel_x,
        "panel_y": panel_y,
        "panel_w": panel_w,
        "panel_h": panel_h,
        "panel_rect": (panel_x, panel_y, panel_x + panel_w, panel_y + panel_h),
        "center_y": center_y,
        "icon_cx": icon_cx,
        "icon_rect": (panel_x + 10, panel_y + 8, panel_x + 46, panel_y + panel_h - 8),
        "track_x1": track_x1,
        "track_x2": track_x2,
        "slider_rect": (track_x1 - 10, panel_y + 8, track_x2 + 10, panel_y + panel_h - 8),
        "text_x": track_x2 + 14,
    }


def point_in_rect(px, py, rect):
    """Comprueba si un punto se encuentra dentro de un rectángulo (x1, y1, x2, y2)."""
    return rect[0] <= px <= rect[2] and rect[1] <= py <= rect[3]


def volume_from_x(mx, layout):
    """
    Convierte una posición horizontal del ratón en un volumen 0.0-1.0 del slider.

    Devuelve None si el slider no tiene ancho válido.
    """
    track_w = layout["track_x2"] - layout["track_x1"]
    if track_w <= 0:
        return None
    return max(0.0, min(1.0, (mx - layout["track_x1"]) / track_w))


# ---------------------------------------------------------------------------
# Animación
# ---------------------------------------------------------------------------
def compute_overlay_alpha(elapsed):
    """
    Devuelve la opacidad de la barra según los segundos desde el último movimiento.

    Visible por completo durante OVERLAY_HOLD_SECONDS, luego se desvanece con
    una curva suave (smoothstep) durante OVERLAY_FADE_SECONDS.
    """
    if elapsed < OVERLAY_HOLD_SECONDS:
        return 1.0
    if elapsed < CURSOR_HIDE_SECONDS:
        t = 1.0 - (elapsed - OVERLAY_HOLD_SECONDS) / OVERLAY_FADE_SECONDS
        return t * t * (3.0 - 2.0 * t)
    return 0.0


# ---------------------------------------------------------------------------
# Dibujo
# ---------------------------------------------------------------------------
def render_overlay(gl, fb_w, fb_h, visible_h, volume, muted, alpha, dragging):
    """Dibuja la barra flotante semitransparente con slider horizontal de volumen."""
    if alpha <= OVERLAY_MIN_DRAW_ALPHA or fb_w <= 0 or fb_h <= 0:
        return

    layout = get_overlay_layout(fb_w, visible_h)
    eff_vol = 0.0 if muted else volume

    gl.glViewport(0, 0, fb_w, fb_h)
    gl.glDisable(GL_TEXTURE_2D)
    gl.glEnable(GL_BLEND)
    gl.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    # Fondo del panel.
    draw_rounded_rect(
        gl,
        layout["panel_x"], layout["panel_y"], layout["panel_w"], layout["panel_h"],
        14.0, fb_w, fb_h,
        0.0, 0.0, 0.0, 0.48 * alpha,
    )

    # Ícono de altavoz (también actúa como botón de silencio).
    draw_speaker_icon(gl, layout["icon_cx"], layout["center_y"], fb_w, fb_h, volume, muted, alpha)

    # Pista del slider.
    track_x1 = layout["track_x1"]
    track_x2 = layout["track_x2"]
    track_w = track_x2 - track_x1
    track_h = 6.0
    track_y = layout["center_y"] - track_h * 0.5

    draw_rounded_rect(
        gl,
        track_x1, track_y, track_w, track_h,
        3.0, fb_w, fb_h,
        1.0, 1.0, 1.0, 0.24 * alpha,
    )

    # Parte rellena de la pista (volumen actual).
    fill_w = track_w * eff_vol
    if fill_w > 1.0:
        draw_rounded_rect(
            gl,
            track_x1, track_y, fill_w, track_h,
            3.0, fb_w, fb_h,
            1.0, 1.0, 1.0, 0.92 * alpha,
        )

    # Perilla (más grande mientras se arrastra).
    knob_x = track_x1 + fill_w
    knob_radius = 8.5 if dragging else 7.0
    draw_circle(gl, knob_x, layout["center_y"], knob_radius, fb_w, fb_h, 1.0, 1.0, 1.0, alpha)

    # Porcentaje de volumen.
    pct_text = f"{int(round(eff_vol * 100))}%"
    pixel_size = 2.5
    text_h = pixel_size * 5.0
    draw_bitmap_text(
        gl,
        pct_text,
        layout["text_x"], layout["center_y"] - text_h * 0.5,
        pixel_size, fb_w, fb_h,
        1.0, 1.0, 1.0, 0.92 * alpha,
    )

    # Restaura el estado para el dibujo del video.
    gl.glDisable(GL_BLEND)
    gl.glEnable(GL_TEXTURE_2D)
    gl.glColor4f(1.0, 1.0, 1.0, 1.0)
