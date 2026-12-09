# -*- mode: python ; coding: utf-8 -*-
# Receta para generar FM_Overlay.exe. Se usa con Crear_EXE.bat (no hace falta tocarla).
import os
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas, binaries, hiddenimports = [], [], []

# librerías que PyInstaller no detecta solo (cargan módulos y ficheros por nombre)
# torchvision trae operadores nativos (torchvision::nms...) en sus DLL/.pyd; sin recogerlos "operator ... does not exist"
for paquete in ("fmsave", "easyocr", "torch", "torchvision"):
    d, b, h = collect_all(paquete)
    datas += d
    binaries += b
    hiddenimports += h

# fmsave descomprime las partidas con zstd: en Python 3.12 viene de backports.zstd
try:
    hiddenimports += collect_submodules("backports.zstd")
    hiddenimports += ["backports", "backports.zstd"]
except Exception:
    pass

hiddenimports += ["keyboard", "pyautogui", "pyperclip", "psutil", "mss", "pytesseract", "pyclipper", "shapely"]

# no se usan y solo engordan el programa
excludes = ["matplotlib", "IPython", "notebook", "pytest", "rapidocr_onnxruntime", "onnxruntime"]

CONSOLA = os.environ.get("FM_CONSOLA") == "1"   # Crear_EXE.bat consola → versión que enseña errores

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FM_Overlay",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,          # UPX corrompe las DLL de Qt y torch y dispara falsos positivos del antivirus
    console=CONSOLA,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="FM_Overlay",
)
