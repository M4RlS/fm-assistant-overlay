import json
import pickle
import re
import unicodedata
from collections import defaultdict
from enum import Enum
from functools import lru_cache
from pathlib import Path

try:
    import fmsave
except ImportError:
    fmsave = None

CONFIG_PATH = Path("copilot_config.json")
CACHE_PATH = Path("cache_partida.pkl")

ORDEN_POSICION_FIFA = {
    "POR": 1,
    "DFC": 2, "LI": 3, "LD": 4, "CAI": 5, "CAD": 6,
    "MCD": 7, "MC": 8, "MI": 9, "MD": 10, "MCO": 11,
    "EI": 12, "ED": 13, "SD": 14, "DC": 15, "JUG": 99
}

ROLES_FM26_POR_POSICION = {
    "POR": [
        {"nombre": "Portero con juego de pies", "attrs": ["blocaje", "alcance aereo", "mando en el area", "comunicacion", "saques de puerta", "colocacion", "reflejos", "agilidad"]},
        {"nombre": "Portero", "attrs": ["blocaje", "alcance aereo", "mando en el area", "comunicacion", "colocacion", "reflejos", "agilidad", "concentracion"]},
        {"nombre": "Portero sin complicaciones", "attrs": ["blocaje", "alcance aereo", "mando en el area", "comunicacion", "colocacion", "reflejos", "agilidad", "concentracion"]}
    ],
    "DFC": [
        {"nombre": "Central con toque", "attrs": ["cabeceo", "marcaje", "pases", "entradas", "anticipacion", "colocacion", "fuerza", "alcance de salto"]},
        {"nombre": "Central avanzado", "attrs": ["cabeceo", "marcaje", "pases", "entradas", "anticipacion", "decisiones", "colocacion", "tecnica"]},
        {"nombre": "Central", "attrs": ["cabeceo", "marcaje", "pases", "entradas", "anticipacion", "colocacion", "fuerza", "alcance de salto"]},
        {"nombre": "Central defensivo", "attrs": ["cabeceo", "marcaje", "pases", "entradas", "anticipacion", "colocacion", "fuerza", "alcance de salto"]}
    ],
    "LAT": [
        {"nombre": "Lateral ofensivo", "attrs": ["centros", "marcaje", "entradas", "juego en equipo", "sacrificio", "aceleracion", "resistencia", "velocidad"]},
        {"nombre": "Lateral ofensivo creador", "attrs": ["pases", "entradas", "vision", "decisiones", "control", "tecnica", "juego en equipo", "aceleracion"]},
        {"nombre": "Carrilero por dentro", "attrs": ["pases", "entradas", "anticipacion", "decisiones", "colocacion", "juego en equipo", "aceleracion", "serenidad"]},
        {"nombre": "Lateral por dentro", "attrs": ["cabeceo", "marcaje", "entradas", "anticipacion", "colocacion", "fuerza"]},
        {"nombre": "Lateral defensivo", "attrs": ["marcaje", "entradas", "anticipacion", "colocacion", "juego en equipo", "aceleracion", "concentracion"]}
    ],
    "CAR": [
        {"nombre": "Lateral ofensivo avanzado", "attrs": ["centros", "regate", "desmarques", "tecnica", "juego en equipo", "sacrificio", "aceleracion", "resistencia"]},
        {"nombre": "Lateral ofensivo", "attrs": ["centros", "marcaje", "entradas", "juego en equipo", "sacrificio", "aceleracion", "resistencia", "velocidad"]},
        {"nombre": "Lateral ofensivo creador", "attrs": ["pases", "entradas", "vision", "decisiones", "control", "tecnica", "juego en equipo", "aceleracion"]},
        {"nombre": "Carrilero por dentro", "attrs": ["pases", "entradas", "anticipacion", "decisiones", "colocacion", "juego en equipo", "aceleracion", "serenidad"]}
    ],
    "MCD": [
        {"nombre": "Pivote organizador", "attrs": ["pases", "vision", "decisiones", "control", "tecnica", "juego en equipo", "serenidad"]},
        {"nombre": "Organizador todoterreno", "attrs": ["desmarques", "pases", "vision", "decisiones", "control", "tecnica", "juego en equipo", "sacrificio"]},
        {"nombre": "Centrocampista todoterreno", "attrs": ["desmarques", "pases", "entradas", "juego en equipo", "sacrificio", "resistencia"]},
        {"nombre": "Medio cierre", "attrs": ["cabeceo", "marcaje", "entradas", "anticipacion", "colocacion", "juego en equipo", "fuerza", "alcance de salto"]},
        {"nombre": "Mediocentro", "attrs": ["entradas", "anticipacion", "colocacion", "juego en equipo", "concentracion"]}
    ],
    "MC": [
        {"nombre": "Centrocampista organizador", "attrs": ["desmarques", "pases", "vision", "decisiones", "control", "tecnica", "juego en equipo", "serenidad"]},
        {"nombre": "Organizador adelantado", "attrs": ["desmarques", "pases", "vision", "decisiones", "control", "tecnica", "juego en equipo", "serenidad"]},
        {"nombre": "Centrocampista interior", "attrs": ["centros", "desmarques", "pases", "control", "tecnica", "sacrificio", "aceleracion", "serenidad"]},
        {"nombre": "Mediapunta", "attrs": ["tiros lejanos", "desmarques", "pases", "control", "tecnica", "talento", "serenidad"]},
        {"nombre": "Centrocampista", "attrs": ["pases", "entradas", "decisiones", "control", "juego en equipo"]}
    ],
    "MED_BANDA": [
        {"nombre": "Centrocampista de banda", "attrs": ["centros", "pases", "decisiones", "tecnica", "juego en equipo", "sacrificio", "resistencia", "velocidad"]},
        {"nombre": "Extremo", "attrs": ["centros", "regate", "tecnica", "juego en equipo", "aceleracion", "velocidad", "agilidad"]},
        {"nombre": "Extremo organizador", "attrs": ["centros", "regate", "desmarques", "pases", "vision", "decisiones", "control", "tecnica"]},
        {"nombre": "Extremo por dentro", "attrs": ["regate", "control", "tecnica", "juego en equipo", "aceleracion", "agilidad", "serenidad"]}
    ],
    "MCO": [
        {"nombre": "Organizador adelantado (MP)", "attrs": ["desmarques", "pases", "vision", "decisiones", "control", "tecnica", "juego en equipo", "serenidad"]},
        {"nombre": "Rol libre", "attrs": ["regate", "tiros lejanos", "desmarques", "pases", "vision", "control", "tecnica", "talento"]},
        {"nombre": "Segundo delantero", "attrs": ["remate", "desmarques", "anticipacion", "control", "aceleracion", "serenidad"]},
        {"nombre": "Mediapunta (MP)", "attrs": ["tiros lejanos", "desmarques", "pases", "control", "tecnica", "talento", "serenidad"]},
        {"nombre": "Centrocampista interior (MP)", "attrs": ["centros", "desmarques", "pases", "control", "tecnica", "sacrificio", "aceleracion", "serenidad"]}
    ],
    "EXT": [
        {"nombre": "Delantero por dentro", "attrs": ["regate", "desmarques", "anticipacion", "control", "tecnica", "aceleracion", "agilidad", "serenidad"]},
        {"nombre": "Delantero escorado", "attrs": ["regate", "desmarques", "anticipacion", "control", "tecnica", "aceleracion", "velocidad", "agilidad"]},
        {"nombre": "Extremo organizador", "attrs": ["centros", "regate", "desmarques", "pases", "vision", "decisiones", "control", "tecnica"]},
        {"nombre": "Extremo por dentro", "attrs": ["regate", "control", "tecnica", "juego en equipo", "aceleracion", "agilidad", "serenidad"]},
        {"nombre": "Extremo", "attrs": ["centros", "regate", "tecnica", "juego en equipo", "aceleracion", "velocidad", "agilidad"]}
    ],
    "DC": [
        {"nombre": "Delantero centro", "attrs": ["remate", "cabeceo", "desmarques", "control", "tecnica", "aceleracion", "fuerza", "serenidad"]},
        {"nombre": "Ariete", "attrs": ["remate", "cabeceo", "desmarques", "anticipacion", "aceleracion", "serenidad", "concentracion"]},
        {"nombre": "Delantero buscaespacios", "attrs": ["remate", "cabeceo", "desmarques", "control", "tecnica", "aceleracion", "fuerza", "serenidad"]},
        {"nombre": "Delantero de apoyo", "attrs": ["remate", "desmarques", "control", "tecnica", "fuerza", "serenidad"]},
        {"nombre": "Falso nueve", "attrs": ["regate", "desmarques", "pases", "vision", "decisiones", "control", "tecnica", "juego en equipo"]},
        {"nombre": "Hombre objetivo", "attrs": ["remate", "cabeceo", "desmarques", "fuerza", "alcance de salto", "equilibrio", "valentia", "agresividad"]}
    ]
}

MAPA_ENTRENAMIENTO_INDIVIDUAL = {
    "remate": "Finalización (Remate y Serenidad)",
    "serenidad": "Finalización / Serenidad bajo presión",
    "tiros lejanos": "Disparo (Tiros lejanos y Técnica)",
    "cabeceo": "Juego Aéreo (Cabeceo y Salto)",
    "alcance de salto": "Potencia y Salto (Fuerza/Salto)",
    "pases": "Pases y Visión (Distribución)",
    "vision": "Pases y Visión (Juego entre líneas)",
    "centros": "Centros y Desborde por Banda",
    "control": "Control de Balón y Primer Toque",
    "tecnica": "Técnica Individual y Control",
    "regate": "Regate y Conducción",
    "entradas": "Entradas y Robo de Balón",
    "marcaje": "Marcaje y Defensa Individual",
    "colocacion": "Posicionamiento Defensivo",
    "anticipacion": "Lectura de Juego y Anticipación",
    "concentracion": "Concentración y Disciplina Táctica",
    "decisiones": "Toma de Decisiones con/sin Balón",
    "desmarques": "Desmarques y Ataque sin Balón",
    "juego en equipo": "Cohesión y Juego en Equipo",
    "sacrificio": "Aguante y Sacrificio Defensivo",
    "aceleracion": "Rapidez (Aceleración y Agilidad)",
    "velocidad": "Rapidez (Velocidad Punta)",
    "agilidad": "Agilidad y Equilibrio",
    "equilibrio": "Equilibrio y Protección de Balón",
    "fuerza": "Fuerza Física y Duelos",
    "resistencia": "Resistencia y Aguante Físico",
    "talento": "Creatividad y Talento Ofensivo",
    "valentia": "Valentía y Disputas Divididas",
    "agresividad": "Intensidad y Presión",
    "blocaje": "Portería: Blocaje y Seguridad Aérea",
    "alcance aereo": "Portería: Alcance Aéreo y Centros",
    "mando en el area": "Portería: Mando en el Área",
    "comunicacion": "Portería: Comunicación Defensiva",
    "saques de puerta": "Portería: Distribución con el Pie",
    "reflejos": "Portería: Paradas y Reflejos"
}

NOMBRE_POSICION_FOCO = {
    "POR": "Portería",
    "DFC": "Central",
    "LI": "Lateral Izquierdo",
    "LD": "Lateral Derecho",
    "CAI": "Carrilero Izquierdo",
    "CAD": "Carrilero Derecho",
    "MCD": "Pivote / MCD",
    "MC": "Centrocampista",
    "MI": "Interior Izquierdo",
    "MD": "Interior Derecho",
    "MCO": "Mediapunta",
    "EI": "Extremo Izquierdo",
    "ED": "Extremo Derecho",
    "DC": "Delantero Centro"
}

_COLS_OJEO = ["attributes_judging_player_ability", "attributes_judging_player_potential", "attributes_judging_staff_ability"]
# Los analistas de contrataciones/rendimiento no destacan juzgando jugadores sino analizando datos y negociando
_COLS_ANALISIS = ["attributes_analysing_data", "attributes_negotiating"]

AREAS_STAFF_FM = {
    "Preparación física": ["attributes_fitness", "attributes_sports_science"],
    "Táctica y análisis": ["attributes_tactical", "attributes_tactical_knowledge", "attributes_analysing_data"],
    "Entrenamiento técnico": ["attributes_technical", "attributes_attacking", "attributes_defending", "attributes_possession", "attributes_set_pieces"],
    "Porteros": ["attributes_goalkeeping"],
    "Ojeo y captación": _COLS_OJEO,
    "Fisioterapia": ["attributes_physiotherapy"],
    "Gestión y jóvenes": ["attributes_people_management", "attributes_motivating", "attributes_working_with_youngsters"]
}

CATEGORIAS_STAFF = [
    ("Preparadores", ["Preparación física", "Entrenamiento técnico", "Porteros", "Táctica y análisis", "Gestión y jóvenes"]),
    ("Captación", ["Ojeo y captación"]),
    ("Médico", ["Fisioterapia"]),
]
_CATEGORIA_POR_AREA = {area: cat for cat, areas in CATEGORIAS_STAFF for area in areas}


def categoria_staff(area):
    return _CATEGORIA_POR_AREA.get(area, CATEGORIAS_STAFF[0][0])


PUESTO_SUGERIDO_FM = {
    "Preparación física": "Preparador físico",
    "Táctica y análisis": "Segundo entrenador / Analista",
    "Entrenamiento técnico": "Entrenador de primer equipo",
    "Porteros": "Entrenador de porteros",
    "Ojeo y captación": "Ojeador / Jefe de ojeadores",
    "Fisioterapia": "Fisioterapeuta",
    "Gestión y jóvenes": "Responsable de cantera",
}

PLANTILLA_IDEAL_STAFF_DEFECTO = {
    "Preparación física": 2,
    "Táctica y análisis": 2,
    "Entrenamiento técnico": 3,
    "Porteros": 2,
    "Ojeo y captación": 3,
    "Fisioterapia": 3,
    "Gestión y jóvenes": 1,
}

ICONO_TIPO_STAFF = {
    "hueco": "🟢", "mejora": "🟢", "pareja": "🟡",
    "no_mejora": "🔴", "no_llega": "🔴", "sin_necesidad": "⚪",
}


def _umbrales_staff(nivel_liga):
    ok = 14.0 if nivel_liga == "Primera División" else (12.5 if nivel_liga == "Segunda División" else 11.0)
    return ok, ok - 2.0


def _texto_opcion_staff(op, resumen, umbral_rev):
    area = op["area"]
    r = resumen[area]
    flojo = r["mas_flojo"]
    tipo = op["tipo"]
    if tipo == "hueco":
        txt = f"Cubre un hueco: te faltan {r['vacantes']} en {area} (competentes {r['competentes']}/{r['ideal']})"
        if flojo is not None and flojo["nota_20"] < umbral_rev:
            txt += f" · sustituiría a {flojo['nombre']} ({flojo['nota_20']}/20)"
        return txt
    if tipo == "mejora":
        return f"+{op['diff']} sobre {flojo['nombre']} ({flojo['nota_20']}/20), el titular más flojo de {area}"
    if tipo == "pareja":
        signo = "+" if op["diff"] >= 0 else ""
        return f"{signo}{op['diff']} vs {flojo['nombre']} ({flojo['nota_20']}/20): nivel similar al que ya tienes en {area}"
    if tipo == "no_mejora":
        return f"{op['diff']} vs {flojo['nombre']} ({flojo['nota_20']}/20): tus titulares de {area} son mejores"
    if tipo == "no_llega":
        return f"Nota {op['nota']}/20: por debajo del mínimo ({umbral_rev}/20) para {area}"
    return f"Tu estructura ideal no contempla plazas en {area}"


# ---------------------------------------------------------------------------------------------
# PUESTO REAL DEL STAFF
# El departamento de cada persona (preparadores / captación / médico) lo decide su PUESTO en el juego, no sus
# atributos. Si el guardado trae una columna con el puesto, se usa; si no, se estima por atributos como antes.
# ---------------------------------------------------------------------------------------------
_COLUMNAS_PUESTO = (
    "job", "role", "staff_role", "job_role", "job_title", "current_job", "job_name", "role_name",
    "staff_job", "job_type", "position", "staff_position",
)

# (fragmentos del puesto en inglés o español sin tildes, área, departamento). Lo más específico va primero.
_REGLAS_PUESTO = [
    (("sports scien", "cientifico deport"), "Preparación física", "Médico"),
    (("physio", "fisio", "doctor", "medic"), "Fisioterapia", "Médico"),
    (("recruit", "contrat", "chief scout", "jefe de ojead", "scout", "ojead", "data analyst", "analista de datos"),
     "Ojeo y captación", "Captación"),
    (("performance analyst", "match analyst", "analista de rendim", "analyst", "analista"),
     "Táctica y análisis", "Preparadores"),
    (("goalkeep", "porter"), "Porteros", "Preparadores"),
    (("fitness", "preparador fis", "conditioning"), "Preparación física", "Preparadores"),
    (("youth", "cantera", "juvenil", "desarrollo"), "Gestión y jóvenes", "Preparadores"),
    (("assistant", "segundo entren", "number two"), "Táctica y análisis", "Preparadores"),
    (("coach", "entrenador", "set piece", "balon parado"), "Entrenamiento técnico", "Preparadores"),
]


def _uid_txt(valor):
    """uid como texto estable: 680, 680.0 y '680' dan lo mismo."""
    s = limpiar_valor(valor)
    if not s:
        return ""
    try:
        return str(int(float(s)))
    except (TypeError, ValueError):
        return s


def _indices_lista(valor):
    """Índices de las listas del club en las que figura una persona: (1,) → [1]; () → []."""
    if valor is None:
        return []
    items = list(valor) if isinstance(valor, (tuple, list, set)) else re.findall(r"\d+", str(valor))
    out = []
    for x in items:
        try:
            out.append(int(x))
        except (TypeError, ValueError):
            pass
    return out


def _a_num(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return -1.0


def _en_primer_equipo(row):
    try:
        return int(float(limpiar_valor(row.get("team_slot")))) == 0
    except (TypeError, ValueError):
        return False


_DEPARTAMENTOS = ("Preparadores", "Captación", "Médico")
_MAPA_LISTAS_FMSAVE = {0: "Médico", 1: "Preparadores", 2: "Captación"}
_AREAS_PREPARADORES = [a for c, areas in CATEGORIAS_STAFF if c == "Preparadores" for a in areas]


def _puntuaciones_departamento(row):
    """Nota de la persona en cada departamento (la de su mejor área dentro de él)."""
    return {
        "Preparadores": max(_score_staff_area(row, AREAS_STAFF_FM[a]) for a in _AREAS_PREPARADORES),
        "Captación": _score_staff_area(row, AREAS_STAFF_FM["Ojeo y captación"]),
        "Médico": max(_score_staff_area(row, ["attributes_physiotherapy"]),
                      _score_staff_area(row, ["attributes_sports_science"])),
    }


_JOB_PREPARADORES = ("job_ratings_fitness_coach", "job_ratings_goalkeeping_coach", "job_ratings_set_piece_coach")
_JOB_MEDICO = ("job_ratings_physio", "job_ratings_sports_scientist")


def _num_seguro(v):
    try:
        x = float(v)
        return None if x != x else x
    except (TypeError, ValueError):
        return None


def _tiene_atributos_staff(filas):
    """¿Trae la partida atributos de staff (attributes_*) con valor? En algunas versiones del guardado no vienen."""
    for f in filas[:60]:
        for k, v in f.items():
            if str(k).startswith("attributes_") and _num_seguro(v) is not None:
                return True
    return False


def _estadisticas_job_ratings(filas):
    """Media y desviación de cada job_ratings_* entre las filas dadas (para comparar personas entre sí)."""
    cols = [c for c in _JOB_PREPARADORES + _JOB_MEDICO]
    out = {}
    for c in cols:
        vals = [x for x in (_num_seguro(f.get(c)) for f in filas) if x is not None]
        if len(vals) >= 3:
            m = sum(vals) / len(vals)
            sd = (sum((x - m) ** 2 for x in vals) / len(vals)) ** 0.5
            if sd > 1e-9:
                out[c] = (m, sd)
    return out


def _puntuaciones_por_job_ratings(row, stats):
    """Notas 0-20 por departamento a partir de job_ratings_* (cuando no hay atributos). Los ojeadores no tienen
    valoración propia: son quienes puntúan bajo en todos los trabajos de entrenador, fisio y científico deportivo."""
    def z(c):
        if c not in stats:
            return None
        v = _num_seguro(row.get(c))
        return None if v is None else (v - stats[c][0]) / stats[c][1]

    def nota(zs):
        zs = [x for x in zs if x is not None]
        return None if not zs else max(1.0, min(20.0, 10.0 + 3.0 * max(zs)))

    prep = nota([z(c) for c in _JOB_PREPARADORES])
    med = nota([z(c) for c in _JOB_MEDICO])
    todos = [x for x in [z(c) for c in _JOB_PREPARADORES + _JOB_MEDICO] if x is not None]
    capt = None if not todos else max(1.0, min(20.0, 10.0 - 3.0 * max(todos)))
    return {"Preparadores": prep if prep is not None else 10.0,
            "Médico": med if med is not None else 10.0,
            "Captación": capt if capt is not None else 10.0}


def _perfil_direccion(row):
    """Perfil de directivo (director deportivo/técnico): negocia y juzga al personal muy por encima de lo normal.
    Estas personas no pertenecen a los equipos de preparadores, captación o médico del informe del juego."""
    vals = [_num_seguro(row.get(c)) for c in ("attributes_negotiating", "attributes_judging_staff_ability",
                                              "attributes_people_management")]
    if any(v is None for v in vals):
        return False
    media = sum(vals) / len(vals)
    return media >= (66 if _STAFF_ESCALA_100 else 13.2)


def clasificar_puesto_staff(valor):
    """(área, departamento) a partir del texto del puesto, o None si no se reconoce (p. ej. un id numérico)."""
    texto = normalizar_texto(limpiar_valor(valor))
    if not texto or texto.replace(".", "").isdigit():
        return None
    for fragmentos, area, departamento in _REGLAS_PUESTO:
        if any(f in texto for f in fragmentos):
            return area, departamento
    return None


_STAFF_ESCALA_100 = False   # el guardado trae los atributos de staff en 0-100 (no en 1-20): se detecta al cargar


def _detectar_escala_staff(filas):
    global _STAFF_ESCALA_100
    _STAFF_ESCALA_100 = False
    for f in filas[:400]:
        for k, v in f.items():
            if str(k).startswith("attributes_"):
                n = _num_seguro(v)
                if n is not None and n > 20:
                    _STAFF_ESCALA_100 = True
                    return


def _score_staff_area(fila, cols_area):
    vals = []
    for c in cols_area:
        v = fila.get(c)
        if v is not None and str(v).lower() not in ("nan", "<na>", "none", "nat", ""):
            try:
                num = float(v)
                vals.append(num / 5.0 if (_STAFF_ESCALA_100 or num > 20.0) else num)
            except Exception:
                pass
    if not vals:
        return 10.0
    nota = round(sum(vals) / len(vals), 1)
    if cols_area is _COLS_OJEO:   # en captación vale tanto ser buen ojeador como buen analista
        return max(nota, _score_staff_area(fila, _COLS_ANALISIS))
    return nota


def _semaforo_staff(nota_20, contrato_fin="", anio_partida=None, nivel_liga="Primera División"):
    umbral_ok = 14.0 if nivel_liga == "Primera División" else (12.5 if nivel_liga == "Segunda División" else 11.0)
    umbral_rev = umbral_ok - 2.0
    anio_ref = int(anio_partida) if anio_partida else 2026
    m = re.search(r"\b(20\d{2})\b", str(contrato_fin or ""))
    vence_pronto = bool(m and int(m.group(1)) <= anio_ref)

    if nota_20 >= umbral_ok and not vence_pronto:
        return "🟢 ÓPTIMO", "#10B981"
    if nota_20 >= umbral_rev:
        return ("🟡 REVISAR (CONTRATO)" if vence_pronto else "🟡 CUMPLIDOR"), "#F59E0B"
    return "🔴 REFORZAR", "#EF4444"


@lru_cache(maxsize=262144)
def _normalizar_cacheado(texto):
    return "".join(
        c for c in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(c) != "Mn"
    ).strip()


def normalizar_texto(texto):
    if not texto:
        return ""
    return _normalizar_cacheado(texto if isinstance(texto, str) else str(texto))


_VALORES_NULOS = {"", "nan", "<na>", "none", "nat", "null"}


def limpiar_valor(valor, defecto=""):
    if valor is None:
        return defecto
    if isinstance(valor, float) and valor != valor:
        return defecto
    s = str(valor).strip()
    if s.lower() in _VALORES_NULOS:
        return defecto
    return s


def limpiar_entero(valor, defecto=0):
    s = limpiar_valor(valor)
    if not s:
        return defecto
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return defecto


def es_verdadero(valor):
    if isinstance(valor, bool):
        return valor
    return limpiar_valor(valor).lower() in ("true", "1", "1.0", "yes", "si", "sí")


def cargar_config():
    if CONFIG_PATH.exists():
        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if cfg.get("nivel_liga") == "Élite / Champions":
                cfg["nivel_liga"] = "Primera División"
            if not isinstance(cfg.get("preseleccion"), list):
                cfg["preseleccion"] = []
            if not isinstance(cfg.get("focos_creados"), list):
                cfg["focos_creados"] = []
            if not isinstance(cfg.get("focos_guia_extra"), list):
                cfg["focos_guia_extra"] = []
            if not isinstance(cfg.get("notas_rival"), dict):
                cfg["notas_rival"] = {}
            if not isinstance(cfg.get("proximo_rival"), str):
                cfg["proximo_rival"] = ""
            return cfg
        except Exception:
            pass
    return {
        "ruta_fm": "",
        "club_seleccionado": "",
        "nivel_liga": "Primera División",
        "anio_partida": None,
        "intocables": [],
        "preseleccion": [],
        "focos_creados": [],
        "focos_guia_extra": [],
        "notas_rival": {},
        "proximo_rival": ""
    }


def guardar_config(datos):
    CONFIG_PATH.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")


def escalar_fifa_1_20(media_20):
    if media_20 is None:
        return 50
    return max(1, min(99, round(media_20 * 5)))


def _obtener_attr(attrs, nombre, defecto=10):
    if attrs is None:
        return defecto
    val = getattr(attrs, nombre, None)
    if val is None and isinstance(attrs, dict):
        val = attrs.get(nombre)
    return float(val) if val is not None else float(defecto)


def _extraer_anio_de_objeto_fecha(obj):
    if obj is None:
        return None
    if isinstance(obj, int) and 2020 <= obj <= 2060:
        return obj
    anio_attr = getattr(obj, "year", None)
    if isinstance(anio_attr, int) and 2020 <= anio_attr <= 2060:
        return anio_attr
    m = re.search(r"\b(20\d{2})\b", str(obj))
    if m:
        anio = int(m.group(1))
        if 2020 <= anio <= 2060:
            return anio
    return None


def _extraer_anio_partida_save(save):
    candidatos_attr = (
        "current_date", "game_date", "date", "world_date", "season_year", "current_year"
    )
    for attr in candidatos_attr:
        val = getattr(save, attr, None)
        if callable(val):
            try:
                val = val()
            except Exception:
                val = None
        anio = _extraer_anio_de_objeto_fecha(val)
        if anio:
            return anio

    for attr in dir(save):
        if attr.startswith("_"):
            continue
        low = attr.lower()
        if any(k in low for k in ("date", "year", "season")):
            try:
                val = getattr(save, attr, None)
                if callable(val):
                    val = val()
                anio = _extraer_anio_de_objeto_fecha(val)
                if anio:
                    return anio
            except Exception:
                continue
    return None


def _extraer_dict_atributos_fm(p):
    attrs = getattr(p, "attributes", None)
    mapa = {
        "aceleracion": "acceleration", "velocidad": "pace", "agilidad": "agility",
        "equilibrio": "balance", "fuerza": "strength", "resistencia": "stamina",
        "alcance de salto": "jumping_reach", "remate": "finishing", "tiros lejanos": "long_shots",
        "serenidad": "composure", "desmarques": "off_the_ball", "cabeceo": "heading",
        "pases": "passing", "vision": "vision", "centros": "crossing",
        "tecnica": "technique", "control": "first_touch", "regate": "dribbling",
        "entradas": "tackling", "marcaje": "marking", "colocacion": "positioning",
        "anticipacion": "anticipation", "decisiones": "decisions", "sacrificio": "work_rate",
        "juego en equipo": "teamwork", "concentracion": "concentration", "talento": "flair",
        "valentia": "bravery", "agresividad": "aggressiveness", "liderazgo": "leadership",
        "reflejos": "reflexes", "uno contra uno": "one_on_ones", "blocaje": "handling",
        "saques de puerta": "kicking", "mando en el area": "command_of_area",
        "comunicacion": "communication", "alcance aereo": "aerial_reach"
    }
    return {k_es: _obtener_attr(attrs, k_en, 10) for k_es, k_en in mapa.items()}


def _calcular_stats_fifa_desde_dict(a, es_portero=False):
    if es_portero:
        est = escalar_fifa_1_20((a["alcance aereo"] + a["agilidad"] + a["mando en el area"]) / 3)
        par = escalar_fifa_1_20((a["blocaje"] + a["uno contra uno"]) / 2)
        saq = escalar_fifa_1_20((a["saques de puerta"] + a["pases"]) / 2)
        ref = escalar_fifa_1_20((a["reflejos"] + a["agilidad"]) / 2)
        vel = escalar_fifa_1_20((a["aceleracion"] + a["velocidad"]) / 2)
        col = escalar_fifa_1_20((a["colocacion"] + a["anticipacion"] + a["comunicacion"]) / 3)
        return {"PAC": est, "SHO": par, "PAS": saq, "DRI": ref, "DEF": vel, "PHY": col}

    pac = escalar_fifa_1_20((a["aceleracion"] + a["velocidad"]) / 2)
    sho = escalar_fifa_1_20(a["remate"] * 0.45 + a["tiros lejanos"] * 0.25 + a["serenidad"] * 0.30)
    pas = escalar_fifa_1_20(a["pases"] * 0.40 + a["vision"] * 0.30 + a["centros"] * 0.15 + a["tecnica"] * 0.15)
    dri = escalar_fifa_1_20(a["regate"] * 0.35 + a["control"] * 0.30 + a["agilidad"] * 0.20 + a["equilibrio"] * 0.15)
    def_stat = escalar_fifa_1_20(a["entradas"] * 0.35 + a["marcaje"] * 0.35 + a["colocacion"] * 0.20 + a["cabeceo"] * 0.10)
    phy = escalar_fifa_1_20(a["fuerza"] * 0.40 + a["resistencia"] * 0.35 + a["alcance de salto"] * 0.25)
    return {"PAC": pac, "SHO": sho, "PAS": pas, "DRI": dri, "DEF": def_stat, "PHY": phy}


def _grupo_posicional_fm(pos_fifa):
    p = pos_fifa.upper()
    if p == "POR":
        return "POR"
    if p == "DFC":
        return "DFC"
    if p in ("LI", "LD"):
        return "LAT"
    if p in ("CAI", "CAD"):
        return "CAR"
    if p == "MCD":
        return "MCD"
    if p == "MC":
        return "MC"
    if p in ("MI", "MD"):
        return "MED_BANDA"
    if p == "MCO":
        return "MCO"
    if p in ("EI", "ED"):
        return "EXT"
    return "DC"


def _rol_sin_posesion_fm26(grupo, a):
    presion_alta = (a.get("sacrificio", 10) + a.get("agresividad", 10) + a.get("resistencia", 10)) / 3 >= 13.5
    if grupo == "POR":
        return "Portero cierre" if a.get("anticipacion", 10) >= 12 else "Portero"
    if grupo == "DFC":
        if a.get("anticipacion", 10) >= 13 and a.get("agresividad", 10) >= 13:
            return "Central contundente"
        return "Central de cobertura" if a.get("velocidad", 10) >= 13 else "Central (DF)"
    if grupo == "LAT":
        return "Lateral presionante" if presion_alta else "Lateral defensivo"
    if grupo == "CAR":
        return "Carrilero presionante" if presion_alta else "Lateral ofensivo"
    if grupo == "MCD":
        if a.get("colocacion", 10) >= 14 and not presion_alta:
            return "Mediocentro de contención"
        return "Mediocentro (DF)"
    if grupo == "MC":
        return "Mediocampista presionante" if presion_alta else "Centrocampista central"
    if grupo == "MED_BANDA":
        return "Centrocampista de banda marcador" if a.get("entradas", 10) >= 12 else "Centrocampista de banda (DF)"
    if grupo == "MCO":
        return "Mediapunta itinerante" if presion_alta else "Mediapunta central iniciador"
    if grupo == "EXT":
        return "Extremo marcador" if presion_alta else "Extremo de salida"
    return "Delantero centro (DF)" if presion_alta else "Delantero centro de enlace"


# ---------------------------------------------------------------------------------------------
# ESTIMACIÓN DE POSICIÓN POR ATRIBUTOS (solo cuando el jugador no está en la base y se lee por OCR).
# Centroides por grupo de posición calculados con los jugadores de tu propia base (valores z).
# Sustituye a la regla anterior, que mandaba casi todo a «DC».
# ---------------------------------------------------------------------------------------------
_ATRIBUTOS_POSICION = ["cabeceo", "centros", "control", "entradas", "marcaje", "pases", "regate", "remate", "tecnica", "tiros lejanos", "anticipacion", "colocacion", "concentracion", "decisiones", "desmarques", "juego en equipo", "liderazgo", "sacrificio", "serenidad", "talento", "valentia", "vision", "aceleracion", "agilidad", "alcance de salto", "equilibrio", "fuerza", "resistencia", "velocidad"]
_MEDIA_ATRIBUTOS = [9.22, 8.59, 10.86, 9.26, 8.59, 10.41, 9.45, 8.41, 10.70, 8.11, 10.34, 9.30, 9.51, 10.95, 9.84, 10.53, 8.75, 11.25, 9.84, 9.29, 9.94, 9.52, 11.85, 11.39, 10.01, 10.22, 9.01, 10.74, 11.71]
_DESV_ATRIBUTOS = [3.22, 3.25, 2.49, 3.54, 3.35, 2.74, 3.42, 3.46, 2.82, 3.13, 2.69, 3.16, 2.88, 2.38, 3.10, 3.09, 3.53, 2.78, 2.84, 3.40, 3.33, 3.06, 2.16, 2.12, 3.16, 2.90, 3.65, 2.86, 2.09]
_CENTROIDES_POSICION = {
    "BANDA": [-0.89, 0.48, -0.26, -0.60, -0.64, -0.25, 0.15, -0.05, 0.02, -0.21, -0.61, -0.70, -0.53, -0.66, -0.10, -0.18, -0.19, -0.12, -0.46, 0.17, -0.55, -0.27, 0.14, 0.05, -0.62, -0.31, -0.64, -0.27, 0.04],
    "CAR": [-0.46, 0.81, -0.10, 0.27, 0.14, 0.04, 0.24, -0.29, 0.07, -0.11, -0.14, 0.03, 0.03, -0.25, 0.10, 0.19, -0.11, 0.15, -0.11, 0.06, -0.03, -0.02, 0.46, 0.34, -0.31, 0.04, -0.12, 0.35, 0.48],
    "DC": [0.63, -0.39, 0.16, -1.11, -0.90, -0.44, 0.40, 1.13, 0.06, 0.12, 0.10, -0.74, -0.24, -0.25, 0.63, -0.28, -0.17, -0.26, 0.25, 0.41, -0.17, -0.28, 0.05, -0.11, 0.28, 0.01, 0.17, -0.19, 0.06],
    "DFC": [0.86, -0.76, -0.76, 0.83, 1.05, -0.42, -0.89, -0.91, -0.79, -0.71, 0.20, 0.85, 0.22, 0.22, -0.85, -0.11, 0.27, -0.23, -0.16, -0.88, 0.47, -0.56, -0.55, -0.54, 0.79, -0.01, 0.45, -0.13, -0.33],
    "EXT": [-0.62, 0.62, 0.25, -0.75, -0.79, 0.10, 0.74, 0.52, 0.38, 0.30, -0.23, -0.74, -0.29, -0.42, 0.42, -0.18, -0.30, -0.09, -0.08, 0.83, -0.36, 0.11, 0.56, 0.50, -0.54, 0.02, -0.36, -0.06, 0.45],
    "LAT": [-0.17, 0.70, -0.24, 0.60, 0.44, -0.13, -0.10, -0.64, -0.20, -0.39, -0.07, 0.29, 0.19, 0.06, -0.16, 0.20, -0.01, 0.12, -0.16, -0.37, 0.22, -0.19, 0.32, 0.23, -0.18, -0.01, -0.07, 0.26, 0.29],
    "MC": [-0.49, -0.08, 0.45, 0.17, 0.07, 0.59, -0.05, 0.01, 0.38, 0.47, -0.06, 0.09, 0.05, 0.23, 0.10, 0.19, 0.05, 0.31, 0.07, 0.02, -0.15, 0.61, -0.13, 0.02, -0.25, -0.01, -0.15, 0.10, -0.21],
    "MCD": [-0.11, -0.23, 0.29, 0.79, 0.50, 0.53, -0.31, -0.31, 0.18, 0.34, 0.27, 0.67, 0.31, 0.41, -0.20, 0.46, 0.29, 0.52, 0.20, -0.45, 0.23, 0.44, -0.37, -0.19, 0.02, 0.10, 0.19, 0.23, -0.38],
    "MCO": [-0.56, 0.27, 0.55, -0.57, -0.64, 0.46, 0.56, 0.61, 0.66, 0.62, -0.07, -0.45, -0.13, 0.06, 0.42, -0.02, -0.06, -0.07, 0.19, 0.93, -0.36, 0.69, 0.13, 0.30, -0.50, -0.00, -0.36, -0.09, -0.02],
}
_POSICION_POR_GRUPO = {
    "DFC": "DFC", "LAT": "LD", "CAR": "CAD", "MCD": "MCD", "MC": "MC",
    "BANDA": "MD", "MCO": "MCO", "EXT": "ED", "DC": "DC",
}


def _estimar_posicion_por_atributos(a):
    z = [
        ((a.get(nombre, 10) or 10) - media) / desv
        for nombre, media, desv in zip(_ATRIBUTOS_POSICION, _MEDIA_ATRIBUTOS, _DESV_ATRIBUTOS)
    ]
    mejor_grupo, mejor_dist = "DC", None
    for grupo, centro in _CENTROIDES_POSICION.items():
        dist = sum((x - c) ** 2 for x, c in zip(z, centro))
        if mejor_dist is None or dist < mejor_dist:
            mejor_grupo, mejor_dist = grupo, dist
    return _POSICION_POR_GRUPO[mejor_grupo]


def recomendar_rol_y_entrenamiento(pos_lista, a):
    pos_validas = [p for p in (pos_lista or []) if p and p != "JUG"]

    if not pos_validas:
        pos_validas = [_estimar_posicion_por_atributos(a)]

    mejor_score = -1.0
    mejor_pos = pos_validas[0]
    mejor_rol_obj = None

    for pos in pos_validas[:2]:
        grupo = _grupo_posicional_fm(pos)
        roles_candidatos = ROLES_FM26_POR_POSICION.get(grupo, ROLES_FM26_POR_POSICION["DC"])
        for rol_info in roles_candidatos:
            attrs_clave = rol_info["attrs"]
            vals = [a.get(k, 10) for k in attrs_clave]
            media = sum(vals) / len(vals)
            bonus_natural = 0.5 if pos == pos_validas[0] else 0.0
            score = media + bonus_natural
            if score > mejor_score:
                mejor_score = score
                mejor_pos = pos
                mejor_rol_obj = rol_info

    afinidad_pct = min(99, max(45, round((mejor_score / 20.0) * 100)))
    rol_con_posesion = f"{mejor_rol_obj['nombre']} ({afinidad_pct}%)"
    rol_sin_posesion = _rol_sin_posesion_fm26(_grupo_posicional_fm(mejor_pos), a)

    attr_mas_debil = min(mejor_rol_obj["attrs"], key=lambda k: a.get(k, 10))
    val_debil = int(round(a.get(attr_mas_debil, 10)))
    foco_entreno = MAPA_ENTRENAMIENTO_INDIVIDUAL.get(
        attr_mas_debil,
        f"Rol: {mejor_rol_obj['nombre']}"
    )
    entrenamiento_txt = f"{foco_entreno} [Mejorar {attr_mas_debil.capitalize()}: {val_debil}/20]"

    return mejor_pos, rol_con_posesion, rol_sin_posesion, entrenamiento_txt


def _token_a_fifa(item):
    if item is None or isinstance(item, bool) or isinstance(item, (int, float)):
        return None
    if isinstance(item, Enum):
        raw_str = item.name or str(item.value)
    else:
        raw_str = str(item)

    s = raw_str.upper().strip()
    if not s or s in ("NONE", "NULL", "UNKNOWN", "NA", "0", "-1"):
        return None
    if "." in s:
        s = s.split(".")[-1].strip()

    mapeo_exacto = {
        "GK": "POR", "POR": "POR", "GOALKEEPER": "POR",
        "DC": "DFC", "CB": "DFC", "SW": "DFC", "DEFENDER_CENTER": "DFC", "CENTER_BACK": "DFC",
        "DL": "LI", "LB": "LI", "LEFT_BACK": "LI",
        "DR": "LD", "RB": "LD", "RIGHT_BACK": "LD",
        "WBL": "CAI", "LWB": "CAI", "LEFT_WING_BACK": "CAI",
        "WBR": "CAD", "RWB": "CAD", "RIGHT_WING_BACK": "CAD",
        "DM": "MCD", "DMC": "MCD", "CDM": "MCD", "DEFENSIVE_MIDFIELDER": "MCD",
        "MC": "MC", "CM": "MC", "CENTRAL_MIDFIELDER": "MC",
        "ML": "MI", "LM": "MI", "LEFT_MIDFIELDER": "MI",
        "MR": "MD", "RM": "MD", "RIGHT_MIDFIELDER": "MD",
        "AMC": "MCO", "CAM": "MCO", "ATTACKING_MIDFIELDER_CENTER": "MCO",
        "AML": "EI", "LW": "EI", "LEFT_WINGER": "EI", "ATTACKING_MIDFIELDER_LEFT": "EI",
        "AMR": "ED", "RW": "ED", "RIGHT_WINGER": "ED", "ATTACKING_MIDFIELDER_RIGHT": "ED",
        "ST": "DC", "STC": "DC", "CF": "DC", "STRIKER": "DC", "FORWARD": "DC",
        "SS": "MCO", "SECOND_STRIKER": "MCO"
    }
    if s in mapeo_exacto:
        return mapeo_exacto[s]

    limpio = re.sub(r"[^A-Z_]", "", s)
    if limpio in mapeo_exacto:
        return mapeo_exacto[limpio]

    if "GOALKEEPER" in limpio or limpio.startswith("GK"):
        return "POR"

    base = re.sub(r"\(.*?\)", "", limpio).strip("_")
    lado = ""
    if "(L)" in s or limpio.endswith("_L") or limpio.endswith("LEFT"):
        lado = "L"
    elif "(R)" in s or limpio.endswith("_R") or limpio.endswith("RIGHT"):
        lado = "R"
    elif "(C)" in s or limpio.endswith("_C") or limpio.endswith("CENTER"):
        lado = "C"

    if "WB" in base or "WING_BACK" in base:
        return "CAD" if lado == "R" else "CAI"
    if base in ("AM", "ATTACKING_MID", "ATTACKING_MIDFIELDER"):
        return "EI" if lado == "L" else ("ED" if lado == "R" else "MCO")
    if base in ("DM", "DEFENSIVE_MID", "DEFENSIVE_MIDFIELDER"):
        return "MCD"
    if base in ("D", "DFC", "CB", "SW", "DEF", "DEFENDER", "CENTER_BACK", "DEFENDER_CENTER"):
        return "LI" if lado == "L" else ("LD" if lado == "R" else "DFC")
    if base in ("M", "MID", "MIDFIELDER"):
        return "MI" if lado == "L" else ("MD" if lado == "R" else "MC")
    if base in ("ST", "STC", "CF", "STRIKER", "FORWARD", "F", "DC"):
        return "DC"

    if base.startswith("AM"):
        return "EI" if "L" in base else ("ED" if "R" in base else "MCO")
    if base.startswith("DM"):
        return "MCD"
    if base.startswith("WB"):
        return "CAD" if "R" in base else "CAI"
    if base.startswith("ST") or base.startswith("CF") or base.startswith("STRIK") or base.startswith("FORW"):
        return "DC"
    if base in ("DL", "LB") or base.endswith("_L"):
        return "LI"
    if base in ("DR", "RB") or base.endswith("_R"):
        return "LD"
    if base.startswith("M"):
        return "MI" if "L" in base else ("MD" if "R" in base else "MC")

    return None


def _extraer_secuencia_posiciones(val):
    if not val:
        return []
    if isinstance(val, dict):
        pares = []
        for k, v in val.items():
            pos = _token_a_fifa(k)
            if pos:
                peso = float(v) if isinstance(v, (int, float)) else 1.0
                if peso > 0:
                    pares.append((pos, peso))
        pares.sort(key=lambda x: x[1], reverse=True)
        return [pos for pos, _ in pares]

    if isinstance(val, (list, tuple, set)):
        out = []
        for item in val:
            pos = _token_a_fifa(item)
            if pos and pos not in out:
                out.append(pos)
        return out

    partes = re.split(r"[,;/|]+", str(val))
    out = []
    for parte in partes:
        pos = _token_a_fifa(parte)
        if pos and pos not in out:
            out.append(pos)
    return out


# ---------------------------------------------------------------------------------------------
# POSICIONES: el guardado añade, DETRÁS de las posiciones reales del jugador, todas las demás en este
# orden fijo. Sin limpiarlas, un delantero salía como «DC/DFC» y el cálculo del rol lo comparaba
# con roles de central (ganando a veces el DFC).
# ---------------------------------------------------------------------------------------------
_COLA_POSICIONES_FM = ["DFC", "LI", "LD", "MCD", "MI", "MC", "MD", "EI", "MCO", "ED", "DC", "CAI", "CAD"]


def limpiar_cola_posiciones(lista):
    """Devuelve solo las posiciones reales (natural + dominadas), sin la cola de relleno. Es idempotente."""
    if not lista or len(lista) < 2 or lista[0] == "POR":
        return list(lista or [])
    for k in range(1, len(lista)):
        if lista[k:] == [c for c in _COLA_POSICIONES_FM if c not in lista[:k]]:
            return list(lista[:k])
    return list(lista)


# ---------------------------------------------------------------------------------------------
# NOMBRES: comparación por palabras completas y tolerante a letras que el OCR «plancha» (ł, ø, ć...)
# ---------------------------------------------------------------------------------------------
_PLEGADO_EXTRA = str.maketrans({
    "ł": "l", "ø": "o", "đ": "d", "æ": "ae", "œ": "oe", "ß": "ss", "ð": "d", "þ": "th", "ı": "i", "ħ": "h",
})


def _plegar_nombre(texto):
    n = normalizar_texto(texto).translate(_PLEGADO_EXTRA)
    n = re.sub(r"[-'’.]", " ", n)
    return " ".join(n.split())


def _puntuar_nombre_jugador(buscado, palabras, nombres_p):
    """0 = no coincide. 100 exacto · 80 el OCR está completo dentro del nombre · 75 el nombre está dentro del OCR
    · 50 solo un apellido/apodo (ambiguo)."""
    mejor = 0
    for n in nombres_p:
        if n == buscado:
            return 100
        toks_n = n.split()
        if not toks_n:
            continue
        set_n = set(toks_n)
        if len(palabras) >= 2 and all(w in set_n for w in palabras):
            mejor = max(mejor, 80)
        elif len(palabras) >= 2 and len(toks_n) >= 2 and all(w in palabras for w in toks_n):
            mejor = max(mejor, 75)
        elif len(palabras) == 1 and palabras[0] in set_n:
            mejor = max(mejor, 50)
        elif len(toks_n) == 1 and len(n) >= 4 and n in palabras:
            mejor = max(mejor, 50)
    return mejor


def traducir_posicion_a_fifa(p):
    nat = _extraer_secuencia_posiciones(getattr(p, "natural_positions", None))
    sec = _extraer_secuencia_posiciones(getattr(p, "accomplished_positions", None))
    alt = _extraer_secuencia_posiciones(getattr(p, "positions", None))

    combinadas = []
    for lista in (nat, sec, alt):
        for pos in lista:
            if pos not in combinadas:
                combinadas.append(pos)

    if not combinadas:
        return ["JUG"]
    if combinadas[0] == "POR":
        return ["POR"]
    sin_por = [pos for pos in combinadas if pos != "POR"]
    return limpiar_cola_posiciones(sin_por) if sin_por else ["JUG"]


def _extraer_valor_millones(p):
    tv = getattr(p, "transfer_value", None)
    if tv is None:
        return 0.0
    if isinstance(tv, (int, float)):
        return round(float(tv) / 1_000_000, 1) if tv > 10000 else round(float(tv), 1)
    v_min = getattr(tv, "min", getattr(tv, "low", getattr(tv, "value", None)))
    v_max = getattr(tv, "max", getattr(tv, "high", v_min))
    if v_min is not None and v_max is not None:
        media = (float(v_min) + float(v_max)) / 2
        return round(media / 1_000_000, 1) if media > 10000 else round(media, 1)
    return 0.0


def _extraer_pie_y_contrato(p):
    izq = _obtener_attr(p, "left_foot", _obtener_attr(p, "raw_left_foot", 0))
    der = _obtener_attr(p, "right_foot", _obtener_attr(p, "raw_right_foot", 0))

    if izq > 100:
        izq = izq / 10.0
    if der > 100:
        der = der / 10.0

    if izq >= 15 and der >= 15:
        pie_txt = "Ambidiestro"
    elif izq > der and izq > 0:
        fuerza = "Muy fuerte" if izq >= 18 else ("Fuerte" if izq >= 14 else "Normal")
        pie_txt = f"Izq ({fuerza})"
    elif der > 0:
        fuerza = "Muy fuerte" if der >= 18 else ("Fuerte" if der >= 14 else "Normal")
        pie_txt = f"Der ({fuerza})"
    else:
        pie_txt = "--"

    contrato_txt = "--"
    c_obj = getattr(p, "contract", None)
    if c_obj is not None:
        for attr_name in ("expiry_date", "end_date", "contract_end", "expiry", "end_year", "year", "date"):
            val = getattr(c_obj, attr_name, None)
            if val is None and isinstance(c_obj, dict):
                val = c_obj.get(attr_name)
            if val:
                m = re.search(r"(20\d{2})", str(val))
                contrato_txt = m.group(1) if m else str(val)[:10]
                break
        if contrato_txt == "--":
            for attr_name in dir(c_obj):
                if attr_name.startswith("_"):
                    continue
                low = attr_name.lower()
                if any(k in low for k in ("date", "end", "expir", "year")):
                    val = getattr(c_obj, attr_name, None)
                    if val:
                        m = re.search(r"(20\d{2})", str(val))
                        if m:
                            contrato_txt = m.group(1)
                            break

    return pie_txt, contrato_txt


def _umbrales_categoria(nivel_liga):
    umbrales = {
        "Primera División": (74, 66),
        "Segunda División": (66, 58),
        "Tercera / Inferiores": (58, 50)
    }
    return umbrales.get(nivel_liga, (74, 66))


def _formatear_anios_restantes(contrato_fin, anio_partida):
    if not contrato_fin or contrato_fin == "--":
        return None, "contrato sin fecha clara"
    m = re.search(r"\b(20\d{2})\b", str(contrato_fin))
    if not m:
        return None, f"contrato ({contrato_fin})"
    anio_fin = int(m.group(1))
    anio_ref = int(anio_partida) if anio_partida else 2026
    diff = anio_fin - anio_ref
    if diff <= 0:
        return 0, f"acaba en {anio_fin} (último tramo)"
    if diff == 1:
        return 1, f"queda 1 año (fin {anio_fin})"
    return diff, f"quedan {diff} años (fin {anio_fin})"


def _proyeccion_edad_txt(edad):
    if edad >= 32:
        return "declive probable de rendimiento por edad avanzada"
    if edad >= 30:
        return "rendimiento futuro a la baja o en meseta por edad"
    if edad >= 28:
        return "plenitud cercana a su techo, margen físico limitado"
    return "edad con margen o estabilidad"


def evaluar_recomendacion_contractual(
    edad,
    media_top3,
    ca=0,
    pa=0,
    contrato_fin="--",
    nivel_liga="Primera División",
    anio_partida=None,
    es_intocable=False,
    media_plantilla=None,
    potencial_plantilla=None
):
    umbral_titular, umbral_rotacion = _umbrales_categoria(nivel_liga)
    anios_rest, txt_contrato = _formatear_anios_restantes(contrato_fin, anio_partida)
    proy_edad_txt = _proyeccion_edad_txt(edad)

    if pa and pa > 0:
        potencial_100 = max(media_top3, min(99, round((float(pa) / 200.0) * 100)))
        margen_pot = max(0, int(pa) - int(ca)) if ca else 0
    else:
        margen_pot = 0
        potencial_100 = media_top3 + (4 if edad <= 21 else 0)

    ref_pot_plantilla = (
        float(potencial_plantilla)
        if potencial_plantilla is not None
        else (float(media_plantilla) if media_plantilla is not None else float(umbral_rotacion))
    )
    ref_nivel_plantilla = float(media_plantilla) if media_plantilla is not None else float(umbral_rotacion)

    potencial_supera_plantilla = potencial_100 > (ref_pot_plantilla + 1.5)
    potencial_similar_plantilla = abs(potencial_100 - ref_pot_plantilla) <= 1.5

    if media_top3 >= umbral_titular:
        rol_estatus = "rol de titular/clave"
        nivel_vs_cat = f"nivel {media_top3} >= umbral titular ({umbral_titular}) en {nivel_liga}"
    elif media_top3 >= umbral_rotacion:
        rol_estatus = "rol de promesa/cesión" if edad <= 21 else "rol de rotación"
        nivel_vs_cat = f"nivel {media_top3} en rango de rotación ({umbral_rotacion}-{umbral_titular - 1}) en {nivel_liga}"
    else:
        rol_estatus = "rol de cantera/desarrollo" if edad <= 20 else "rol prescindible/fondo"
        nivel_vs_cat = f"nivel {media_top3} < umbral rotación ({umbral_rotacion}) en {nivel_liga}"

    if es_intocable:
        rol_estatus = "estatus intocable"

    pot_vs_plantilla_txt = (
        f"potencial {potencial_100} superior a la media de plantilla ({round(ref_pot_plantilla, 1)})"
        if potencial_supera_plantilla
        else (
            f"potencial {potencial_100} parejo a la media de plantilla ({round(ref_pot_plantilla, 1)})"
            if potencial_similar_plantilla
            else f"potencial {potencial_100} por debajo de la media de plantilla ({round(ref_pot_plantilla, 1)})"
        )
    )

    if edad >= 30:
        if not es_intocable and (
            (edad >= 32 and media_top3 < umbral_titular)
            or (edad >= 31 and media_top3 < umbral_rotacion)
            or (anios_rest is not None and anios_rest <= 0 and media_top3 < umbral_rotacion)
        ):
            return {
                "estado": "No renovar",
                "etiqueta_corta": "NO RENOVAR",
                "color": "#EF4444",
                "motivo": (
                    f"{edad} años ({proy_edad_txt}), {nivel_vs_cat}, {txt_contrato} "
                    f"y {rol_estatus}; no se valora subir ficha ni alargar contrato con rendimiento futuro a la baja."
                )
            }

        if media_top3 >= umbral_rotacion and (anios_rest is None or anios_rest <= 1):
            return {
                "estado": "Renovarlo a la baja",
                "etiqueta_corta": "RENOVAR A LA BAJA",
                "color": "#38BDF8",
                "motivo": (
                    f"{edad} años ({proy_edad_txt}), {nivel_vs_cat}, {txt_contrato} "
                    f"y {rol_estatus}; por edad y previsible bajada de nivel, solo conviene renovar bajando salario."
                )
            }

        return {
            "estado": "Esperar",
            "etiqueta_corta": "ESPERAR",
            "color": "#F59E0B",
            "motivo": (
                f"{edad} años ({proy_edad_txt}), {nivel_vs_cat}, {txt_contrato} "
                f"y {rol_estatus}; no procede subir el sueldo ante el desgaste futuro, mejor esperar."
            )
        }

    if not potencial_supera_plantilla:
        if not es_intocable and (
            (edad >= 23 and media_top3 < (umbral_rotacion - 3))
            or (anios_rest is not None and anios_rest <= 0 and media_top3 < umbral_rotacion)
        ):
            return {
                "estado": "No renovar",
                "etiqueta_corta": "NO RENOVAR",
                "color": "#EF4444",
                "motivo": (
                    f"{edad} años, {pot_vs_plantilla_txt}, {nivel_vs_cat}, {txt_contrato} "
                    f"y {rol_estatus}; no se valora renovar al no superar la media del grupo."
                )
            }

        if media_top3 >= umbral_rotacion and (edad >= 27 or (anios_rest is not None and anios_rest <= 1)):
            return {
                "estado": "Renovarlo a la baja",
                "etiqueta_corta": "RENOVAR A LA BAJA",
                "color": "#38BDF8",
                "motivo": (
                    f"{edad} años, {pot_vs_plantilla_txt}, {nivel_vs_cat}, {txt_contrato} "
                    f"y {rol_estatus}; sin potencial por encima de la media, solo encaja a la baja."
                )
            }

        return {
            "estado": "Esperar",
            "etiqueta_corta": "ESPERAR",
            "color": "#F59E0B",
            "motivo": (
                f"{edad} años, {pot_vs_plantilla_txt}, {nivel_vs_cat}, {txt_contrato} "
                f"y {rol_estatus}; no se valora renovar ni mejorar ficha salvo cambio claro de nivel."
            )
        }

    if (
        (es_intocable or media_top3 >= umbral_titular)
        and media_top3 >= ref_nivel_plantilla
        and (anios_rest is None or anios_rest <= 2)
    ):
        return {
            "estado": "Subirle el sueldo",
            "etiqueta_corta": "SUBIR SUELDO",
            "color": "#10B981",
            "motivo": (
                f"{edad} años, {pot_vs_plantilla_txt}, {nivel_vs_cat}, {txt_contrato} "
                f"y {rol_estatus}; se valora renovar al alza por rendimiento y techo superior al grupo."
            )
        }

    if edad >= 28 and media_top3 < umbral_titular and (anios_rest is None or anios_rest <= 1):
        return {
            "estado": "Renovarlo a la baja",
            "etiqueta_corta": "RENOVAR A LA BAJA",
            "color": "#38BDF8",
            "motivo": (
                f"{edad} años ({proy_edad_txt}), {pot_vs_plantilla_txt}, {nivel_vs_cat}, {txt_contrato} "
                f"y {rol_estatus}; se valora renovar ajustando salario a su rol actual."
            )
        }

    return {
        "estado": "Esperar",
        "etiqueta_corta": "ESPERAR",
        "color": "#F59E0B",
        "motivo": (
            f"{edad} años, {pot_vs_plantilla_txt} (margen +{margen_pot}), {nivel_vs_cat}, "
            f"{txt_contrato} y {rol_estatus}; potencial válido para valorar renovación, conviene esperar a ver su evolución."
        )
    }


def _serializar_jugador(p):
    ab = getattr(p, "ability", None)
    ca = int(getattr(ab, "ca", getattr(ab, "current", 0)) or 0) if ab else 0
    pa = int(getattr(ab, "pa", getattr(ab, "potential", 0)) or 0) if ab else 0

    raw_cond = getattr(p, "raw_condition", None)
    condicion_pct = min(100, round(raw_cond / 100)) if raw_cond and raw_cond > 100 else (int(raw_cond) if raw_cond else 100)

    pos_lista = traducir_posicion_a_fifa(p)
    es_portero = (pos_lista[0] == "POR")
    attrs_fm = _extraer_dict_atributos_fm(p)
    stats = _calcular_stats_fifa_desde_dict(attrs_fm, es_portero=es_portero)
    top3 = sorted(stats.items(), key=lambda x: x[1], reverse=True)[:3]
    media_top3 = round(sum(v for _, v in top3) / 3)
    pie_habil, contrato_fin = _extraer_pie_y_contrato(p)

    return {
        "uid": str(getattr(p, "uid", getattr(p, "unique_id", getattr(p, "name", "")))),
        "nombre": str(getattr(p, "common_name", None) or getattr(p, "name", "Jugador")),
        "name_raw": str(getattr(p, "name", "")),
        "full_name": str(getattr(p, "full_name", "")),
        "last_name": str(getattr(p, "last_name", "")),
        "edad": int(getattr(p, "age", 25)),
        "club_name": str(getattr(p, "club_name", "") or ""),
        "club_uid": getattr(p, "club_uid", None),
        "team_slot": getattr(p, "team_slot", None),
        "pos_lista": pos_lista,
        "pos_principal": pos_lista[0],
        "pos_texto": "/".join(pos_lista[:2]),
        "attrs_fm": attrs_fm,
        "stats": stats,
        "media_top3": media_top3,
        "ca": ca,
        "pa": pa,
        "valor_m": _extraer_valor_millones(p),
        "estado_val": normalizar_texto(str(getattr(p, "transfer_value_state", ""))),
        "condicion": condicion_pct,
        "pie_habil": pie_habil,
        "contrato_fin": contrato_fin
    }


class FMDataEngine:
    def __init__(self):
        self.config = cargar_config()
        self.ruta_fm = Path(self.config["ruta_fm"]) if self.config.get("ruta_fm") else None
        self.ultima_modificacion = 0
        self.players_cache = []
        self.staff_cache = []
        self.clubs_info = []
        self.clubs_femeninos_uids = set()
        self.club_dirigido = self.config.get("club_seleccionado", "")
        self.anio_partida = self.config.get("anio_partida")
        self._cache_derivada = {}
        self._memo_clasif = {}
        self._idx_por_uid = {}
        self._idx_club_exacto = {}
        self._idx_club_norm = {}
        self._idx_nombres = []
        self._idx_blob = {}
        self._idx_staff_club = {}
        self._staff_idx_marca = None

    # ------------------------------------------------------------------
    # ÍNDICES Y CACHÉS (evitan recorrer toda la base de datos en cada consulta)
    # ------------------------------------------------------------------
    def invalidar_cache_derivada(self):
        """Descarta resultados calculados (plantilla, medias, staff...). Llamar si cambian datos de jugadores."""
        self._cache_derivada = {}

    def _memo(self, clave, fn):
        valor = self._cache_derivada.get(clave)
        if valor is None:
            valor = fn()
            self._cache_derivada[clave] = valor
        return valor

    def _reindexar(self):
        self._cache_derivada = {}
        por_uid = {}
        club_exacto = defaultdict(list)
        club_norm = defaultdict(list)
        nombres = []
        blobs = {}
        for p in self.players_cache:
            lista_pos = p.get("pos_lista")
            if lista_pos:  # repara cachés guardadas antes de limpiar la cola de posiciones
                limpia = limpiar_cola_posiciones(lista_pos)
                if limpia != lista_pos:
                    p["pos_lista"] = limpia
                    p["pos_texto"] = "/".join(limpia[:2])
            por_uid.setdefault(str(p["uid"]), p)
            cn = p.get("club_name", "")
            club_exacto[cn].append(p)
            club_norm[normalizar_texto(cn)].append(p)
            n_nombre = normalizar_texto(p.get("nombre"))
            n_raw = normalizar_texto(p.get("name_raw"))
            n_full = normalizar_texto(p.get("full_name"))
            n_last = normalizar_texto(p.get("last_name"))
            nombres.append((tuple(dict.fromkeys(
                n for n in (_plegar_nombre(p.get("nombre")), _plegar_nombre(p.get("name_raw")),
                            _plegar_nombre(p.get("full_name")), _plegar_nombre(p.get("last_name"))) if n
            )), p))
            blobs[id(p)] = "\x00".join(
                c for c in (n_nombre, n_full, normalizar_texto(cn), normalizar_texto(p.get("pos_texto"))) if c
            )
        self._idx_por_uid = por_uid
        self._idx_club_exacto = dict(club_exacto)
        self._idx_club_norm = dict(club_norm)
        self._idx_nombres = nombres
        self._idx_blob = blobs
        self._staff_idx_marca = None
        self._reindexar_staff_si_cambio()

    def _reindexar_staff_si_cambio(self):
        marca = (id(self.staff_cache), len(self.staff_cache))
        if marca == self._staff_idx_marca:
            return
        _detectar_escala_staff(self.staff_cache)
        idx = defaultdict(list)
        for row in self.staff_cache:
            idx[normalizar_texto(limpiar_valor(row.get("club_name")))].append(row)
        self._idx_staff_club = dict(idx)
        self._staff_idx_marca = marca
        for k in [k for k in self._cache_derivada if isinstance(k, tuple) and k and k[0] == "staff1"]:
            self._cache_derivada.pop(k, None)

    def _filas_staff_club(self, club_norm):
        return self._idx_staff_club.get(club_norm, [])

    def tiene_partida_cargada(self):
        return len(self.players_cache) > 0

    def nombre_archivo_fm(self):
        return self.ruta_fm.name if self.ruta_fm else "Sin partida"

    def establecer_partida(self, ruta_archivo):
        self.ruta_fm = Path(ruta_archivo)
        self.config["ruta_fm"] = str(self.ruta_fm)
        guardar_config(self.config)
        self.ultima_modificacion = 0
        return self.cargar_datos(forzar=True)

    def _cargar_desde_cache_disco(self, mtime_actual):
        if not CACHE_PATH.exists():
            return False
        try:
            with open(CACHE_PATH, "rb") as f:
                data = pickle.load(f)
            if data.get("ruta_fm") == str(self.ruta_fm) and data.get("mtime") == mtime_actual:
                players = data.get("players", [])
                if (
                    players
                    and "attrs_fm" in players[0]
                    and "pie_habil" in players[0]
                    and "contrato_fin" in players[0]
                ):
                    self.players_cache = players
                    self.staff_cache = data.get("staff", [])
                    self.clubs_info = data.get("clubs_info", [])
                    self.clubs_femeninos_uids = data.get("clubs_femeninos_uids", set())
                    if data.get("anio_partida"):
                        self.anio_partida = data.get("anio_partida")
                    if data.get("proximo_rival"):
                        self.config["proximo_rival"] = data.get("proximo_rival")
                    self.ultima_modificacion = mtime_actual
                    self._reindexar()
                    return True
        except Exception:
            pass
        return False

    def _guardar_en_cache_disco(self, mtime_actual):
        try:
            with open(CACHE_PATH, "wb") as f:
                pickle.dump({
                    "ruta_fm": str(self.ruta_fm),
                    "mtime": mtime_actual,
                    "players": self.players_cache,
                    "staff": self.staff_cache,
                    "clubs_info": self.clubs_info,
                    "clubs_femeninos_uids": self.clubs_femeninos_uids,
                    "anio_partida": self.anio_partida,
                    "proximo_rival": self.config.get("proximo_rival", "")
                }, f, protocol=pickle.HIGHEST_PROTOCOL)
        except Exception:
            pass

    def cargar_datos(self, forzar=False):
        if not self.ruta_fm or not self.ruta_fm.exists():
            return False

        mtime = self.ruta_fm.stat().st_mtime
        if not forzar and mtime == self.ultima_modificacion and self.players_cache:
            return True

        if not forzar and self._cargar_desde_cache_disco(mtime):
            return True

        if fmsave is None:
            raise RuntimeError("La librería 'fmsave' no está instalada. Ejecuta: pip install fmsave")

        save = fmsave.open(str(self.ruta_fm))
        try:
            raw_players = save.players() if callable(save.players) else save.players
            raw_clubs = save.clubs() if callable(save.clubs) else save.clubs
            managed = save.managed_clubs() if callable(save.managed_clubs) else save.managed_clubs
            raw_staff = save.staff() if hasattr(save, "staff") else None

            anio_detectado = _extraer_anio_partida_save(save)
            if anio_detectado:
                self.anio_partida = anio_detectado
                self.config["anio_partida"] = anio_detectado
                guardar_config(self.config)

            self.clubs_info = []
            self.clubs_femeninos_uids = set()
            if raw_clubs is not None:
                df_clubs = raw_clubs.to_pandas() if hasattr(raw_clubs, "to_pandas") else None
                if df_clubs is not None and not df_clubs.empty:
                    for _, row in df_clubs.iterrows():
                        genero = str(row.get("gender", "") or "").lower()
                        nombre_c = limpiar_valor(row.get("name") or row.get("club_name"))
                        cuid = row.get("uid", row.get("unique_id"))
                        parent_uid = ""
                        for pcol in ("parent_club_uid", "parent_uid", "parent_id", "senior_club_uid"):
                            if pcol in row and limpiar_valor(row.get(pcol)):
                                parent_uid = limpiar_valor(row.get(pcol))
                                break
                        if cuid is not None:
                            self.clubs_info.append({
                                "uid": str(cuid),
                                "nombre": nombre_c,
                                "parent_uid": parent_uid
                            })
                        if "female" in genero or "women" in genero or "femenino" in nombre_c.lower() or "women" in nombre_c.lower():
                            if cuid is not None:
                                self.clubs_femeninos_uids.add(cuid)
                                self.clubs_femeninos_uids.add(str(cuid))
                else:
                    for c in raw_clubs:
                        genero = str(getattr(c, "gender", "")).lower()
                        nombre_c = limpiar_valor(getattr(c, "name", getattr(c, "club_name", "")))
                        cuid = getattr(c, "uid", getattr(c, "unique_id", getattr(c, "id", None)))
                        parent_uid = ""
                        for pattr in ("parent_club_uid", "parent_uid", "parent_id", "senior_club_uid"):
                            val_p = getattr(c, pattr, None)
                            if val_p is not None and limpiar_valor(val_p):
                                parent_uid = limpiar_valor(val_p)
                                break
                        if cuid is not None:
                            self.clubs_info.append({
                                "uid": str(cuid),
                                "nombre": nombre_c,
                                "parent_uid": parent_uid
                            })
                        if "female" in genero or "women" in genero or "femenino" in nombre_c.lower() or "women" in nombre_c.lower():
                            if cuid is not None:
                                self.clubs_femeninos_uids.add(cuid)
                                self.clubs_femeninos_uids.add(str(cuid))

            self.players_cache = [_serializar_jugador(p) for p in raw_players] if raw_players else []

            if raw_staff is not None and hasattr(raw_staff, "to_pandas"):
                df_st = raw_staff.to_pandas()
                self.staff_cache = df_st.to_dict(orient="records") if df_st is not None and not df_st.empty else []
            else:
                self.staff_cache = []

            if managed is not None and not self.club_dirigido:
                df_m = managed.to_pandas() if hasattr(managed, "to_pandas") else None
                if df_m is not None and not df_m.empty and "club_name" in df_m.columns:
                    nombre_m = str(df_m.iloc[0]["club_name"] or "").strip()
                    if nombre_m:
                        self.club_dirigido = nombre_m
                        self.config["club_seleccionado"] = self.club_dirigido
                        guardar_config(self.config)
                else:
                    lista_m = list(managed)
                    if lista_m:
                        primer_club = lista_m[0]
                        nombre_m = getattr(primer_club, "name", getattr(primer_club, "club_name", ""))
                        if nombre_m:
                            self.club_dirigido = str(nombre_m)
                            self.config["club_seleccionado"] = self.club_dirigido
                            guardar_config(self.config)

            proximo_detectado = self._buscar_proximo_rival_en_save(save, raw_clubs)
            self.config["proximo_rival"] = proximo_detectado or ""
            guardar_config(self.config)
        finally:
            if hasattr(save, "close") and not getattr(save, "closed", False):
                save.close()

        self.ultima_modificacion = mtime
        self._guardar_en_cache_disco(mtime)
        self._reindexar()
        return True

    def guardar_nivel_liga(self, nivel):
        self.config["nivel_liga"] = nivel
        guardar_config(self.config)
        self.invalidar_cache_derivada()

    def alternar_intocable(self, uid_jugador):
        intocables = set(self.config.get("intocables", []))
        uid_str = str(uid_jugador)
        if uid_str in intocables:
            intocables.remove(uid_str)
            estado = False
        else:
            intocables.add(uid_str)
            estado = True
        self.config["intocables"] = list(intocables)
        guardar_config(self.config)
        self.invalidar_cache_derivada()
        return estado

    def esta_en_preseleccion(self, uid_jugador):
        return str(uid_jugador) in {str(x) for x in self.config.get("preseleccion", [])}

    def alternar_preseleccion(self, uid_jugador):
        lista = [str(x) for x in self.config.get("preseleccion", [])]
        uid_str = str(uid_jugador)
        if uid_str in lista:
            lista.remove(uid_str)
            estado = False
        else:
            lista.append(uid_str)
            estado = True
        self.config["preseleccion"] = lista
        guardar_config(self.config)
        return estado

    def obtener_preseleccion_detallada(self):
        ids_pre = [str(x) for x in self.config.get("preseleccion", [])]
        if not ids_pre or not self.players_cache:
            return []
        mi_plantilla = self.obtener_plantilla_club(
            self.club_dirigido,
            self.config.get("nivel_liga", "Primera División")
        )
        mapa_jug = {str(p["uid"]): p for p in self.players_cache}
        out = []
        for uid_str in ids_pre:
            p = mapa_jug.get(uid_str)
            if p:
                out.append(self._resumen_candidato_ojeo(p, mi_plantilla))
        return out

    def obtener_focos_creados(self):
        return list(self.config.get("focos_creados", []))

    def registrar_foco_creado(self, foco_dict):
        focos = list(self.config.get("focos_creados", []))
        clave = foco_dict.get("id") or f"{foco_dict.get('pos')}|{foco_dict.get('rol')}"
        for item in focos:
            item_id = item.get("id") or f"{item.get('pos')}|{item.get('rol')}"
            if item_id == clave:
                return item
        nuevo = {
            "id": clave,
            "pos": foco_dict.get("pos", "MC"),
            "titulo": foco_dict.get("titulo", "Foco"),
            "rol": foco_dict.get("rol", ""),
            "filtros": foco_dict.get("filtros", ""),
            "motivo": foco_dict.get("motivo", "")
        }
        focos.append(nuevo)
        self.config["focos_creados"] = focos
        self.eliminar_guia_foco_extra(clave)
        guardar_config(self.config)
        return nuevo

    def eliminar_foco_creado(self, foco_id):
        focos = [f for f in self.config.get("focos_creados", []) if f.get("id") != foco_id]
        self.config["focos_creados"] = focos
        guardar_config(self.config)

    def obtener_guias_foco_extra(self):
        return list(self.config.get("focos_guia_extra", []))

    def registrar_guia_foco_planificador(self, foco_dict):
        clave = foco_dict.get("id") or f"{foco_dict.get('pos')}|{foco_dict.get('rol')}"
        creados_ids = {
            (f.get("id") or f"{f.get('pos')}|{f.get('rol')}")
            for f in self.obtener_focos_creados()
        }
        if clave in creados_ids:
            return None

        extras = list(self.config.get("focos_guia_extra", []))
        for item in extras:
            item_id = item.get("id") or f"{item.get('pos')}|{item.get('rol')}"
            if item_id == clave:
                return item

        nueva_guia = {
            "id": clave,
            "pos": foco_dict.get("pos", "MC"),
            "titulo": foco_dict.get("titulo", "Foco"),
            "rol": foco_dict.get("rol", ""),
            "filtros": foco_dict.get("filtros", ""),
            "motivo": foco_dict.get("motivo", "")
        }
        extras.append(nueva_guia)
        self.config["focos_guia_extra"] = extras
        guardar_config(self.config)
        return nueva_guia

    def eliminar_guia_foco_extra(self, clave):
        extras = [
            f for f in self.config.get("focos_guia_extra", [])
            if (f.get("id") or f"{f.get('pos')}|{f.get('rol')}") != clave
        ]
        self.config["focos_guia_extra"] = extras

    def obtener_notas_rival(self, nombre_rival):
        clave = normalizar_texto(nombre_rival)
        if not clave:
            return []
        notas_map = self.config.get("notas_rival", {})
        lista = notas_map.get(clave, [])
        return list(lista) if isinstance(lista, list) else []

    def agregar_nota_rival(self, nombre_rival, texto_nota):
        clave = normalizar_texto(nombre_rival)
        limpio = (texto_nota or "").strip()
        if not clave or not limpio:
            return []
        notas_map = dict(self.config.get("notas_rival", {}))
        lista = list(notas_map.get(clave, []))
        lista.append(limpio)
        notas_map[clave] = lista
        self.config["notas_rival"] = notas_map
        guardar_config(self.config)
        return lista

    def eliminar_nota_rival(self, nombre_rival, indice):
        clave = normalizar_texto(nombre_rival)
        if not clave:
            return []
        notas_map = dict(self.config.get("notas_rival", {}))
        lista = list(notas_map.get(clave, []))
        if 0 <= indice < len(lista):
            lista.pop(indice)
            notas_map[clave] = lista
            self.config["notas_rival"] = notas_map
            guardar_config(self.config)
        return lista

    def _buscar_proximo_rival_en_save(self, save, raw_clubs=None):
        if not hasattr(save, "fixtures"):
            return ""
        try:
            raw_fx = save.fixtures() if callable(save.fixtures) else save.fixtures
            df = raw_fx.to_pandas() if hasattr(raw_fx, "to_pandas") else None
            if df is None or df.empty:
                return ""

            club_uid_objetivo = None
            nombre_objetivo = self.club_dirigido or ""

            if hasattr(save, "managed_clubs"):
                raw_m = save.managed_clubs() if callable(save.managed_clubs) else save.managed_clubs
                df_m = raw_m.to_pandas() if hasattr(raw_m, "to_pandas") else None
                if df_m is not None and not df_m.empty and "club_uid" in df_m.columns:
                    if nombre_objetivo and "club_name" in df_m.columns:
                        coinc = df_m[
                            df_m["club_name"].fillna("").astype(str).map(normalizar_texto)
                            == normalizar_texto(nombre_objetivo)
                        ]
                        if not coinc.empty:
                            club_uid_objetivo = coinc.iloc[0]["club_uid"]
                            nombre_objetivo = str(coinc.iloc[0]["club_name"])
                    if club_uid_objetivo is None:
                        club_uid_objetivo = df_m.iloc[0]["club_uid"]
                        if "club_name" in df_m.columns and not nombre_objetivo:
                            nombre_objetivo = str(df_m.iloc[0]["club_name"] or "")

            objetivo_norm = normalizar_texto(nombre_objetivo)

            if (
                club_uid_objetivo is not None
                and "home_club_uid" in df.columns
                and "away_club_uid" in df.columns
            ):
                uid_int = int(club_uid_objetivo)
                home_uid = df["home_club_uid"].fillna(-1).astype(int)
                away_uid = df["away_club_uid"].fillna(-1).astype(int)
                es_local_mask = (home_uid == uid_int)
                es_visit_mask = (away_uid == uid_int)
            elif objetivo_norm and "home_club_name" in df.columns and "away_club_name" in df.columns:
                home_nom = df["home_club_name"].fillna("").astype(str).map(normalizar_texto)
                away_nom = df["away_club_name"].fillna("").astype(str).map(normalizar_texto)
                es_local_mask = (home_nom == objetivo_norm)
                es_visit_mask = (away_nom == objetivo_norm)
            else:
                return ""

            if "home_team_slot" in df.columns:
                es_local_mask = es_local_mask & (df["home_team_slot"].fillna(0).astype(int) == 0)
            if "away_team_slot" in df.columns:
                es_visit_mask = es_visit_mask & (df["away_team_slot"].fillna(0).astype(int) == 0)

            partidos = df[es_local_mask | es_visit_mask].copy()
            if partidos.empty:
                return ""

            if "played" in partidos.columns:
                partidos = partidos[partidos["played"].fillna(False) == False]
            if "home_goals" in partidos.columns and "away_goals" in partidos.columns:
                partidos = partidos[partidos["home_goals"].isna() & partidos["away_goals"].isna()]

            if partidos.empty:
                return ""

            if "date" in partidos.columns:
                partidos = partidos[partidos["date"].notna()].copy()
                if partidos.empty:
                    return ""
                partidos["_fecha_str"] = partidos["date"].astype(str)
                partidos["_hora_str"] = (
                    partidos["kick_off_time"].fillna("00:00:00").astype(str)
                    if "kick_off_time" in partidos.columns
                    else "00:00:00"
                )
                partidos = partidos.sort_values(["_fecha_str", "_hora_str"], ascending=[True, True])

            siguiente = partidos.iloc[0]

            es_local = False
            if club_uid_objetivo is not None and "home_club_uid" in partidos.columns:
                try:
                    es_local = int(siguiente["home_club_uid"]) == int(club_uid_objetivo)
                except Exception:
                    es_local = False
            if not es_local and objetivo_norm and "home_club_name" in partidos.columns:
                es_local = normalizar_texto(str(siguiente.get("home_club_name", ""))) == objetivo_norm

            rival_nombre = str(
                siguiente.get("away_club_name" if es_local else "home_club_name", "") or ""
            ).strip()
            if not rival_nombre or rival_nombre.lower() in ("none", "nan", "<na>"):
                rival_nombre = str(
                    siguiente.get("away_club_short_name" if es_local else "home_club_short_name", "") or ""
                ).strip()

            return "" if rival_nombre.lower() in ("none", "nan", "<na>") else rival_nombre
        except Exception:
            return ""

    def obtener_proximo_rival(self):
        return (self.config.get("proximo_rival") or "").strip()

    # =========================================================================
    # BLOQUE CANTERA Y FILIALES
    # =========================================================================

    def _clasificar_nombre_cantera_filial(self, nombre_club, club_principal=""):
        clave = (nombre_club, club_principal)
        try:
            return self._memo_clasif[clave]
        except KeyError:
            pass
        except TypeError:
            return self._clasificar_nombre_cantera_filial_calc(nombre_club, club_principal)
        res = self._clasificar_nombre_cantera_filial_calc(nombre_club, club_principal)
        self._memo_clasif[clave] = res
        return res

    def _clasificar_nombre_cantera_filial_calc(self, nombre_club, club_principal=""):
        n = normalizar_texto(nombre_club)
        c = normalizar_texto(club_principal)
        if not n:
            return None

        patrones_juvenil = (
            r"\bu18\b", r"\bu19\b", r"\bu20\b", r"\bu21\b",
            r"\bsub-?18\b", r"\bsub-?19\b", r"\bsub-?20\b", r"\bsub-?21\b",
            r"\bjuvenil\b", r"\byouth\b", r"\bacademy\b", r"\bcantera\b",
        )
        for pat in patrones_juvenil:
            if re.search(pat, n):
                return "juveniles"

        patrones_filial = (
            r"\bb\b", r"\bii\b", r"\bfilial\b", r"\breserva\b", r"\breserve\b",
            r"\bcastilla\b", r"\batletico b\b", r"\bbilbao athletic\b",
        )
        for pat in patrones_filial:
            if re.search(pat, n):
                if c and n == c:
                    continue
                return "filial"

        if c and c in n and n != c:
            return "filial"

        return None

    def _uids_clubs_vinculados(self, club_dirigido):
        return self._memo(("uids", normalizar_texto(club_dirigido)),
                          lambda: self._uids_clubs_vinculados_calc(club_dirigido))

    def _uids_clubs_vinculados_calc(self, club_dirigido):
        objetivo_norm = normalizar_texto(club_dirigido)
        uids = set()
        if not objetivo_norm:
            return uids

        for info in self.clubs_info:
            if normalizar_texto(info.get("nombre", "")) == objetivo_norm and info.get("uid"):
                uids.add(str(info["uid"]))

        for p in self.players_cache:
            if normalizar_texto(p.get("club_name", "")) == objetivo_norm and p.get("club_uid") is not None:
                uids.add(str(p["club_uid"]))

        for info in self.clubs_info:
            if info.get("parent_uid") and str(info["parent_uid"]) in uids and info.get("uid"):
                uids.add(str(info["uid"]))

        return uids

    def _es_jugador_cantera_o_filial(self, p, club_ref, uids_vinculados):
        if p.get("club_uid") in self.clubs_femeninos_uids or str(p.get("club_uid")) in self.clubs_femeninos_uids:
            return False, None

        club_p = limpiar_valor(p.get("club_name"))
        club_p_norm = normalizar_texto(club_p)
        club_ref_norm = normalizar_texto(club_ref)
        cuid_str = str(p.get("club_uid") or "")
        slot_val = limpiar_entero(p.get("team_slot"), 0)
        edad = limpiar_entero(p.get("edad"), 0)

        es_mismo_club = bool(club_ref_norm and club_p_norm == club_ref_norm)
        tipo_nombre = self._clasificar_nombre_cantera_filial(club_p, club_ref)
        es_club_filial_vinculado = bool(cuid_str and cuid_str in uids_vinculados and not es_mismo_club)

        if not (es_mismo_club or es_club_filial_vinculado or tipo_nombre is not None):
            return False, None

        if es_mismo_club and slot_val == 0 and tipo_nombre is None and edad >= 20:
            return False, None

        if tipo_nombre == "juveniles" or slot_val in (2, 3, 99) or (0 < edad <= 19 and slot_val != 0):
            grupo = "juveniles"
        else:
            grupo = "filial"

        return True, grupo

    def obtener_cantera_y_filiales(self, club_dirigido=None, nivel_liga=None):
        if not self.players_cache:
            return {"jugadores": []}
        club_k = limpiar_valor(club_dirigido or self.club_dirigido)
        nivel_k = nivel_liga or self.config.get("nivel_liga", "Primera División")
        return self._memo(("cantera", club_k, nivel_k),
                          lambda: self._calcular_cantera_y_filiales(club_dirigido, nivel_liga))

    def _calcular_cantera_y_filiales(self, club_dirigido=None, nivel_liga=None):

        club_ref = limpiar_valor(club_dirigido or self.club_dirigido)
        nivel_ref = nivel_liga or self.config.get("nivel_liga", "Primera División")
        umbral_titular, umbral_rotacion = _umbrales_categoria(nivel_ref)
        uids_vinculados = self._uids_clubs_vinculados(club_ref)

        jugadores_cantera = []
        for p in self.players_cache:
            pertenece, grupo = self._es_jugador_cantera_o_filial(p, club_ref, uids_vinculados)
            if not pertenece:
                continue

            edad = limpiar_entero(p.get("edad"), 0)
            media = limpiar_entero(p.get("media_top3"), 50)
            pa = limpiar_entero(p.get("pa"), 0)

            if pa > 0:
                pot_100 = max(media, min(99, round((float(pa) / 200.0) * 100)))
                pot_orden = pot_100
                potencial_texto = f"Pot {pot_100}"
            elif edad <= 19 and media >= umbral_rotacion - 6:
                pot_orden = min(92, media + 8)
                potencial_texto = f"Techo ~{pot_orden}"
            else:
                pot_orden = media
                potencial_texto = ""

            if media >= umbral_titular - 1 and (edad >= 18 or grupo == "filial"):
                estado_txt = "SUBIR 1ER EQ."
                estado_color = "#10B981"
                prioridad_promocion = True
            elif edad >= 19 and media >= umbral_rotacion and grupo == "filial":
                estado_txt = "CEDER / MINUTOS"
                estado_color = "#38BDF8"
                prioridad_promocion = True
            elif grupo == "juveniles" and edad >= 18 and media < umbral_rotacion - 8:
                estado_txt = "REVISAR SALIDA"
                estado_color = "#F59E0B"
                prioridad_promocion = False
            else:
                estado_txt = "DESARROLLO"
                estado_color = "#A855F7"
                prioridad_promocion = False

            mejor_pos, rol_con, _, _ = recomendar_rol_y_entrenamiento(
                p.get("pos_lista", []), p.get("attrs_fm", {})
            )
            club_p = limpiar_valor(p.get("club_name"))
            es_mismo = bool(club_ref and normalizar_texto(club_p) == normalizar_texto(club_ref))
            equipo_etiqueta = (
                club_p
                if (club_p and not es_mismo)
                else ("Juveniles del club" if grupo == "juveniles" else "Equipo Filial / B")
            )

            jugadores_cantera.append({
                "uid": p["uid"],
                "nombre": p["nombre"],
                "full_name": p.get("full_name") or p["nombre"],
                "edad": edad,
                "posicion": p.get("pos_texto") or mejor_pos,
                "club_equipo": club_p,
                "equipo_etiqueta": equipo_etiqueta,
                "grupo": grupo,
                "media_top3": media,
                "pot_orden": pot_orden,
                "potencial_texto": potencial_texto,
                "estado_txt": estado_txt,
                "estado_color": estado_color,
                "prioridad_promocion": prioridad_promocion,
                "rol_sugerido": rol_con,
            })

        jugadores_cantera.sort(
            key=lambda x: (
                0 if x["prioridad_promocion"] else 1,
                -(x["pot_orden"] or x["media_top3"]),
                -x["media_top3"],
                x["edad"],
            )
        )
        return {"jugadores": jugadores_cantera}

    # =========================================================================
    # BLOQUE STAFF PRIMER EQUIPO + ESCÁNER + COMPARACIÓN
    # =========================================================================

    def _asegurar_staff_cargado(self):
        self._asegurar_staff_cargado_calc()
        self._reindexar_staff_si_cambio()

    def _asegurar_staff_cargado_calc(self):
        if not self.staff_cache and self.ruta_fm and self.ruta_fm.exists():
            self.cargar_datos(forzar=False)
        if not self.staff_cache and self.ruta_fm and self.ruta_fm.exists() and fmsave is not None:
            save = fmsave.open(str(self.ruta_fm))
            try:
                if hasattr(save, "staff"):
                    raw_st = save.staff() if callable(save.staff) else save.staff
                    if raw_st is not None and hasattr(raw_st, "to_pandas"):
                        df_st = raw_st.to_pandas()
                        self.staff_cache = df_st.to_dict(orient="records") if df_st is not None and not df_st.empty else []
            finally:
                if hasattr(save, "close") and not getattr(save, "closed", False):
                    save.close()

    def _detectar_area_y_nota(self, row, area_forzada=None):
        if area_forzada and area_forzada in AREAS_STAFF_FM:
            nota = _score_staff_area(row, AREAS_STAFF_FM[area_forzada])
            return area_forzada, nota

        mejor_area = "Táctica y análisis"
        mejor_nota = -1.0
        for area, cols in AREAS_STAFF_FM.items():
            nota = _score_staff_area(row, cols)
            if nota > mejor_nota:
                mejor_nota = nota
                mejor_area = area
        return mejor_area, max(0.0, mejor_nota)

    @staticmethod
    def _uid_staff(row):
        for clave in ("uid", "unique_id", "name", "common_name"):
            valor = limpiar_valor(row.get(clave))
            if valor:
                return valor
        return ""

    def obtener_staff_primer_equipo(self, nombre_club=None):
        self._asegurar_staff_cargado()
        club_obj = nombre_club or self.club_dirigido
        if not self.staff_cache or not club_obj:
            return []
        clave = ("staff1", normalizar_texto(club_obj),
                 self.config.get("nivel_liga", "Primera División"), self.anio_partida)
        cacheado = self._cache_derivada.get(clave)
        if cacheado is None:
            cacheado = self._calcular_staff_primer_equipo(nombre_club)
            self._cache_derivada[clave] = cacheado
        return list(cacheado)

    def _seleccionar_staff_primer_equipo(self, filas_club, propio):
        """De todas las filas que llevan el nombre del club, deja solo su primer equipo real.

        Tu guardado trae también al club femenino con el MISMO nombre (otro club_uid), a personas que llevan el
        nombre del club sin formar parte de su estructura (in_club_lists = False) y a los equipos inferiores.
        """
        femeninos = {_uid_txt(u) for u in self.clubs_femeninos_uids}
        info = {"club_coincide": len(filas_club)}
        mi_uid = ""
        if propio:
            for f in filas_club:
                if es_verdadero(f.get("is_human_manager")):
                    mi_uid = _uid_txt(f.get("club_uid"))
                    break
        info["mi_club_uid"] = mi_uid

        cand = [f for f in filas_club if not es_verdadero(f.get("is_human_manager"))]
        info["sin_manager"] = len(cand)

        def del_club(f):
            u = _uid_txt(f.get("club_uid"))
            if mi_uid:
                return not u or u == mi_uid
            return u not in femeninos

        cand = [f for f in cand if del_club(f)]
        info["solo_tu_club"] = len(cand)
        # Primer equipo = team_slot 0 (los slots 1 y 2 son filial/sub-18). Quien consta en una lista del club pero no tiene
        # equipo ni contrato (has_contract = False) no trabaja en el club: son candidatos o ex empleados.
        def del_primer_equipo(f):
            if _en_primer_equipo(f):
                return True
            # El cuerpo médico es común al primer equipo y al filial: el informe del juego cuenta a los del slot 1
            # (lista 0 = médico, con contrato). Los entrenadores y ojeadores del filial, no.
            return (limpiar_valor(f.get("team_slot")) in ("1", "1.0") and es_verdadero(f.get("has_contract"))
                    and _indices_lista(f.get("list_indexes")) == [0])

        cand = [f for f in cand if del_primer_equipo(f)]
        info["primer_equipo"] = len(cand)
        # Quien está en slot 0 pero no figura en ninguna lista (director técnico, analistas...) solo cuenta si tiene contrato.
        hay_listas = any("in_club_lists" in f for f in cand) and any(es_verdadero(f.get("in_club_lists")) for f in cand)
        if hay_listas:
            cand = [f for f in cand
                    if es_verdadero(f.get("in_club_lists")) or es_verdadero(f.get("has_contract"))]
        info["en_listas_del_club"] = len(cand)
        return cand, info

    def _notas_departamento(self, row):
        stats = getattr(self, "_stats_job", None)
        if stats:
            return _puntuaciones_por_job_ratings(row, stats)
        return _puntuaciones_departamento(row)

    def _mapa_por_tamanos(self, grupos):
        """Si ya leíste el informe del juego, cada lista es el departamento cuyo nº de ocupados coincide con su
        tamaño. Solo vale si el reparto es único."""
        from itertools import permutations
        try:
            inf = self.obtener_informe_staff()
        except Exception:
            inf = None
        if not inf:
            return None
        ocup = {d.get("clave"): d.get("ocupados") for d in inf.get("departamentos", [])}
        if any(ocup.get(d) is None for d in _DEPARTAMENTOS):
            return None
        indices = sorted(grupos)
        validos = []
        for perm in permutations(_DEPARTAMENTOS):
            if all(len(grupos[i]) == ocup[d] for i, d in zip(indices, perm)):
                validos.append(dict(zip(indices, perm)))
        return validos[0] if len(validos) == 1 else None

    def _mapa_departamentos_por_lista(self, filas):
        """Las listas del club (índices 0/1/2) son los tres departamentos del juego. El guardado no dice cuál es
        cuál, así que se deduce: se asigna a cada lista el departamento cuyos atributos más destacan en sus
        miembros. Si la deducción no es clara, devuelve None y se usa la estimación por atributos."""
        from itertools import permutations
        grupos = {}
        for f in filas:
            idx = _indices_lista(f.get("list_indexes"))
            if len(idx) == 1:
                grupos.setdefault(idx[0], []).append(f)
        self._motivo_listas = ""
        if len(grupos) != 3 or any(len(g) < 2 for g in grupos.values()):
            self._motivo_listas = (f"hay {len(grupos)} listas distintas con tamaños "
                                   f"{ {i: len(g) for i, g in sorted(grupos.items())} } (se esperaban 3 con 2 o más personas)")
            return None
        if sum(len(g) for g in grupos.values()) < 0.8 * len(filas):
            self._motivo_listas = (f"solo {sum(len(g) for g in grupos.values())} de {len(filas)} personas tienen una lista única")
            return None

        por_tamano = self._mapa_por_tamanos(grupos)
        if por_tamano:
            return {"mapa": por_tamano, "miembros": {i: len(g) for i, g in grupos.items()},
                    "ventaja": {}, "pureza": None, "origen": "informe del juego"}
        # fmsave documenta que las tres listas de un club son las pantallas del juego, en este orden:
        # 0 = médico, 1 = entrenadores, 2 = captación (comprobado persona a persona con el informe del juego).
        if set(grupos) == {0, 1, 2}:
            return {"mapa": dict(_MAPA_LISTAS_FMSAVE), "miembros": {i: len(g) for i, g in grupos.items()},
                    "ventaja": {}, "pureza": None, "origen": "orden documentado de fmsave"}

        punt = {id(f): self._notas_departamento(f) for g in grupos.values() for f in g}
        todas = [p for p in punt.values()]
        media_global = {d: sum(p[d] for p in todas) / len(todas) for d in _DEPARTAMENTOS}
        ventaja = {
            idx: {d: sum(punt[id(f)][d] for f in g) / len(g) - media_global[d] for d in _DEPARTAMENTOS}
            for idx, g in grupos.items()
        }
        # «Pureza»: qué parte de la gente de cada lista destaca de verdad en el departamento asignado a esa lista.
        # Con listas al azar ronda el 0,4 (máx. ~0,57); con una estructura real, 0,9 o más.
        mejor_dep = {id(f): max(_DEPARTAMENTOS, key=lambda d: punt[id(f)][d] - media_global[d])
                     for g in grupos.values() for f in g}
        total = sum(len(g) for g in grupos.values())
        indices = sorted(grupos)
        mejor, mejor_clave = None, None
        for perm in permutations(_DEPARTAMENTOS):
            mapa = dict(zip(indices, perm))
            pureza = sum(1 for i, g in grupos.items() for f in g if mejor_dep[id(f)] == mapa[i]) / total
            clave = (pureza, sum(ventaja[i][d] for i, d in mapa.items()))
            if mejor_clave is None or clave > mejor_clave:
                mejor, mejor_clave = mapa, clave
        if mejor_clave[0] < 0.65 or any(ventaja[i][d] < 0.4 for i, d in mejor.items()):
            self._motivo_listas = (f"las listas no se parecen a departamentos: pureza {mejor_clave[0]:.2f} (mínimo 0,65), "
                                   f"mejor reparto {mejor}, ventajas { {i: round(ventaja[i][d], 1) for i, d in mejor.items()} }")
            return None   # las listas no se parecen a los departamentos: mejor no inventar
        return {"mapa": mejor, "miembros": {i: len(g) for i, g in grupos.items()},
                "ventaja": {i: round(ventaja[i][mejor[i]], 1) for i in indices},
                "pureza": round(mejor_clave[0], 2)}

    def _calcular_staff_primer_equipo(self, nombre_club=None):
        self._asegurar_staff_cargado()
        club_obj = nombre_club or self.club_dirigido
        if not self.staff_cache or not club_obj:
            return []

        club_norm = normalizar_texto(club_obj)
        propio = nombre_club is None or club_norm == normalizar_texto(self.club_dirigido or "")
        nivel_liga = self.config.get("nivel_liga", "Primera División")
        resultado = []
        estado_previo = getattr(self, "estado_clasificacion_staff", None)

        filas_club = list(self._filas_staff_club(club_norm))
        seleccion, info_sel = self._seleccionar_staff_primer_equipo(filas_club, propio)
        col_puesto = self._detectar_columna_puesto(seleccion)
        self._stats_job = None if _tiene_atributos_staff(seleccion) else (_estadisticas_job_ratings(seleccion) or None)
        mapa_listas = None if col_puesto else self._mapa_departamentos_por_lista(seleccion)
        self.estado_clasificacion_staff.update({
            "metodo": "puesto" if col_puesto else ("lista" if mapa_listas else "atributos"),
            "mapa_listas": mapa_listas, "seleccion": info_sel,
            "motivo_listas": "" if mapa_listas else getattr(self, "_motivo_listas", ""),
            "notas_de": "job_ratings" if self._stats_job else "atributos",
        })

        medias_dep, desv_dep = {d: 0.0 for d in _DEPARTAMENTOS}, {d: 1.0 for d in _DEPARTAMENTOS}
        if mapa_listas:
            todas = [self._notas_departamento(f) for f in seleccion]
            for d in _DEPARTAMENTOS:
                v = [n[d] for n in todas]
                medias_dep[d] = sum(v) / len(v)
                desv_dep[d] = max(0.5, (sum((x - medias_dep[d]) ** 2 for x in v) / len(v)) ** 0.5)

        direccion = []
        for row in seleccion:
            if mapa_listas and not _indices_lista(row.get("list_indexes")) and _perfil_direccion(row):
                # Director deportivo o similar: no figura en ninguna lista y no cuenta en los tres equipos del juego
                direccion.append(limpiar_valor(row.get("common_name")) or limpiar_valor(row.get("name")))
                continue
            puesto_real = clasificar_puesto_staff(row.get(col_puesto)) if col_puesto else None
            lista_idx = None
            if puesto_real:
                area, categoria = puesto_real
                nota_20 = _score_staff_area(row, AREAS_STAFF_FM[area])
            elif mapa_listas and len(_indices_lista(row.get("list_indexes"))) == 1:
                lista_idx = _indices_lista(row.get("list_indexes"))[0]
                categoria = mapa_listas["mapa"].get(lista_idx)
                if categoria == "Captación":
                    area = "Ojeo y captación"
                elif categoria == "Médico":
                    area = "Fisioterapia"
                elif categoria == "Preparadores":
                    area = max(_AREAS_PREPARADORES, key=lambda a: _score_staff_area(row, AREAS_STAFF_FM[a]))
                else:
                    categoria = None
                if categoria:
                    nota_20 = round(self._notas_departamento(row)[categoria], 1)
                else:
                    area, nota_20 = self._detectar_area_y_nota(row)
                    categoria = categoria_staff(area)
            elif mapa_listas and not _indices_lista(row.get("list_indexes")):
                # Sin lista (director técnico, analistas...): se mira en qué departamento destaca MÁS respecto a la media
                notas = self._notas_departamento(row)
                categoria = max(_DEPARTAMENTOS, key=lambda d: (notas[d] - medias_dep[d]) / desv_dep[d])
                if categoria == "Captación":
                    area = "Ojeo y captación"
                elif categoria == "Médico":
                    area = "Fisioterapia"
                else:
                    area = max(_AREAS_PREPARADORES, key=lambda a: _score_staff_area(row, AREAS_STAFF_FM[a]))
                nota_20 = round(notas[categoria], 1)
            else:
                area, nota_20 = self._detectar_area_y_nota(row)
                categoria = categoria_staff(area)
            contrato = limpiar_valor(row.get("contract_end"), "--")
            estado_txt, estado_color = _semaforo_staff(nota_20, contrato, self.anio_partida, nivel_liga)

            nombre_real = limpiar_valor(row.get("common_name")) or limpiar_valor(row.get("name"))
            full_name = limpiar_valor(row.get("full_name"))
            salario = row.get("wage") if limpiar_valor(row.get("wage")) else None

            resultado.append({
                "uid": self._uid_staff(row),
                "nombre": nombre_real or "Staff sin nombre",
                "full_name": full_name,
                "nombre_busqueda": full_name or nombre_real,
                "edad": limpiar_entero(row.get("age")),
                "area": area,
                "puesto": limpiar_valor(row.get(col_puesto)) if (col_puesto and puesto_real) else "",
                "categoria": categoria,
                "lista": lista_idx,
                "nota_20": nota_20,
                "nota_100": min(99, round((nota_20 / 20.0) * 100)),
                "contrato_fin": contrato,
                "salario": salario,
                "estado_txt": estado_txt,
                "estado_color": estado_color
            })

        self.estado_clasificacion_staff["direccion_excluida"] = direccion
        if not propio:
            self.estado_clasificacion_staff = estado_previo   # el diagnóstico habla siempre de TU club
        resultado.sort(key=lambda x: (-x["nota_20"], x["nombre"]))
        return resultado

    def comparar_staff_primer_equipo(self, nombre_club_rival=None):
        mio = self.obtener_staff_primer_equipo(self.club_dirigido)
        rival_obj = nombre_club_rival or self.obtener_proximo_rival()
        riv = self.obtener_staff_primer_equipo(rival_obj) if rival_obj else []

        def medias_por_area(lista):
            out = {}
            for area in AREAS_STAFF_FM:
                vals = [x["nota_20"] for x in lista if x["area"] == area]
                out[area] = round(sum(vals) / len(vals), 1) if vals else None
            return out

        m_mio = medias_por_area(mio)
        m_riv = medias_por_area(riv)
        comparativa = []
        for area in AREAS_STAFF_FM:
            v_mio = m_mio[area]
            v_riv = m_riv[area]
            diff = round(v_mio - v_riv, 1) if (v_mio is not None and v_riv is not None) else None
            comparativa.append({
                "area": area,
                "mi_nota": v_mio,
                "rival_nota": v_riv,
                "diff": diff
            })

        return {
            "mi_club": self.club_dirigido,
            "rival_club": rival_obj,
            "total_mio": len(mio),
            "total_rival": len(riv),
            "areas": comparativa
        }

    def comparar_miembro_staff(self, uid_staff, nombre_club=None):
        equipo = self.obtener_staff_primer_equipo(nombre_club)
        uid_txt = str(uid_staff)
        miembro = next((s for s in equipo if s["uid"] == uid_txt), None)
        if miembro is None:
            return None

        mismos = [s for s in equipo if s["area"] == miembro["area"] and s["uid"] != miembro["uid"]]
        resultado = {
            "miembro": miembro,
            "modo": "solo",
            "companeros": [],
            "media_club": None,
            "diff_media": None,
            "puesto_area": None,
            "total_area": None,
            "media_area": None
        }

        if mismos:
            resultado["modo"] = "area"
            resultado["companeros"] = [
                {
                    "nombre": s["nombre"],
                    "nota_20": s["nota_20"],
                    "diff": round(miembro["nota_20"] - s["nota_20"], 1)
                }
                for s in sorted(mismos, key=lambda x: (-x["nota_20"], x["nombre"]))
            ]
            notas_area = [miembro["nota_20"]] + [s["nota_20"] for s in mismos]
            resultado["total_area"] = len(notas_area)
            resultado["puesto_area"] = 1 + sum(1 for n in notas_area[1:] if n > miembro["nota_20"])
            resultado["media_area"] = round(sum(notas_area) / len(notas_area), 1)
            return resultado

        otros = [s for s in equipo if s["uid"] != miembro["uid"]]
        if otros:
            media = round(sum(s["nota_20"] for s in otros) / len(otros), 1)
            resultado["modo"] = "media_club"
            resultado["media_club"] = media
            resultado["diff_media"] = round(miembro["nota_20"] - media, 1)
        return resultado

    def obtener_plantilla_ideal_staff(self):
        ideal = dict(PLANTILLA_IDEAL_STAFF_DEFECTO)
        guardado = self.config.get("staff_ideal")
        if isinstance(guardado, dict):
            for area, n in guardado.items():
                if area in ideal:
                    try:
                        ideal[area] = max(0, min(10, int(n)))
                    except (TypeError, ValueError):
                        pass
        return ideal

    def guardar_staff_ideal(self, area, cantidad):
        if area not in AREAS_STAFF_FM:
            return
        guardado = self.config.get("staff_ideal")
        if not isinstance(guardado, dict):
            guardado = {}
        guardado[area] = max(0, min(10, int(cantidad)))
        self.config["staff_ideal"] = guardado
        guardar_config(self.config)

    def _resumen_areas_staff(self, mi_staff=None):
        nivel = self.config.get("nivel_liga", "Primera División")
        umbral_ok, umbral_rev = _umbrales_staff(nivel)
        if mi_staff is None:
            mi_staff = self.obtener_staff_primer_equipo(self.club_dirigido)
        ideal = self.obtener_plantilla_ideal_staff()

        resumen = {}
        for _categoria, areas in CATEGORIAS_STAFF:
            for area in areas:
                miembros = sorted(
                    [s for s in mi_staff if s["area"] == area],
                    key=lambda x: (-x["nota_20"], x["nombre"])
                )
                n_ideal = ideal.get(area, 0)
                titulares = miembros[:n_ideal]
                competentes = sum(1 for s in miembros if s["nota_20"] >= umbral_rev)
                resumen[area] = {
                    "ideal": n_ideal,
                    "miembros": miembros,
                    "titulares": titulares,
                    "competentes": competentes,
                    "vacantes": max(0, n_ideal - competentes),
                    "mas_flojo": titulares[-1] if (n_ideal and len(titulares) == n_ideal) else None,
                }
        return resumen, umbral_ok, umbral_rev

    def obtener_huecos_staff(self):
        mi_staff = self.obtener_staff_primer_equipo(self.club_dirigido)
        resumen, umbral_ok, umbral_rev = self._resumen_areas_staff(mi_staff)

        filas = []
        for categoria, areas in CATEGORIAS_STAFF:
            for area in areas:
                r = resumen[area]
                mejorables = sum(1 for s in r["titulares"] if s["nota_20"] < umbral_ok)
                if r["ideal"] == 0:
                    estado, estado_txt, color = "sin_necesidad", "⚪ SIN PLAZAS", "#94A3B8"
                elif r["vacantes"] > 0:
                    plural = "S" if r["vacantes"] > 1 else ""
                    estado, estado_txt, color = "vacante", f"🔴 {r['vacantes']} VACANTE{plural}", "#EF4444"
                elif mejorables:
                    plural = "S" if mejorables > 1 else ""
                    estado, estado_txt, color = "mejorable", f"🟡 {mejorables} MEJORABLE{plural}", "#F59E0B"
                else:
                    estado, estado_txt, color = "cubierto", "🟢 CUBIERTO", "#10B981"
                filas.append({
                    "categoria": categoria,
                    "area": area,
                    "puesto": PUESTO_SUGERIDO_FM.get(area, area),
                    "ideal": r["ideal"],
                    "competentes": r["competentes"],
                    "vacantes": r["vacantes"],
                    "mejorables": mejorables if r["vacantes"] == 0 else 0,
                    "mas_flojo": r["mas_flojo"],
                    "estado": estado,
                    "estado_txt": estado_txt,
                    "color": color,
                })

        return {
            "filas": filas,
            "total_staff": len(mi_staff),
            "total_vacantes": sum(f["vacantes"] for f in filas if f["estado"] != "sin_necesidad"),
            "total_mejorables": sum(f["mejorables"] for f in filas),
            "umbral_ok": umbral_ok,
            "umbral_rev": umbral_rev,
        }

    def evaluar_candidato_staff(self, row):
        mi_staff = self.obtener_staff_primer_equipo(self.club_dirigido)
        resumen, umbral_ok, umbral_rev = self._resumen_areas_staff(mi_staff)

        uid = self._uid_staff(row)
        nombre = limpiar_valor(row.get("common_name")) or limpiar_valor(row.get("name")) or "Staff sin nombre"
        club = limpiar_valor(row.get("club_name")) or "Agente libre"
        edad = limpiar_entero(row.get("age"))
        contrato = limpiar_valor(row.get("contract_end"), "--")

        notas = {area: _score_staff_area(row, cols) for area, cols in AREAS_STAFF_FM.items()}
        area_natural = max(notas, key=lambda a: notas[a])

        ficha = {
            "tipo": "staff",
            "fuente": "BASE DE DATOS · STAFF",
            "uid": uid,
            "nombre": nombre,
            "full_name": limpiar_valor(row.get("full_name")),
            "edad": edad,
            "club": club,
            "contrato_fin": contrato,
            "area_natural": area_natural,
            "puesto_natural": PUESTO_SUGERIDO_FM.get(area_natural, area_natural),
            "nota_natural": notas[area_natural],
            "es_propio": False,
            "ranking": [],
        }

        propio = next((s for s in mi_staff if s["uid"] == uid), None) if uid else None
        if propio is not None:
            r = resumen[propio["area"]]
            posicion = 1 + sum(1 for s in r["miembros"] if s["nota_20"] > propio["nota_20"])
            ficha.update({
                "es_propio": True,
                "veredicto_clave": "propio",
                "veredicto_txt": "ℹ️ YA ESTÁ EN TU STAFF",
                "veredicto_color": "#38BDF8",
                "lineas": [
                    f"Trabaja como {PUESTO_SUGERIDO_FM.get(propio['area'], propio['area'])} ({propio['area']}) con nota {propio['nota_20']}/20.",
                    f"Es el {posicion}º de {len(r['miembros'])} en su área · {propio['estado_txt']}.",
                ],
            })
            return ficha

        opciones = []
        for area, nota in notas.items():
            r = resumen[area]
            flojo = r["mas_flojo"]
            diff = None
            if r["ideal"] == 0:
                tipo, ganancia = "sin_necesidad", -99.0
            elif r["vacantes"] > 0:
                if nota >= umbral_rev:
                    tipo, ganancia = "hueco", 5.0 + (nota - umbral_rev)
                else:
                    tipo, ganancia = "no_llega", nota - umbral_rev
            else:
                diff = round(nota - flojo["nota_20"], 1)
                if diff >= 1.5:
                    tipo, ganancia = "mejora", min(diff, 4.9)
                elif diff >= -0.5:
                    tipo, ganancia = "pareja", diff
                else:
                    tipo, ganancia = "no_mejora", diff
            opciones.append({
                "area": area,
                "puesto": PUESTO_SUGERIDO_FM.get(area, area),
                "nota": nota,
                "tipo": tipo,
                "icono": ICONO_TIPO_STAFF[tipo],
                "diff": diff,
                "ganancia": ganancia,
            })
        for op in opciones:
            op["texto"] = _texto_opcion_staff(op, resumen, umbral_rev)

        por_area = {op["area"]: op for op in opciones}
        mejor = max(opciones, key=lambda o: o["ganancia"])
        natural = por_area[area_natural]
        puesto_mejor = mejor["puesto"]
        cambia_de_puesto = mejor["area"] != area_natural

        if mejor["tipo"] in ("hueco", "mejora"):
            if cambia_de_puesto:
                txt = f"🟢 ENCAJA MEJOR COMO {puesto_mejor.upper()}"
            elif mejor["tipo"] == "hueco":
                txt = f"🟢 CUBRE UN HUECO · {puesto_mejor}"
            else:
                txt = f"🟢 MEJORA A TU STAFF · {puesto_mejor}"
            color, clave = "#10B981", mejor["tipo"]
        elif mejor["tipo"] == "pareja":
            txt, color, clave = f"🟡 ALTERNATIVA PAREJA · {puesto_mejor}", "#F59E0B", "pareja"
        elif natural["tipo"] == "no_llega":
            txt, color, clave = "🔴 NO LLEGA AL NIVEL MÍNIMO", "#EF4444", "no_llega"
        else:
            txt, color, clave = "🔴 TU STAFF YA ES MEJOR", "#EF4444", "no_mejora"

        lineas = [
            f"Perfil natural: {ficha['puesto_natural']} · {area_natural} ({notas[area_natural]}/20)",
            f"{natural['icono']} Como {natural['puesto']}: {natural['texto']}",
        ]
        if cambia_de_puesto and mejor["tipo"] in ("hueco", "mejora", "pareja"):
            lineas.append(f"💡 Te aporta más como {puesto_mejor} ({mejor['nota']}/20): {mejor['texto']}")

        ficha.update({
            "veredicto_clave": clave,
            "veredicto_txt": txt,
            "veredicto_color": color,
            "area_recomendada": mejor["area"],
            "puesto_recomendado": puesto_mejor,
            "lineas": lineas,
            "ranking": [
                {k: op[k] for k in ("area", "puesto", "nota", "tipo", "icono", "texto")}
                for op in sorted(opciones, key=lambda o: -o["ganancia"])[:3]
            ],
        })
        return ficha

    def buscar_staff_por_nombre(self, nombre_ocr, edad_ocr=None):
        self._asegurar_staff_cargado()
        buscado = _plegar_nombre(limpiar_valor(nombre_ocr))
        if not self.staff_cache or len(buscado) < 3:
            return None
        palabras = buscado.split()

        candidatos = []
        for row in self.staff_cache:
            if es_verdadero(row.get("is_human_manager")):
                continue
            nombres = [
                _plegar_nombre(limpiar_valor(row.get(k)))
                for k in ("common_name", "name", "full_name")
            ]
            nombres = [n for n in nombres if n]
            if not nombres:
                continue
            if buscado in nombres:
                prioridad = 0
            elif len(palabras) >= 2 and any(all(p in n.split() for p in palabras) for n in nombres):
                prioridad = 1
            else:
                continue
            edad_row = limpiar_entero(row.get("age"))
            diff = abs(edad_row - edad_ocr) if (edad_ocr and edad_row) else 0
            candidatos.append((prioridad, diff, row))

        if not candidatos:
            return None
        candidatos.sort(key=lambda x: (x[0], x[1]))
        return candidatos[0]

    def evaluar_staff_por_nombre(self, nombre_ocr, edad_ocr=None):
        hallado = self.buscar_staff_por_nombre(nombre_ocr, edad_ocr)
        if hallado is None:
            return None
        prioridad, diff_edad, row = hallado
        ficha = self.evaluar_candidato_staff(row)
        ficha["coincidencia_exacta"] = prioridad == 0
        ficha["coincide_edad"] = (not edad_ocr) or diff_edad <= 1
        return ficha

    def evaluar_staff_por_uid(self, uid_staff):
        uid_txt = str(uid_staff)
        for row in self.staff_cache:
            if self._uid_staff(row) == uid_txt:
                return self.evaluar_candidato_staff(row)
        return None

    @staticmethod
    def staff_gana_a_jugador(ficha_staff, ficha_jugador, edad_ocr):
        if ficha_staff is None:
            return False
        if ficha_jugador is None:
            return True
        if not edad_ocr:
            return False
        edad_jug = ficha_jugador.get("edad")
        jugador_coincide = isinstance(edad_jug, int) and abs(edad_jug - edad_ocr) <= 1
        return bool(
            ficha_staff.get("coincidencia_exacta")
            and ficha_staff.get("coincide_edad")
            and not jugador_coincide
        )

    def _detectar_columna_puesto(self, filas_club):
        """Busca en el guardado la columna con el puesto de cada miembro; None si no existe o no se entiende."""
        self.estado_clasificacion_staff = {
            "columna": None, "reconocidos": 0, "total": len(filas_club), "candidatas": [], "no_reconocidos": [],
        }
        if not filas_club:
            return None
        claves = set()
        for f in filas_club[:200]:
            claves.update(f.keys())
        candidatas = [c for c in _COLUMNAS_PUESTO if c in claves]
        self.estado_clasificacion_staff["candidatas"] = candidatas
        mejor, mejor_n = None, 0
        for c in candidatas:
            n = sum(1 for f in filas_club if clasificar_puesto_staff(f.get(c)) is not None)
            if n > mejor_n:
                mejor, mejor_n = c, n
        if mejor is None and candidatas:
            vistos = []
            for f in filas_club:
                v = limpiar_valor(f.get(candidatas[0]))
                if v and v not in vistos:
                    vistos.append(v)
                if len(vistos) >= 6:
                    break
            self.estado_clasificacion_staff["no_reconocidos"] = vistos
        self.estado_clasificacion_staff["columna"] = mejor
        self.estado_clasificacion_staff["reconocidos"] = mejor_n
        return mejor if mejor_n >= max(1, len(filas_club) // 2) else None

    def guardar_informe_staff(self, datos):
        """Guarda el último «Informe del cuerpo técnico» leído del juego (plazas y vacantes reales)."""
        if not isinstance(datos, dict) or not datos.get("departamentos"):
            return
        self.config["informe_staff"] = datos
        guardar_config(self.config)

    def obtener_informe_staff(self):
        inf = self.config.get("informe_staff")
        return inf if isinstance(inf, dict) and inf.get("departamentos") else None

    def conciliar_staff_con_informe(self):
        """Compara lo que el guardado dice de tu staff con lo que cuenta el juego en su informe."""
        inf = self.obtener_informe_staff()
        if not inf:
            return None
        staff = self.obtener_staff_primer_equipo(self.club_dirigido)
        por_cat = defaultdict(int)
        for s in staff:
            por_cat[s["categoria"]] += 1
        filas = []
        for d in inf["departamentos"]:
            filas.append({
                "clave": d.get("clave", ""), "nombre": d.get("nombre", ""),
                "juego_ocupados": d.get("ocupados"), "capacidad": d.get("capacidad"),
                "vacantes": d.get("vacantes"), "roles_vacantes": list(d.get("roles_vacantes") or []),
                "guardado": por_cat.get(d.get("clave", ""), 0),
            })
        total_juego = inf.get("total_ocupados") or 0
        return {
            "filas": filas, "fecha": inf.get("fecha", ""),
            "total_guardado": len(staff), "total_juego": total_juego,
            "total_plazas": inf.get("total_plazas") or 0, "total_vacantes": inf.get("total_vacantes") or 0,
            "coincide": len(staff) == total_juego and all(f["guardado"] == f["juego_ocupados"] for f in filas),
        }

    def informe_tecnico_staff(self):
        """Texto para copiar: cómo guarda tu partida al staff y qué hace el panel con él."""
        from collections import Counter
        self._asegurar_staff_cargado()
        club = self.club_dirigido or ""
        club_norm = normalizar_texto(club)
        filas = list(self._filas_staff_club(club_norm)) if club else []
        L = ["INFORME TÉCNICO DEL STAFF (v2)",
             f"Club: {club or '(sin club)'}  ·  filas de staff en la partida: {len(self.staff_cache)}"]

        equipo = self.obtener_staff_primer_equipo() if club else []   # calcula y registra el estado
        est = getattr(self, "estado_clasificacion_staff", None) or {}
        sel = est.get("seleccion") or {}
        L.append("")
        L.append("FILTRO DEL PANEL: " + " → ".join(f"{k} {v}" for k, v in sel.items()) + f" → mostrados {len(equipo)}")
        L.append(f"Método de clasificación: {est.get('metodo')}  ·  columna de puesto: {est.get('columna')}  ·  "
                 f"listas: {est.get('mapa_listas')}")
        if est.get("motivo_listas"):
            L.append(f"Por qué NO se usaron las listas: {est['motivo_listas']}")
        con = self.conciliar_staff_con_informe()
        if con:
            L.append(f"Informe del juego ({con['fecha']}): " + "; ".join(
                f"{f['clave']} {f['juego_ocupados']}/{f['capacidad']} (panel: {f['guardado']})" for f in con["filas"])
                + f"  ·  total juego {con['total_juego']} / panel {con['total_guardado']}")
        L.append("Departamentos en el panel: " + str(dict(Counter(s["categoria"] for s in equipo))))

        claves = []
        for f in (filas[:200] or self.staff_cache[:50]):
            for k in f.keys():
                if k not in claves:
                    claves.append(k)
        atributos = [k for k in claves if str(k).startswith("attributes_")]
        otras = [k for k in claves if not str(k).startswith("attributes_")]
        L.append("")
        L.append(f"Columnas de atributos ({len(atributos)}): " + ", ".join(map(str, atributos)))
        esperadas = sorted({c for cols in AREAS_STAFF_FM.values() for c in cols} | {"attributes_sports_science"})
        faltan = [c for c in esperadas if c not in claves]
        L.append("Atributos que el panel usa y NO existen en tu guardado (se leen como 10 por defecto): "
                 + (", ".join(faltan) if faltan else "ninguno"))
        L.append("")
        L.append("CRUCE (club_uid, team_id, team_slot, in_club_lists, list_indexes) en las filas con el nombre de tu club:")
        cruce = Counter(
            (limpiar_valor(f.get("club_uid"), "∅"), limpiar_valor(f.get("team_id"), "∅"),
             limpiar_valor(f.get("team_slot"), "∅"), limpiar_valor(f.get("in_club_lists"), "∅"),
             str(_indices_lista(f.get("list_indexes"))), "MANAGER" if es_verdadero(f.get("is_human_manager")) else "")
            for f in filas)
        for k, n in cruce.most_common(30):
            L.append(f"  {n:3d} × club_uid={k[0]} team_id={k[1]} slot={k[2]} en_listas={k[3]} lista={k[4]} {k[5]}".rstrip())

        L.append("")
        L.append("PERFIL POR LISTA en el primer equipo mostrado (media de nota por departamento):")
        por_lista = {}
        for s in equipo:
            por_lista.setdefault(s.get("lista"), []).append(s["uid"])
        brutas = {self._uid_staff(f): f for f in filas}
        for idx in sorted(por_lista, key=lambda x: (x is None, x)):
            ps = [_puntuaciones_departamento(brutas[u]) for u in por_lista[idx] if u in brutas]
            if ps:
                L.append(f"  lista {idx}: {len(ps)} personas · " + " · ".join(
                    f"{d} {sum(p[d] for p in ps) / len(ps):.1f}" for d in _DEPARTAMENTOS))

        mi_uid = (est.get("seleccion") or {}).get("mi_club_uid", "")
        en_panel = {s["uid"] for s in equipo}
        L.append("")
        L.append("PERSONA A PERSONA en tu club (club_uid propio; * = aparece en el panel). "
                 "tm=team_id sl=team_slot L=en listas·índice | P/C/M = nota Preparadores/Captación/Médico | atributos más altos:")
        for f in filas:
            if mi_uid and _uid_txt(f.get("club_uid")) != mi_uid:
                continue
            p = _puntuaciones_departamento(f)
            tops = sorted(((str(k)[11:], limpiar_valor(f.get(k))) for k in atributos), key=lambda kv: -_a_num(kv[1]))[:4]
            marca = "M" if es_verdadero(f.get("is_human_manager")) else ("*" if self._uid_staff(f) in en_panel else " ")
            L.append(f"  {marca} {limpiar_valor(f.get('name'))[:20]:20} tm={limpiar_valor(f.get('team_id'), '-')} "
                     f"sl={limpiar_valor(f.get('team_slot'), '-')} L={'S' if es_verdadero(f.get('in_club_lists')) else 'N'}"
                     f"{_indices_lista(f.get('list_indexes'))} | P{p['Preparadores']:.0f} C{p['Captación']:.0f} M{p['Médico']:.0f} | "
                     + " ".join(f"{k}={v}" for k, v in tops))
        L.append("")
        L.append("job_ratings_* (media entre quienes tienen valor):")
        for k in [c for c in claves if str(c).startswith("job_ratings_")]:
            vals = []
            for f in filas:
                try:
                    vals.append(float(limpiar_valor(f.get(k))))
                except (TypeError, ValueError):
                    pass
            L.append(f"  · {k}: {len(vals)} con valor" + (f", media {sum(vals) / len(vals):.1f}" if vals else ""))

        L.append("")
        L.append("VALORES por columna (pocos valores distintos):")
        for k in otras:
            if str(k).startswith(("personality_", "preferences_", "unknown_")):
                continue
            vals = Counter(limpiar_valor(f.get(k), "∅") for f in filas)
            if 1 < len(vals) <= 30:
                L.append(f"  · {k}: " + str(dict(vals.most_common(15))))
            elif len(vals) > 30:
                L.append(f"  · {k}: {len(vals)} valores distintos")
        return "\n".join(L)

    # =========================================================================
    # FIN BLOQUE STAFF
    # =========================================================================

    def _medias_plantilla_club(self, nombre_club=None):
        club_objetivo = nombre_club or self.club_dirigido
        if not self.players_cache or not club_objetivo:
            return None, None
        return self._memo(("medias", normalizar_texto(club_objetivo)),
                          lambda: self._calcular_medias_plantilla_club(club_objetivo))

    def _calcular_medias_plantilla_club(self, club_objetivo):
        jugadores_club = [
            p for p in self._idx_club_norm.get(normalizar_texto(club_objetivo), [])
            if p.get("club_uid") not in self.clubs_femeninos_uids
            and limpiar_entero(p.get("team_slot"), 0) == 0
        ]
        if not jugadores_club:
            return None, None

        media_niv = sum(j.get("media_top3", 65) for j in jugadores_club) / len(jugadores_club)
        pot_escalados = []
        for j in jugadores_club:
            pa = j.get("pa", 0)
            if pa and pa > 0:
                pot_escalados.append(max(j.get("media_top3", 65), min(99, round((float(pa) / 200.0) * 100))))
            else:
                pot_escalados.append(float(j.get("media_top3", 65)))
        media_pot = sum(pot_escalados) / len(pot_escalados) if pot_escalados else media_niv
        return round(media_niv, 1), round(media_pot, 1)

    def _evaluar_jugador_propio(self, p, mejor_pos, rol_con, rol_sin, entreno_rec):
        edad = p["edad"]
        pos_texto = p["pos_texto"]
        media = p["media_top3"]
        margen_pot = (p["pa"] - p["ca"]) if (p["ca"] and p["pa"]) else 0
        intocables = set(self.config.get("intocables", []))
        es_intocable = str(p["uid"]) in intocables

        nivel_liga = self.config.get("nivel_liga", "Primera División")
        umbral_titular, umbral_rotacion = _umbrales_categoria(nivel_liga)
        media_niv_club, media_pot_club = self._medias_plantilla_club(self.club_dirigido)

        if edad >= 30 and media < umbral_rotacion and not es_intocable:
            semaforo_color = "#EF4444"
            semaforo_titulo = "🔴 VETERANO EN DECLIVE · BUSCAR SALIDA"
            accion_linea = f"Estatus: Veterano ({edad}a)  |  Valor venta: ~{p['valor_m']}M €"
            consejo = f"Con {edad} años ({pos_texto}) y rendimiento futuro a la baja, su nivel ({media}/100) ya no compensa ficha alta."
        elif es_intocable or (media >= umbral_titular and edad <= 29):
            semaforo_color = "#10B981"
            semaforo_titulo = "🟢 TITULAR CLAVE · RENOVAR / BLINDAR"
            accion_linea = f"Estatus: Titular en tu club ({p['club_name']})  |  Nivel: {media}/100"
            extra_pot = f" Aún tiene +{margen_pot} pts de margen." if margen_pot >= 10 else ""
            consejo = f"Pieza clave ({edad} años · {pos_texto}).{extra_pot} Aprovecha su nivel actual sin hipotecar el futuro si supera los 30."
        elif edad <= 21 and (margen_pot >= 12 or media >= umbral_rotacion - 4):
            semaforo_color = "#3B82F6"
            semaforo_titulo = "🔵 PROMESA DEL CLUB · RENOVAR Y CEDER"
            accion_linea = f"Estatus: Proyecto futuro  |  Potencial margen: +{margen_pot} pts"
            consejo = f"Canterano/Joven con proyección ({edad} años · {pos_texto}). Asegura contrato largo; si no va a jugar +15 partidos, cédelo."
        elif media >= umbral_rotacion:
            semaforo_color = "#F59E0B"
            semaforo_titulo = "🟡 FONDO DE ARMARIO · ROTACIÓN"
            accion_linea = f"Estatus: Rotación útil  |  Nivel: {media}/100"
            aviso_edad = " Vigila su declive por edad." if edad >= 30 else ""
            consejo = f"Cumple como suplente ({edad} años · {pos_texto}).{aviso_edad} Mantén su ficha contenida."
        else:
            semaforo_color = "#EF4444"
            semaforo_titulo = "🔴 TRANSFERIBLE / BUSCAR SALIDA"
            accion_linea = f"Estatus: Prescindible  |  Valor venta: ~{p['valor_m']}M €"
            consejo = f"Con {edad} años ({pos_texto}) presenta nivel ({media}/100) inferior al exigido. Ponlo transferible para liberar masa salarial."

        contrato_fin = p.get("contrato_fin", "--")
        recomp_contractual = evaluar_recomendacion_contractual(
            edad=edad,
            media_top3=media,
            ca=p.get("ca", 0),
            pa=p.get("pa", 0),
            contrato_fin=contrato_fin,
            nivel_liga=nivel_liga,
            anio_partida=self.anio_partida,
            es_intocable=es_intocable,
            media_plantilla=media_niv_club,
            potencial_plantilla=media_pot_club
        )

        return {
            "uid": p["uid"],
            "es_externo": False,
            "fuente": "TU CLUB",
            "nombre": p["nombre"],
            "edad": edad,
            "atributos_crudos": {"db": 36},
            "fifa": p["stats"],
            "mejor_posicion": mejor_pos,
            "mejor_rol": rol_con,
            "rol_sin_posesion": rol_sin,
            "entrenamiento": entreno_rec,
            "semaforo_titulo": semaforo_titulo,
            "semaforo_color": semaforo_color,
            "texto_precio": accion_linea,
            "consejo": consejo,
            "cara_a_cara": "",
            "pie_habil": p.get("pie_habil", "--"),
            "contrato_fin": contrato_fin,
            "condicion": p.get("condicion", "--"),
            "recomp_contractual": recomp_contractual
        }

    def _construir_cara_a_cara(self, p_externo, competidores):
        nombre_ext = p_externo["nombre"]
        if not competidores:
            return f"Cara a cara: Si fichas a {nombre_ext}, cubre una demarcación sin efectivos en tu club."

        principal = competidores[0]
        diff = p_externo["media_top3"] - principal["media_top3"]

        if diff >= 3:
            if principal["edad"] <= 21:
                return f"Cara a cara: Si fichas a {nombre_ext}, desplaza a {principal['nombre']} ({principal['media_top3']}) y convendría cederlo."
            return f"Cara a cara: Si fichas a {nombre_ext}, desplaza a {principal['nombre']} ({principal['media_top3']}) a rotación/venta."
        if diff >= -2:
            if len(competidores) >= 2 and competidores[-1]["edad"] <= 21:
                suplente_joven = competidores[-1]
                return f"Cara a cara: Si fichas a {nombre_ext}, compite con {principal['nombre']} y podría salir cedido {suplente_joven['nombre']}."
            return f"Cara a cara: Si fichas a {nombre_ext}, entra en rotación junto a {principal['nombre']} ({principal['media_top3']})."
        return f"Cara a cara: {nombre_ext} ({p_externo['media_top3']}) quedaría por detrás de {principal['nombre']} ({principal['media_top3']})."

    def _evaluar_fichaje_externo(self, p, mejor_pos, rol_con, rol_sin, entreno_rec):
        edad = p["edad"]
        club = p["club_name"] or "Agente libre"
        pos_texto = p["pos_texto"]
        media_obj = p["media_top3"]
        valor_medio = p["valor_m"]
        margen_pot = (p["pa"] - p["ca"]) if (p["ca"] and p["pa"]) else 0
        estado_val = p["estado_val"]
        no_a_la_venta = ("not_for_sale" in estado_val) or ("not for sale" in estado_val) or ("no a la venta" in estado_val)

        mi_plantilla = self.obtener_plantilla_club(self.club_dirigido, self.config.get("nivel_liga", "Primera División"))
        pos_objetivo = set(p["pos_lista"])
        competidores = [
            j for j in mi_plantilla
            if any(pos in j["posicion"].split("/") for pos in pos_objetivo)
        ]
        competidores.sort(key=lambda x: x["media_top3"], reverse=True)

        if competidores:
            mejor_mio = competidores[0]
            diff = media_obj - mejor_mio["media_top3"]
            comp_txt = f"vs {mejor_mio['nombre']} ({mejor_mio['media_top3']})"
        else:
            diff = 6
            comp_txt = "puesto sin cubrir en tu club"

        if edad <= 21:
            precio_max = round(valor_medio * 1.35, 1)
        elif edad <= 28:
            precio_max = round(valor_medio * 1.15, 1)
        else:
            precio_max = round(valor_medio * 0.85, 1)

        if no_a_la_venta:
            semaforo_color = "#EF4444"
            semaforo_titulo = "🔒 NO VIABLE · INTRANSFERIBLE"
            texto_precio = f"Club: {club} ({comp_txt})"
            consejo = f"{club} declara no transferible a {p['nombre']} ({edad} años · {pos_texto}). Descarta salvo que fuerce su salida."
        elif diff >= 3:
            semaforo_color = "#10B981"
            semaforo_titulo = "🟢 VIABLE · MEJORA A TU TITULAR"
            texto_precio = f"Tope oferta: {precio_max}M €  |  Nivel: {media_obj} ({comp_txt})"
            extra_pot = f" Además tiene +{margen_pot} pts de proyección." if margen_pot >= 12 else ""
            consejo = f"Fichaje recomendado ({edad} años · {club}). Mejora lo que tienes en {pos_texto}.{extra_pot} Negocia hasta {precio_max}M €."
        elif diff >= -2 or (edad <= 21 and margen_pot >= 14):
            semaforo_color = "#3B82F6"
            semaforo_titulo = "🔵 VIABLE · ROTACIÓN / FUTURO"
            texto_precio = f"Tope oferta: {precio_max}M €  |  Nivel: {media_obj} ({comp_txt})"
            consejo = f"Nivel similar a tu plantilla ({edad} años · {club}). Viable solo como recambio o apuesta joven si no supera {precio_max}M €."
        else:
            semaforo_color = "#F59E0B"
            semaforo_titulo = "🟠 NO VIABLE · PEOR QUE TU PLANTILLA"
            texto_precio = f"Valor: ~{valor_medio}M €  |  Nivel: {media_obj} ({comp_txt})"
            consejo = f"No mejora lo que ya tienes en {pos_texto} ({edad} años · {club}). Guarda el presupuesto para puestos prioritarios."

        return {
            "uid": p["uid"],
            "es_externo": True,
            "fuente": "OJEO .FM",
            "nombre": p["nombre"],
            "edad": edad,
            "atributos_crudos": {"db": 36},
            "fifa": p["stats"],
            "mejor_posicion": mejor_pos,
            "mejor_rol": rol_con,
            "rol_sin_posesion": rol_sin,
            "entrenamiento": entreno_rec,
            "semaforo_titulo": semaforo_titulo,
            "semaforo_color": semaforo_color,
            "texto_precio": texto_precio,
            "consejo": consejo,
            "cara_a_cara": self._construir_cara_a_cara(p, competidores),
            "pie_habil": p.get("pie_habil", "--"),
            "contrato_fin": p.get("contrato_fin", "--"),
            "condicion": p.get("condicion", "--"),
            "recomp_contractual": None
        }

    def _construir_ficha_jugador(self, p):
        attrs_fm = p.get("attrs_fm", {})
        mejor_pos, rol_con, rol_sin, entreno_rec = recomendar_rol_y_entrenamiento(p["pos_lista"], attrs_fm)
        if len(p["pos_lista"]) > 1:
            mejor_pos_display = f"{mejor_pos} (Alt: {p['pos_lista'][1]})"
        else:
            mejor_pos_display = mejor_pos

        es_mi_club = (
            self.club_dirigido
            and normalizar_texto(p["club_name"]) == normalizar_texto(self.club_dirigido)
        )
        uids_vinculados = self._uids_clubs_vinculados(self.club_dirigido)
        es_cantera_propia, grupo_cantera = self._es_jugador_cantera_o_filial(
            p, self.club_dirigido, uids_vinculados
        )

        if es_mi_club:
            ficha = self._evaluar_jugador_propio(p, mejor_pos_display, rol_con, rol_sin, entreno_rec)
        elif es_cantera_propia:
            ficha = self._evaluar_jugador_propio(p, mejor_pos_display, rol_con, rol_sin, entreno_rec)
            etiqueta_g = "FILIAL / B" if grupo_cantera == "filial" else "JUVENILES"
            ficha["fuente"] = f"CANTERA · {etiqueta_g}"
            ficha["semaforo_color"] = "#38BDF8" if grupo_cantera == "filial" else "#A855F7"
            ficha["semaforo_titulo"] = f"{'🔵' if grupo_cantera == 'filial' else '🟣'} {etiqueta_g} · {p['club_name'] or self.club_dirigido}"
        else:
            ficha = self._evaluar_fichaje_externo(p, mejor_pos_display, rol_con, rol_sin, entreno_rec)

        ficha["full_name"] = p.get("full_name") or p["nombre"]
        return ficha

    def obtener_ficha_por_uid(self, uid_jugador):
        if not self.players_cache:
            return None
        p = self._idx_por_uid.get(str(uid_jugador))
        return self._construir_ficha_jugador(p) if p is not None else None

    def _candidatos_nombre_aproximado(self, buscado):
        """Segunda pasada para erratas del OCR (p. ej. «Haaiand»): mismo inicio, longitud parecida, similitud alta."""
        from difflib import SequenceMatcher
        out = []
        inicial = buscado[:1]
        for nombres_p, p in self._idx_nombres:
            for n in nombres_p:
                if n[:1] != inicial or abs(len(n) - len(buscado)) > 2:
                    continue
                if SequenceMatcher(None, n, buscado).ratio() >= 0.86:
                    out.append((60, p))
                    break
        return out

    def buscar_jugador_por_nombre(self, nombre_ocr, edad_ocr=None, contrato_ocr=None):
        """Identifica al jugador de la pantalla combinando nombre, edad y año de fin de contrato.

        Antes bastaba con que el texto leído estuviera contenido en algún nombre («Isak» devolvía a Isak Hien
        o a Gustav Isaksen). Ahora se puntúa la calidad del nombre por palabras completas, la edad tiene que
        cuadrar cuando el nombre es parcial y, si no hay un candidato fiable, devuelve None para que el
        escaneo use el análisis OCR en lugar de enseñar a otro jugador.
        """
        if not self.players_cache or not nombre_ocr:
            return None

        self.cargar_datos(forzar=False)
        buscado = _plegar_nombre(nombre_ocr)
        if len(buscado) < 3:
            return None
        palabras = buscado.split()
        edad_ocr = edad_ocr if isinstance(edad_ocr, int) and 14 <= edad_ocr <= 60 else None
        contrato_ocr = str(contrato_ocr) if contrato_ocr and str(contrato_ocr) != "--" else None

        encontrados = []
        for nombres_p, p in self._idx_nombres:
            s = _puntuar_nombre_jugador(buscado, palabras, nombres_p)
            if s:
                encontrados.append((s, p))
        if not encontrados:
            encontrados = self._candidatos_nombre_aproximado(buscado)
        if not encontrados:
            return None

        evaluados = []
        for s, p in encontrados:
            diff_edad = abs(int(p.get("edad") or 0) - edad_ocr) if edad_ocr else None
            cf = str(p.get("contrato_fin") or "--")
            contrato_ok = (cf == contrato_ocr) if (contrato_ocr and cf != "--") else None

            total = float(s)
            if diff_edad is not None:
                total += 30 if diff_edad == 0 else (15 if diff_edad == 1 else -40)
            if contrato_ok is not None:
                total += 15 if contrato_ok else -10
            total += min(int(p.get("ca") or 0), 200) / 1000.0

            if s == 100:
                valido = True                      # nombre exacto: se acepta, avisando si la edad no cuadra
            elif s >= 75:
                valido = diff_edad is None or diff_edad <= 1
            else:                                  # apellido suelto o nombre aproximado: hace falta otra prueba
                valido = (diff_edad is not None and diff_edad <= 1) or contrato_ok is True
            evaluados.append((total, s, p, diff_edad, contrato_ok, valido))

        validos = [e for e in evaluados if e[5]]
        if not validos and edad_ocr is None and contrato_ocr is None and len(evaluados) == 1 and evaluados[0][1] >= 50:
            validos = evaluados                    # único candidato posible y sin más datos en pantalla
        if not validos:
            return None

        validos.sort(key=lambda e: -e[0])
        total, s, p, diff_edad, contrato_ok, _ = validos[0]
        empatados = [e for e in validos if total - e[0] < 10]
        n_amb = len(empatados)
        if n_amb > 1 and s < 75:
            return None          # solo un fragmento del nombre y varios jugadores encajan: mejor no adivinar

        una_palabra = len(palabras) == 1
        etiqueta = "Solo apellido/apodo" if una_palabra else {
            100: "Nombre exacto", 80: "Nombre completo", 75: "Nombre con ruido", 60: "Nombre aproximado",
        }.get(s, "Nombre")
        partes = [etiqueta]
        if diff_edad is not None:
            partes.append("edad ✓" if diff_edad == 0 else ("edad ±1" if diff_edad == 1
                          else f"edad ✗ (BD: {p.get('edad')})"))
        if contrato_ok is True:
            partes.append("contrato ✓")
        elif contrato_ok is False:
            partes.append("contrato ✗")
        if n_amb > 1:
            partes.append(f"{n_amb} jugadores encajan: se muestra el de mayor nivel")

        if (diff_edad is not None and diff_edad >= 2) or n_amb > 1 or (diff_edad is None and s < 75):
            nivel = "baja"
        elif s >= 75 and not una_palabra and diff_edad == 0 and contrato_ok is not False:
            nivel = "alta"
        else:
            nivel = "media"

        ficha = self._construir_ficha_jugador(p)
        ficha["coincidencia_nivel"] = nivel
        ficha["coincidencia_txt"] = " · ".join(partes)
        return ficha

    def _es_jugador_externo_valido(self, p, club_ref_norm=None, uids_vinculados=None):
        if p.get("club_uid") in self.clubs_femeninos_uids or str(p.get("club_uid")) in self.clubs_femeninos_uids:
            return False
        ref_norm = club_ref_norm if club_ref_norm is not None else normalizar_texto(self.club_dirigido)
        if ref_norm and normalizar_texto(p.get("club_name", "")) == ref_norm:
            return False
        vinculados = uids_vinculados if uids_vinculados is not None else self._uids_clubs_vinculados(self.club_dirigido)
        pertenece_cantera, _ = self._es_jugador_cantera_o_filial(p, self.club_dirigido, vinculados)
        if pertenece_cantera:
            return False
        pos_principal = p.get("pos_principal", "JUG")
        return pos_principal != "JUG"

    def _resumen_candidato_ojeo(self, p, mi_plantilla, memo=None):
        clave_memo = tuple(p["pos_lista"])
        if memo is not None and clave_memo in memo:
            competidores = memo[clave_memo]
        else:
            competidores = [
                j for j in mi_plantilla
                if any(pos in j["posicion"].split("/") for pos in p["pos_lista"])
            ]
            competidores.sort(key=lambda x: x["media_top3"], reverse=True)
            if memo is not None:
                memo[clave_memo] = competidores
        margen_pot = (p["pa"] - p["ca"]) if (p["ca"] and p["pa"]) else 0
        no_a_la_venta = ("not_for_sale" in p["estado_val"]) or ("not for sale" in p["estado_val"]) or ("no a la venta" in p["estado_val"])

        if competidores:
            mejor_mio = competidores[0]
            diff = p["media_top3"] - mejor_mio["media_top3"]
            comp_txt = f"vs {mejor_mio['nombre']} ({mejor_mio['media_top3']})"
        else:
            diff = 6
            comp_txt = "Puesto libre"

        if no_a_la_venta:
            estado_txt = "🔒 INTRANSFERIBLE"
            estado_color = "#EF4444"
            categoria = "no_viable"
        elif diff >= 3:
            estado_txt = "🟢 MEJORA TITULAR"
            estado_color = "#10B981"
            categoria = "titular"
        elif diff >= -2 or (p["edad"] <= 21 and margen_pot >= 14):
            estado_txt = "🔵 ROTACIÓN / FUTURO"
            estado_color = "#3B82F6"
            categoria = "rotacion"
        else:
            estado_txt = "🟠 NO MEJORA"
            estado_color = "#F59E0B"
            categoria = "no_viable"

        club_txt = p["club_name"] or "Agente libre"
        contrato_txt = str(p.get("contrato_fin", "--")).strip()
        m_anio = re.search(r"\b(20\d{2})\b", contrato_txt)
        anio_contrato = int(m_anio.group(1)) if m_anio else None

        if self.anio_partida is not None:
            es_chollo = (not p["club_name"]) or (anio_contrato == int(self.anio_partida))
        else:
            es_chollo = (not p["club_name"]) or (anio_contrato is not None and anio_contrato <= 2026)

        top3 = sorted(p["stats"].items(), key=lambda x: x[1], reverse=True)[:3]

        return {
            "uid": p["uid"],
            "nombre": p["nombre"],
            "full_name": p.get("full_name") or p["nombre"],
            "edad": p["edad"],
            "club": club_txt,
            "posicion": p["pos_texto"],
            "pos_principal": p["pos_principal"],
            "media_top3": p["media_top3"],
            "valor_m": p["valor_m"],
            "contrato_fin": contrato_txt,
            "es_chollo": es_chollo,
            "top3": top3,
            "comp_txt": comp_txt,
            "estado_txt": estado_txt,
            "estado_color": estado_color,
            "categoria": categoria
        }

    def _lista_externos(self):
        club_ref_norm = normalizar_texto(self.club_dirigido)

        def construir():
            uids = self._uids_clubs_vinculados(self.club_dirigido)
            return [p for p in self.players_cache if self._es_jugador_externo_valido(p, club_ref_norm, uids)]

        return self._memo(("externos", club_ref_norm), construir)

    def _es_chollo(self, p):
        contrato_txt = str(p.get("contrato_fin", "--")).strip()
        m_anio = re.search(r"\b(20\d{2})\b", contrato_txt)
        anio_contrato = int(m_anio.group(1)) if m_anio else None
        if self.anio_partida is not None:
            return (not p["club_name"]) or (anio_contrato == int(self.anio_partida))
        return (not p["club_name"]) or (anio_contrato is not None and anio_contrato <= 2026)

    def buscar_candidatos_ojeo(self, texto_busqueda="", solo_chollos=False, posicion_filtro=None):
        if not self.players_cache:
            return []

        self.cargar_datos(forzar=False)
        consulta = normalizar_texto(texto_busqueda)
        if not consulta and not solo_chollos and not posicion_filtro:
            return []

        mi_plantilla = self.obtener_plantilla_club(
            self.club_dirigido,
            self.config.get("nivel_liga", "Primera División")
        )
        blobs = self._idx_blob
        memo_competidores = {}

        resultados = []
        for p in self._lista_externos():
            if posicion_filtro and posicion_filtro not in p["pos_lista"]:
                continue

            if consulta and consulta not in blobs.get(id(p), ""):
                continue

            if solo_chollos and not self._es_chollo(p):
                continue

            res = self._resumen_candidato_ojeo(p, mi_plantilla, memo_competidores)
            if solo_chollos and res["categoria"] == "no_viable":
                continue

            resultados.append(res)

        orden_cat = {"titular": 0, "rotacion": 1, "no_viable": 2}
        resultados.sort(key=lambda x: (orden_cat.get(x["categoria"], 9), -x["media_top3"], x["nombre"]))
        return resultados[:80]

    def generar_recomendaciones_focos(self):
        nivel_liga = self.config.get("nivel_liga", "Primera División")
        umbral_titular, _ = _umbrales_categoria(nivel_liga)
        mi_plantilla = self.obtener_plantilla_club(self.club_dirigido, nivel_liga)

        posiciones_relevantes = ["POR", "DFC", "LI", "LD", "MCD", "MC", "MCO", "EI", "ED", "DC"]
        focos = []

        for pos in posiciones_relevantes:
            en_puesto = [j for j in mi_plantilla if pos in j["posicion"].split("/")]
            en_puesto.sort(key=lambda x: x["media_top3"], reverse=True)

            motivo = ""
            if not en_puesto:
                motivo = "Sin efectivos en el puesto"
            elif en_puesto[0]["media_top3"] < umbral_titular:
                motivo = f"Mejor nivel ({en_puesto[0]['media_top3']}) bajo umbral ({umbral_titular})"
            elif len(en_puesto) == 1 and en_puesto[0]["edad"] >= 30:
                motivo = f"Único efectivo veterano ({en_puesto[0]['edad']} años)"

            if motivo:
                grupo = _grupo_posicional_fm(pos)
                rol_base = ROLES_FM26_POR_POSICION.get(grupo, ROLES_FM26_POR_POSICION["DC"])[0]
                attrs_clave = rol_base["attrs"][:3]
                min_attr = 14 if nivel_liga == "Primera División" else (12 if nivel_liga == "Segunda División" else 10)
                filtros_txt = " · ".join(f"{a.capitalize()} ≥ {min_attr}" for a in attrs_clave)
                edad_max = 24 if "veterano" in motivo.lower() or "bajo umbral" in motivo.lower() else 26

                focos.append({
                    "id": f"{pos}|Rol: {rol_base['nombre']}",
                    "pos": pos,
                    "titulo": f"Foco: {NOMBRE_POSICION_FOCO.get(pos, pos)} | Edad máx: {edad_max}",
                    "rol": f"Rol: {rol_base['nombre']}",
                    "filtros": f"Filtrar: {filtros_txt}",
                    "motivo": motivo
                })

        base_focos = focos[:3]
        ids_existentes = {(f.get("id") or f"{f.get('pos')}|{f.get('rol')}") for f in base_focos}
        for extra in self.obtener_guias_foco_extra():
            eid = extra.get("id") or f"{extra.get('pos')}|{extra.get('rol')}"
            if eid not in ids_existentes:
                base_focos.append(extra)
                ids_existentes.add(eid)

        return base_focos

    def _extraer_anio_contrato_num(self, contrato_str):
        if not contrato_str or contrato_str == "--":
            return None
        m = re.search(r"\b(20\d{2})\b", str(contrato_str))
        return int(m.group(1)) if m else None

    def obtener_radiografia_planificador(self):
        nivel_liga = self.config.get("nivel_liga", "Primera División")
        umbral_titular, umbral_rotacion = _umbrales_categoria(nivel_liga)
        mi_plantilla = self.obtener_plantilla_club(self.club_dirigido, nivel_liga)
        focos_creados_ids = {
            (f.get("id") or f"{f.get('pos')}|{f.get('rol')}")
            for f in self.obtener_focos_creados()
        }

        mapa_meta = {
            str(p["uid"]): p
            for p in (self._idx_club_norm.get(normalizar_texto(self.club_dirigido), []) if self.club_dirigido else [])
        }

        anio_ref = int(self.anio_partida) if self.anio_partida else 2026
        posiciones = ["POR", "DFC", "LI", "LD", "MCD", "MC", "MCO", "EI", "ED", "DC"]
        radiografia = []

        for pos in posiciones:
            en_puesto = [j for j in mi_plantilla if pos in j["posicion"].split("/")]
            en_puesto.sort(key=lambda x: (-x["media_top3"], x["edad"], x["nombre"]))

            lider = en_puesto[0] if en_puesto else None
            motivo_carencia = ""
            severidad = "ok"
            color = "#10B981"
            estado_txt = "🟢 CUBIERTO"

            if not en_puesto:
                motivo_carencia = "Sin efectivos en el puesto"
                severidad = "critica"
                color = "#EF4444"
                estado_txt = "🔴 SIN EFECTIVOS"
            elif lider["media_top3"] < umbral_titular:
                motivo_carencia = f"Mejor nivel ({lider['media_top3']}) bajo umbral ({umbral_titular})"
                severidad = "alta"
                color = "#F59E0B"
                estado_txt = "🟡 REFUERZO TITULAR"
            elif len(en_puesto) == 1 and lider["edad"] >= 30:
                motivo_carencia = f"Único efectivo veterano ({lider['edad']} años)"
                severidad = "media"
                color = "#38BDF8"
                estado_txt = "🔵 RELEVO PRONTO"
            elif lider["media_top3"] < umbral_rotacion:
                estado_txt = "🟡 NIVEL JUSTO"
                color = "#F59E0B"

            jovenes_cesion = []
            for j in en_puesto:
                es_lider = (lider is not None and str(j["uid"]) == str(lider["uid"]))
                es_joven_cesible = (
                    (j["edad"] <= 20 and not es_lider)
                    or (j["edad"] <= 21 and not es_lider and j["media_top3"] < umbral_titular)
                    or ("CEDER" in j.get("estado_txt", ""))
                )
                if es_joven_cesible:
                    jovenes_cesion.append(f"{j['nombre']} ({j['edad']}a)")

            edad_media_puesto = (
                round(sum(j["edad"] for j in en_puesto) / len(en_puesto), 1)
                if en_puesto else 0.0
            )
            puesto_envejecido = bool(
                en_puesto and (
                    (lider["edad"] >= 30 and not any(j["edad"] <= 23 for j in en_puesto[1:]))
                    or edad_media_puesto >= 29.0
                )
            )

            notas_generacion = []
            if jovenes_cesion:
                notas_generacion.append(f"Cesión: {', '.join(jovenes_cesion[:2])}")
            if puesto_envejecido:
                if lider and lider["edad"] >= 30:
                    notas_generacion.append(f"Relevo: {lider['nombre']} ({lider['edad']}a)")
                else:
                    notas_generacion.append(f"Media edad: {edad_media_puesto}a")
            nota_generacion = " · ".join(notas_generacion)

            baja_forma = []
            contratos_pronto = []
            for j in en_puesto:
                cond = j.get("condicion", 100)
                if isinstance(cond, (int, float)) and cond < 80:
                    baja_forma.append(f"{j['nombre']} ({int(cond)}%)")

                meta = mapa_meta.get(str(j["uid"]), {})
                anio_fin = self._extraer_anio_contrato_num(meta.get("contrato_fin", "--"))
                if anio_fin is not None and anio_fin <= anio_ref + 1:
                    etiqueta_fin = "acaba ya" if anio_fin <= anio_ref else f"fin {anio_fin}"
                    contratos_pronto.append(f"{j['nombre']} ({etiqueta_fin})")

            notas_estado = []
            if baja_forma:
                notas_estado.append(f"Forma: {', '.join(baja_forma[:2])}")
            if contratos_pronto:
                notas_estado.append(f"Contrato: {', '.join(contratos_pronto[:2])}")
            nota_estado = " · ".join(notas_estado)

            grupo = _grupo_posicional_fm(pos)
            rol_base = ROLES_FM26_POR_POSICION.get(grupo, ROLES_FM26_POR_POSICION["DC"])[0]
            attrs_clave = rol_base["attrs"][:3]
            min_attr = 14 if nivel_liga == "Primera División" else (12 if nivel_liga == "Segunda División" else 10)
            filtros_txt = " · ".join(f"{a.capitalize()} ≥ {min_attr}" for a in attrs_clave)
            edad_max = 24 if ("veterano" in motivo_carencia.lower() or "bajo umbral" in motivo_carencia.lower()) else 26

            clave_foco = f"{pos}|Rol: {rol_base['nombre']}"
            foco_pos = {
                "id": clave_foco,
                "pos": pos,
                "titulo": f"Foco: {NOMBRE_POSICION_FOCO.get(pos, pos)} | Edad máx: {edad_max}",
                "rol": f"Rol: {rol_base['nombre']}",
                "filtros": f"Filtrar: {filtros_txt}",
                "motivo": motivo_carencia or f"Ampliar fondo en {NOMBRE_POSICION_FOCO.get(pos, pos)}"
            }
            foco_ya_creado = clave_foco in focos_creados_ids

            jugadores_puesto = [
                {
                    "uid": j["uid"],
                    "nombre": j["nombre"],
                    "edad": j["edad"],
                    "media_top3": j["media_top3"],
                    "condicion": j["condicion"],
                    "estado_txt": j["estado_txt"],
                    "estado_color": j["estado_color"]
                }
                for j in en_puesto
            ]

            radiografia.append({
                "pos": pos,
                "nombre_pos": NOMBRE_POSICION_FOCO.get(pos, pos),
                "total": len(en_puesto),
                "lider_nombre": lider["nombre"] if lider else "Nadie",
                "lider_edad": lider["edad"] if lider else None,
                "lider_media": lider["media_top3"] if lider else None,
                "estado_txt": estado_txt,
                "color": color,
                "severidad": severidad,
                "motivo": motivo_carencia,
                "tiene_cesion_relevo": bool(notas_generacion),
                "nota_generacion": nota_generacion,
                "tiene_alerta_estado": bool(notas_estado),
                "nota_estado": nota_estado,
                "jugadores_puesto": jugadores_puesto,
                "foco": foco_pos,
                "foco_ya_creado": foco_ya_creado
            })

        orden_sev = {"critica": 0, "alta": 1, "media": 2, "ok": 3}
        radiografia.sort(key=lambda x: (orden_sev.get(x["severidad"], 9), posiciones.index(x["pos"])))
        return radiografia

    def analizar_rival(self, nombre_rival):
        if not nombre_rival or not self.players_cache:
            return None

        rival_norm = normalizar_texto(nombre_rival)
        jugadores_riv = [
            p for p in self._idx_club_norm.get(rival_norm, [])
            if p.get("club_uid") not in self.clubs_femeninos_uids
            and limpiar_entero(p.get("team_slot"), 0) == 0
        ]
        if not jugadores_riv:
            return None

        jugadores_riv.sort(key=lambda x: (-x.get("media_top3", 0), -x.get("ca", 0)))
        bloque_titular = jugadores_riv[:11] if len(jugadores_riv) >= 11 else jugadores_riv

        nivel_riv = round(sum(j.get("media_top3", 60) for j in bloque_titular) / max(1, len(bloque_titular)))
        edad_media_riv = round(sum(j.get("edad", 25) for j in bloque_titular) / max(1, len(bloque_titular)), 1)

        def avg_attr(lista, attr_name):
            if not lista:
                return 10.0
            return sum(j.get("attrs_fm", {}).get(attr_name, 10.0) for j in lista) / len(lista)

        pases_riv = avg_attr(bloque_titular, "pases")
        vision_riv = avg_attr(bloque_titular, "vision")
        ritmo_riv = (avg_attr(bloque_titular, "aceleracion") + avg_attr(bloque_titular, "velocidad")) / 2
        presion_riv = (avg_attr(bloque_titular, "sacrificio") + avg_attr(bloque_titular, "agresividad") + avg_attr(bloque_titular, "resistencia")) / 3
        aereo_riv = (avg_attr(bloque_titular, "cabeceo") + avg_attr(bloque_titular, "alcance de salto")) / 2

        if pases_riv >= 13.5 and vision_riv >= 13.0:
            perfil_estilo = "Asociativo y de posesión"
        elif ritmo_riv >= 13.8 and presion_riv >= 13.2:
            perfil_estilo = "Vertical, intenso y de transiciones"
        elif presion_riv >= 13.5:
            perfil_estilo = "Presionante y agresivo sin balón"
        else:
            perfil_estilo = "Equilibrado / bloque medio"

        if edad_media_riv >= 29.0:
            matiz_edad = "Bloque veterano (vigila el tramo final)"
        elif edad_media_riv <= 23.5:
            matiz_edad = "Bloque joven y dinámico"
        else:
            matiz_edad = "Edad media equilibrada"

        amenazas = []
        grietas = []

        banda_riv = [j for j in bloque_titular if any(pos in j.get("pos_lista", []) for pos in ("LI", "LD", "CAI", "CAD", "EI", "ED", "MI", "MD"))]
        if (banda_riv and avg_attr(banda_riv, "centros") >= 13.0) or avg_attr(banda_riv, "regate") >= 13.5:
            amenazas.append("Desborde y peligro por banda")
        if aereo_riv >= 13.5:
            amenazas.append("Potente en juego aéreo y balón parado")
        if presion_riv >= 13.5:
            amenazas.append("Alta intensidad para robar arriba")
        if not amenazas:
            amenazas.append("Competitivo en duelos de ritmo medio")

        centrales_riv = [j for j in bloque_titular if "DFC" in j.get("pos_lista", [])]
        laterales_riv = [j for j in bloque_titular if any(pos in j.get("pos_lista", []) for pos in ("LI", "LD", "CAI", "CAD"))]

        if centrales_riv and avg_attr(centrales_riv, "velocidad") < 12.0:
            grietas.append("Centrales con poca velocidad a la espalda")
        if laterales_riv and avg_attr(laterales_riv, "entradas") < 12.0:
            grietas.append("Laterales vulnerables en el uno contra uno defensivo")
        if edad_media_riv >= 29.0 and avg_attr(bloque_titular, "resistencia") < 12.5:
            grietas.append("Posible caída física en los últimos 25 minutos")
        if not grietas:
            grietas.append("Espacios al cambiar de orientación rápida")

        jugadores_campo_riv = [
            j for j in jugadores_riv
            if j.get("pos_principal") != "POR" and "POR" not in j.get("pos_lista", [])[:1]
        ] or [j for j in jugadores_riv if j.get("pos_principal") != "POR"]

        jugadores_vigilar = []
        for j in jugadores_campo_riv[:3]:
            mejor_pos, rol_con, _, _ = recomendar_rol_y_entrenamiento(j.get("pos_lista", []), j.get("attrs_fm", {}))
            a = j.get("attrs_fm", {})
            rasgo_clave = max(
                [
                    ("Remate", a.get("remate", 10)),
                    ("Visión/Pase", (a.get("vision", 10) + a.get("pases", 10)) / 2),
                    ("Velocidad", (a.get("velocidad", 10) + a.get("aceleracion", 10)) / 2),
                    ("Regate", a.get("regate", 10))
                ],
                key=lambda x: x[1]
            )[0]
            jugadores_vigilar.append({
                "uid": j["uid"],
                "nombre": j["nombre"],
                "edad": j["edad"],
                "posicion": j["pos_texto"],
                "rol": rol_con,
                "media_top3": j["media_top3"],
                "rasgo_clave": rasgo_clave
            })

        if "Vertical" in perfil_estilo or ritmo_riv >= 13.8:
            bloque_con_balon = "Bloque medio-alto · Ritmo controlado y pases seguros para no regalar contras"
        elif "Asociativo" in perfil_estilo:
            bloque_con_balon = "Ritmo alto · Buscar verticalidad y transiciones rápidas al robar"
        else:
            bloque_con_balon = "Ritmo medio-alto · Alternar juego interior y amplitud"

        if "Presionante" in perfil_estilo or presion_riv >= 13.5:
            instruccion_sin_balon = "Salida limpia desde atrás · Evitar rifar el balón en zonas comprometidas"
        elif "Asociativo" in perfil_estilo:
            instruccion_sin_balon = "Bloque medio · Cerrar líneas de pase interiores y no desordenarse"
        else:
            instruccion_sin_balon = "Presión coordinada en campo rival · Mantener líneas juntas"

        estrella = jugadores_vigilar[0] if jugadores_vigilar else None
        if estrella:
            marcaje_puntual = f"Vigilar de cerca a {estrella['nombre']} ({estrella['posicion']}) y limitar su {estrella['rasgo_clave'].lower()}"
        else:
            marcaje_puntual = "Vigilar apoyos frontales del mediapunta/delantero"

        if "Centrales con poca velocidad" in grietas[0]:
            foco_ataque = "Atacar el espacio a la espalda de los centrales con desmarques al hueco"
        elif "Laterales vulnerables" in grietas[0]:
            foco_ataque = "Cargar el juego por banda y provocar duelos de uno contra uno"
        else:
            foco_ataque = "Cambios de orientación rápidos para mover su bloque"

        mi_plantilla = self.obtener_plantilla_club(self.club_dirigido, self.config.get("nivel_liga", "Primera División"))
        mi_media = round(sum(j.get("media_top3", 65) for j in mi_plantilla) / max(1, len(mi_plantilla))) if mi_plantilla else nivel_riv
        diff_nivel = mi_media - nivel_riv

        if diff_nivel >= 4:
            duelo_general = f"Ventaja de nivel en tu plantilla ({mi_media} vs {nivel_riv}): impón tu plan desde el inicio."
        elif diff_nivel <= -4:
            duelo_general = f"Partido exigente ({mi_media} vs {nivel_riv}): prioriza orden defensivo y balón parado."
        else:
            duelo_general = f"Igualdad de nivel ({mi_media} vs {nivel_riv}): los detalles tácticos y el físico marcarán el partido."

        alertas_plantilla = []
        cansados = [j for j in mi_plantilla if isinstance(j.get("condicion"), (int, float)) and j.get("condicion") < 80]
        if cansados:
            nombres_cansados = ", ".join(f"{j['nombre']} ({int(j['condicion'])}%)" for j in cansados[:3])
            alertas_plantilla.append(f"Baja condición física: {nombres_cansados}. Considera darles descanso o banquillo.")
        if not alertas_plantilla:
            alertas_plantilla.append("Plantilla en buena forma física general para afrontar el partido.")

        notas_recomendadas = []
        if estrella:
            notas_recomendadas.append(
                f"Clave rival: {estrella['nombre']} ({estrella['posicion']}, {estrella['edad']}a) destaca en {estrella['rasgo_clave'].lower()}; no le dejes pensar."
            )
        if grietas:
            notas_recomendadas.append(f"Explotar grieta: {grietas[0]}.")
        if edad_media_riv >= 29.0:
            notas_recomendadas.append(
                f"Factor edad: su bloque promedia {edad_media_riv} años; mete ritmo y cambios frescos a partir del minuto 60."
            )
        elif aereo_riv >= 13.5:
            notas_recomendadas.append("Balón parado: tienen buen juego aéreo; ajusta marcas al primer palo y despejes largos.")

        return {
            "rival": nombre_rival,
            "apartado_1": {
                "nivel_estimado": nivel_riv,
                "edad_media": edad_media_riv,
                "estilo": perfil_estilo,
                "matiz_edad": matiz_edad,
                "amenazas": amenazas,
                "grietas": grietas,
                "jugadores_vigilar": jugadores_vigilar
            },
            "apartado_2": {
                "con_balon": bloque_con_balon,
                "sin_balon": instruccion_sin_balon,
                "foco_ataque": foco_ataque,
                "marcaje_puntual": marcaje_puntual
            },
            "apartado_3": {
                "duelo_general": duelo_general,
                "alertas": alertas_plantilla
            },
            "notas_recomendadas": notas_recomendadas,
            "notas_propias": self.obtener_notas_rival(nombre_rival)
        }

    def obtener_plantilla_club(self, nombre_club=None, nivel_liga="Primera División"):
        club_objetivo = nombre_club or self.club_dirigido
        if not self.players_cache or not club_objetivo:
            return []
        self.cargar_datos(forzar=False)
        res = self._memo(("plantilla", club_objetivo, nivel_liga),
                         lambda: self._calcular_plantilla_club(club_objetivo, nivel_liga))
        return list(res)

    def _calcular_plantilla_club(self, club_objetivo, nivel_liga="Primera División"):
        intocables = set(self.config.get("intocables", []))
        umbral_titular, umbral_rotacion = _umbrales_categoria(nivel_liga)
        media_niv_club, media_pot_club = self._medias_plantilla_club(club_objetivo)

        candidatos_club = [
            p for p in self._idx_club_exacto.get(club_objetivo, [])
            if p["club_uid"] not in self.clubs_femeninos_uids
        ]

        uids_presentes = {}
        for p in candidatos_club:
            cuid = p["club_uid"]
            if cuid is not None:
                uids_presentes.setdefault(cuid, []).append(p["ca"])

        uid_masculino_principal = min(uids_presentes.keys()) if uids_presentes else None

        plantilla = []
        for p in candidatos_club:
            if uid_masculino_principal is not None and p["club_uid"] != uid_masculino_principal:
                continue

            if limpiar_entero(p.get("team_slot"), 0) != 0:
                continue

            stats = p["stats"]
            top3 = sorted(stats.items(), key=lambda x: x[1], reverse=True)[:3]
            media_top3 = round(sum(v for _, v in top3) / 3)
            es_intocable = str(p["uid"]) in intocables

            if es_intocable:
                estado_txt = "⭐ INTOCABLE"
                estado_color = "#A855F7"
            elif media_top3 >= umbral_titular:
                estado_txt = "🟢 TITULAR"
                estado_color = "#10B981"
            elif media_top3 >= umbral_rotacion:
                if p["edad"] <= 21:
                    estado_txt = "🔵 PROMESA (CEDER)"
                    estado_color = "#3B82F6"
                else:
                    estado_txt = "🟡 ROTACIÓN"
                    estado_color = "#F59E0B"
            else:
                if p["edad"] <= 20:
                    estado_txt = "🔵 CANTERANO (CEDER)"
                    estado_color = "#3B82F6"
                else:
                    estado_txt = "🔴 TRANSFERIBLE"
                    estado_color = "#EF4444"

            contrato_fin = str(p.get("contrato_fin", "--")).strip() or "--"
            recomp = evaluar_recomendacion_contractual(
                edad=p["edad"],
                media_top3=media_top3,
                ca=p.get("ca", 0),
                pa=p.get("pa", 0),
                contrato_fin=contrato_fin,
                nivel_liga=nivel_liga,
                anio_partida=self.anio_partida,
                es_intocable=es_intocable,
                media_plantilla=media_niv_club,
                potencial_plantilla=media_pot_club
            )

            plantilla.append({
                "uid": p["uid"],
                "nombre": p["nombre"],
                "full_name": p.get("full_name") or p["nombre"],
                "edad": p["edad"],
                "posicion": p["pos_texto"],
                "orden_campo": ORDEN_POSICION_FIFA.get(p["pos_principal"], 99),
                "top3": top3,
                "media_top3": media_top3,
                "condicion": p["condicion"],
                "contrato_fin": contrato_fin,
                "intocable": es_intocable,
                "estado_txt": estado_txt,
                "estado_color": estado_color,
                "recomp_contractual": recomp
            })

        plantilla.sort(key=lambda x: (x["orden_campo"], -x["media_top3"]))
        return plantilla