@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Crear FM_Overlay.exe

echo ============================================
echo   FM TACTICAL COPILOT - Crear el .exe
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] No encuentro Python. Instala Python 3.12 y marca "Add python.exe to PATH".
    pause
    exit /b 1
)

python -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo Instalando PyInstaller...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo [ERROR] No se pudo instalar PyInstaller.
        pause
        exit /b 1
    )
)

set FM_CONSOLA=0
if /i "%~1"=="consola" (
    set FM_CONSOLA=1
    echo Modo CONSOLA: el programa abrira una ventana negra con los errores.
    echo.
)

echo Generando el programa. Tarda varios minutos (incluye el lector de pantalla)...
echo.
python -m PyInstaller --noconfirm --clean FM_Overlay.spec
if errorlevel 1 (
    echo.
    echo [ERROR] Fallo al generar el programa. Copia el texto de arriba y mandamelo.
    pause
    exit /b 1
)

echo.
echo ============================================
echo   LISTO
echo   Tu programa esta en:  dist\FM_Overlay\FM_Overlay.exe
echo   Puedes crear un acceso directo en el escritorio y abrirlo sin Visual Studio Code.
echo   Si algo falla, ejecuta:  Crear_EXE.bat consola
echo ============================================
echo.
start "" "dist\FM_Overlay"
pause
