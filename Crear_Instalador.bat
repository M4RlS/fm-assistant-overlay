@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Crear instalador de FM Tactical Copilot

if not exist "dist\FM_Overlay\FM_Overlay.exe" (
    echo [!] Falta dist\FM_Overlay. Ejecuta primero Crear_EXE.bat.
    pause
    exit /b 1
)

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
    echo [!] No se ha encontrado Inno Setup 6.
    echo     Descargalo gratis en https://jrsoftware.org/isdl.php , instalalo y vuelve a ejecutar este archivo.
    pause
    exit /b 1
)

"%ISCC%" Instalador.iss
if errorlevel 1 (
    echo [!] Fallo al crear el instalador.
    pause
    exit /b 1
)
echo.
echo Listo: instalador\Instalar_FM_Tactical_Copilot.exe
pause
