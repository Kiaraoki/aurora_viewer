@echo off
REM ============================================================================
REM  Aurora's Viewer - Compilacion desde el codigo fuente
REM ----------------------------------------------------------------------------
REM  1. Verifica que Python este disponible.
REM  2. Instala/actualiza dependencias (requirements.txt + PyInstaller + Pillow).
REM  3. Limpia compilaciones anteriores.
REM  4. Compila con AuroraViewer.spec.
REM
REM  Resultado:  dist\Aurora's Viewer.exe
REM  Icono:      coloca tu imagen en assets\icon.png (si esta vacio, sin icono)
REM ============================================================================
setlocal
cd /d "%~dp0"

echo.
echo === Aurora's Viewer :: Compilacion ===
echo.

REM --- 1. Python ---------------------------------------------------------------
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] No se encontro Python en el PATH.
    goto :fail
)
python --version

REM --- 2. Dependencias ---------------------------------------------------------
echo.
echo [1/3] Instalando dependencias...
python -m pip install --quiet -r requirements.txt pyinstaller pillow
if errorlevel 1 (
    echo [ERROR] Fallo la instalacion de dependencias.
    goto :fail
)

REM --- 3. Limpieza -------------------------------------------------------------
echo.
echo [2/3] Limpiando compilaciones anteriores...
if exist "build\AuroraViewer" rmdir /s /q "build\AuroraViewer"
if exist "dist\Aurora's Viewer.exe" del /f /q "dist\Aurora's Viewer.exe"

REM --- 4. Compilacion ----------------------------------------------------------
echo.
echo [3/3] Compilando con PyInstaller...
python -m PyInstaller --noconfirm --clean AuroraViewer.spec
if errorlevel 1 (
    echo [ERROR] La compilacion fallo.
    goto :fail
)

echo.
echo === Compilacion completada ===
echo Ejecutable: "%~dp0dist\Aurora's Viewer.exe"
echo.
pause
endlocal
exit /b 0

:fail
echo.
pause
endlocal
exit /b 1
