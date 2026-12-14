# Aurora's Viewer

Visor de capturadora de video con baja latencia. Hice esto porque ya no quería usar OBS cada vez que quería jugar en mi PC y no quería cambiar la entrada al Passthrough de la capturadora. Ni siquiera lo voy a negar, esto está completamente vibe-codeado y pensado para uso personal. Usa la GPU (OpenGL) para mostrar la imagen, pasa el audio por WASAPI y tiene una barra flotante para el volumen.

## Ejecutar desde el código fuente

```bat
pip install -r requirements.txt
python main.py
```

## Compilar el .exe

1. (Opcional) Pon tu imagen en `assets\icon.png`. Ese archivo se usa como ícono del ejecutable. Si se deja vacío, el programa se compila sin ícono propio.
2. Ejecuta `build.bat`.
3. El ejecutable queda en `dist\Aurora's Viewer.exe`.

`config.json` se guarda junto al ejecutable. Si ejecutas desde el código fuente, se guarda junto a `main.py`.

## Estructura

```
main.py                     Punto de entrada
build.bat                   Compilación desde el código fuente
AuroraViewer.spec           Configuración de PyInstaller
requirements.txt            Dependencias
assets/icon.png             Ícono del .exe (sustituir por tu imagen)
aurora_viewer/
├── app.py                  Arranque (DPI + ventana de configuración)
├── constants.py            Textos, tiempos, opciones y parámetros ajustables
├── settings.py             Lectura/escritura de config.json
├── system/win32.py         API de Windows: DPI, monitores, temporizador
├── core/
│   ├── devices.py          Enumeración de dispositivos de video/audio
│   ├── audio.py            AudioState + puente WASAPI
│   ├── color.py            Conversión YUY2→BGRA (rango y matriz de color)
│   └── capture.py          Apertura de la capturadora y FrameGrabber
├── render/
│   ├── opengl.py           opengl32.dll, constantes GL, VideoTexture
│   ├── primitives.py       Rectángulos, círculos, ícono de altavoz, texto bitmap
│   ├── overlay.py          Barra de volumen: geometría, animación, dibujo
│   └── video.py            Dibujo del fotograma con relación de aspecto
├── viewer/session.py       Ventana GLFW, eventos y bucle principal
└── ui/
    ├── launcher.py         Ventana de configuración (Tkinter)
    └── advanced_dialog.py  Diálogo de opciones avanzadas de color
```

## Dónde hacer cambios habituales

| Quiero cambiar…                          | Archivo                    |
|------------------------------------------|----------------------------|
| Títulos de ventana, resoluciones, FPS    | `constants.py`             |
| Duración de la barra o paso de la rueda  | `constants.py`             |
| Aspecto de la barra de volumen           | `render/overlay.py`        |
| Atajos de teclado y ratón                | `viewer/session.py`        |
| Controles de la ventana de configuración | `ui/launcher.py`           |
| Conversión de color de la captura        | `core/color.py`            |

## Opciones avanzadas

En la ventana de configuración hay un enlace **Opciones avanzadas...** con dos ajustes pensados para resolver diferencias de color o negros aplastados según la capturadora o consola:

- **Rango de color de entrada** (`Limitado (16-235)` por defecto, o `Completo (0-255)`): ajusta cómo se interpretan los niveles de negro y blanco que entrega la capturadora.
- **Matriz de color** (`BT.709 (HD)` por defecto, o `BT.601 (SD)`): fórmula de conversión YCbCr→RGB.

Los cambios se aplican al abrir la capturadora; pulsa **Guardar opciones** en la ventana principal si quieres conservarlos en `config.json`.

## Controles del visor

| Acción                          | Control                         |
|---------------------------------|---------------------------------|
| Pantalla completa               | `F`, `F11` o doble clic         |
| Cerrar el visor                 | `Esc`                           |
| Silenciar / quitar silencio     | Clic en el altavoz              |
| Volumen                         | Arrastrar el slider o usar la rueda sobre la barra |
