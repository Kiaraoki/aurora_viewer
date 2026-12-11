"""Dibujo del fotograma de video a pantalla completa preservando la relación de aspecto."""

from aurora_viewer.render.opengl import GL_BLEND, GL_COLOR_BUFFER_BIT, GL_QUADS, GL_TEXTURE_2D


def render_frame(gl, fb_w, fb_h, tex_w, tex_h, y_offset=0, visible_h=None):
    """
    Dibuja la textura actual preservando la relación de aspecto en el área visible.

    y_offset / visible_h permiten excluir filas del framebuffer (p. ej. el píxel
    extra que se añade en modo "DWM Rápido") del área donde se centra el video.
    """
    if fb_w <= 0 or fb_h <= 0:
        return

    eff_h = visible_h if visible_h is not None else fb_h
    gl.glDisable(GL_BLEND)
    gl.glEnable(GL_TEXTURE_2D)
    gl.glColor4f(1.0, 1.0, 1.0, 1.0)
    gl.glViewport(0, 0, fb_w, fb_h)
    gl.glClear(GL_COLOR_BUFFER_BIT)

    if tex_w <= 0 or tex_h <= 0 or eff_h <= 0:
        return

    video_aspect = tex_w / tex_h
    window_aspect = fb_w / eff_h

    if window_aspect > video_aspect:
        # Ventana más ancha que el video: barras laterales.
        vp_h = eff_h
        vp_w = int(round(eff_h * video_aspect))
        vp_x = (fb_w - vp_w) // 2
        vp_y = y_offset
    else:
        # Ventana más alta que el video: barras superior e inferior.
        vp_w = fb_w
        vp_h = int(round(fb_w / video_aspect))
        vp_x = 0
        vp_y = y_offset + (eff_h - vp_h) // 2

    gl.glViewport(vp_x, vp_y, vp_w, vp_h)
    gl.glBegin(GL_QUADS)
    gl.glTexCoord2f(0.0, 0.0)
    gl.glVertex2f(-1.0, 1.0)
    gl.glTexCoord2f(1.0, 0.0)
    gl.glVertex2f(1.0, 1.0)
    gl.glTexCoord2f(1.0, 1.0)
    gl.glVertex2f(1.0, -1.0)
    gl.glTexCoord2f(0.0, 1.0)
    gl.glVertex2f(-1.0, -1.0)
    gl.glEnd()
