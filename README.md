<div align="center">

# ⚽ FM Tactical Copilot

### Tu copiloto táctico para **Football Manager 26**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/UI-PyQt6-41CD52?logo=qt&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?logo=windows&logoColor=white)
![FM26](https://img.shields.io/badge/Football%20Manager-26-8B5CF6)

*Un overlay que lee tu partida guardada y te ayuda a decidir, sin salir del juego.*

</div>

---

## ✨ Qué hace

| | Pestaña | Para qué sirve |
|---|---|---|
| 🧑‍🎓 | **Jugador** | Valoración rápida del jugador que tienes en pantalla (F9) |
| 👥 | **Plantilla** | Estado y puntos débiles de tu equipo |
| 🗓️ | **Planificación** | Qué reforzar y cuándo |
| 🌱 | **Cantera** | Promesas listas para subir |
| 🔭 | **Ojeo** | Candidatos por posición |
| 🛡️ | **Rival** | Análisis del próximo oponente |
| 🧑‍🏫 | **Staff** | Cuerpo técnico, huecos y candidatos (preparadores, captación, médico) |
| ❓ | **Ayuda** | Manual y glosario |
| 🩺 | **Sistema** | Comprobaciones, recarga automática y reporte de problemas |

## 🚀 Empezar en 4 pasos

1. 💾 **Guarda** tu partida en FM
2. 📂 **Elige** el archivo `.fm` en el overlay
3. 🔄 El panel se **actualiza solo** al guardar
4. 🎯 Pulsa **F9** sobre un jugador para analizarlo

## ⌨️ Atajos

| Tecla | Acción |
|---|---|
| `F9` | Escanear la pantalla |
| `F10` | Mostrar / ocultar overlay |
| `Esc` | Plegar el overlay |

> 🔒 Con el overlay abierto el juego no recibe clics; al plegarlo (orbe) sí.

## 🛠️ Instalación

### Opción fácil: ejecutable
1. Instala [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (con idioma español)
2. Ejecuta `Crear_EXE.bat` → genera `dist\FM_Overlay\FM_Overlay.exe`
3. *(Opcional)* Instala [Inno Setup 6](https://jrsoftware.org/isdl.php) y ejecuta `Crear_Instalador.bat` para tener un instalador de un clic

### Desde el código
```bash
pip install -r requirements.txt
python main.py
```

## 📚 Documentación

👉 **[Manual del proyecto: qué hace cada archivo](docs/MANUAL_DE_ARCHIVOS.md)** (con diagrama de cómo encajan las piezas)

## 🧩 Estructura

```
main.py          → ventana, pestañas y automatismos
data_engine.py   → lectura de la partida (.fm) y cálculos
parser.py        → OCR de pantalla
staff_ui.py      → pestaña de Staff
ayuda.py / ayuda_ui.py → manual, diagnóstico y Sistema
theme.py         → colores y componentes visuales
```

<div align="center">

Hecho con 💜 para managers que no quieren perder ni un detalle.

</div>
