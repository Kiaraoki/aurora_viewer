# -*- mode: python ; coding: utf-8 -*-
# =============================================================================
#  Aurora's Viewer - Especificación de PyInstaller
# -----------------------------------------------------------------------------
#  Uso:  pyinstaller --noconfirm --clean AuroraViewer.spec   (o ejecuta build.bat)
#
#  Ícono: coloca tu imagen en assets\icon.png. Si el archivo está vacío se
#  compila sin ícono personalizado. PyInstaller convierte el PNG a .ico
#  automáticamente (requiere Pillow, que build.bat instala).
# =============================================================================
import os

from PyInstaller.utils.hooks import collect_all

APP_EXE_NAME = "Aurora's Viewer"
ENTRY_SCRIPT = os.path.join(SPECPATH, "main.py")
ICON_PATH = os.path.join(SPECPATH, "assets", "icon.png")

# --- Librerías con binarios/datos que PyInstaller no detecta por sí solo ------
datas = []
binaries = []
hiddenimports = []
for package in ("cv2_enumerate_cameras", "sounddevice", "glfw"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

# --- Ícono opcional -----------------------------------------------------------
icon = None
if os.path.isfile(ICON_PATH) and os.path.getsize(ICON_PATH) > 0:
    icon = [ICON_PATH]
    print(f"[Aurora's Viewer] Usando icono: {ICON_PATH}")
else:
    print("[Aurora's Viewer] assets\\icon.png vacio o inexistente: se compila sin icono.")


a = Analysis(
    [ENTRY_SCRIPT],
    pathex=[SPECPATH],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=APP_EXE_NAME,
    icon=icon,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
