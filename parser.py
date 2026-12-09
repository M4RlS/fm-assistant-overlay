import re
import unicodedata
import warnings
import mss
import numpy as np
import pytesseract
from PIL import Image, ImageOps
from ayuda import localizar_tesseract, parsear_informe_staff
from data_engine import recomendar_rol_y_entrenamiento

warnings.filterwarnings("ignore", category=UserWarning)

# Tesseract: se localiza solo (PATH, Program Files, LocalAppData…). Antes la ruta estaba fijada y fallaba
# en cualquier equipo con otra instalación.
_ruta_tesseract = localizar_tesseract()
if _ruta_tesseract:
    pytesseract.pytesseract.tesseract_cmd = _ruta_tesseract

_reader = None

def obtener_reader():
    global _reader
    if _reader is None:
        # torch y easyocr tardan varios segundos en importarse: se cargan aquí (en el hilo de precarga),
        # no al abrir el programa, para que la ventana aparezca enseguida
        import easyocr
        import torch
        usar_gpu = torch.cuda.is_available()
        _reader = easyocr.Reader(['en'], gpu=usar_gpu, verbose=False)
    return _reader

MAPA_COLUMNAS_FIJO = [
    [
        "cabeceo", "centros", "control", "entradas", "marcaje",
        "pases", "regate", "remate", "tecnica", "tiros lejanos",
        "penaltis", "saques de esquina", "saques largos", "tiros libres"
    ],
    [
        "agresividad", "anticipacion", "colocacion", "concentracion",
        "decisiones", "desmarques", "determinacion", "juego en equipo",
        "liderazgo", "sacrificio", "serenidad", "talento", "valentia", "vision"
    ],
    [
        "aceleracion", "agilidad", "alcance de salto", "equilibrio",
        "fuerza", "recuperacion fisica", "resistencia", "velocidad"
    ]
]

def quitar_tildes(texto):
    return ''.join(
        c for c in unicodedata.normalize('NFD', texto.lower())
        if unicodedata.category(c) != 'Mn'
    )

def rescatar_numero_fila(img_franja_der, y_centro_escalado, escala=2):
    w, h = img_franja_der.size
    y_real = int(y_centro_escalado / escala)

    y1 = max(0, y_real - 13)
    y2 = min(h, y_real + 13)

    casilla = img_franja_der.crop((0, y1, w, y2))
    casilla_grande = casilla.resize((casilla.width * 4, casilla.height * 4), Image.Resampling.BILINEAR)

    gris = ImageOps.grayscale(casilla_grande)
    binaria = gris.point(lambda p: 0 if p > 72 else 255)
    con_margen = ImageOps.expand(binaria, border=12, fill=255)
    try:
        txt = pytesseract.image_to_string(
            con_margen, lang="eng",
            config="--psm 7 -c tessedit_char_whitelist=0123456789"
        )
    except Exception:
        return 4  # Tesseract no instalado o fallo puntual: el escaneo sigue con el valor por defecto
    digitos = re.sub(r"\D", "", txt.strip())
    if digitos and 1 <= int(digitos) <= 20:
        return int(digitos)
    return 4

def _unir_cajas_nombre(cajas):
    """Une TODAS las cajas de texto de la línea del nombre (antes solo se leía la primera, la de más a la izquierda)."""
    if not cajas:
        return ""

    def altura(c):
        return abs(c[0][2][1] - c[0][0][1])

    ref = max(cajas, key=altura)
    y_ref = (ref[0][0][1] + ref[0][2][1]) / 2
    tol = max(altura(ref), 1) * 0.7
    misma_linea = [c for c in cajas if abs((c[0][0][1] + c[0][2][1]) / 2 - y_ref) <= tol]
    misma_linea.sort(key=lambda c: c[0][0][0])
    return " ".join(c[1] for c in misma_linea)


def _limpiar_nombre_ocr(texto):
    """Conserva cualquier letra (ć, ö, ł, ñ...), espacios, guiones, apóstrofes y puntos. Antes solo sobrevivían las del español."""
    limpio = "".join(c for c in texto if c.isalpha() or c in " -'’.")
    return " ".join(limpio.split())


def _leer_contrato_ocr(texto_valor_norm):
    """Extrae el año de fin de contrato desde el bloque superior derecho (ej. '30/6/2030' -> '2030')."""
    match_fecha = re.search(r"\d{1,2}/\d{1,2}/(20\d{2})", texto_valor_norm)
    if not match_fecha:
        match_fecha = re.search(r"(20\d{2})", texto_valor_norm)
    return match_fecha.group(1) if match_fecha else "--"

def capturar_pantalla_completa():
    with mss.mss() as sct:
        captura = sct.grab(sct.monitors[1])
        return Image.frombytes("RGB", captura.size, captura.bgra, "raw", "BGRX")


def leer_informe_staff(img):
    """Lee la pantalla «Informe del cuerpo técnico» del juego: plazas, ocupados y vacantes por departamento.

    Devuelve un dict con los departamentos o None si esa pantalla no está a la vista.
    """
    reader = obtener_reader()
    if img.width > 1920:  # en 4K el OCR sería lento sin ganar precisión: el análisis solo usa posiciones relativas
        img = img.resize((1920, int(img.height * 1920 / img.width)), Image.Resampling.BILINEAR)
    return parsear_informe_staff(reader.readtext(np.array(img), detail=1))


def capturar_solo_identidad():
    reader = obtener_reader()

    with mss.mss() as sct:
        monitor = sct.monitors[1]
        captura = sct.grab(monitor)
        img = Image.frombytes("RGB", captura.size, captura.bgra, "raw", "BGRX")

    ancho, alto = img.size
    zona_nombre = img.crop((int(ancho * 0.105), int(alto * 0.118), int(ancho * 0.24), int(alto * 0.155)))
    zona_edad = img.crop((int(ancho * 0.145), int(alto * 0.180), int(ancho * 0.255), int(alto * 0.218)))

    zona_valor = img.crop((int(ancho * 0.655), int(alto * 0.120), int(ancho * 0.810), int(alto * 0.215)))

    nombre_limpio = _limpiar_nombre_ocr(_unir_cajas_nombre(reader.readtext(np.array(zona_nombre), detail=1)))

    res_edad = reader.readtext(np.array(zona_edad), detail=0)
    match_edad = re.search(r"(\d{2})\s*a", quitar_tildes(" ".join(res_edad)))
    edad = int(match_edad.group(1)) if match_edad else None

    # Año de fin de contrato: tercera pista (junto a nombre y edad) para distinguir jugadores parecidos
    res_valor = reader.readtext(np.array(zona_valor), detail=0)
    contrato_fin = _leer_contrato_ocr(quitar_tildes(" ".join(res_valor)))

    return {"nombre": nombre_limpio, "edad": edad, "contrato_fin": contrato_fin, "imagen_completa": img}

def capturar_y_analizar(img_precapturada=None):
    reader = obtener_reader()

    if img_precapturada is not None:
        img = img_precapturada
    else:
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            captura = sct.grab(monitor)
            img = Image.frombytes("RGB", captura.size, captura.bgra, "raw", "BGRX")

    ancho, alto = img.size

    zona_nombre = img.crop((int(ancho * 0.105), int(alto * 0.118), int(ancho * 0.24), int(alto * 0.155)))
    zona_edad = img.crop((int(ancho * 0.145), int(alto * 0.180), int(ancho * 0.255), int(alto * 0.218)))
    zona_valor = img.crop((int(ancho * 0.655), int(alto * 0.120), int(ancho * 0.810), int(alto * 0.215)))

    nombre_limpio = _limpiar_nombre_ocr(
        _unir_cajas_nombre(reader.readtext(np.array(zona_nombre), detail=1))
    ) or "Jugador Detectado"

    res_edad = reader.readtext(np.array(zona_edad), detail=0)
    match_edad = re.search(r"(\d{2})\s*a", quitar_tildes(" ".join(res_edad)))
    edad = int(match_edad.group(1)) if match_edad else 25

    res_valor = reader.readtext(np.array(zona_valor), detail=0)
    texto_valor_norm = quitar_tildes(" ".join(res_valor))
    no_a_la_venta = ("no a la venta" in texto_valor_norm) or ("venta" in texto_valor_norm and "no" in texto_valor_norm)
    valores_m = [float(v.replace(",", ".")) for v in re.findall(r"(\d+(?:[.,]\d+)?)\s*m", texto_valor_norm)]
    valor_medio = sum(valores_m) / len(valores_m) if valores_m else 0.0
    contrato_fin = _leer_contrato_ocr(texto_valor_norm)

    tiras_numeros = [
        img.crop((int(ancho * 0.375), int(alto * 0.32), int(ancho * 0.425), int(alto * 0.84))),
        img.crop((int(ancho * 0.555), int(alto * 0.32), int(ancho * 0.605), int(alto * 0.84))),
        img.crop((int(ancho * 0.735), int(alto * 0.32), int(ancho * 0.785), int(alto * 0.84)))
    ]

    ys_col1 = [0.036, 0.097, 0.158, 0.219, 0.280, 0.341, 0.402, 0.463, 0.524, 0.585,
               0.728, 0.789, 0.850, 0.911]
    ys_col2 = [0.036 + i * 0.061 for i in range(14)]
    ys_col3 = [0.036 + i * 0.061 for i in range(8)]
    ys_por_columna = [ys_col1, ys_col2, ys_col3]

    atributos_fm = {}
    escala_num = 2

    for idx_col, tira in enumerate(tiras_numeros):
        w_t, h_t = tira.size
        tira_escalada = tira.resize((w_t * escala_num, h_t * escala_num), Image.Resampling.BILINEAR)
        h_esc = h_t * escala_num

        det_numeros = reader.readtext(
            np.array(tira_escalada),
            allowlist='0123456789',
            detail=1
        )

        numeros = []
        for bbox, texto, _ in det_numeros:
            y_centro = (bbox[0][1] + bbox[2][1]) / 2
            solo_digitos = re.sub(r"\D", "", texto.strip())
            if solo_digitos and 1 <= int(solo_digitos) <= 20:
                numeros.append((y_centro, int(solo_digitos)))

        nombres_col = MAPA_COLUMNAS_FIJO[idx_col]
        ys_col = ys_por_columna[idx_col]

        for nombre_attr, y_rel in zip(nombres_col, ys_col):
            y_esperada = y_rel * h_esc
            mejor_num = None
            menor_dist = 32
            for y_num, val in numeros:
                dist = abs(y_esperada - y_num)
                if dist < menor_dist:
                    menor_dist = dist
                    mejor_num = val

            if mejor_num is None:
                mejor_num = rescatar_numero_fila(tira, y_esperada, escala=escala_num)

            atributos_fm[nombre_attr] = mejor_num

    def media_fifa(lista_claves):
        valores = [atributos_fm[k] for k in lista_claves if k in atributos_fm]
        if not valores:
            return 0
        return round((sum(valores) / len(valores)) * 5)

    stats_fifa = {
        "PAC": media_fifa(["aceleracion", "velocidad"]),
        "SHO": media_fifa(["remate", "remate", "tiros lejanos", "penaltis", "serenidad"]),
        "PAS": media_fifa(["pases", "vision", "centros", "tecnica"]),
        "DRI": media_fifa(["regate", "control", "agilidad", "equilibrio"]),
        "DEF": media_fifa(["entradas", "entradas", "marcaje", "marcaje", "colocacion", "cabeceo", "anticipacion"]),
        "PHY": media_fifa(["fuerza", "resistencia", "agresividad", "alcance de salto"])
    }

    mejor_pos, rol_con, rol_sin, entreno_rec = recomendar_rol_y_entrenamiento([], atributos_fm)

    semaforo_color = "#38BDF8"
    semaforo_titulo = "🔍 RECOMIENDA OJEAR (PERFIL PARCIAL OCR)"
    if no_a_la_venta:
        texto_precio = "🔒 Declarado no a la venta  |  Manda ojeador 1 sem."
    elif valor_medio > 0:
        texto_precio = f"Valor estimado: ~{round(valor_medio, 1)}M €  |  Manda ojeador 1-2 sem."
    else:
        texto_precio = "Perfil sin ojeo completo  |  Manda ojeador 1-2 sem."

    consejo = (
        f"Jugador externo ({edad} años). Envía un ojeador durante 1-2 semanas y guarda partida "
        f"para destapar su informe completo, lesiones y viabilidad real frente a tu plantilla."
    )

    return {
        "fuente": "OCR · OJEAR",
        "nombre": nombre_limpio,
        "edad": edad,
        "atributos_crudos": atributos_fm,
        "fifa": stats_fifa,
        "mejor_posicion": f"{mejor_pos} (Estimada)",
        "mejor_rol": rol_con,
        "rol_sin_posesion": rol_sin,
        "entrenamiento": entreno_rec,
        "semaforo_titulo": semaforo_titulo,
        "semaforo_color": semaforo_color,
        "texto_precio": texto_precio,
        "consejo": consejo,
        "pie_habil": "--",
        "contrato_fin": contrato_fin,
        "condicion": "--"
    }