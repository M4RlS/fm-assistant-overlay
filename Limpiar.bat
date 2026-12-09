@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Limpiar archivos sobrantes
echo Se van a borrar SOLO estos archivos y carpetas (se pueden regenerar o ya no se usan):
echo.
echo    __pycache__      (copias temporales de Python)
echo    build            (restos de crear el .exe)
echo    debug_numero.png, diagnostico_ocr.txt, staff_diagnostico.txt   (pruebas antiguas)
echo    diagnostico_staff.py   (script antiguo; ahora se usa la pestana Sistema)
echo.
echo NO se tocan: dist (tu .exe), el codigo, copilot_config.json, cache_partida.pkl ni exports.
echo.
choice /m "Quieres continuar"
if errorlevel 2 exit /b 0

for /d /r %%d in (__pycache__) do if exist "%%d" rd /s /q "%%d"
if exist "build" rd /s /q "build"
for %%f in (debug_numero.png diagnostico_ocr.txt staff_diagnostico.txt diagnostico_staff.py fm_fallos.log) do if exist "%%f" del /q "%%f"

echo.
echo Hecho.
pause
