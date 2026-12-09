<div align="center">

# 📚 Manual del proyecto — qué hace cada archivo

**FM Tactical Copilot** · Overlay de escritorio para Football Manager 26

*Pensado para que cualquier persona, sepa programar o no, entienda cómo está construido.*

</div>

---

## 🎯 La idea en 30 segundos

Football Manager no ofrece una API pública. Este proyecto combina **dos fuentes de datos** para ayudar al manager:

| Fuente | Cómo se obtiene | Para qué |
|---|---|---|
| 💾 **Partida guardada (`.fm`)** | Se lee con la librería `fmsave` | Plantilla, staff, atributos, contratos… |
| 👁️ **La pantalla del juego** | Captura + OCR (EasyOCR y Tesseract) | Saber qué jugador estás mirando ahora mismo |

Todo se muestra en un **overlay** (ventana flotante sobre el juego) con PyQt6.

## 🗺️ Cómo encajan las piezas

```mermaid
flowchart LR
    FM[("💾 Partida .fm")] --> DE["🧠 data_engine.py<br/>lee y calcula"]
    PANT["🖥️ Pantalla de FM"] --> PA["👁️ parser.py<br/>OCR"]
    PA --> DE
    KEY["⌨️ watcher.py<br/>atajos F9 / F10"] --> MAIN
    DE --> MAIN["🪟 main.py<br/>ventana y pestañas"]
    MAIN --> STAFF["🧑‍🏫 staff_ui.py"]
    MAIN --> AYUDA["❓ ayuda.py + ayuda_ui.py"]
    TH["🎨 theme.py<br/>estilo visual"] --> MAIN
    TH --> STAFF
    TH --> AYUDA
```

---

## 🧩 Código fuente (`.py`)

### 🪟 `main.py` — el director de orquesta
*≈2.800 líneas · es el archivo que se ejecuta.*

- Crea la **ventana overlay** siempre visible, con sus pestañas: Jugador, Plantilla, Planificación, Cantera, Ojeo, Rival, Staff, Ayuda y Sistema.
- Muestra la **pantalla de carga** al arrancar y el **manual de bienvenida**.
- **Bloquea los clics hacia el juego** mientras el overlay está desplegado y los deja pasar cuando se pliega a orbe.
- Vigila el archivo guardado: **avisa si es antiguo** y **recarga solo** cuando guardas en FM.
- Lanza los **automatismos** (clics sobre FM con `pyautogui`) y gestiona los hilos para que la interfaz nunca se congele.
- Guarda y recupera la configuración del usuario.

### 🧠 `data_engine.py` — el cerebro
*≈3.700 líneas · sin interfaz gráfica.*

- Abre la partida `.fm` con `fmsave` y la convierte en tablas de jugadores y staff.
- Calcula **valoraciones, roles recomendados, planes de entrenamiento, ojeo y cantera**.
- **Staff:** separa a los empleados en *Preparadores / Captación / Médico* usando el orden documentado de las listas del juego, ignora perfiles de directivos y reproduce los mismos recuentos que el informe del juego.
- Detecta la escala de los atributos y puntúa cada puesto (por ejemplo, los analistas se valoran por *análisis de datos* y *negociación*).
- Guarda una **caché** para no releer la partida entera cada vez.

### 👁️ `parser.py` — los ojos
*≈280 líneas*

- Captura la pantalla (`mss`) y lee texto con **EasyOCR** y **Tesseract**.
- Limpia nombres, contratos y números que el OCR suele leer mal.
- Carga `torch` y `easyocr` **en segundo plano** para que la ventana aparezca al instante.

### 🧑‍🏫 `staff_ui.py` — pantalla del cuerpo técnico
*≈700 líneas*

- Dibuja tarjetas de cada miembro del staff con su nota y estado (OK / REFORZAR).
- Muestra los **huecos** por departamento y los candidatos recomendados.
- Perfiles clicables con el detalle de atributos.

### ❓ `ayuda.py` — datos de ayuda y diagnóstico
*≈620 líneas · lógica, sin ventanas.*

- Contiene el **manual** (texto de cada sección) y el glosario.
- Hace las **comprobaciones del sistema**: ¿Tesseract instalado?, ¿FM abierto?, ¿partida cargada y reciente?
- Genera el **informe de diagnóstico** que se copia con el botón *Reportar un problema*.
- Busca automáticamente la partida más reciente en Documentos.

### 🩺 `ayuda_ui.py` — pantalla de Ayuda y Sistema
*≈420 líneas*

- `DialogoManual`: la **ventana emergente de bienvenida** con la casilla *No volver a mostrar*.
- `PestanaAyuda`: las pestañas **Ayuda** (manual, glosario, atajos) y **Sistema** (semáforos de estado, recarga automática, reporte de problemas).

### ⌨️ `watcher.py` — los atajos de teclado
*≈60 líneas*

- Hilo que escucha **F9** (escanear) y **F10** (mostrar/ocultar) incluso con FM en primer plano.
- Con antirrebote: mantener la tecla pulsada no dispara el escaneo varias veces.

### 🎨 `theme.py` — la identidad visual
*≈700 líneas*

- Paleta de colores (fondo oscuro, violeta y cian), estilos de botones y etiquetas.
- Animaciones de despliegue y *fade-in*, brillo del panel (`PanelCristal`) y colores por posición.

---

## 📦 Empaquetado y utilidades

| Archivo | Qué hace |
|---|---|
| 📄 `requirements.txt` | Lista de librerías necesarias (`pip install -r requirements.txt`) |
| 🧱 `FM_Overlay.spec` | Receta de **PyInstaller** para crear el `.exe` con todo incluido (torch, easyocr, fmsave…) |
| ▶️ `Crear_EXE.bat` | Doble clic → genera `dist\FM_Overlay\FM_Overlay.exe` |
| 🔁 `Reinicia.bat` | Atajo para volver a compilar |
| 🧹 `Limpiar.bat` | Borra temporales (`__pycache__`, `build`, logs) pidiendo confirmación |
| 📀 `Instalador.iss` | Script de **Inno Setup**: crea un instalador con acceso directo y aviso si falta Tesseract |
| 🛠️ `Crear_Instalador.bat` | Localiza Inno Setup y compila el instalador |
| 🙈 `.gitignore` | Evita subir configuración personal, cachés, logs y partidas `.fm` |

---

## 🔄 Un ejemplo de principio a fin

1. Abres el programa → `main.py` muestra la **pantalla de carga** y precarga el OCR en segundo plano.
2. `data_engine.py` abre tu partida y rellena las pestañas.
3. Estás en FM mirando a un jugador → pulsas **F9** (`watcher.py`).
4. `parser.py` captura la pantalla y lee el nombre; `data_engine.py` lo busca en la partida.
5. `main.py` te enseña su valoración, rol ideal y plan de entrenamiento.
6. Guardas la partida → el overlay **detecta el cambio y se actualiza solo**.

## 🧰 Tecnologías

`Python` · `PyQt6` · `fmsave` · `EasyOCR` · `Tesseract` · `PyTorch` · `mss` · `pyautogui` · `keyboard` · `PyInstaller` · `Inno Setup`

---

<div align="center">

⬅️ [Volver al README](../README.md)

</div>
