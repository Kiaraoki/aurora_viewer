"""
Sesión del visor: ventana GLFW, eventos de entrada y bucle de render.

Flujo de ViewerSession.run()
----------------------------
    1. Abrir la capturadora (Media Foundation, YUY2 crudo).
    2. Inicializar GLFW.
    3. Iniciar el puente de audio WASAPI (opcional).
    4. Ocultar la ventana de configuración.
    5. Crear la ventana OpenGL y registrar los eventos.
    6. Preparar OpenGL y la textura de video.
    7. Arrancar el hilo de captura y entrar al bucle principal.
    8. Al cerrar: liberar todo y volver a mostrar la ventana de configuración.

La sesión no depende de Tkinter: se comunica con la interfaz mediante
LauncherHooks (mostrar errores/avisos, ocultar/restaurar la ventana).

Controles dentro del visor
--------------------------
    F / F11 / doble clic -> Alternar pantalla completa (sin bordes).
    Esc                  -> Cerrar el visor.
    Mover el ratón       -> Mostrar cursor y barra de volumen.
    Clic en el altavoz   -> Silenciar / quitar silencio.
    Clic/arrastre slider -> Ajustar volumen.
    Rueda del ratón      -> Ajustar volumen (sobre la barra).
"""

import time
from dataclasses import dataclass
from typing import Callable, Optional

import glfw

from aurora_viewer.constants import (
    CURSOR_HIDE_SECONDS,
    DEFAULT_COLOR_MATRIX,
    DEFAULT_COLOR_RANGE,
    DOUBLE_CLICK_SECONDS,
    FRAME_WAIT_TIMEOUT,
    SCROLL_VOLUME_STEP,
    SYNC_DWM_FAST,
    SYNC_VSYNC,
    VIEWER_WINDOW_TITLE,
    WINDOWED_SCALE,
)
from aurora_viewer.core.audio import start_audio_stream, stop_audio_stream
from aurora_viewer.core.capture import FrameGrabber, open_capture_device
from aurora_viewer.render.opengl import VideoTexture, init_gl_state, load_opengl
from aurora_viewer.render.overlay import (
    OVERLAY_MIN_DRAW_ALPHA,
    OVERLAY_MIN_INTERACT_ALPHA,
    compute_overlay_alpha,
    get_overlay_layout,
    point_in_rect,
    render_overlay,
    volume_from_x,
)
from aurora_viewer.render.video import render_frame
from aurora_viewer.system.win32 import begin_high_resolution_timer, end_high_resolution_timer


# ---------------------------------------------------------------------------
# Datos de entrada de la sesión
# ---------------------------------------------------------------------------
@dataclass
class ViewerOptions:
    """Parámetros elegidos en la ventana de configuración."""
    cam_info: dict                  # Dispositivo de video ({"index", "backend", "name"}).
    width: int                      # Resolución de captura (ancho).
    height: int                     # Resolución de captura (alto).
    fps: int                        # Framerate solicitado a la capturadora.
    sync_mode: str                  # Uno de constants.SYNC_OPTIONS.
    monitor: dict                   # Monitor de salida ({"left", "top", "width", "height"}).
    fullscreen: bool                # Iniciar en pantalla completa.
    audio_device_index: Optional[int] = None  # Índice de entrada de audio o None (sin audio).
    color_range: str = DEFAULT_COLOR_RANGE
    color_matrix: str = DEFAULT_COLOR_MATRIX


@dataclass
class LauncherHooks:
    """Funciones que la sesión usa para comunicarse con la interfaz de configuración."""
    show_error: Callable[[str, str], None]
    show_warning: Callable[[str, str], None]
    hide_launcher: Callable[[], None]
    restore_launcher: Callable[[], None]


class WindowGeometry:
    """Posiciones y tamaños de la ventana en modo ventana y pantalla completa."""

    def __init__(self, monitor, sync_mode):
        """Calcula la geometría a partir del monitor de salida y el modo de sincronización."""
        self.mon_x = monitor["left"]
        self.mon_y = monitor["top"]
        self.mon_w = monitor["width"]
        self.mon_h = monitor["height"]

        # Modo ventana: centrada y al 75 % del monitor.
        self.win_w = int(self.mon_w * WINDOWED_SCALE)
        self.win_h = int(self.mon_h * WINDOWED_SCALE)
        self.win_x = self.mon_x + (self.mon_w - self.win_w) // 2
        self.win_y = self.mon_y + (self.mon_h - self.win_h) // 2

        # En "DWM Rápido" la ventana mide 1 píxel más que el monitor para que
        # Windows no la trate como pantalla completa exclusiva y siga componiendo
        # con DWM (sin tearing y sin la latencia del VSync clásico).
        self.fs_target_h = self.mon_h + 1 if sync_mode == SYNC_DWM_FAST else self.mon_h


# ---------------------------------------------------------------------------
# Sesión del visor
# ---------------------------------------------------------------------------
class ViewerSession:
    """Abre el visor acelerado por GPU de baja latencia con interfaz flotante de volumen."""

    def __init__(self, options, audio_state, hooks):
        """
        options     -> ViewerOptions con la configuración elegida.
        audio_state -> AudioState compartido (volumen / silencio).
        hooks       -> LauncherHooks para comunicarse con la interfaz.
        """
        self.options = options
        self.audio_state = audio_state
        self.hooks = hooks
        self.sync_mode = options.sync_mode
        self.geo = WindowGeometry(options.monitor, options.sync_mode)

        self.cap = None
        self.audio_stream = None
        self.window = None
        self.gl = None
        self.texture = None
        self.grabber = None

        # Estado de interacción de la ventana.
        self.fullscreen = options.fullscreen
        self.last_mouse_move = 0.0
        self.cursor_hidden = True
        self.last_pos = None
        self.last_click = 0.0
        self.dragging_volume = False
        self.overlay_alpha = 0.0
        self.needs_redraw = True

    # ------------------------------------------------------------------
    # Punto de entrada
    # ------------------------------------------------------------------
    def run(self):
        """Ejecuta la sesión completa (bloquea hasta que se cierra el visor)."""
        opts = self.options

        # 1. Capturadora.
        self.cap = open_capture_device(opts.cam_info, opts.width, opts.height, opts.fps)
        if self.cap is None:
            self.hooks.show_error("Error", "No se pudo abrir el dispositivo de video.")
            return

        # 2. GLFW.
        if not glfw.init():
            self.cap.release()
            self.hooks.show_error("Error", "No se pudo inicializar GLFW.")
            return

        # 3. Audio.
        self._start_audio()

        # 4. Ocultar configuración.
        self.hooks.hide_launcher()

        # 5. Ventana.
        self._reset_interaction_state()
        if not self._create_window():
            stop_audio_stream(self.audio_stream)
            self.cap.release()
            glfw.terminate()
            self.hooks.restore_launcher()
            self.hooks.show_error("Error", "No se pudo crear la ventana OpenGL.")
            return

        self._register_callbacks()
        self._show_window()

        # 6. OpenGL.
        self._init_opengl()

        # 7. Captura + bucle principal.
        self.grabber = FrameGrabber(
            self.cap,
            opts.width,
            opts.height,
            color_range=opts.color_range,
            color_matrix=opts.color_matrix,
        )
        self.grabber.start()
        begin_high_resolution_timer()

        try:
            self._main_loop()
        finally:
            # 8. Limpieza.
            self._cleanup()

    # ------------------------------------------------------------------
    # Preparación
    # ------------------------------------------------------------------
    def _start_audio(self):
        """Inicia el puente de audio si se eligió un dispositivo; avisa si falla."""
        if self.options.audio_device_index is None:
            return
        try:
            self.audio_stream = start_audio_stream(self.options.audio_device_index, self.audio_state)
        except Exception as exc:
            self.hooks.show_warning("Audio", f"No se pudo iniciar el audio WASAPI:\n{exc}")

    def _reset_interaction_state(self):
        """Estado inicial: cursor oculto, barra invisible y redibujado pendiente."""
        self.fullscreen = self.options.fullscreen
        self.last_mouse_move = time.monotonic() - CURSOR_HIDE_SECONDS
        self.cursor_hidden = True
        self.last_pos = None
        self.last_click = 0.0
        self.dragging_volume = False
        self.overlay_alpha = 0.0
        self.needs_redraw = True

    def _create_window(self):
        """Crea la ventana GLFW (invisible al principio). Devuelve True si se creó."""
        glfw.default_window_hints()
        glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
        glfw.window_hint(glfw.DOUBLEBUFFER, glfw.TRUE)
        glfw.window_hint(glfw.AUTO_ICONIFY, glfw.FALSE)
        glfw.window_hint(glfw.DECORATED, glfw.FALSE if self.fullscreen else glfw.TRUE)

        init_w = self.geo.mon_w if self.fullscreen else self.geo.win_w
        init_h = self.geo.fs_target_h if self.fullscreen else self.geo.win_h
        self.window = glfw.create_window(init_w, init_h, VIEWER_WINDOW_TITLE, None, None)
        return bool(self.window)

    def _register_callbacks(self):
        """Conecta los eventos de teclado, ratón y ventana con sus manejadores."""
        glfw.set_key_callback(self.window, self._on_key)
        glfw.set_mouse_button_callback(self.window, self._on_mouse_button)
        glfw.set_cursor_pos_callback(self.window, self._on_cursor_pos)
        glfw.set_scroll_callback(self.window, self._on_scroll)
        glfw.set_window_refresh_callback(self.window, self._on_refresh)
        glfw.set_framebuffer_size_callback(self.window, self._on_framebuffer_size)

    def _show_window(self):
        """Coloca la ventana en su modo inicial, la muestra y oculta el cursor."""
        self._apply_window_mode()
        glfw.show_window(self.window)
        # Se reaplica tras mostrarla: algunos drivers ignoran la posición antes de ser visible.
        self._apply_window_mode()
        glfw.focus_window(self.window)
        self.last_pos = glfw.get_cursor_pos(self.window)
        glfw.set_input_mode(self.window, glfw.CURSOR, glfw.CURSOR_HIDDEN)

    def _init_opengl(self):
        """Activa el contexto, fija el intervalo de sincronización y crea la textura."""
        glfw.make_context_current(self.window)
        glfw.swap_interval(1 if self.sync_mode == SYNC_VSYNC else 0)

        self.gl = load_opengl()
        init_gl_state(self.gl)
        self.texture = VideoTexture(self.gl)

    # ------------------------------------------------------------------
    # Bucle principal
    # ------------------------------------------------------------------
    def _main_loop(self):
        """Espera fotogramas, procesa eventos, anima la barra y presenta en pantalla."""
        last_fid = 0
        grabber = self.grabber

        while not glfw.window_should_close(self.window):
            grabber.new_frame_event.wait(timeout=FRAME_WAIT_TIMEOUT)
            glfw.poll_events()

            self._update_overlay_animation()

            # Subir el fotograma nuevo (si lo hay) a la textura.
            with grabber.lock:
                grabber.new_frame_event.clear()
                frame = grabber.latest_frame
                fid = grabber.frame_id
                has_new_frame = frame is not None and fid != last_fid
                if has_new_frame:
                    self.texture.upload(frame)
                    last_fid = fid

            if has_new_frame or self.needs_redraw:
                self._draw()

    def _update_overlay_animation(self):
        """Actualiza la opacidad de la barra y oculta el cursor tras el desvanecido."""
        if self.dragging_volume:
            self.last_mouse_move = time.monotonic()

        elapsed = time.monotonic() - self.last_mouse_move
        new_alpha = compute_overlay_alpha(elapsed)
        if elapsed >= CURSOR_HIDE_SECONDS and not self.cursor_hidden:
            self.cursor_hidden = True
            glfw.set_input_mode(self.window, glfw.CURSOR, glfw.CURSOR_HIDDEN)

        if abs(new_alpha - self.overlay_alpha) > 0.001:
            self.overlay_alpha = new_alpha
            self.needs_redraw = True

    def _draw(self):
        """Dibuja el video y, si es visible, la barra de volumen; luego intercambia búferes."""
        fb_w, fb_h = glfw.get_framebuffer_size(self.window)
        visible_h = self._get_visible_height(fb_h)
        y_offset = fb_h - visible_h
        render_frame(
            self.gl, fb_w, fb_h, self.texture.width, self.texture.height,
            y_offset=y_offset, visible_h=visible_h,
        )
        if self.overlay_alpha > OVERLAY_MIN_DRAW_ALPHA:
            render_overlay(
                self.gl,
                fb_w,
                fb_h,
                visible_h,
                self.audio_state.volume,
                self.audio_state.muted,
                self.overlay_alpha,
                self.dragging_volume,
            )
        glfw.swap_buffers(self.window)
        self.needs_redraw = False

    def _cleanup(self):
        """Libera audio, captura, textura y ventana; restaura la ventana de configuración."""
        end_high_resolution_timer()
        stop_audio_stream(self.audio_stream)
        self.grabber.stop()
        self.cap.release()
        self.texture.delete()
        glfw.destroy_window(self.window)
        glfw.terminate()
        self.hooks.restore_launcher()

    # ------------------------------------------------------------------
    # Utilidades de ventana
    # ------------------------------------------------------------------
    def _get_visible_height(self, fb_h):
        """Devuelve la altura visible del monitor descontando el píxel de composición DWM."""
        if self.fullscreen and self.sync_mode == SYNC_DWM_FAST and fb_h > self.geo.mon_h:
            return fb_h - 1
        return fb_h

    def _get_cursor_fb_pos(self, win):
        """Devuelve la posición actual del cursor convertida a píxeles del framebuffer."""
        xpos, ypos = glfw.get_cursor_pos(win)
        cw, ch = glfw.get_window_size(win)
        fb_w, fb_h = glfw.get_framebuffer_size(win)
        if cw > 0 and ch > 0:
            return xpos * (fb_w / cw), ypos * (fb_h / ch), fb_w, fb_h
        return xpos, ypos, fb_w, fb_h

    def _get_cursor_layout(self, win):
        """Devuelve (mx, my, layout) con la posición del cursor y la geometría de la barra."""
        mx, my, fb_w, fb_h = self._get_cursor_fb_pos(win)
        layout = get_overlay_layout(fb_w, self._get_visible_height(fb_h))
        return mx, my, layout

    def _wake_interface(self, win):
        """Muestra el cursor y reinicia el temporizador de visibilidad de la interfaz."""
        self.last_mouse_move = time.monotonic()
        self.needs_redraw = True
        if self.cursor_hidden:
            self.cursor_hidden = False
            glfw.set_input_mode(win, glfw.CURSOR, glfw.CURSOR_NORMAL)

    def _update_volume_from_x(self, mx, layout):
        """Calcula y aplica el nuevo nivel de volumen según la posición horizontal en el slider."""
        vol = volume_from_x(mx, layout)
        if vol is None:
            return
        self.audio_state.set_volume(vol)
        self.needs_redraw = True

    def _toggle_fullscreen(self):
        """Alterna entre pantalla completa sin bordes y modo ventana."""
        self.fullscreen = not self.fullscreen
        self._apply_window_mode()

    def _apply_window_mode(self):
        """Posiciona la ventana en modo sin bordes o ventana estándar en el monitor activo."""
        geo = self.geo
        if self.fullscreen:
            glfw.set_window_attrib(self.window, glfw.DECORATED, glfw.FALSE)
            glfw.set_window_pos(self.window, geo.mon_x, geo.mon_y)
            glfw.set_window_size(self.window, geo.mon_w, geo.fs_target_h)
            glfw.set_window_pos(self.window, geo.mon_x, geo.mon_y)
        else:
            glfw.set_window_attrib(self.window, glfw.DECORATED, glfw.TRUE)
            glfw.set_window_pos(self.window, geo.win_x, geo.win_y)
            glfw.set_window_size(self.window, geo.win_w, geo.win_h)
        self.needs_redraw = True

    # ------------------------------------------------------------------
    # Manejadores de eventos GLFW
    # ------------------------------------------------------------------
    def _on_key(self, win, key, scancode, action, mods):
        """Gestiona los atajos F, F11 y Esc dentro del visor."""
        if action == glfw.PRESS:
            if key in (glfw.KEY_F, glfw.KEY_F11):
                self._toggle_fullscreen()
            elif key == glfw.KEY_ESCAPE:
                glfw.set_window_should_close(win, True)

    def _on_mouse_button(self, win, button, action, mods):
        """Controla clics sobre el slider, botón de silencio y doble clic de pantalla completa."""
        if button != glfw.MOUSE_BUTTON_LEFT:
            return

        if action == glfw.RELEASE:
            self.dragging_volume = False
            self.needs_redraw = True
            return

        if action != glfw.PRESS:
            return

        mx, my, layout = self._get_cursor_layout(win)

        # Clic sobre la barra de volumen visible.
        if self.overlay_alpha > OVERLAY_MIN_INTERACT_ALPHA and point_in_rect(mx, my, layout["panel_rect"]):
            self._wake_interface(win)
            if point_in_rect(mx, my, layout["icon_rect"]):
                self.audio_state.toggle_mute()
                self.needs_redraw = True
            elif point_in_rect(mx, my, layout["slider_rect"]):
                self.dragging_volume = True
                self._update_volume_from_x(mx, layout)
            return

        # Clic sobre el video: detección de doble clic.
        now = time.monotonic()
        if (now - self.last_click) <= DOUBLE_CLICK_SECONDS:
            self._toggle_fullscreen()
            self.last_click = 0.0
        else:
            self.last_click = now

    def _on_cursor_pos(self, win, xpos, ypos):
        """Activa la interfaz al mover el ratón y actualiza el slider si se está arrastrando."""
        pos = (xpos, ypos)
        if self.last_pos is None:
            self.last_pos = pos
            return

        if self.last_pos != pos:
            self.last_pos = pos
            self._wake_interface(win)
            if self.dragging_volume:
                mx, _, layout = self._get_cursor_layout(win)
                self._update_volume_from_x(mx, layout)

    def _on_scroll(self, win, xoffset, yoffset):
        """Permite ajustar el volumen con la rueda del ratón sobre la barra flotante."""
        if self.overlay_alpha <= OVERLAY_MIN_INTERACT_ALPHA:
            return
        mx, my, layout = self._get_cursor_layout(win)
        if point_in_rect(mx, my, layout["panel_rect"]):
            self._wake_interface(win)
            step = SCROLL_VOLUME_STEP if yoffset > 0 else -SCROLL_VOLUME_STEP
            self.audio_state.set_volume(self.audio_state.effective_volume + step)
            self.needs_redraw = True

    def _on_refresh(self, win):
        """Marca el framebuffer para redibujado cuando la ventana cambia de tamaño o visibilidad."""
        self.needs_redraw = True

    def _on_framebuffer_size(self, win, width, height):
        """Redibuja al cambiar el tamaño del framebuffer."""
        self._on_refresh(win)
