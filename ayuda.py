"""Ayuda, diagnóstico y utilidades de primer arranque de FM Tactical Copilot.

Módulo sin dependencias de Qt: se puede probar solo y lo usan main.py (pestaña ❓ Ayuda, estado del
sistema, selector de partida) y parser.py (localizar Tesseract).
"""
import importlib.util
import os
import shutil
import sys
import time
from pathlib import Path

# ----------------------------------------------------------------------------------------------
# PARTIDAS GUARDADAS
# ----------------------------------------------------------------------------------------------
# FM26 usa «Football Manager 26» en la carpeta de usuario; se acepta también «2026» por si cambia.
CARPETAS_FM = ("Football Manager 26", "Football Manager 2026")
_NOMBRES_DOCUMENTOS = ("Documents", "Documentos", "Mis documentos", "My Documents")


def _documentos_windows():
    """Carpeta «Documentos» real según Windows (respeta redirecciones a OneDrive y el idioma)."""
    try:
        import ctypes
        from ctypes import wintypes
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:  # 5 = CSIDL_PERSONAL
            return Path(buf.value)
    except Exception:
        pass
    return None


def carpetas_documentos():
    """Posibles carpetas «Documentos», de la más fiable a la menos."""
    candidatas = []
    real = _documentos_windows()
    if real is not None:
        candidatas.append(real)
    bases = []
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        valor = os.environ.get(var)
        if valor:
            bases.append(Path(valor))
    bases.append(Path.home())
    for base in bases:
        for nombre in _NOMBRES_DOCUMENTOS:
            candidatas.append(base / nombre)
    vistas, unicas = set(), []
    for c in candidatas:
        clave = str(c).lower()
        if clave not in vistas:
            vistas.add(clave)
            unicas.append(c)
    return unicas


def carpetas_partidas(documentos=None):
    """Carpetas «games» de FM que existen realmente en este equipo."""
    encontradas = []
    for docs in (documentos if documentos is not None else carpetas_documentos()):
        for nombre_fm in CARPETAS_FM:
            carpeta = Path(docs) / "Sports Interactive" / nombre_fm / "games"
            try:
                if carpeta.is_dir() and carpeta not in encontradas:
                    encontradas.append(carpeta)
            except OSError:
                continue
    return encontradas


def partida_mas_reciente(carpetas):
    """El .fm modificado más recientemente (en la carpeta y un nivel por debajo), o None."""
    mejor, mejor_t = None, -1.0
    for carpeta in carpetas:
        try:
            archivos = list(Path(carpeta).glob("*.fm")) + list(Path(carpeta).glob("*/*.fm"))
        except OSError:
            continue
        for f in archivos:
            try:
                t = f.stat().st_mtime
            except OSError:
                continue
            if t > mejor_t:
                mejor, mejor_t = f, t
    return mejor


def sugerir_partida(ruta_actual=None, documentos=None):
    """Ruta con la que abrir el selector de archivos: ya viene el guardado más reciente seleccionado.

    Si ya había una partida cargada se sugiere el .fm más reciente de su misma carpeta; si no, el más
    reciente de las carpetas de FM detectadas; y si no hay ninguna, la carpeta personal del usuario.
    """
    try:
        if ruta_actual:
            carpeta = Path(ruta_actual).parent
            if carpeta.is_dir():
                reciente = partida_mas_reciente([carpeta])
                return str(reciente or carpeta)
        carpetas = carpetas_partidas(documentos)
        reciente = partida_mas_reciente(carpetas)
        if reciente is not None:
            return str(reciente)
        if carpetas:
            return str(carpetas[0])
    except Exception:
        pass
    return str(Path.home())


# ----------------------------------------------------------------------------------------------
# TESSERACT (lo usa el OCR de reserva para leer números)
# ----------------------------------------------------------------------------------------------
def localizar_tesseract():
    """Ruta a tesseract.exe o None. Antes estaba fijada a C:\\Program Files\\Tesseract-OCR."""
    explicita = os.environ.get("TESSERACT_CMD")
    if explicita and Path(explicita).is_file():
        return explicita
    en_path = shutil.which("tesseract")
    if en_path:
        return en_path
    candidatas = []
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            candidatas.append(Path(base) / "Tesseract-OCR" / "tesseract.exe")
            candidatas.append(Path(base) / "Programs" / "Tesseract-OCR" / "tesseract.exe")
    candidatas.append(Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"))
    candidatas.append(Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"))
    for c in candidatas:
        try:
            if c.is_file():
                return str(c)
        except OSError:
            continue
    return None


# ----------------------------------------------------------------------------------------------
# DIAGNÓSTICO DEL SISTEMA («¿por qué no me funciona?»)
# ----------------------------------------------------------------------------------------------
def _hace(horas):
    if horas < 1:
        return "menos de 1 hora"
    if horas < 48:
        return f"{int(horas)} h"
    return f"{int(horas // 24)} días"


def diagnostico_sistema(db_lista=False, n_jugadores=0, club="", ruta_fm="", fm_abierto=False,
                        ocr_listo=False, error_ocr="", error_atajos="", horas_desde_guardado=None,
                        automatizacion=True, hay_tesseract=None, hay_fmsave=None, staff_info=None):
    """Lista de comprobaciones: dicts con nivel (ok/warn/err/info), titulo, detalle y solucion."""
    if hay_tesseract is None:
        hay_tesseract = localizar_tesseract() is not None
    if hay_fmsave is None:
        hay_fmsave = importlib.util.find_spec("fmsave") is not None

    items = []

    def add(nivel, titulo, detalle="", solucion=""):
        items.append({"nivel": nivel, "titulo": titulo, "detalle": detalle, "solucion": solucion})

    # 1. Librería para leer partidas
    if hay_fmsave:
        add("ok", "Lector de partidas instalado")
    else:
        add("err", "Falta la librería «fmsave»", "Sin ella no se puede leer el archivo .fm.",
            "Abre una terminal y ejecuta: pip install fmsave")

    # 2. Partida cargada
    if db_lista and n_jugadores > 0:
        add("ok", "Partida cargada", f"{n_jugadores:,} jugadores en memoria.".replace(",", "."))
    elif ruta_fm:
        add("err", "No se pudo leer la partida", f"Archivo: {Path(ruta_fm).name}",
            "Comprueba que es un guardado de FM26 y pulsa 📂 para elegirlo otra vez.")
    else:
        add("err", "Todavía no has cargado ninguna partida", "El panel necesita el archivo .fm de tu guardado.",
            "Pulsa 📂 CARGAR PARTIDA (.FM) y elige tu guardado más reciente.")

    # 3. Club
    if db_lista and n_jugadores > 0:
        if club:
            add("ok", f"Club detectado: {club}")
        else:
            add("warn", "No se ha detectado tu club",
                "Sin club no se pueden calcular plantilla, huecos ni recomendaciones.",
                "Guarda la partida en FM con tu club activo y pulsa 🔄.")

    # 4. Antigüedad del guardado
    if horas_desde_guardado is not None and db_lista:
        if horas_desde_guardado >= 72:
            add("warn", f"Tu guardado tiene {_hace(horas_desde_guardado)}",
                "Si has jugado desde entonces, el panel no lo sabe.",
                "Guarda la partida en FM y pulsa 🔄 para actualizar.")
        else:
            add("info", f"Último guardado hace {_hace(horas_desde_guardado)}")

    # 5. Juego abierto
    if not automatizacion:
        add("warn", "Automatización desactivada",
            "Faltan librerías (pyautogui, psutil o pyperclip): «Abrir en FM» no funcionará.",
            "Ejecuta: pip install pyautogui psutil pyperclip")
    elif fm_abierto:
        add("ok", "Football Manager detectado")
    else:
        add("info", "No veo Football Manager abierto",
            "El panel funciona igual, pero escanear (F9) y «Abrir en FM» necesitan el juego a la vista.")

    # 6. OCR
    if error_ocr:
        add("err", "El lector de pantalla (OCR) no ha arrancado", error_ocr,
            "Reinstala las dependencias (pip install easyocr torch) y reinicia el programa.")
    elif ocr_listo:
        add("ok", "Lector de pantalla (OCR) listo")
    else:
        add("info", "El lector de pantalla se está preparando", "La primera vez puede tardar un minuto.")

    # 7. Tesseract
    if hay_tesseract:
        add("ok", "Tesseract encontrado")
    else:
        add("warn", "Tesseract no encontrado",
            "El escaneo funciona, pero puede fallar al leer algún atributo suelto.",
            "Instálalo desde github.com/UB-Mannheim/tesseract/wiki (marca «añadir al PATH»).")

    # 8. Staff: ¿cómo se sabe a qué departamento pertenece cada persona?
    if staff_info and staff_info.get("cargado"):
        metodo = staff_info.get("metodo")
        sel = staff_info.get("seleccion") or {}
        if sel:
            add("info", f"Primer equipo: {sel.get('en_listas_del_club', 0)} personas",
                f"Filas con el nombre del club: {sel.get('club_coincide', 0)} → solo tu club (sin el femenino) "
                f"{sel.get('solo_tu_club', 0)} → primer equipo {sel.get('primer_equipo', 0)} → en las listas del club "
                f"{sel.get('en_listas_del_club', 0)}.")
        if metodo == "puesto":
            add("ok", "Staff clasificado por su puesto real",
                f"Columna «{staff_info.get('columna')}» ({staff_info.get('reconocidos', 0)} de {staff_info.get('total_club', 0)} reconocidos).")
        elif metodo == "lista":
            add("ok", "Staff clasificado por las listas de tu club",
                "El guardado agrupa al staff en tres listas, que equivalen a los departamentos del juego.")
        else:
            add("warn", "Los departamentos del staff son una estimación",
                "No se pudo deducir el departamento de cada persona a partir del guardado: se estima por atributos y puede "
                "no coincidir con el juego." + (f" Motivo: {staff_info['motivo_listas']}." if staff_info.get("motivo_listas") else ""),
                "Lee el informe del juego (Staff ▸ Huecos ▸ 📋) o pulsa 🔬 Copiar informe del staff y envíalo.")
        inf = staff_info.get("informe")
        if inf:
            if inf.get("coincide"):
                add("ok", "El staff coincide con el informe del juego", f"{inf['total_juego']} personas · leído {inf['fecha']}.")
            else:
                add("warn", "El staff no coincide con el informe del juego",
                    f"El panel cuenta {inf['total_guardado']} en el primer equipo y el juego {inf['total_juego']}.",
                    "Pulsa 🔬 Copiar informe del staff y envíalo para afinarlo.")

    # 9. Atajos de teclado
    if error_atajos:
        add("warn", "Los atajos de teclado no están activos", error_atajos,
            "Prueba a ejecutar el programa como administrador. Mientras tanto usa el botón ⚡ ESCANEAR.")
    else:
        add("ok", "Atajos F9 / F10 activos")

    return items


def resumen_diagnostico(items):
    """(nivel global, texto corto) a partir de las comprobaciones."""
    errores = sum(1 for i in items if i["nivel"] == "err")
    avisos = sum(1 for i in items if i["nivel"] == "warn")
    if errores:
        return "err", f"{errores} problema{'s' if errores != 1 else ''} por resolver"
    if avisos:
        return "warn", f"Todo funciona · {avisos} aviso{'s' if avisos != 1 else ''}"
    return "ok", "Todo listo"


def informe_texto(items):
    """Texto plano para copiar y pegar al pedir ayuda."""
    marca = {"ok": "[OK]  ", "warn": "[AVISO]", "err": "[ERROR]", "info": "[INFO] "}
    lineas = [f"FM Tactical Copilot · diagnóstico ({time.strftime('%Y-%m-%d %H:%M')})",
              f"Python {sys.version.split()[0]} · {sys.platform}", ""]
    for i in items:
        lineas.append(f"{marca.get(i['nivel'], '[INFO] ')} {i['titulo']}")
        if i["detalle"]:
            lineas.append(f"        {i['detalle']}")
        if i["solucion"] and i["nivel"] in ("warn", "err"):
            lineas.append(f"        -> {i['solucion']}")
    return "\n".join(lineas)


# ----------------------------------------------------------------------------------------------
# CONTENIDO DE AYUDA
# ----------------------------------------------------------------------------------------------
PASOS_INICIO = [
    ("1", "Guarda tu partida en Football Manager",
     "El panel lee el archivo guardado (.fm). No ve nada que no hayas guardado: hazlo antes de empezar y "
     "después de cada partido."),
    ("2", "Cárgala aquí",
     "Pulsa 📂 CARGAR PARTIDA (.FM) arriba. Te abrirá la carpeta de tus guardados con el más reciente ya "
     "seleccionado. La primera lectura tarda unos segundos; después carga al instante."),
    ("3", "Abre un perfil y pulsa F9",
     "En FM26 abre la ficha de cualquier jugador (o de un miembro del staff) y pulsa F9, o el botón "
     "⚡ ESCANEAR. Verás su mejor posición y rol, cómo entrenarle y si te conviene."),
    ("4", "Explora las pestañas",
     "Plantilla (tu equipo), Planif. (qué posiciones reforzar), Cantera (jóvenes), Ojeo (fichajes), "
     "Rival (cómo se juega contra el próximo equipo) y Staff (tu cuerpo técnico)."),
]

# (texto a buscar en el título de la ficha, título visible, explicación en lenguaje llano)
# El orden importa: las claves más específicas van antes (p. ej. INTRANSFERIBLE antes que TRANSFERIBLE).
SEMAFOROS = [
    ("INTRANSFERIBLE", "🔒 NO VIABLE · INTRANSFERIBLE",
     "Su club lo ha declarado no a la venta. Olvídate de él por ahora."),
    ("PEOR QUE TU PLANTILLA", "🟠 NO VIABLE · PEOR QUE TU PLANTILLA",
     "No mejora lo que ya tienes en esa posición. No merece la pena pagar por él."),
    ("MEJORA A TU TITULAR", "🟢 VIABLE · MEJORA A TU TITULAR",
     "Subiría el nivel de tu once. Es un fichaje que merece la pena intentar."),
    ("ROTACIÓN / FUTURO", "🔵 VIABLE · ROTACIÓN / FUTURO",
     "Te sirve de recambio o como inversión a medio plazo. No es urgente."),
    ("TITULAR CLAVE", "🟢 TITULAR CLAVE · RENOVAR / BLINDAR",
     "Es importante para tu equipo y rinde. Renueva su contrato antes de que se acerque al final."),
    ("PROMESA DEL CLUB", "🔵 PROMESA DEL CLUB · RENOVAR Y CEDER",
     "Joven con potencial. Renuévalo y, si no juega, cédelo a un equipo donde sume minutos."),
    ("FONDO DE ARMARIO", "🟡 FONDO DE ARMARIO · ROTACIÓN",
     "Cumple como recambio para rotaciones y copas, sin ser clave."),
    ("VETERANO EN DECLIVE", "🔴 VETERANO EN DECLIVE · BUSCAR SALIDA",
     "Mayor y con el rendimiento a la baja. Véndelo o no renueves mientras aún tenga valor."),
    ("TRANSFERIBLE", "🔴 TRANSFERIBLE / BUSCAR SALIDA",
     "Está por debajo de lo que necesitas. Lo mejor es traspasarlo y liberar sitio y sueldo."),
    ("OJEAR", "🔍 RECOMIENDA OJEAR",
     "No tienes su informe completo, así que lo que ves es una estimación. Envía un ojeador 1-2 semanas, "
     "guarda la partida y vuelve a escanearlo."),
]


def explicar_ficha(datos):
    """Explicación en lenguaje llano del diagnóstico de una ficha ('' si no hay ninguna)."""
    titulo = str((datos or {}).get("semaforo_titulo", "")).upper()
    for clave, _visible, texto in SEMAFOROS:
        if clave in titulo:
            return texto
    return ""


GLOSARIO = [
    ("Posición y rol",
     "La posición es dónde juega (DC, MC, LD…). El rol es cómo juega ahí (ariete, organizador, carrilero…). "
     "El panel te sugiere los dos: el que mejor encaja con sus atributos."),
    ("Con y sin posesión",
     "Un jugador puede tener un rol cuando tu equipo tiene el balón y otro cuando lo pierde. El panel indica "
     "uno para cada fase."),
    ("Nivel y potencial",
     "El nivel es lo bueno que es hoy; el potencial, hasta dónde puede llegar. Un jugador joven con mucho "
     "margen entre ambos es una inversión; uno mayor con poco margen rinde ya, pero no crecerá."),
    ("Foco de entrenamiento",
     "En 🏋️ Entrenar el panel te indica qué trabajar con ese jugador para que mejore en lo que más le sirve "
     "para su posición."),
    ("Contrato",
     "Cuando le queda poco, su valor baja y puede marcharse gratis. Por eso el panel te avisa de renovar a "
     "los importantes y de vender a los que no cuentan antes de que se devalúen."),
    ("Intocables ⭐",
     "Jugadores que marcas como clave. El panel los destaca para que no los vendas por error."),
    ("Preselección",
     "Tu lista de objetivos de fichaje: los jugadores externos que has guardado con «+ Preselección»."),
    ("Ojeo",
     "En FM no ves todos los atributos de un jugador de otro club hasta que un ojeador lo estudia. Si lo "
     "escaneas sin informe completo, el panel estima y te lo avisa."),
    ("Chollo",
     "Un jugador bueno para lo poco que cuesta en comparación con su nivel."),
    ("Cantera y filial",
     "Jóvenes de tu propio club. La pestaña Cantera te dice a quién promocionar, a quién ceder y a quién "
     "revisar."),
    ("Nivel de liga (Primera / Segunda / Tercera)",
     "Ajusta lo exigente que es el panel: en Primera pide más calidad para dar el visto bueno que en "
     "categorías inferiores. Elige la de tu equipo."),
    ("Staff: huecos y titulares",
     "Para cada área del cuerpo técnico (preparación física, porteros, ojeo, fisioterapia…) defines cuántas "
     "plazas quieres. «Vacante» = te faltan personas competentes; «mejorable» = están cubiertas pero con "
     "gente justa; «cubierto» = vas bien."),
]

CONSEJOS_NOVATO = [
    "Guarda antes de fichar o renovar. Si sale mal, puedes volver atrás.",
    "Mira siempre edad y contrato: un jugador de 33 años con dos temporadas por delante es un riesgo; uno de "
    "19 con potencial es una inversión.",
    "No necesitas un once de estrellas: necesitas buenos titulares, recambios decentes en cada posición y "
    "algunos jóvenes que crezcan. La pestaña Planif. te enseña dónde estás flojo.",
    "Ojea antes de pagar mucho por alguien de otro club: sus atributos pueden estar ocultos hasta que un "
    "ojeador lo informe.",
    "Cuida tu cuerpo técnico: mejores entrenadores y preparadores hacen progresar más a toda la plantilla "
    "(pestaña Staff → Huecos).",
    "Adapta el rol al jugador, no al revés: el panel te dice el rol que mejor le encaja.",
    "Renueva con tiempo a los importantes y vende a quien no entra en tus planes antes de que su contrato "
    "se acabe.",
]

# Manual de instrucciones: (icono + nombre de la pestaña, para qué sirve, [pasos o trucos])
MANUAL_RESUMEN = (
    "FM Tactical Copilot lee tu partida guardada de Football Manager 26 y la combina con lo que ves en pantalla "
    "(pulsando F9) para decirte a quién fichar, cómo entrenar a cada jugador y cómo está tu cuerpo técnico. "
    "Todo se calcula en tu ordenador."
)

MANUAL = [
    ("🔰  Antes de empezar",
     "Lo que necesita la app para funcionar bien.",
     ["Guarda la partida en Football Manager (el panel solo ve lo que está guardado en el archivo .fm).",
      "Pulsa 📂 CARGAR PARTIDA (.FM) y elige tu guardado. Se abre la carpeta de tus partidas con la más reciente "
      "marcada. La primera lectura tarda unos segundos.",
      "Tras cada partido: guarda en FM y pulsa 🔄 en la barra superior para que el panel se actualice.",
      "Para escanear pantallas (F9) mantén FM abierto y visible; el lector de pantalla (OCR) tarda un poco en "
      "arrancar la primera vez."]),
    ("👤  Jugador",
     "La ficha de análisis de cualquier jugador.",
     ["En FM abre la ficha de un jugador y pulsa F9 (o el botón ⚡ ESCANEAR). La app lo identifica por nombre, "
      "edad y contrato en tu partida.",
      "Verás su mejor posición, el rol con y sin posesión, el foco de entrenamiento y un diagnóstico de fichaje "
      "o de contrato con su explicación.",
      "«+ Preselección» lo guarda para seguirlo; «🎮 Abrir en FM» te lleva a su ficha en el juego.",
      "También puedes abrirlo desde Plantilla, Cantera u Ojeo; «⬅ Volver» te devuelve a donde estabas."]),
    ("👥  Plantilla",
     "Tu equipo de un vistazo.",
     ["Lista a tus jugadores con su nivel y su estado. Pulsa uno para ver su ficha completa.",
      "Sirve para decidir renovaciones, ventas y quién necesita un cambio de rol o de entrenamiento."]),
    ("🧭  Planif.",
     "Qué posiciones necesitas reforzar.",
     ["Hace una radiografía de cada demarcación (titular, suplente y relevo) y marca dónde faltan efectivos o "
      "nivel.",
      "Desde una posición débil puedes crear un foco de búsqueda (🎯 Foco) que se conecta con la pestaña Ojeo."]),
    ("🌱  Cantera",
     "Tus juveniles y filiales.",
     ["Muestra a los jóvenes de tu club y los equipos inferiores, con su potencial.",
      "Pulsa a uno para ver su ficha y decidir si subirlo, cederlo o seguir formándolo."]),
    ("🔭  Ojeo",
     "Encontrar fichajes.",
     ["🔎 Buscar: escribe nombre, club o posición para comprobar si encaja contigo.",
      "🎯 Focos: búsquedas guardadas (por posición, edad y nivel). La app te propone guías para crearlas en FM26.",
      "📌 Preselección: tu lista corta de objetivos. 💎 Libres / Últ. año filtra los chollos: agentes libres o con "
      "el contrato a punto de acabar."]),
    ("⚔️  Rival",
     "Preparar el próximo partido.",
     ["Muestra a tu próximo rival y notas recomendadas sobre cómo jugarle.",
      "Puedes añadir tus propias notas (por ejemplo «sufren a la espalda»); quedan guardadas por equipo."]),
    ("👔  Staff",
     "Tu cuerpo técnico, dividido en tres departamentos: Preparadores, Captación y Médico.",
     ["Equipo: tus miembros por departamento con su nota sobre 20 y un semáforo (ÓPTIMO, CUMPLIDOR, REFORZAR). "
      "Pulsa uno para ver su perfil y comparar.",
      "Huecos: las plazas libres de cada departamento y qué perfil conviene buscar.",
      "Candidato: abre el perfil de un miembro del staff en FM y pulsa F9; la app te dice si mejora a los que ya "
      "tienes y para qué puesto es mejor.",
      "Vs rival: compara tu staff con el de tu próximo rival.",
      "📋 Leer informe del juego: con el «Informe del cuerpo técnico» abierto en FM, lee las cifras oficiales "
      "(por ejemplo 25/28) y las compara con las de la partida guardada."]),
    ("❓  Ayuda",
     "Esta pestaña.",
     ["El estado del sistema te dice si falta algo (partida, lector de pantalla, FM abierto).",
      "Si algo falla, «📋 Copiar informe» deja el diagnóstico listo para pegarlo al pedir ayuda."]),
    ("⌨️  Atajos y ventana",
     "Manejar la app sin tocar el ratón.",
     ["F9: escanear lo que se ve en FM.  F10: mostrar u ocultar la app.  Esc: minimizar.",
      "La ventana se queda encima de FM; arrástrala y se acuerda de dónde la dejaste."]),
]

ATAJOS = [
    ("F9", "Escanear el perfil abierto en FM26"),
    ("F10", "Mostrar u ocultar el panel"),
    ("Esc", "Minimizar el panel a un cuadradito"),
    ("🔄", "Actualizar datos tras guardar la partida en FM"),
]

PROBLEMAS = [
    ("F9 no hace nada",
     "Prueba a ejecutar el programa como administrador. Si FM está en pantalla completa exclusiva, ponlo en "
     "ventana o «ventana sin bordes». Mientras tanto puedes usar el botón ⚡ ESCANEAR."),
    ("Lee mal el nombre del jugador",
     "Deja la ficha completa a la vista, sin ventanas encima, y pulsa F9 sin mover el ratón. Si aun así falla, "
     "abre al jugador desde la pestaña Plantilla u Ojeo: ahí no hace falta leer la pantalla."),
    ("«Abrir en FM» no encuentra al jugador",
     "Esa función pulsa en posiciones de pantalla pensadas para FM26 en español y a pantalla completa. Con "
     "otra resolución o idioma puede fallar: busca al jugador a mano en FM y pulsa F9."),
    ("Faltan jugadores o los datos están viejos",
     "El panel solo conoce lo que hay en el archivo guardado. Guarda la partida en FM y pulsa 🔄."),
    ("Error al leer el .fm",
     "Comprueba que es un guardado de FM26 y que «fmsave» está instalado (pip install fmsave). El estado "
     "del sistema de arriba te dice qué falta."),
    ("La primera carga es lenta",
     "La primera vez lee todo el archivo de la partida. Las siguientes usan una copia en memoria y tardan "
     "segundos."),
]


# ----------------------------------------------------------------------------------------------
# INFORME DEL CUERPO TÉCNICO DEL JUEGO (Club ▸ Informe del cuerpo técnico)
# Es la fuente de verdad de plazas y vacantes: el guardado no dice a qué departamento pertenece cada
# persona, pero esta pantalla sí, así que se lee por OCR.
# ----------------------------------------------------------------------------------------------
import difflib
import re
import unicodedata

DEPARTAMENTOS_INFORME = [
    ("Preparadores", "Equipo de preparadores", "prepar"),
    ("Captación", "Equipo de captación", "captac"),
    ("Médico", "Equipo médico", "medic"),
]

ROLES_STAFF_ES = [
    "Analista de rendimiento", "Analista de contrataciones", "Ojeador", "Jefe de ojeadores",
    "Científico deportivo", "Fisioterapeuta", "Jefe de fisioterapia", "Médico",
    "Segundo entrenador", "Entrenador", "Entrenador de porteros", "Preparador físico",
    "Entrenador de balón parado", "Responsable de desarrollo juvenil",
]


def _sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", str(texto).lower()) if unicodedata.category(c) != "Mn")


def canonizar_rol(texto):
    """Devuelve el nombre del puesto con su ortografía correcta si se reconoce (el OCR suele perder las tildes)."""
    limpio = re.sub(r"\s+", " ", str(texto)).strip(" .,;:()")
    if not limpio:
        return ""
    norm = _sin_tildes(limpio)
    mejor, mejor_r = None, 0.0
    for rol in ROLES_STAFF_ES:
        r = difflib.SequenceMatcher(None, norm, _sin_tildes(rol)).ratio()
        if r > mejor_r:
            mejor, mejor_r = rol, r
    return mejor if mejor_r >= 0.86 else limpio


def _caja(c):
    bbox, texto = c[0], str(c[1])
    xs = [p[0] for p in bbox]
    ys = [p[1] for p in bbox]
    return {"texto": texto, "norm": _sin_tildes(texto), "x1": min(xs), "x2": max(xs),
            "y1": min(ys), "y2": max(ys), "yc": (min(ys) + max(ys)) / 2.0, "alto": max(max(ys) - min(ys), 1.0)}


_RE_FRACCION = re.compile(r"(\d{1,3})\s*[/|\\Il]\s*(\d{1,3})")
_RE_VACANTES = re.compile(r"(\d+)\s*puestos?\s*vacantes?", re.IGNORECASE)


def parsear_informe_staff(cajas):
    """Convierte las cajas de texto del OCR de la pantalla en plazas y vacantes por departamento.

    `cajas`: lista de (bbox, texto, confianza) como la de EasyOCR. Solo usa posiciones relativas, así que
    no depende de la resolución. Devuelve None si no encuentra el informe en pantalla.
    """
    items = [_caja(c) for c in cajas if str(c[1]).strip()]
    if not items:
        return None

    cabeceras = []
    for clave, nombre, patron in DEPARTAMENTOS_INFORME:
        candidatas = [i for i in items if "equipo" in i["norm"] and patron in i["norm"]]
        if candidatas:
            cabeceras.append((clave, nombre, min(candidatas, key=lambda i: i["yc"])))
    if not cabeceras:
        return None
    cabeceras.sort(key=lambda t: t[2]["yc"])

    if len(cabeceras) >= 2:
        difs = sorted(b[2]["yc"] - a[2]["yc"] for a, b in zip(cabeceras, cabeceras[1:]))
        alto_bloque = difs[len(difs) // 2]
    else:
        alto_bloque = cabeceras[0][2]["alto"] * 4.5

    departamentos = []
    for n, (clave, nombre, cab) in enumerate(cabeceras):
        y_min = cab["yc"] - cab["alto"]
        if n + 1 < len(cabeceras):
            sig = cabeceras[n + 1][2]
            y_max = sig["yc"] - sig["alto"]
        else:
            y_max = cab["yc"] + alto_bloque * 0.75
        bloque = [i for i in items if i is not cab and y_min <= i["yc"] < y_max]
        bloque.append(cab)

        ocupados = capacidad = None
        for i in sorted(bloque, key=lambda i: -i["x1"]):          # la fracción está a la derecha
            m = _RE_FRACCION.search(i["texto"])
            if m and int(m.group(2)) >= int(m.group(1)):
                ocupados, capacidad = int(m.group(1)), int(m.group(2))
                break

        vacantes, roles = None, []
        for i in sorted(bloque, key=lambda i: i["yc"]):
            if "vacant" not in i["norm"]:
                continue
            if re.search(r"\b(sin|no hay|ningun)\b", i["norm"]) or "completo" in i["norm"]:
                vacantes = 0
                break
            m = _RE_VACANTES.search(i["texto"])
            if m:
                vacantes = int(m.group(1))
            par = re.search(r"\((.*?)(\)|$)", i["texto"])
            if par:
                roles = [canonizar_rol(r) for r in par.group(1).split(",") if r.strip()]
            break
        if vacantes is None and ocupados is not None:
            vacantes = capacidad - ocupados
        if ocupados is None and capacidad is None and vacantes is None:
            continue
        departamentos.append({"clave": clave, "nombre": nombre, "ocupados": ocupados, "capacidad": capacidad,
                              "vacantes": vacantes, "roles_vacantes": [r for r in roles if r]})

    if not departamentos:
        return None
    return {
        "departamentos": departamentos,
        "total_ocupados": sum(d["ocupados"] or 0 for d in departamentos),
        "total_plazas": sum(d["capacidad"] or 0 for d in departamentos),
        "total_vacantes": sum(d["vacantes"] or 0 for d in departamentos),
        "epoch": time.time(),
        "fecha": time.strftime("%Y-%m-%d %H:%M"),
    }