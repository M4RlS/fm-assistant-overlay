import ctypes
import faulthandler
import os
import re
import sys
import io
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8") if os.name != "nt" else io.StringIO()
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8") if os.name != "nt" else io.StringIO()
import time
import traceback
from ctypes import wintypes
from pathlib import Path



def _preparar_carpeta_de_datos():
    """Como .exe, la configuración, la caché de la partida y los informes viven en
    %LOCALAPPDATA%\\FM_Tactical_Copilot (así sobreviven a regenerar el programa y no dependen de desde dónde se abra).
    Desde el código fuente no cambia nada: se sigue usando la carpeta del proyecto."""
    if not getattr(sys, "frozen", False):
        return
    import shutil
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "FM_Tactical_Copilot"
    try:
        base.mkdir(parents=True, exist_ok=True)
        exe_dir = Path(sys.executable).resolve().parent
        # primera vez: se traen la configuración y la caché que ya tenías junto al proyecto (dist\\FM_Overlay → proyecto)
        for nombre in ("copilot_config.json", "cache_partida.pkl"):
            destino = base / nombre
            if destino.exists():
                continue
            for carpeta in (exe_dir, exe_dir.parent, exe_dir.parent.parent):
                origen = carpeta / nombre
                if origen.is_file():
                    shutil.copy2(origen, destino)
                    break
        os.chdir(base)
    except OSError:
        pass


_preparar_carpeta_de_datos()

# Registro de fallos graves. Sin consola (.exe) no hay stderr real, y faulthandler necesita un fichero de verdad.
try:
    _log_fallos = open("fm_fallos.log", "a", encoding="utf-8")
    faulthandler.enable(file=_log_fallos)
except Exception:
    try:
        faulthandler.enable()
    except Exception:
        pass

try:
    import psutil
    import pyautogui
    import pyperclip
    pyautogui.PAUSE = 0  # por defecto pyautogui espera 0.1 s tras CADA acción: aquí se quita
    AUTOMATION_DISPONIBLE = True
except ImportError:
    AUTOMATION_DISPONIBLE = False

from PyQt6.QtCore import (
    QEasingCurve, QParallelAnimationGroup, QPoint, QPropertyAnimation, QRect, QRectF, Qt, QThread, QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QGuiApplication, QPainter
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)

# ---------------------------------------------------------------------------------------------
# PANTALLA DE CARGA (aparece al instante, antes de importar el lector de pantalla, que tarda unos segundos)
# ---------------------------------------------------------------------------------------------
class PantallaCarga(QWidget):
    ANCHO, ALTO = 480, 230

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                            | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.ANCHO, self.ALTO)
        self._texto = "Cargando overlay…"
        self._fase = 0
        pantalla = QGuiApplication.primaryScreen().availableGeometry()
        self.move(pantalla.center().x() - self.ANCHO // 2, pantalla.center().y() - self.ALTO // 2)

    def mensaje(self, texto):
        """Cambia el texto y repinta al momento (los imports pesados bloquean el bucle de eventos)."""
        self._texto = texto
        self._fase += 1
        self.repaint()
        QApplication.processEvents()

    def paintEvent(self, _e):
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QBrush, QFont, QLinearGradient, QPen
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        marco = QRectF(6, 6, self.ANCHO - 12, self.ALTO - 12)
        p.setPen(QPen(QColor("#3A4068"), 1.5))
        p.setBrush(QBrush(QColor("#0A0B14")))
        p.drawRoundedRect(marco, 20, 20)

        # logotipo
        g = QLinearGradient(QPointF(40, 40), QPointF(100, 100))
        g.setColorAt(0.0, QColor("#8B5CF6"))
        g.setColorAt(1.0, QColor("#6D28D9"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawRoundedRect(QRectF(40, 42, 58, 58), 14, 14)
        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        p.drawText(QRectF(40, 42, 58, 58), Qt.AlignmentFlag.AlignCenter, "FM")

        # títulos
        p.setPen(QColor("#F4F5FB"))
        p.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        p.drawText(QRectF(116, 42, 330, 30), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                   "FM TACTICAL COPILOT")
        p.setPen(QColor("#A3AAC4"))
        p.setFont(QFont("Segoe UI", 11))
        p.drawText(QRectF(116, 72, 330, 26), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._texto)

        # barra de progreso animada (un tramo que avanza cada vez que cambia el mensaje)
        x0, y0, ancho, alto = 40, 140, self.ANCHO - 80, 8
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor("#1D2138")))
        p.drawRoundedRect(QRectF(x0, y0, ancho, alto), 4, 4)
        tramo = ancho * 0.34
        pos = x0 + ((self._fase * 0.23) % 1.0) * (ancho - tramo)
        gb = QLinearGradient(QPointF(pos, 0), QPointF(pos + tramo, 0))
        gb.setColorAt(0.0, QColor("#8B5CF6"))
        gb.setColorAt(1.0, QColor("#22D3EE"))
        p.setBrush(QBrush(gb))
        p.drawRoundedRect(QRectF(pos, y0, tramo, alto), 4, 4)

        p.setPen(QColor("#6C7494"))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(QRectF(40, 164, self.ANCHO - 80, 36), Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
                   "La primera vez puede tardar un poco más. Este aviso se cierra solo.")


_app_temprana = QApplication.instance() or QApplication(sys.argv)
_pantalla_carga = PantallaCarga()
_pantalla_carga.show()
_pantalla_carga.mensaje("Cargando overlay…")


def _mensaje_carga(texto):
    if _pantalla_carga is not None:
        _pantalla_carga.mensaje(texto)


def _cerrar_pantalla_carga():
    global _pantalla_carga
    if _pantalla_carga is not None:
        _pantalla_carga.close()
        _pantalla_carga = None


_mensaje_carga("Cargando atajos de teclado…")
from watcher import HotkeyThread
_mensaje_carga("Cargando lector de pantalla (OCR)…")
from parser import (
    capturar_pantalla_completa, capturar_solo_identidad, capturar_y_analizar, leer_informe_staff, obtener_reader,
)
_mensaje_carga("Cargando datos de la partida…")
from data_engine import FMDataEngine, guardar_config, limpiar_valor
_mensaje_carga("Preparando la interfaz…")
from ayuda import explicar_ficha, sugerir_partida
from ayuda_ui import DialogoManual, PestanaAyuda
from staff_ui import VentanaStaffPrimerEquipo
from theme import (
    C, Agarre, AuroraBar, EstadoPill, Fantasma, ListaScroll, LogoMini, Orbe, PanelCristal, StatBox,
    animar_despliegue, badge_pos, boton, color_pos, estilo_boton, fade_in, lbl, pintar_resplandor, qss_global,
    qss_lbl, rgba,
)

# ---------------------------------------------------------------------------------------------
# AJUSTES RÁPIDOS
# ---------------------------------------------------------------------------------------------
# Esperas (segundos) de la automatización de FM26. Si tu PC va justo y FM tarda en reaccionar, súbelas.
T_CLIC = 0.03
T_TRAS_BUSCADOR = 0.35
T_RESULTADOS = 1.6
T_NAV_FOCOS = (1.3, 1.3, 0.7)

MARGEN = 20            # margen transparente alrededor del panel (para el resplandor)
MIN_ANCHO, MIN_ALTO = 860, 600
FRACCION_ANCHO, FRACCION_ALTO = 0.80, 0.86   # tamaño del panel respecto a la ventana de FM / pantalla

ORDEN_POSICIONES = {
    "POR": 0, "DFC": 1, "LI": 2, "LD": 2, "CAI": 2, "CAD": 2,
    "MCD": 3, "MC": 4, "MI": 5, "MD": 5, "MCO": 6, "EI": 7, "ED": 7, "DC": 8,
}
# pestaña -> método que la dibuja (se dibujan solo cuando están visibles: mucho más rápido)
RENDER_TAB = {
    1: "renderizar_plantilla", 2: "renderizar_planificador", 3: "renderizar_cantera",
    4: "refrescar_vista_ojeo", 5: "renderizar_rival", 6: "refrescar_staff_integrado", 7: "renderizar_ayuda", 8: "renderizar_sistema",
}
color_badge_posicion = color_pos


def clave_orden_posicion(jug):
    pos_ppal = str(jug.get("posicion", "ZZZ")).split("/")[0].strip().upper()
    return (
        ORDEN_POSICIONES.get(pos_ppal, 99),
        pos_ppal,
        -float(jug.get("media_top3", 0) or 0),
        str(jug.get("nombre", "")),
    )


def _normalizar_texto(texto):
    return " ".join(str(texto or "").strip().lower().split())


def excepthook_global(exc_type, exc_value, exc_tb):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    print("\n[ERROR CRITICO CAPTURADO]:")
    traceback.print_exception(exc_type, exc_value, exc_tb)


sys.excepthook = excepthook_global

# ---------------------------------------------------------------------------------------------
# WINDOWS API (instancia privada de user32 para no tocar la que usan otras librerías)
# ---------------------------------------------------------------------------------------------
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.IsWindow.argtypes = [wintypes.HWND]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
_user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
_user32.ClipCursor.argtypes = [ctypes.POINTER(wintypes.RECT)]

NAVEGADORES = {
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe", "code.exe",
}


def _titulo_ventana(hwnd):
    n = _user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    _user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def _rect_ventana(hwnd):
    """(left, top, width, height) en píxeles físicos, o None si la ventana ya no existe."""
    if not hwnd or not _user32.IsWindow(hwnd):
        return None
    r = wintypes.RECT()
    if not _user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def _es_titulo_fm(titulo):
    t = (titulo or "").lower()
    return "football manager" in t and "copilot" not in t


def _buscar_hwnd_fm():
    """Localiza la ventana de Football Manager (ignora navegadores con ese texto en el título)."""
    candidatos = []

    def cb(hwnd, _lp):
        if _user32.IsWindowVisible(hwnd) and _es_titulo_fm(_titulo_ventana(hwnd)):
            candidatos.append(hwnd)
        return True

    _user32.EnumWindows(_WNDENUMPROC(cb), 0)
    pid = wintypes.DWORD()
    for hwnd in candidatos:
        try:
            _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if psutil.Process(pid.value).name().lower() not in NAVEGADORES:
                return int(hwnd)
        except Exception:
            continue
    return 0


def _congelar_cursor_en(x, y):
    _user32.SetCursorPos(int(x), int(y))
    rect = wintypes.RECT(int(x), int(y), int(x) + 1, int(y) + 1)
    _user32.ClipCursor(ctypes.byref(rect))


def _liberar_cursor():
    _user32.ClipCursor(None)


# ---------------------------------------------------------------------------------------------
# BLOQUEO DE CLICS (overlay desplegado)
# ---------------------------------------------------------------------------------------------
class BloqueoClics(QWidget):
    """Capa a pantalla completa, invisible a la vista, que recoge los clics mientras el overlay está desplegado
    para que no lleguen al juego. No roba el foco: FM sigue siendo la ventana activa y los atajos siguen valiendo."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 3))   # alpha > 0: Windows lo trata como sólido y captura el clic

    def mousePressEvent(self, e):
        e.accept()

    def mouseReleaseEvent(self, e):
        e.accept()

    def wheelEvent(self, e):
        e.accept()


# ---------------------------------------------------------------------------------------------
# ESCUDO DE BLOQUEO (aviso mientras se automatiza FM26)
# ---------------------------------------------------------------------------------------------
class EscudoBloqueoPantalla(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGeometry(QApplication.primaryScreen().geometry())

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        layout.setContentsMargins(0, 48, 0, 0)
        aviso = QLabel("🔒  AUTOMATIZANDO EN FM26  ·  RATÓN BLOQUEADO…")
        aviso.setStyleSheet(
            f"background-color: rgba(10, 11, 20, 238); color: {C['verde_l']}; border: 1px solid {C['verde']}; "
            f"border-radius: 12px; padding: 10px 22px; font-family: 'Bahnschrift', 'Segoe UI', sans-serif; "
            f"font-size: 13px; font-weight: bold; letter-spacing: 0.8px;"
        )
        layout.addWidget(aviso)


# ---------------------------------------------------------------------------------------------
# HILOS
# ---------------------------------------------------------------------------------------------
class AbrirJugadorEnFMThread(QThread):
    terminado = pyqtSignal(bool, str)
    solicitar_escudo = pyqtSignal(bool)

    def __init__(self, nombre_busqueda, hwnd_fm):
        super().__init__()
        self.nombre_busqueda = nombre_busqueda
        self.hwnd_fm = hwnd_fm

    def _clic_congelado(self, x, y):
        _congelar_cursor_en(x, y)
        time.sleep(T_CLIC)
        pyautogui.click(x, y)
        time.sleep(T_CLIC)

    def run(self):
        if not AUTOMATION_DISPONIBLE:
            self.terminado.emit(False, "Falta instalar: pip install psutil pyautogui pyperclip")
            return

        self.solicitar_escudo.emit(True)
        try:
            rect = _rect_ventana(self.hwnd_fm)
            if rect is None:
                self.terminado.emit(False, "Football Manager no está abierto")
                return
            left, top, width, height = rect

            self._clic_congelado(left + int(width * 0.71), top + int(height * 0.026))
            time.sleep(T_TRAS_BUSCADOR)

            pyperclip.copy(self.nombre_busqueda)
            pyautogui.keyDown("ctrl")
            time.sleep(0.05)
            pyautogui.press("a")
            time.sleep(0.03)
            pyautogui.press("v")
            time.sleep(0.05)
            pyautogui.keyUp("ctrl")

            time.sleep(T_RESULTADOS)
            self._clic_congelado(left + int(width * 0.325), top + int(height * 0.238))

            self.terminado.emit(True, f"Abierto en FM: {self.nombre_busqueda}")
        except Exception as e:
            self.terminado.emit(False, str(e))
        finally:
            _liberar_cursor()
            self.solicitar_escudo.emit(False)


class IrAFocosEnFMThread(QThread):
    terminado = pyqtSignal(bool, str)
    solicitar_escudo = pyqtSignal(bool)

    def __init__(self, hwnd_fm):
        super().__init__()
        self.hwnd_fm = hwnd_fm

    def _clic_congelado(self, x, y, pausa_despues):
        _congelar_cursor_en(x, y)
        time.sleep(0.04)
        pyautogui.click(x, y)
        time.sleep(pausa_despues)

    def run(self):
        if not AUTOMATION_DISPONIBLE:
            self.terminado.emit(False, "Falta instalar: pip install psutil pyautogui pyperclip")
            return

        self.solicitar_escudo.emit(True)
        try:
            rect = _rect_ventana(self.hwnd_fm)
            if rect is None:
                self.terminado.emit(False, "Football Manager no está abierto")
                return
            left, top, width, height = rect
            p1, p2, p3 = T_NAV_FOCOS

            self._clic_congelado(left + int(width * 0.245), top + int(height * 0.023), p1)
            self._clic_congelado(left + int(width * 0.415), top + int(height * 0.068), p2)
            self._clic_congelado(left + int(width * 0.085), top + int(height * 0.275), p3)

            self.terminado.emit(True, "Asistente de nuevo foco abierto en FM26")
        except Exception as e:
            self.terminado.emit(False, str(e))
        finally:
            _liberar_cursor()
            self.solicitar_escudo.emit(False)


class EscanearContratoFondoThread(QThread):
    contrato_detectado = pyqtSignal(str, str)
    antes_captura = pyqtSignal()    # el panel debe apartarse para no salir en la captura
    despues_captura = pyqtSignal()

    def __init__(self, uid_jugador, delay_seg=2.6):
        super().__init__()
        self.uid_jugador = str(uid_jugador)
        self.delay_seg = delay_seg

    def run(self):
        try:
            time.sleep(self.delay_seg)
            self.antes_captura.emit()
            time.sleep(0.25)
            try:
                datos_ocr = capturar_y_analizar()
            finally:
                self.despues_captura.emit()
            contrato = datos_ocr.get("contrato_fin", "--")
            if contrato and contrato != "--":
                self.contrato_detectado.emit(self.uid_jugador, contrato)
        except Exception:
            self.despues_captura.emit()


class PrecargaMotoresThread(QThread):
    listo = pyqtSignal(bool)

    def __init__(self, engine):
        super().__init__()
        self.engine = engine

    def run(self):
        db_cargada = False
        try:
            db_cargada = self.engine.cargar_datos(forzar=False)
        except Exception:
            pass
        self.listo.emit(db_cargada or self.engine.tiene_partida_cargada())


class PrecargaOCRThread(QThread):
    """El motor OCR tarda en arrancar: se calienta en paralelo a la carga de la partida."""
    listo = pyqtSignal(str)  # texto del error; vacío si arrancó bien

    def run(self):
        error = ""
        try:
            obtener_reader()
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
        self.listo.emit(error)


class CargarPartidaThread(QThread):
    terminado = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, engine, ruta=None):
        super().__init__()
        self.engine = engine
        self.ruta = ruta

    def run(self):
        try:
            if self.ruta:
                self.engine.establecer_partida(self.ruta)
            else:
                self.engine.cargar_datos(forzar=True)
            self.terminado.emit(self.engine.club_dirigido)
        except Exception as e:
            self.error.emit(str(e))


class EscaneoHibridoThread(QThread):
    terminado = pyqtSignal(dict)
    error = pyqtSignal(str)
    captura_lista = pyqtSignal()   # ya se ha hecho la foto de pantalla: el panel puede volver

    def __init__(self, engine):
        super().__init__()
        self.engine = engine

    def run(self):
        try:
            if self.engine.tiene_partida_cargada():
                identidad = capturar_solo_identidad()
                self.captura_lista.emit()
                datos_db = self.engine.buscar_jugador_por_nombre(
                    identidad["nombre"], identidad["edad"], identidad.get("contrato_fin")
                )
                try:
                    datos_staff = self.engine.evaluar_staff_por_nombre(identidad["nombre"], identidad["edad"])
                except Exception:
                    datos_staff = None
                if self.engine.staff_gana_a_jugador(datos_staff, datos_db, identidad["edad"]):
                    self.terminado.emit(datos_staff)
                    return
                if datos_db is not None:
                    if datos_db.get("contrato_fin") == "--":
                        datos_ocr = capturar_y_analizar(img_precapturada=identidad["imagen_completa"])
                        if datos_ocr.get("contrato_fin") != "--":
                            datos_db["contrato_fin"] = datos_ocr["contrato_fin"]
                    self.terminado.emit(datos_db)
                    return
                datos_ocr = capturar_y_analizar(img_precapturada=identidad["imagen_completa"])
                self.terminado.emit(datos_ocr)
            else:
                datos_ocr = capturar_y_analizar()
                self.captura_lista.emit()
                self.terminado.emit(datos_ocr)
        except Exception as e:
            self.error.emit(str(e))


class LeerInformeStaffThread(QThread):
    """Lee por OCR el «Informe del cuerpo técnico» del juego (plazas y vacantes reales)."""
    terminado = pyqtSignal(dict)
    error = pyqtSignal(str)
    captura_lista = pyqtSignal()

    def run(self):
        try:
            img = capturar_pantalla_completa()
            self.captura_lista.emit()
            self.terminado.emit(leer_informe_staff(img) or {})
        except Exception as e:
            self.error.emit(str(e))


# ---------------------------------------------------------------------------------------------
# TARJETAS
# ---------------------------------------------------------------------------------------------
class TarjetaJugador(QFrame):
    """Tarjeta genérica de jugador (plantilla, cantera, ojeo). Clic en la tarjeta = abrir su perfil."""
    clic_jugador = pyqtSignal(str)

    def __init__(self, uid, color, pos, titulo, detalle, estado_txt, estado_color,
                 botones=(), extras=(), parent=None):
        super().__init__(parent)
        self.uid_jugador = str(uid)
        self.setObjectName("CardJugador")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Haz clic para abrir el perfil táctico completo")
        self.setStyleSheet(f"""
            QFrame#CardJugador {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {rgba(color, 38)}, stop:0.5 {C['card']}, stop:1 {C['card']});
                border: 1px solid {C['borde']}; border-left: 4px solid {color}; border-radius: 12px;
            }}
            QFrame#CardJugador:hover {{
                background: {C['card_h']}; border: 1px solid {C['violeta']}; border-left: 4px solid {color};
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(13, 10, 12, 10)
        lay.setSpacing(5)

        fila = QHBoxLayout()
        fila.setSpacing(8)
        fila.addWidget(badge_pos(pos))
        fila.addWidget(lbl(titulo, 13.5, C["txt"], True))
        fila.addStretch()
        for texto, tipo, cb, tip in botones:
            fila.addWidget(boton(texto, tipo, 25, tip, size=11, cb=cb))
        lay.addLayout(fila)

        fila2 = QHBoxLayout()
        fila2.addWidget(lbl(detalle, 11.5, C["txt2"], wrap=True), 1)
        fila2.addWidget(lbl(estado_txt, 11, estado_color, True))
        lay.addLayout(fila2)

        for texto, col in extras:
            lay.addWidget(lbl(texto, 11.5, col, wrap=True))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clic_jugador.emit(self.uid_jugador)
        super().mousePressEvent(event)


class TarjetaDemarcacionPlanificador(QFrame):
    solicitar_foco = pyqtSignal(dict)
    abrir_jugador = pyqtSignal(str)

    def __init__(self, item, parent=None):
        super().__init__(parent)
        self.item = dict(item)
        self.desplegada_jugadores = False
        color = item["color"]
        self.setObjectName("CardDemar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            QFrame#CardDemar {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {rgba(color, 34)}, stop:0.5 {C['card']}, stop:1 {C['card']});
                border: 1px solid {C['borde']}; border-left: 4px solid {color}; border-radius: 12px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(13, 10, 12, 10)
        lay.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(badge_pos(item["pos"]))
        top.addWidget(lbl(f"{item['nombre_pos']} ({item['total']})", 13.5, C["txt"], True))
        top.addStretch()
        self.btn_jugadores = boton(f"▼ Jugadores ({item['total']})", "neutro", 25, size=11,
                                   cb=self.alternar_jugadores)
        foco_payload = dict(item["foco"])
        btn_foco = boton("✓ Activo" if item["foco_ya_creado"] else "🎯 Foco",
                         "verde" if item["foco_ya_creado"] else "fantasma", 25, size=11,
                         cb=lambda _=False, f=foco_payload: self.solicitar_foco.emit(f))
        top.addWidget(self.btn_jugadores)
        top.addWidget(btn_foco)
        lay.addLayout(top)

        inf = QHBoxLayout()
        if item["lider_nombre"] != "Nadie":
            lider_txt = f"Top: {item['lider_nombre']} ({item['lider_media']} · {item['lider_edad']}a)"
        else:
            lider_txt = "Top: Sin efectivos"
        inf.addWidget(lbl(lider_txt, 11.5, C["txt2"]))
        inf.addStretch()
        inf.addWidget(lbl(item["estado_txt"], 11, color, True))
        lay.addLayout(inf)

        if item["motivo"]:
            lay.addWidget(lbl(item["motivo"], 11.5, C["ambar_l"], wrap=True))
        if item.get("nota_generacion"):
            lay.addWidget(lbl(f"🌱 {item['nota_generacion']}", 11.5, "#93C5FD", wrap=True))
        if item.get("nota_estado"):
            lay.addWidget(lbl(f"⚠️ {item['nota_estado']}", 11.5, C["rojo_l"], wrap=True))

        self.panel_jugadores = QFrame()
        self.panel_jugadores.setObjectName("PanelJug")
        self.panel_jugadores.setStyleSheet(
            f"QFrame#PanelJug {{ background: #0F1224; border: 1px solid {C['borde']}; border-radius: 9px; }}"
        )
        pj = QVBoxLayout(self.panel_jugadores)
        pj.setContentsMargins(9, 7, 9, 7)
        pj.setSpacing(4)

        jugadores = item.get("jugadores_puesto", [])
        if not jugadores:
            pj.addWidget(lbl(f"No hay jugadores en {item['nombre_pos']} en tu plantilla.", 11.5, C["txt3"]))
        else:
            for idx, j in enumerate(jugadores, start=1):
                fila_j = QHBoxLayout()
                fila_j.setSpacing(6)
                fila_j.addWidget(
                    lbl(f"{idx}. {j['nombre']} ({j['edad']}a) · Cal {j['media_top3']} · {j['condicion']}%",
                        11.5, C["txt"], True), 1)
                fila_j.addWidget(lbl(j["estado_txt"], 10.5, j["estado_color"], True))
                uid_cap = str(j["uid"])
                fila_j.addWidget(boton("Ver", "fantasma", 22, size=10.5,
                                       cb=lambda _=False, u=uid_cap: self.abrir_jugador.emit(u)))
                pj.addLayout(fila_j)

        self.panel_jugadores.hide()
        lay.addWidget(self.panel_jugadores)

    def alternar_jugadores(self):
        self.desplegada_jugadores = not self.desplegada_jugadores
        animar_despliegue(self.panel_jugadores, self.desplegada_jugadores)
        total = self.item.get("total", 0)
        self.btn_jugadores.setText(
            f"▲ Jugadores ({total})" if self.desplegada_jugadores else f"▼ Jugadores ({total})"
        )


class TarjetaFocoRecomendado(QFrame):
    ir_a_focos = pyqtSignal(dict)
    marcar_creado = pyqtSignal(dict)

    def __init__(self, foco, guia, parent=None):
        super().__init__(parent)
        self.foco = dict(foco)
        self.guia = dict(guia)
        self.desplegada = False
        self.setObjectName("CardFoco")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            QFrame#CardFoco {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {rgba(C['violeta'], 36)}, stop:0.5 {C['card']}, stop:1 {C['card']});
                border: 1px solid {C['borde']}; border-left: 4px solid {C['violeta']}; border-radius: 12px;
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 10, 12, 10)
        layout.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(badge_pos(str(self.foco.get("pos", "CUALQ")).upper(), 46))
        top.addWidget(lbl(self.foco.get("titulo", "Foco recomendado"), 13, C["txt"], True, wrap=True), 1)
        self.btn_toggle = boton("▼ Guía", "neutro", 25, size=11, cb=self.alternar_despliegue)
        top.addWidget(self.btn_toggle)
        layout.addLayout(top)

        layout.addWidget(lbl(self.foco.get("motivo", ""), 11.5, C["ambar_l"], wrap=True))

        self.panel_detalle = QWidget()
        self.panel_detalle.setStyleSheet("background: transparent;")
        det = QVBoxLayout(self.panel_detalle)
        det.setContentsMargins(0, 4, 0, 0)
        det.setSpacing(6)

        caja = QFrame()
        caja.setObjectName("CajaGuia")
        caja.setStyleSheet(
            f"QFrame#CajaGuia {{ background: #0F1224; border: 1px solid {C['borde']}; border-radius: 9px; }}"
        )
        ins = QVBoxLayout(caja)
        ins.setContentsMargins(11, 9, 11, 9)
        ins.setSpacing(4)
        ins.addWidget(lbl("📋 CONFIGURACIÓN RECOMENDADA EN FM26", 11, C["violeta"], True))
        filas = [
            ("📍 Posición:", self.guia["posicion"], "#38BDF8"),
            ("⚽ Rol sugerido:", self.guia["rol"], "#C084FC"),
            ("🎂 Edad entre (años):", self.guia["edad"], C["txt"]),
            ("⭐ Calidad actual mín.:", self.guia["calidad_actual"], C["ambar_l"]),
            ("🌟 Calidad potencial mín.:", self.guia["calidad_potencial"], "#34D399"),
            ("⚡ Prioridad del foco:", self.guia["prioridad"], "#F87171"),
        ]
        for etiqueta, valor, color in filas:
            fila = QHBoxLayout()
            fila.setSpacing(6)
            fila.addWidget(lbl(etiqueta, 11.5, C["txt3"], True))
            fila.addWidget(lbl(valor, 11.5, color, True, wrap=True), 1)
            ins.addLayout(fila)
        det.addWidget(caja)

        botones = QHBoxLayout()
        botones.setSpacing(6)
        botones.addWidget(boton("🎮 Ir a focos en FM26", "verde", 28, cb=lambda: self.ir_a_focos.emit(self.foco)), 1)
        botones.addWidget(boton("✅ Ya lo he creado", "fantasma", 28, cb=lambda: self.marcar_creado.emit(self.foco)), 1)
        det.addLayout(botones)

        self.panel_detalle.hide()
        layout.addWidget(self.panel_detalle)

    def expandir(self):
        if not self.desplegada:
            self.alternar_despliegue()

    def alternar_despliegue(self):
        self.desplegada = not self.desplegada
        animar_despliegue(self.panel_detalle, self.desplegada)
        self.btn_toggle.setText("▲ Ocultar" if self.desplegada else "▼ Guía")


# ---------------------------------------------------------------------------------------------
# VENTANA PRINCIPAL (panel flotante)
# ---------------------------------------------------------------------------------------------
class FMOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.drag_pos = None
        self.jugador_actual = None
        self.uid_jugador_actual = None
        self.plegado = False
        self.escaneando = False
        self.automatismo_activo = False
        self.tab_origen_jugador = None
        self.modo_ojeo = "buscador"
        self.solo_chollos_ojeo = False
        self.form_manual_abierto = False
        self.filtro_planificador = "todos"
        self.filtro_cantera = "todos"
        self.engine = FMDataEngine()
        self.ventana_staff = None
        self.escudo_bloqueo = EscudoBloqueoPantalla()
        self.bloqueo_clics = BloqueoClics()
        self.orbe = Orbe()
        self.orbe.expandir.connect(self.desplegar_panel)
        self.orbe.movido.connect(self._guardar_pos_orbe)
        self._fantasma = Fantasma()
        self._hwnd_fm = 0
        self._ultima_busqueda_fm = 0.0
        self._animando = False
        self._anim_ventana = None
        self._en_captura = False
        self._sucio = {8}  # la pestaña Sistema siempre se calcula al abrirla
        self._db_lista = False
        self._ocr_listo = False
        self._error_ocr = ""
        self._error_atajos = ""
        self._primer_arranque = False
        self._rect_usuario = None
        self._pos_orbe = None
        self._arranca_plegado = False
        self._timer_geom = QTimer(self)
        self._timer_geom.setSingleShot(True)
        self._timer_geom.timeout.connect(self._guardar_geometria_usuario)
        self._timer_busqueda = QTimer(self)
        self._timer_busqueda.setSingleShot(True)
        self._timer_busqueda.timeout.connect(self.refrescar_vista_ojeo)

        self.init_ui()
        self._restaurar_preferencias()
        self.iniciar_escucha()
        self.iniciar_vinculo_con_fm()
        self.precargar_motores()
        self.iniciar_vigilancia_guardado()

    # ------------------------------------------------------------------ estado / helpers
    def _estado(self, texto, nivel="ok"):
        self.lbl_estado.set_estado(texto, nivel)
        self.orbe.set_color_estado(EstadoPill.COLORES.get(nivel, C["verde"]))

    def _reconstruir(self, lista, llenar):
        """Reconstruye una lista sin repintados intermedios."""
        lista.setUpdatesEnabled(False)
        try:
            lista.limpiar()
            llenar(lista)
        finally:
            lista.fin()
            lista.setUpdatesEnabled(True)

    def _refrescar_todo(self):
        self._sucio = set(RENDER_TAB)
        self._renderizar_si_sucio(self.tabs.currentIndex())

    def _invalidar(self, *indices):
        self._sucio.update(i for i in indices if i in RENDER_TAB)
        self._renderizar_si_sucio(self.tabs.currentIndex())

    def _renderizar_si_sucio(self, idx):
        if idx in self._sucio:
            self._sucio.discard(idx)
            getattr(self, RENDER_TAB[idx])()

    def _on_tab_cambiada(self, idx):
        self._renderizar_si_sucio(idx)
        fade_in(self.tabs.widget(idx), 180)

    # ------------------------------------------------------------------ vínculo con la ventana de FM
    def iniciar_vinculo_con_fm(self):
        self.timer_vinculo = QTimer(self)
        self.timer_vinculo.timeout.connect(self._sincronizar_con_ventana_fm)
        self.timer_vinculo.start(300)

    def _buscar_ventana_fm(self, forzar=False):
        """Devuelve el hwnd de FM (0 si no está abierto). Cachea el resultado: antes se recorrían todas
        las ventanas del sistema 3 veces por segundo."""
        if not AUTOMATION_DISPONIBLE:
            return 0
        h = self._hwnd_fm
        if h and _user32.IsWindow(h) and _es_titulo_fm(_titulo_ventana(h)):
            return h
        ahora = time.monotonic()
        if not forzar and ahora - self._ultima_busqueda_fm < 1.2:
            return 0
        self._ultima_busqueda_fm = ahora
        self._hwnd_fm = _buscar_hwnd_fm()
        return self._hwnd_fm

    def _sincronizar_con_ventana_fm(self):
        if self.automatismo_activo or self._animando or self._en_captura:
            return
        hwnd_fm = self._buscar_ventana_fm()
        if not hwnd_fm:
            self._set_ui_visible(True)
            return
        if _user32.IsIconic(hwnd_fm):
            self._set_ui_visible(False)
            return

        fg = _user32.GetForegroundWindow() or 0
        fg_pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(fg, ctypes.byref(fg_pid))
        desplegable = self.combo_liga.view().isVisible() or (QApplication.activePopupWidget() is not None)
        activo = (fg == hwnd_fm) or (int(fg_pid.value) == os.getpid()) or desplegable
        self._set_ui_visible(activo, no_elevar=desplegable)

    def _actualizar_bloqueo_clics(self, bloquear):
        """Con el overlay desplegado ningún clic llega al juego; plegado u oculto, el juego responde normal."""
        capa = getattr(self, "bloqueo_clics", None)
        if capa is None:
            return
        if not bloquear:
            if capa.isVisible():
                capa.hide()
            return
        if capa.isVisible():
            return
        capa.setGeometry(QGuiApplication.primaryScreen().virtualGeometry())
        capa.show()
        self.raise_()               # el panel debe quedar por encima de la capa
        dlg = getattr(self, "_dialogo_manual", None)
        if dlg is not None and dlg.isVisible():
            dlg.raise_()

    def _set_ui_visible(self, visible, no_elevar=False):
        destino = self.orbe if self.plegado else self
        otro = self if self.plegado else self.orbe
        if visible:
            if otro.isVisible():
                otro.hide()
            if not destino.isVisible():
                destino.show()
            dlg = getattr(self, "_dialogo_manual", None)
            if dlg is not None and dlg.isVisible():
                no_elevar = True   # la ventana del manual debe quedar por encima del overlay
            if not no_elevar:
                destino.raise_()
            self._actualizar_bloqueo_clics(not self.plegado and not self.automatismo_activo)
        else:
            self._actualizar_bloqueo_clics(False)
            if self.isVisible():
                self.hide()
            if self.orbe.isVisible():
                self.orbe.hide()

    # ------------------------------------------------------------------ geometría y animaciones
    def _factor_pantalla(self):
        pantalla = QGuiApplication.primaryScreen()
        return pantalla.devicePixelRatio() if pantalla else 1.0

    def _rect_base(self):
        """Zona sobre la que se coloca el panel: la ventana de FM si existe, si no la pantalla."""
        hwnd = self._hwnd_fm if (self._hwnd_fm and _user32.IsWindow(self._hwnd_fm)) else 0
        r = _rect_ventana(hwnd) if hwnd else None
        if r and r[2] > 500 and r[3] > 400:
            f = self._factor_pantalla()
            return QRect(int(r[0] / f), int(r[1] / f), int(r[2] / f), int(r[3] / f))
        return QGuiApplication.primaryScreen().availableGeometry()

    def _limitar_a_pantalla(self, rect):
        pantalla = QGuiApplication.primaryScreen().availableGeometry()
        w = max(MIN_ANCHO + 2 * MARGEN, min(rect.width(), pantalla.width() + 2 * MARGEN))
        h = max(MIN_ALTO + 2 * MARGEN, min(rect.height(), pantalla.height() + 2 * MARGEN))
        x = max(pantalla.left() - MARGEN, min(rect.x(), pantalla.right() - w + MARGEN))
        y = max(pantalla.top() - MARGEN, min(rect.y(), pantalla.bottom() - h + MARGEN))
        return QRect(x, y, w, h)

    def _rect_destino(self):
        if self._rect_usuario is not None:
            return self._limitar_a_pantalla(QRect(self._rect_usuario))
        base = self._rect_base()
        ancho = int(base.width() * FRACCION_ANCHO) + 2 * MARGEN
        alto = int(base.height() * FRACCION_ALTO) + 2 * MARGEN
        x = base.x() + (base.width() - ancho) // 2
        y = base.y() + (base.height() - alto) // 2
        return self._limitar_a_pantalla(QRect(x, y, ancho, alto))

    def _transicion(self, pix, desde, hasta, op0, op1, ms, curva, fin=None):
        """Anima una 'foto' del panel entre dos rectángulos (efecto genio) sin recolocar la interfaz."""
        self._animando = True
        g = self._fantasma
        g.set_pixmap(pix)
        g.setGeometry(desde)
        g.setWindowOpacity(op0)
        g.show()
        grupo = QParallelAnimationGroup(self)
        a = QPropertyAnimation(g, b"geometry", grupo)
        a.setDuration(ms)
        a.setStartValue(desde)
        a.setEndValue(hasta)
        a.setEasingCurve(curva)
        b = QPropertyAnimation(g, b"windowOpacity", grupo)
        b.setDuration(ms)
        b.setStartValue(op0)
        b.setEndValue(op1)
        b.setEasingCurve(QEasingCurve.Type.OutCubic)
        grupo.addAnimation(a)
        grupo.addAnimation(b)

        def listo():
            self._animando = False
            self._anim_ventana = None
            if fin is not None:
                fin()
            g.hide()

        grupo.finished.connect(listo)
        self._anim_ventana = grupo
        grupo.start()

    def _detener_animaciones(self):
        if self._anim_ventana is not None:
            self._anim_ventana.stop()
            self._anim_ventana = None
        self._animando = False
        self._fantasma.hide()
        self.setWindowOpacity(1.0)

    def _pos_orbe_defecto(self, rect_panel):
        return QPoint(rect_panel.right() - Orbe.TAM - MARGEN, rect_panel.top() + MARGEN)

    def _colocar_orbe(self, rect_panel):
        if self._pos_orbe is not None:
            p = QPoint(*self._pos_orbe)
        else:
            p = self._pos_orbe_defecto(rect_panel)
        pantalla = QGuiApplication.primaryScreen().availableGeometry()
        p.setX(max(pantalla.left(), min(p.x(), pantalla.right() - Orbe.TAM)))
        p.setY(max(pantalla.top(), min(p.y(), pantalla.bottom() - Orbe.TAM)))
        self.orbe.move(p)

    def plegar_panel(self, instantaneo=False):
        if self.plegado:
            return
        self._guardar_geometria_usuario()
        self.plegado = True
        self._actualizar_bloqueo_clics(False)
        rect = self.geometry()
        self._colocar_orbe(rect)
        if instantaneo or not self.isVisible() or self._animando:
            self._detener_animaciones()
            self.hide()
            return
        pix = self.grab()
        self.hide()
        orb_rect = QRect(self.orbe.pos(), self.orbe.size())

        def fin():
            self.orbe.show()
            fade_in(self.orbe, 200)

        self._transicion(pix, rect, orb_rect, 1.0, 0.0, 280, QEasingCurve.Type.InCubic, fin)

    def desplegar_panel(self):
        if not self.plegado:
            return
        self.plegado = False
        destino = self._rect_destino()
        self.setGeometry(destino)
        orb_rect = QRect(self.orbe.pos(), self.orbe.size())
        pix = self.grab()
        self.orbe.hide()
        if pix.isNull():
            self.show()
            self.raise_()
            return

        def fin():
            self.setWindowOpacity(1.0)
            self.show()
            self.raise_()
            self.activateWindow()

        self._transicion(pix, orb_rect, destino, 0.0, 1.0, 340, QEasingCurve.Type.OutCubic, fin)

    def _alternar_panel(self):
        if self.plegado:
            self.desplegar_panel()
        else:
            self.plegar_panel()

    def mostrar_inicial(self):
        if self._arranca_plegado:
            self.plegado = True
            self._colocar_orbe(self._rect_destino())
            self.orbe.show()
            return
        destino = self._rect_destino()
        self.setGeometry(destino.translated(0, 28))
        self.setWindowOpacity(0.0)
        self._animando = True
        self.show()
        grupo = QParallelAnimationGroup(self)
        a = QPropertyAnimation(self, b"pos", grupo)
        a.setDuration(420)
        a.setStartValue(destino.topLeft() + QPoint(0, 28))
        a.setEndValue(destino.topLeft())
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        b = QPropertyAnimation(self, b"windowOpacity", grupo)
        b.setDuration(420)
        b.setStartValue(0.0)
        b.setEndValue(1.0)
        grupo.addAnimation(a)
        grupo.addAnimation(b)

        def listo():
            self._animando = False
            self._anim_ventana = None
            self.setWindowOpacity(1.0)

        grupo.finished.connect(listo)
        self._anim_ventana = grupo
        grupo.start()

    # ------------------------------------------------------------------ preferencias de ventana
    def _restaurar_preferencias(self):
        ui = self.engine.config.get("ui", {})
        if not isinstance(ui, dict):
            return
        g = ui.get("geom")
        if isinstance(g, list) and len(g) == 4 and all(isinstance(v, int) for v in g):
            self._rect_usuario = QRect(*g)
        o = ui.get("orbe")
        if isinstance(o, list) and len(o) == 2 and all(isinstance(v, int) for v in o):
            self._pos_orbe = (o[0], o[1])
        self._arranca_plegado = bool(ui.get("minimizado", False))

    def _guardar_preferencias(self):
        ui = {"minimizado": self.plegado}
        if self._rect_usuario is not None:
            r = self._rect_usuario
            ui["geom"] = [r.x(), r.y(), r.width(), r.height()]
        if self._pos_orbe is not None:
            ui["orbe"] = list(self._pos_orbe)
        self.engine.config["ui"] = ui
        try:
            guardar_config(self.engine.config)
        except Exception:
            pass

    def _guardar_geometria_usuario(self):
        if self.plegado or self._animando or self.automatismo_activo or not self.isVisible():
            return
        self._rect_usuario = QRect(self.geometry())

    def _guardar_pos_orbe(self):
        p = self.orbe.pos()
        self._pos_orbe = (p.x(), p.y())
        self._guardar_preferencias()

    def moveEvent(self, e):
        super().moveEvent(e)
        if not self._animando:
            self._timer_geom.start(500)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if not self._animando:
            self._timer_geom.start(500)

    # ------------------------------------------------------------------ captura limpia para el OCR
    def _ocultar_para_captura(self):
        """El panel ahora cubre gran parte del juego: se hace invisible justo mientras se captura la pantalla."""
        self._en_captura = True
        self.setWindowOpacity(0.0)
        self.orbe.setWindowOpacity(0.0)
        QTimer.singleShot(15000, self._restaurar_tras_captura)  # red de seguridad

    def _restaurar_tras_captura(self):
        if not self._en_captura:
            return
        self._en_captura = False
        self.setWindowOpacity(1.0)
        self.orbe.setWindowOpacity(1.0)

    # ------------------------------------------------------------------ interfaz
    def init_ui(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(MIN_ANCHO + 2 * MARGEN, MIN_ALTO + 2 * MARGEN)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(MARGEN, MARGEN, MARGEN, MARGEN)
        raiz.setSpacing(0)

        self.panel = PanelCristal(self, radio=20)
        self.panel.setStyleSheet(qss_global())
        raiz.addWidget(self.panel)

        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(20, 14, 20, 12)
        layout.setSpacing(9)

        # ---- cabecera (zona de arrastre)
        self.cabecera = QWidget()
        header = QHBoxLayout(self.cabecera)
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(12)
        header.addWidget(LogoMini(40))

        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        title_box.addWidget(lbl("FM TACTICAL COPILOT", 19, C["txt"], True, extra="letter-spacing: 2px;"))
        self.lbl_estado = EstadoPill()
        self.lbl_estado.set_estado("Iniciando…", "info")
        title_box.addWidget(self.lbl_estado, alignment=Qt.AlignmentFlag.AlignLeft)
        header.addLayout(title_box)
        header.addStretch()

        header.addWidget(boton("⚡ ESCANEAR · F9", "primario", 36, "Escanear el perfil abierto en FM26 (F9)",
                               size=12.5, cb=self.procesar_pantalla))
        header.addWidget(boton("—", "neutro", 36, "Minimizar a cuadradito (Esc / F10)", 40, 14,
                               cb=lambda: self.plegar_panel()))
        header.addWidget(boton("✕", "peligro", 36, "Cerrar aplicación", 40, 14, cb=self.cerrar_aplicacion))
        layout.addWidget(self.cabecera)
        layout.addWidget(AuroraBar())

        # ---- barra de partida
        barra = QHBoxLayout()
        barra.setSpacing(8)
        self.btn_partida_activa = boton("📂 CARGAR PARTIDA (.FM)", "neutro", 30,
                                        "Cambiar archivo de partida guardada (.fm)", size=12,
                                        cb=self.seleccionar_archivo_fm)
        self.btn_partida_activa.setStyleSheet(
            estilo_boton("neutro", 12) + "QPushButton { text-align: left; padding-left: 12px; }"
        )
        self.lbl_mi_club = lbl(f"🏟️ {(self.engine.club_dirigido or 'MI CLUB').upper()}", 12.5, C["cian"], True,
                               extra=f"padding: 0 6px;")
        self.combo_liga = QComboBox()
        self.combo_liga.setFixedHeight(30)
        self.combo_liga.setToolTip("Nivel de tu liga: ajusta lo exigente que es el panel al valorar jugadores y staff")
        self.combo_liga.addItems(["Primera División", "Segunda División", "Tercera / Inferiores"])
        idx_nivel = self.combo_liga.findText(self.engine.config.get("nivel_liga", "Primera División"))
        if idx_nivel >= 0:
            self.combo_liga.setCurrentIndex(idx_nivel)
        self.combo_liga.currentTextChanged.connect(self.on_cambio_liga)
        btn_sync = boton("🔄", "verde", 30, "Actualizar datos tras guardar la partida en FM", 36, 13,
                         cb=self.recargar_partida_actual)
        self.lbl_aviso_guardado = lbl("", 11.5, C["ambar_l"], True,
                                      extra=f"background: {rgba(C['ambar'], 24)}; border: 1px solid "
                                            f"{rgba(C['ambar'], 80)}; border-radius: 9px; padding: 4px 10px;")
        self.lbl_aviso_guardado.setVisible(False)
        barra.addWidget(self.btn_partida_activa, 1)
        barra.addWidget(self.lbl_aviso_guardado)
        barra.addWidget(self.lbl_mi_club)
        barra.addWidget(self.combo_liga)
        barra.addWidget(btn_sync)
        layout.addLayout(barra)

        # ---- pestañas
        self.tabs = QTabWidget()
        self.tabs.addTab(self.crear_tab_jugador(), "👤  Jugador")
        self.tabs.addTab(self.crear_tab_plantilla(), "👥  Plantilla")
        self.tabs.addTab(self.crear_tab_planificador(), "🧭  Planif.")
        self.tabs.addTab(self.crear_tab_cantera(), "🌱  Cantera")
        self.tabs.addTab(self.crear_tab_ojeo(), "🔭  Ojeo")
        self.tabs.addTab(self.crear_tab_rival(), "⚔️  Rival")
        self.tabs.addTab(self.crear_tab_staff(), "👔  Staff")
        self.tabs.addTab(self.crear_tab_ayuda(), "❓  Ayuda")
        self.tabs.addTab(self.ayuda_ui.widget_sistema, "🩺  Sistema")
        self.tabs.currentChanged.connect(self._on_tab_cambiada)
        layout.addWidget(self.tabs, 1)

        # ---- pie
        pie = QHBoxLayout()
        pie.setSpacing(10)
        pie.addWidget(lbl(
            "💾 GUARDA LA PARTIDA TRAS CADA PARTIDO Y PULSA 🔄 PARA ACTUALIZAR", 11.5, C["ambar_l"], True,
            extra=f"background: {rgba(C['ambar'], 24)}; border: 1px solid {rgba(C['ambar'], 80)}; "
                  f"border-radius: 9px; padding: 6px 12px;"), 1)
        pie.addWidget(lbl("🔒 Con el overlay abierto el juego no recibe clics  ·  F9 escanear  ·  "
                          "F10 mostrar/ocultar  ·  Esc o ➖ plegar", 11, C["txt3"]))
        pie.addWidget(Agarre(), 0, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        layout.addLayout(pie)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Velo casi invisible sobre TODA la ventana (margen del resplandor y esquinas incluidos): en Windows los
        # píxeles totalmente transparentes dejan pasar los clics al juego, y con alpha > 0 los recoge el overlay.
        p.fillRect(self.rect(), QColor(0, 0, 0, 3))
        pintar_resplandor(p, QRectF(self.panel.geometry()), 20)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and QApplication.activePopupWidget() is None:
            self.plegar_panel()
            return
        super().keyPressEvent(event)

    # ------------------------------------------------------------------ helpers de interfaz
    def _scroll_contenedor(self, contenido):
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sc.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        sc.viewport().setStyleSheet("background: transparent;")
        contenido.setStyleSheet("QWidget#ContTab { background: transparent; }")
        contenido.setObjectName("ContTab")
        sc.setWidget(contenido)
        return sc

    def _caja(self, nombre, color=None):
        f = QFrame()
        f.setObjectName(nombre)
        f.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._estilo_caja(f, nombre, color)
        return f

    def _estilo_caja(self, frame, nombre, color=None):
        borde_izq = f"border-left: 4px solid {color};" if color else ""
        frame.setStyleSheet(
            f"QFrame#{nombre} {{ background: {C['card']}; border: 1px solid {C['borde']}; {borde_izq} "
            f"border-radius: 12px; }}"
        )

    def _pintar_chips(self, botones, activo):
        for clave, btn in botones.items():
            btn.setStyleSheet(estilo_boton("chip_on" if clave == activo else "chip_off", 11.5))

    def _fila_chips(self, definicion, callback, destino):
        fila = QHBoxLayout()
        fila.setSpacing(6)
        for clave, texto in definicion:
            btn = boton(texto, "chip_off", 28, size=11.5, cb=lambda _=False, k=clave: callback(k))
            destino[clave] = btn
            fila.addWidget(btn)
        fila.addStretch()
        return fila

    # ------------------------------------------------------------------ carga inicial
    def precargar_motores(self):
        self._estado("Cargando memoria de partida y OCR…", "warn")
        self.hilo_precarga = PrecargaMotoresThread(self.engine)
        self.hilo_precarga.listo.connect(self.on_motores_listos)
        self.hilo_precarga.start()
        self.hilo_ocr = PrecargaOCRThread()
        self.hilo_ocr.listo.connect(self._on_ocr_listo)
        self.hilo_ocr.start()

    def _on_ocr_listo(self, error=""):
        self._error_ocr = error or ""
        self._ocr_listo = not error
        self._invalidar(8)
        if error:
            self._estado("El lector de pantalla no arrancó · mira 🩺 Sistema", "err")
            return
        if self._db_lista:
            self._estado("Partida en memoria + OCR listo", "ok")

    def on_motores_listos(self, db_lista):
        self._db_lista = bool(db_lista)
        if db_lista:
            self.actualizar_barra_partida()
            self._refrescar_todo()
            if self._ocr_listo:
                self._estado("Partida en memoria + OCR listo", "ok")
            else:
                self._estado("Partida en memoria · arrancando OCR…", "info")
        else:
            self._primer_arranque = True
            self._estado("Selecciona tu partida .FM para empezar", "warn")
            # el manual de bienvenida (ventana) explica los primeros pasos mientras eliges la partida
            QTimer.singleShot(250, self.seleccionar_archivo_fm)

    def actualizar_barra_partida(self):
        nombre_fm = self.engine.nombre_archivo_fm()
        club = self.engine.club_dirigido or "Sin club"
        self.btn_partida_activa.setText(f"📂 {nombre_fm}  ({club})")
        self.lbl_mi_club.setText(f"🏟️ {club.upper()}")

    # ------------------------------------------------------------------ pestaña AYUDA
    def crear_tab_ayuda(self):
        helpers = {
            "lbl": lbl, "boton": boton, "C": C, "qss_lbl": qss_lbl, "estilo_boton": estilo_boton,
            "caja": self._caja, "scroll": self._scroll_contenedor,
            "informe_staff": self.engine.informe_tecnico_staff,
        }
        self.ayuda_ui = PestanaAyuda(
            helpers, self._estado_sistema, self._on_modo_novato,
            modo_novato=bool(self.engine.config.get("modo_novato", True)),
            al_cambiar_inicio=self._on_manual_al_inicio,
            al_cambiar_autorecarga=self._on_autorecarga,
            autorecarga=bool(self.engine.config.get("autorecarga", True)),
            manual_al_inicio=bool(self.engine.config.get("mostrar_manual_inicio", True)),
        )
        return self.ayuda_ui.widget

    def renderizar_ayuda(self):
        pass   # la ayuda es texto fijo; las comprobaciones viven en la pestaña 🩺 Sistema

    def renderizar_sistema(self):
        self.ayuda_ui.refrescar()

    def _estado_sistema(self):
        ruta = self.engine.ruta_fm
        horas = None
        try:
            if ruta and Path(ruta).exists():
                horas = (time.time() - Path(ruta).stat().st_mtime) / 3600.0
        except Exception:
            horas = None
        return {
            "db_lista": self._db_lista,
            "n_jugadores": len(self.engine.players_cache),
            "club": self.engine.club_dirigido or "",
            "ruta_fm": str(ruta) if ruta else "",
            "fm_abierto": bool(self._buscar_ventana_fm(forzar=True)),
            "ocr_listo": self._ocr_listo,
            "error_ocr": self._error_ocr,
            "error_atajos": self._error_atajos,
            "horas_desde_guardado": horas,
            "automatizacion": AUTOMATION_DISPONIBLE,
            "staff_info": self._info_staff_diagnostico(),
        }

    def _info_staff_diagnostico(self):
        """Estado de la clasificación del staff, sin forzar su carga (el staff se lee al abrir la pestaña Staff)."""
        if not self.engine.staff_cache:
            return None
        try:
            self.engine.obtener_staff_primer_equipo()
        except Exception:
            return None
        est = getattr(self.engine, "estado_clasificacion_staff", None) or {}
        con = self.engine.conciliar_staff_con_informe()
        return {
            "cargado": True, "metodo": est.get("metodo"), "seleccion": est.get("seleccion"),
            "motivo_listas": est.get("motivo_listas", ""),
            "columna": est.get("columna"), "reconocidos": est.get("reconocidos", 0),
            "total_club": est.get("total", 0), "candidatas": est.get("candidatas", []),
            "no_reconocidos": est.get("no_reconocidos", []),
            "informe": ({"coincide": con["coincide"], "total_juego": con["total_juego"],
                         "total_guardado": con["total_guardado"], "fecha": con["fecha"]} if con else None),
        }

    def mostrar_manual_bienvenida(self):
        """Ventana con el manual al arrancar, salvo que el usuario haya marcado «No volver a mostrar»."""
        if not self.engine.config.get("mostrar_manual_inicio", True):
            return
        helpers = {"lbl": lbl, "boton": boton, "C": C, "caja": self._caja, "scroll": self._scroll_contenedor}

        def al_cerrar(seguir_mostrando):
            self._on_manual_al_inicio(seguir_mostrando)
            if hasattr(self.ayuda_ui, "fijar_manual_al_inicio"):
                self.ayuda_ui.fijar_manual_al_inicio(seguir_mostrando)

        self._dialogo_manual = DialogoManual(helpers, self, al_cerrar)
        self._dialogo_manual.show()
        self._dialogo_manual.raise_()
        self._dialogo_manual.activateWindow()

    def _on_manual_al_inicio(self, activo):
        self.engine.config["mostrar_manual_inicio"] = bool(activo)
        try:
            guardar_config(self.engine.config)
        except Exception:
            pass

    def _on_modo_novato(self, activo):
        self.engine.config["modo_novato"] = bool(activo)
        try:
            guardar_config(self.engine.config)
        except Exception:
            pass
        self._actualizar_explicacion_ficha()

    def _actualizar_explicacion_ficha(self):
        activo = bool(self.engine.config.get("modo_novato", True))
        texto = explicar_ficha(self.jugador_actual) if (activo and self.jugador_actual) else ""
        self.lbl_sem_explica.setText(f"💡 {texto}" if texto else "")
        self.lbl_sem_explica.setVisible(bool(texto))

    # ------------------------------------------------------------------ pestaña STAFF
    def crear_tab_staff(self):
        widget = QWidget()
        v = QVBoxLayout(widget)
        v.setContentsMargins(2, 2, 2, 2)
        v.setSpacing(6)

        top = QHBoxLayout()
        self.lbl_resumen_staff_tab = lbl("👔 STAFF PRIMER EQUIPO", 13, C["cian"], True)
        top.addWidget(self.lbl_resumen_staff_tab)
        top.addStretch()
        top.addWidget(boton("⛶ Ventana completa", "fantasma", 28, cb=self.abrir_ventana_staff_completa))
        v.addLayout(top)

        self.widget_staff_embebido = VentanaStaffPrimerEquipo(self.engine, embebido=True)
        self.widget_staff_embebido.setWindowFlags(Qt.WindowType.Widget)
        self.widget_staff_embebido.solicitar_buscar_en_fm.connect(self.buscar_staff_en_fm)
        self.widget_staff_embebido.solicitar_leer_informe.connect(self.leer_informe_del_juego)
        v.addWidget(self.widget_staff_embebido, stretch=1)
        return widget

    def abrir_ventana_staff_completa(self):
        if self.ventana_staff is None:
            self.ventana_staff = VentanaStaffPrimerEquipo(self.engine)
            self.ventana_staff.solicitar_buscar_en_fm.connect(self.buscar_staff_en_fm)
            self.ventana_staff.solicitar_leer_informe.connect(self.leer_informe_del_juego)
        self.ventana_staff.refrescar_todo()
        self.ventana_staff.show()
        self.ventana_staff.raise_()
        self.ventana_staff.activateWindow()

    def buscar_staff_en_fm(self, nombre):
        nombre = limpiar_valor(nombre)
        if not nombre:
            self._estado("Nombre de staff no válido para buscar en FM", "warn")
            return
        if not self._buscar_ventana_fm(forzar=True):
            self._estado("Abre Football Manager primero", "warn")
            return
        if self.ventana_staff is not None and self.ventana_staff.isVisible():
            self.ventana_staff.hide()
        self.ejecutar_salto_a_fm(nombre)

    def refrescar_staff_integrado(self):
        self.widget_staff_embebido.refrescar_todo()
        total = len(self.engine.obtener_staff_primer_equipo())
        club = (self.engine.club_dirigido or "TU CLUB").upper()
        self.lbl_resumen_staff_tab.setText(f"👔 {club} · 1ER EQUIPO ({total})")
        if self.ventana_staff is not None and self.ventana_staff.isVisible():
            self.ventana_staff.refrescar_todo()

    # ------------------------------------------------------------------ pestaña CANTERA
    def crear_tab_cantera(self):
        widget = QWidget()
        v = QVBoxLayout(widget)
        v.setContentsMargins(2, 2, 2, 2)
        v.setSpacing(7)

        self.lbl_resumen_cantera = lbl("Juveniles y equipos filiales vinculados a tu club.", 12, "#38BDF8", True,
                                       wrap=True)
        v.addWidget(self.lbl_resumen_cantera)

        self.botones_filtro_cantera = {}
        v.addLayout(self._fila_chips(
            [("todos", "Todos"), ("filial", "Filial / B"), ("juveniles", "Juveniles"),
             ("promocion", "Subir / Ceder")],
            self.cambiar_filtro_cantera, self.botones_filtro_cantera))
        self._pintar_chips(self.botones_filtro_cantera, self.filtro_cantera)

        self.lista_cantera = ListaScroll(columnas_max=2, ancho_col=430)
        v.addWidget(self.lista_cantera, 1)
        return widget

    def cambiar_filtro_cantera(self, filtro_clave):
        self.filtro_cantera = filtro_clave
        self._pintar_chips(self.botones_filtro_cantera, filtro_clave)
        self.renderizar_cantera()

    def _abrir_perfil(self, uid_jugador, origen, texto_volver, saltar_a_fm=False, ocr_contrato=True):
        datos = self.engine.obtener_ficha_por_uid(uid_jugador)
        if not datos:
            return
        self.uid_jugador_actual = str(uid_jugador)
        self.tab_origen_jugador = origen
        self.btn_volver_atras.setText(texto_volver)
        self.mostrar_ficha_jugador(datos, mostrar_volver=True)
        self.tabs.setCurrentIndex(0)
        if saltar_a_fm:
            nombre_obj = datos.get("full_name") or datos.get("nombre")
            self.ejecutar_salto_a_fm(nombre_obj, escanear_contrato_tras_abrir=True)
        elif ocr_contrato and datos.get("contrato_fin") == "--":
            self._lanzar_ocr_contrato_fondo(uid_jugador, delay_seg=0.4)

    def abrir_perfil_desde_cantera(self, uid_jugador, saltar_a_fm=False):
        self._abrir_perfil(uid_jugador, 3, "⬅ Volver a Cantera", saltar_a_fm)

    def abrir_desde_cantera_y_fm(self, uid_jugador, nombre_completo):
        self.abrir_perfil_desde_cantera(uid_jugador, saltar_a_fm=True)

    def _jugador_pertenece_a_cantera_del_club(self, jug, club_dirigido):
        if jug.get("es_externo") is True:
            return False
        club_norm = _normalizar_texto(club_dirigido)
        if not club_norm:
            return True
        campos_club = [jug.get("club_equipo"), jug.get("equipo_etiqueta"), jug.get("club_padre"),
                       jug.get("club_name"), jug.get("club")]
        valores_norm = [_normalizar_texto(c) for c in campos_club if c]
        if not valores_norm:
            return True
        claves = (club_norm, "filial", "juvenil", "juveniles", "u21", "u19", "sub-21", "sub-19",
                  "sub 21", "sub 19", "reserva", "reservas", "b ", " b")
        return any(any(k in val for k in claves) for val in valores_norm)

    def renderizar_cantera(self):
        self._reconstruir(self.lista_cantera, self._llenar_cantera)

    def _llenar_cantera(self, lista):
        if not self.engine.tiene_partida_cargada():
            self.lbl_resumen_cantera.setText("Carga una partida (.fm) para ver juveniles y filiales.")
            lista.vacio("Sin partida cargada.")
            return
        if not hasattr(self.engine, "obtener_cantera_y_filiales"):
            self.lbl_resumen_cantera.setText("Motor de cantera pendiente de cargar en data_engine.py.")
            lista.vacio("Añade obtener_cantera_y_filiales() en data_engine.py para listar filiales y juveniles.")
            return

        nivel = self.combo_liga.currentText()
        datos = self.engine.obtener_cantera_y_filiales(self.engine.club_dirigido, nivel)
        crudos = datos.get("jugadores", []) if isinstance(datos, dict) else list(datos or [])
        jugadores = [j for j in crudos if self._jugador_pertenece_a_cantera_del_club(j, self.engine.club_dirigido)]

        n_fil = sum(1 for j in jugadores if j.get("grupo") == "filial")
        n_juv = sum(1 for j in jugadores if j.get("grupo") == "juveniles")
        n_pro = sum(1 for j in jugadores if j.get("prioridad_promocion"))
        self.lbl_resumen_cantera.setText(
            f"Total: {len(jugadores)}  ·  Filial/B: {n_fil}  ·  Juveniles: {n_juv}  ·  Subir/Ceder: {n_pro}"
        )

        f = self.filtro_cantera
        if f == "filial":
            filtrados = [j for j in jugadores if j.get("grupo") == "filial"]
        elif f == "juveniles":
            filtrados = [j for j in jugadores if j.get("grupo") == "juveniles"]
        elif f == "promocion":
            filtrados = [j for j in jugadores if j.get("prioridad_promocion")]
        else:
            filtrados = jugadores
        filtrados = sorted(filtrados, key=clave_orden_posicion)

        if not filtrados:
            lista.vacio("No hay jugadores de cantera o filial para este filtro.")
            return

        for jug in filtrados:
            uid = jug["uid"]
            nombre_completo = jug.get("full_name") or jug["nombre"]
            eq = jug.get("equipo_etiqueta") or jug.get("club_equipo") or "Cantera"
            pot = jug.get("potencial_texto") or ""
            detalle = f"{eq}  ·  Cal {jug.get('media_top3', '--')}" + (f"  ·  {pot}" if pot else "")
            extras = [(f"⚽ {jug['rol_sugerido']}", "#C084FC")] if jug.get("rol_sugerido") else []
            card = TarjetaJugador(
                uid, jug.get("estado_color", C["borde"]), str(jug.get("posicion", "JUG")).split("/")[0],
                f"{jug['nombre']} ({jug.get('edad', '--')}a)", detalle,
                jug.get("estado_txt", ""), jug.get("estado_color", "#38BDF8"),
                botones=[
                    ("Perfil ➔", "fantasma", lambda _=False, u=uid: self.abrir_perfil_desde_cantera(u), ""),
                    ("🎮 FM", "verde", lambda _=False, u=uid, n=nombre_completo:
                        self.abrir_desde_cantera_y_fm(u, n), "Abrir jugador en Football Manager"),
                ],
                extras=extras,
            )
            card.clic_jugador.connect(self.abrir_perfil_desde_cantera)
            lista.add(card)

    # ------------------------------------------------------------------ pestaña RIVAL
    def crear_tab_rival(self):
        widget = QWidget()
        v = QVBoxLayout(widget)
        v.setContentsMargins(2, 2, 2, 2)
        v.setSpacing(7)

        self.banner_proximo_rival = self._caja("BannerRival", C["violeta"])
        b = QVBoxLayout(self.banner_proximo_rival)
        b.setContentsMargins(14, 10, 14, 10)
        b.setSpacing(2)
        self.lbl_proximo_rival_titulo = lbl("⚔️ PRÓXIMO RIVAL: --", 15, C["txt"], True)
        self.lbl_recordatorio_guardado = lbl(
            "💾 Tras cada partido, guarda la partida en FM y pulsa 🔄 para actualizar al siguiente rival.",
            11.5, C["ambar_l"], True, wrap=True)
        b.addWidget(self.lbl_proximo_rival_titulo)
        b.addWidget(self.lbl_recordatorio_guardado)
        v.addWidget(self.banner_proximo_rival)

        self.lista_rival = ListaScroll(columnas_max=2, ancho_col=470)
        v.addWidget(self.lista_rival, 1)
        return widget

    def _crear_caja_apartado_rival(self, titulo, color_borde, lineas):
        caja = self._caja("CajaRival", color_borde)
        lay = QVBoxLayout(caja)
        lay.setContentsMargins(14, 10, 12, 10)
        lay.setSpacing(4)
        lay.addWidget(lbl(titulo, 12.5, color_borde, True, wrap=True))
        for texto in lineas:
            lay.addWidget(lbl(texto, 12, "#E5E7EB", wrap=True))
        return caja

    def _fila_nota_rival(self, texto, color, accion_txt, accion_tipo, cb, tooltip=""):
        fila = self._caja("FilaNota", color)
        lay = QHBoxLayout(fila)
        lay.setContentsMargins(12, 7, 8, 7)
        lay.setSpacing(8)
        lay.addWidget(lbl(texto, 11.5, "#E5E7EB", wrap=True), 1)
        lay.addWidget(boton(accion_txt, accion_tipo, 24, tooltip, size=10.5, cb=cb))
        return fila

    def renderizar_rival(self):
        self._reconstruir(self.lista_rival, self._llenar_rival)

    def _llenar_rival(self, lista):
        if not self.engine.tiene_partida_cargada():
            self.lbl_proximo_rival_titulo.setText("⚔️ PRÓXIMO RIVAL: SIN PARTIDA")
            lista.vacio("Carga una partida (.fm) para detectar tu próximo rival y ver el análisis.")
            return

        proximo = self.engine.obtener_proximo_rival()
        if not proximo:
            self.lbl_proximo_rival_titulo.setText("⚔️ PRÓXIMO RIVAL: NO DETECTADO")
            lista.vacio("No se ha encontrado un próximo partido pendiente en el save actual. Guarda la partida "
                        "en FM después de jugar/avanzar y pulsa 🔄 para actualizar.")
            return

        self.lbl_proximo_rival_titulo.setText(f"⚔️ PRÓXIMO RIVAL: {proximo.upper()}")
        informe = self.engine.analizar_rival(proximo)
        if not informe:
            lista.vacio(f"No se han encontrado datos de plantilla para {proximo}.")
            return

        ap1, ap2, ap3 = informe["apartado_1"], informe["apartado_2"], informe["apartado_3"]
        vigilar = [f"• {j['nombre']} ({j['posicion']}, {j['edad']}a · Niv {j['media_top3']}) — {j['rasgo_clave']}"
                   for j in ap1["jugadores_vigilar"]]
        lista.add(self._crear_caja_apartado_rival(
            f"1. DIAGNÓSTICO · NIVEL {ap1['nivel_estimado']} · EDAD {ap1['edad_media']}a", "#38BDF8",
            [f"Estilo: {ap1['estilo']} ({ap1['matiz_edad']})",
             f"Puntos fuertes: {' · '.join(ap1['amenazas'])}",
             f"Grietas: {' · '.join(ap1['grietas'])}", "A vigilar:", *vigilar]))
        lista.add(self._crear_caja_apartado_rival(
            "2. INSTRUCCIONES RECOMENDADAS", C["verde"],
            [f"Con balón: {ap2['con_balon']}", f"Sin balón: {ap2['sin_balon']}",
             f"Foco ofensivo: {ap2['foco_ataque']}", f"Marcaje / encimar: {ap2['marcaje_puntual']}"]))
        alerta_fisica = any("Baja condición" in a for a in ap3["alertas"])
        lista.add(self._crear_caja_apartado_rival(
            "3. DUELOS Y ALERTAS DE TU PLANTILLA", C["ambar"] if alerta_fisica else "#A855F7",
            [f"Choque: {ap3['duelo_general']}",
             *[f"⚠️ {a}" if "Baja condición" in a else f"✓ {a}" for a in ap3["alertas"]]]))

        lista.add(lbl("📝 NOTAS DEL RIVAL", 12.5, "#A855F7", True, extra="padding-top: 4px;"), full=True)
        lista.add(lbl("Recomendadas por el motor", 11.5, "#93C5FD", True), full=True)
        for nota in informe["notas_recomendadas"]:
            lista.add(self._fila_nota_rival(
                nota, "#38BDF8", "Guardar", "fantasma",
                lambda _=False, t=nota: self._guardar_nota_rival(proximo, t), "Guardar como nota propia"))

        lista.add(lbl("Tus notas", 11.5, C["verde_l"], True, extra="padding-top: 4px;"), full=True)
        fila_add = QWidget()
        fa = QHBoxLayout(fila_add)
        fa.setContentsMargins(0, 0, 0, 0)
        fa.setSpacing(6)
        self.txt_nueva_nota_rival = QLineEdit()
        self.txt_nueva_nota_rival.setPlaceholderText("Escribe una nota (ej. sufren a la espalda)...")
        self.txt_nueva_nota_rival.returnPressed.connect(self._on_add_nota_rival)
        fa.addWidget(self.txt_nueva_nota_rival, 1)
        fa.addWidget(boton("Añadir", "verde", 32, cb=self._on_add_nota_rival))
        lista.add(fila_add, full=True)

        propias = informe["notas_propias"]
        if not propias:
            lista.add(lbl("Sin notas propias guardadas para este rival.", 11.5, C["txt3"]), full=True)
        else:
            for idx, n_txt in enumerate(propias):
                lista.add(self._fila_nota_rival(
                    f"📌 {n_txt}", C["verde"], "✕", "peligro",
                    lambda _=False, i=idx: self._borrar_nota_rival(proximo, i), "Borrar nota"))

    def _on_add_nota_rival(self):
        if not hasattr(self, "txt_nueva_nota_rival"):
            return
        proximo = self.engine.obtener_proximo_rival()
        texto = self.txt_nueva_nota_rival.text().strip()
        if not proximo or not texto:
            return
        self._guardar_nota_rival(proximo, texto)

    def _guardar_nota_rival(self, nombre_rival, texto):
        self.engine.agregar_nota_rival(nombre_rival, texto)
        self.renderizar_rival()

    def _borrar_nota_rival(self, nombre_rival, indice):
        self.engine.eliminar_nota_rival(nombre_rival, indice)
        self.renderizar_rival()

    # ------------------------------------------------------------------ cierre
    def cerrar_aplicacion(self):
        self._guardar_geometria_usuario()
        self._guardar_preferencias()
        self.automatismo_activo = False
        _liberar_cursor()
        self.escudo_bloqueo.hide()
        if hasattr(self, "timer_vinculo"):
            self.timer_vinculo.stop()
        if hasattr(self, "hilo_tecla") and self.hilo_tecla.isRunning():
            self.hilo_tecla.requestInterruption()
            self.hilo_tecla.wait(500)
        if self.ventana_staff is not None:
            self.ventana_staff.close()
        self.orbe.close()
        self._fantasma.close()
        QApplication.quit()

    # ------------------------------------------------------------------ pestaña JUGADOR
    def crear_tab_jugador(self):
        contenido = QWidget()
        v = QVBoxLayout(contenido)
        v.setContentsMargins(4, 4, 8, 4)
        v.setSpacing(9)

        self.barra_acciones_jugador = QWidget()
        acc = QHBoxLayout(self.barra_acciones_jugador)
        acc.setContentsMargins(0, 0, 0, 0)
        acc.setSpacing(6)
        self.btn_volver_atras = boton("⬅ Volver", "neutro", 30, cb=self.volver_a_pestana_origen)
        self.btn_preseleccion_ficha = boton("+ Preselección", "cian", 30, cb=self.toggle_preseleccion_jugador_actual)
        self.btn_abrir_en_fm_ficha = boton("🎮 Abrir en FM", "verde", 30,
                                           "Buscar y abrir automáticamente a este jugador en Football Manager",
                                           cb=self.lanzar_jugador_actual_en_fm)
        acc.addWidget(self.btn_volver_atras)
        acc.addStretch()
        acc.addWidget(self.btn_preseleccion_ficha)
        acc.addWidget(self.btn_abrir_en_fm_ficha)
        for w in (self.btn_volver_atras, self.btn_preseleccion_ficha, self.btn_abrir_en_fm_ficha,
                  self.barra_acciones_jugador):
            w.hide()
        v.addWidget(self.barra_acciones_jugador)

        top = QHBoxLayout()
        self.lbl_nombre_jugador = lbl("NINGÚN JUGADOR ESCANEADO", 24, C["txt"], True, extra="letter-spacing: 1px;")
        self.lbl_badge_fuente = lbl("", 12, C["verde"], True)
        top.addWidget(self.lbl_nombre_jugador)
        top.addStretch()
        top.addWidget(self.lbl_badge_fuente)
        v.addLayout(top)

        self.lbl_micro_info = lbl("🦶 Pie: --   ·   📄 Contrato: --   ·   💚 Forma: --", 12.5, C["txt2"], True)
        v.addWidget(self.lbl_micro_info)

        columnas = QHBoxLayout()
        columnas.setSpacing(14)
        izq = QVBoxLayout()
        izq.setSpacing(8)
        der = QVBoxLayout()
        der.setSpacing(8)

        izq.addWidget(lbl("ESTADÍSTICAS", 11.5, "#A855F7", True, extra="letter-spacing: 1.2px;"))
        grid = QGridLayout()
        grid.setSpacing(8)
        self.stat_boxes = {}
        claves = [("PAC", "RITMO"), ("SHO", "TIRO"), ("PAS", "PASE"),
                  ("DRI", "REGATE"), ("DEF", "DEFENSA"), ("PHY", "FÍSICO")]
        for idx, (sigla, nombre) in enumerate(claves):
            caja = StatBox(f"{sigla} · {nombre}")
            self.stat_boxes[sigla] = caja
            grid.addWidget(caja, idx // 3, idx % 3)
        izq.addLayout(grid)

        caja_tactica = self._caja("CajaTactica", C["cian"])
        tac = QVBoxLayout(caja_tactica)
        tac.setContentsMargins(14, 11, 14, 11)
        tac.setSpacing(5)
        self.lbl_mejor_pos = lbl("📍 Mejor Posición: --", 13, "#38BDF8", True, wrap=True)
        self.lbl_mejor_rol = lbl("⚽ Con posesión: --", 13, "#C084FC", True, wrap=True)
        self.lbl_rol_sin = lbl("🛡️ Sin posesión: --", 12.5, "#93C5FD", True, wrap=True)
        self.lbl_entrenamiento = lbl("🏋️ Entrenar: Escanea un jugador para calcular su foco individual.",
                                     12.5, "#34D399", True, wrap=True)
        for w in (self.lbl_mejor_pos, self.lbl_mejor_rol, self.lbl_rol_sin, self.lbl_entrenamiento):
            tac.addWidget(w)
        izq.addWidget(caja_tactica)
        izq.addStretch()

        self.caja_semaforo = self._caja("CajaSemaforo", "#7C3AED")
        sem = QVBoxLayout(self.caja_semaforo)
        sem.setContentsMargins(15, 12, 15, 12)
        sem.setSpacing(4)
        self.lbl_sem_titulo = lbl("DIAGNÓSTICO DE JUGADOR", 14, "#A855F7", True, wrap=True)
        self.lbl_sem_precio = lbl("Abre un perfil en FM26 y pulsa F9, o elige un jugador en la pestaña Plantilla.",
                                  12.5, C["txt"], True, wrap=True)
        self.lbl_sem_consejo = lbl("Te diré su mejor posición y rol, cómo entrenarle y si te conviene fichar, "
                                   "renovar o vender. ¿Primera vez? Abre la pestaña ❓ Ayuda.",
                                   12.5, "#D1D5DB", wrap=True)
        self.lbl_sem_explica = lbl("", 12, C["verde_l"], wrap=True)
        self.lbl_sem_explica.hide()
        self.lbl_cara_a_cara = lbl("", 12, C["ambar_l"], True, wrap=True)
        self.lbl_cara_a_cara.hide()
        for w in (self.lbl_sem_titulo, self.lbl_sem_precio, self.lbl_sem_consejo, self.lbl_sem_explica,
                  self.lbl_cara_a_cara):
            sem.addWidget(w)
        der.addWidget(self.caja_semaforo)

        self.caja_contrato_ficha = self._caja("CajaContrato", "#A855F7")
        con = QVBoxLayout(self.caja_contrato_ficha)
        con.setContentsMargins(15, 11, 15, 11)
        con.setSpacing(3)
        self.lbl_contrato_estado = lbl("📄 CONTRATO: --", 13, "#A855F7", True)
        self.lbl_contrato_motivo = lbl("Selecciona un jugador de tu plantilla para ver la recomendación contractual.",
                                       12, "#D1D5DB", wrap=True)
        con.addWidget(self.lbl_contrato_estado)
        con.addWidget(self.lbl_contrato_motivo)
        self.caja_contrato_ficha.hide()
        der.addWidget(self.caja_contrato_ficha)
        der.addStretch()

        columnas.addLayout(izq, 5)
        columnas.addLayout(der, 6)
        v.addLayout(columnas)
        v.addStretch()
        return self._scroll_contenedor(contenido)

    def mostrar_ficha_jugador(self, datos, mostrar_volver=False):
        self.jugador_actual = datos
        es_portero = datos.get("mejor_posicion", "").startswith("POR")
        es_externo = bool(datos.get("es_externo"))
        tiene_nombre_valido = bool(datos.get("nombre") and datos.get("nombre") != "Jugador Detectado")

        self._actualizar_visibilidad_acciones_jugador(
            mostrar_volver=mostrar_volver, mostrar_fm=tiene_nombre_valido,
            mostrar_presec=es_externo and bool(self.uid_jugador_actual))
        self._refrescar_boton_preseleccion()

        etiquetas_gk = {"PAC": "EST · ESTIRADA", "SHO": "PAR · PARADAS", "PAS": "SAQ · SAQUES",
                        "DRI": "REF · REFLEJOS", "DEF": "VEL · VELOCIDAD", "PHY": "COL · COLOCACIÓN"}
        etiquetas_out = {"PAC": "PAC · RITMO", "SHO": "SHO · TIRO", "PAS": "PAS · PASE",
                         "DRI": "DRI · REGATE", "DEF": "DEF · DEFENSA", "PHY": "PHY · FÍSICO"}
        mapa = etiquetas_gk if es_portero else etiquetas_out
        for k, caja in self.stat_boxes.items():
            caja.set_titulo(mapa[k])

        nombre = datos.get("nombre", "Jugador")
        edad = datos.get("edad")
        self.lbl_nombre_jugador.setText(f"{nombre.upper()}{f' ({edad})' if edad else ''}")
        fuente = datos.get("fuente", "OCR")
        self.lbl_badge_fuente.setText(f"[{fuente}]")
        self.lbl_badge_fuente.setStyleSheet(qss_lbl(12, "#38BDF8" if es_externo else C["verde"], True))
        self._refrescar_micro_info(datos)

        fifa = datos.get("fifa", {})
        for k, caja in self.stat_boxes.items():
            caja.set_valor(fifa.get(k, "--"))

        self.lbl_mejor_pos.setText(f"📍 Mejor Posición: {datos.get('mejor_posicion', '--')}")
        self.lbl_mejor_rol.setText(f"⚽ Con posesión: {datos.get('mejor_rol', '--')}")
        self.lbl_rol_sin.setText(f"🛡️ Sin posesión: {datos.get('rol_sin_posesion', '--')}")
        self.lbl_entrenamiento.setText(f"🏋️ Entrenar: {datos.get('entrenamiento', '--')}")

        sem_color = datos.get("semaforo_color", "#A855F7")
        self._estilo_caja(self.caja_semaforo, "CajaSemaforo", sem_color)
        self.lbl_sem_titulo.setText(datos.get("semaforo_titulo", "DIAGNÓSTICO DE JUGADOR"))
        self.lbl_sem_titulo.setStyleSheet(qss_lbl(14, sem_color, True))
        self.lbl_sem_precio.setText(datos.get("texto_precio", ""))
        self.lbl_sem_consejo.setText(datos.get("consejo", ""))

        cara = datos.get("cara_a_cara", "")
        self.lbl_cara_a_cara.setText(cara)
        self.lbl_cara_a_cara.setVisible(bool(cara))

        recomp = datos.get("recomp_contractual")
        if recomp and not es_externo:
            c_rec = recomp.get("color", "#A855F7")
            self._estilo_caja(self.caja_contrato_ficha, "CajaContrato", c_rec)
            self.lbl_contrato_estado.setText(f"📄 CONTRATO: {recomp.get('etiqueta_corta', '--')}")
            self.lbl_contrato_estado.setStyleSheet(qss_lbl(13, c_rec, True))
            self.lbl_contrato_motivo.setText(recomp.get("motivo", ""))
            self.caja_contrato_ficha.show()
        else:
            self.caja_contrato_ficha.hide()
        self._actualizar_explicacion_ficha()
        fade_in(self.caja_semaforo, 260)

    def _refrescar_micro_info(self, datos):
        pie = datos.get("pie_habil", "--")
        contrato = datos.get("contrato_fin", "--")
        cond = datos.get("condicion", "--")
        cond_txt = f"{cond}%" if isinstance(cond, (int, float)) else str(cond)
        self.lbl_micro_info.setText(f"🦶 Pie: {pie}   ·   📄 Contrato: {contrato}   ·   💚 Forma: {cond_txt}")

    def _actualizar_visibilidad_acciones_jugador(self, mostrar_volver=False, mostrar_fm=False, mostrar_presec=False):
        self.btn_volver_atras.setVisible(mostrar_volver)
        self.btn_abrir_en_fm_ficha.setVisible(mostrar_fm)
        self.btn_preseleccion_ficha.setVisible(mostrar_presec)
        self.barra_acciones_jugador.setVisible(mostrar_volver or mostrar_fm or mostrar_presec)

    def volver_a_pestana_origen(self):
        self.tabs.setCurrentIndex(self.tab_origen_jugador if self.tab_origen_jugador is not None else 1)

    # ------------------------------------------------------------------ pestaña PLANIFICADOR
    def crear_tab_planificador(self):
        widget = QWidget()
        v = QVBoxLayout(widget)
        v.setContentsMargins(2, 2, 2, 2)
        v.setSpacing(7)

        self.lbl_resumen_planificador = lbl("Radiografía de demarcaciones conectada con Focos.", 12, "#A855F7",
                                            True, wrap=True)
        v.addWidget(self.lbl_resumen_planificador)

        self.botones_filtro_plan = {}
        v.addLayout(self._fila_chips(
            [("todos", "Todos"), ("carencias", "Carencias"), ("cesiones", "Cesión/Relevo"),
             ("estado", "Físico/Cont.")],
            self.cambiar_filtro_planificador, self.botones_filtro_plan))
        self._pintar_chips(self.botones_filtro_plan, self.filtro_planificador)

        self.lista_planificador = ListaScroll(columnas_max=2, ancho_col=430)
        v.addWidget(self.lista_planificador, 1)
        return widget

    def cambiar_filtro_planificador(self, filtro_clave):
        self.filtro_planificador = filtro_clave
        self._pintar_chips(self.botones_filtro_plan, filtro_clave)
        self.renderizar_planificador()

    def abrir_perfil_desde_planificador(self, uid_jugador):
        self._abrir_perfil(uid_jugador, 2, "⬅ Planificador", ocr_contrato=False)

    def renderizar_planificador(self):
        self._reconstruir(self.lista_planificador, self._llenar_planificador)

    def _llenar_planificador(self, lista):
        if not self.engine.tiene_partida_cargada():
            self.lbl_resumen_planificador.setText("Carga una partida (.fm) para ver la radiografía.")
            lista.vacio("Sin partida cargada.")
            return

        datos = self.engine.obtener_radiografia_planificador()
        carencias = sum(1 for d in datos if d["severidad"] != "ok")
        cesiones = sum(1 for d in datos if d["tiene_cesion_relevo"])
        alertas = sum(1 for d in datos if d["tiene_alerta_estado"])
        self.lbl_resumen_planificador.setText(
            f"Alertas: {carencias}/{len(datos)}  ·  Cesión/Relevo: {cesiones}  ·  Físico/Cont.: {alertas}")

        f = self.filtro_planificador
        if f == "carencias":
            filtrados = [d for d in datos if d["severidad"] != "ok"]
        elif f == "cesiones":
            filtrados = [d for d in datos if d["tiene_cesion_relevo"]]
        elif f == "estado":
            filtrados = [d for d in datos if d["tiene_alerta_estado"]]
        else:
            filtrados = datos

        if not filtrados:
            lista.vacio("No hay demarcaciones que cumplan este filtro ahora mismo.")
            return
        for item in filtrados:
            card = TarjetaDemarcacionPlanificador(item)
            card.solicitar_foco.connect(self.ir_a_foco_desde_planificador)
            card.abrir_jugador.connect(self.abrir_perfil_desde_planificador)
            lista.add(card)

    def ir_a_foco_desde_planificador(self, foco_dict):
        self.engine.registrar_guia_foco_planificador(foco_dict)
        self.solo_chollos_ojeo = False
        self._actualizar_estilo_chollos_ojeo()
        self.modo_ojeo = "recomendaciones"
        self._actualizar_estilos_submodo_ojeo()
        self._sucio.discard(4)
        self.tabs.setCurrentIndex(4)
        self.refrescar_vista_ojeo()

        clave = foco_dict.get("id") or f"{foco_dict.get('pos')}|{foco_dict.get('rol')}"
        for w in self.lista_ojeo.widgets():
            if isinstance(w, TarjetaFocoRecomendado):
                clave_w = w.foco.get("id") or f"{w.foco.get('pos')}|{w.foco.get('rol')}"
                if clave_w == clave:
                    w.expandir()
                    QTimer.singleShot(60, lambda tar=w: self.lista_ojeo.ensureWidgetVisible(tar))
                    break

    # ------------------------------------------------------------------ pestaña OJEO
    def crear_tab_ojeo(self):
        widget = QWidget()
        v = QVBoxLayout(widget)
        v.setContentsMargins(2, 2, 2, 2)
        v.setSpacing(7)

        fila_modos = QHBoxLayout()
        fila_modos.setSpacing(6)
        self.btn_sub_buscar = boton("🔎 Buscar", "chip_off", 30, size=12, cb=lambda: self.cambiar_modo_ojeo("buscador"))
        self.btn_sub_recom = boton("🎯 Focos", "chip_off", 30, size=12,
                                   cb=lambda: self.cambiar_modo_ojeo("recomendaciones"))
        self.btn_sub_presec = boton("📌 Preselección", "chip_off", 30, size=12,
                                    cb=lambda: self.cambiar_modo_ojeo("preseleccion"))
        for b in (self.btn_sub_buscar, self.btn_sub_recom, self.btn_sub_presec):
            fila_modos.addWidget(b)
        fila_modos.addStretch()
        v.addLayout(fila_modos)

        self.panel_buscador_ojeo = QWidget()
        bl = QHBoxLayout(self.panel_buscador_ojeo)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(6)
        self.txt_buscar_ojeo = QLineEdit()
        self.txt_buscar_ojeo.setPlaceholderText("Escribe nombre, club o posición...")
        self.txt_buscar_ojeo.textChanged.connect(lambda _t: self._timer_busqueda.start(180))
        bl.addWidget(self.txt_buscar_ojeo, 1)
        bl.addWidget(boton("✕", "neutro", 32, "Limpiar búsqueda", 36, 12, cb=self._limpiar_busqueda_ojeo))
        v.addWidget(self.panel_buscador_ojeo)

        self.panel_recom_ojeo = QWidget()
        rl = QHBoxLayout(self.panel_recom_ojeo)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(6)
        self.btn_chollos_ojeo = boton("💎 Libres / Últ. año", "chip_off", 30, size=12, cb=self.toggle_chollos_ojeo)
        self.btn_nuevo_foco_manual = boton("+ Añadir foco", "fantasma", 30, size=12, cb=self._toggle_form_foco_manual)
        rl.addWidget(self.btn_chollos_ojeo)
        rl.addWidget(self.btn_nuevo_foco_manual)
        rl.addStretch()
        self.panel_recom_ojeo.hide()
        v.addWidget(self.panel_recom_ojeo)

        self.caja_form_foco_manual = self._caja("FormFoco", C["violeta"])
        fm = QVBoxLayout(self.caja_form_foco_manual)
        fm.setContentsMargins(12, 10, 12, 10)
        fm.setSpacing(6)
        f1 = QHBoxLayout()
        f1.setSpacing(6)
        self.txt_manual_titulo = QLineEdit()
        self.txt_manual_titulo.setPlaceholderText("Nombre del foco (ej: Promesas Sub-20)...")
        self.combo_manual_pos = QComboBox()
        self.combo_manual_pos.addItems(["CUALQ", "POR", "DFC", "LI", "LD", "MCD", "MC", "MCO", "EI", "ED", "DC"])
        self.combo_manual_pos.setFixedWidth(86)
        f1.addWidget(self.txt_manual_titulo, 1)
        f1.addWidget(self.combo_manual_pos)
        f2 = QHBoxLayout()
        f2.setSpacing(6)
        self.txt_manual_notas = QLineEdit()
        self.txt_manual_notas.setPlaceholderText("Edad / Estrellas / Prioridad (ej: 15-20, 4⭐ pot, Alta)...")
        f2.addWidget(self.txt_manual_notas, 1)
        f2.addWidget(boton("Guardar", "verde", 32, cb=self._guardar_foco_manual))
        fm.addLayout(f1)
        fm.addLayout(f2)
        self.caja_form_foco_manual.hide()
        v.addWidget(self.caja_form_foco_manual)

        self.lbl_info_ojeo = lbl("Escribe un nombre para comprobar viabilidad directa.", 11.5, C["txt2"], wrap=True)
        v.addWidget(self.lbl_info_ojeo)

        self.lista_ojeo = ListaScroll(columnas_max=2, ancho_col=430)
        v.addWidget(self.lista_ojeo, 1)

        self._actualizar_estilos_submodo_ojeo()
        self._actualizar_estilo_chollos_ojeo()
        return widget

    def _toggle_form_foco_manual(self):
        self.form_manual_abierto = not self.form_manual_abierto
        visible = self.form_manual_abierto and self.modo_ojeo == "recomendaciones"
        self.caja_form_foco_manual.setVisible(visible)
        if visible:
            fade_in(self.caja_form_foco_manual, 200)

    def _guardar_foco_manual(self):
        titulo = self.txt_manual_titulo.text().strip()
        if not titulo:
            return
        pos = self.combo_manual_pos.currentText()
        notas = self.txt_manual_notas.text().strip() or "Foco personalizado"
        foco_obj = {"id": f"MANUAL|{pos}|{titulo.lower()}", "pos": pos, "titulo": titulo,
                    "rol": "Personalizado", "filtros": notas}
        self.engine.registrar_foco_creado(foco_obj)
        self.txt_manual_titulo.clear()
        self.txt_manual_notas.clear()
        self.form_manual_abierto = False
        self.caja_form_foco_manual.hide()
        self.refrescar_vista_ojeo()
        self._invalidar(2)

    def _limpiar_busqueda_ojeo(self):
        self._timer_busqueda.stop()
        self.txt_buscar_ojeo.blockSignals(True)
        self.txt_buscar_ojeo.clear()
        self.txt_buscar_ojeo.blockSignals(False)
        self.refrescar_vista_ojeo()

    def _actualizar_estilos_submodo_ojeo(self):
        for modo, btn in (("buscador", self.btn_sub_buscar), ("recomendaciones", self.btn_sub_recom),
                          ("preseleccion", self.btn_sub_presec)):
            btn.setStyleSheet(estilo_boton("chip_on" if self.modo_ojeo == modo else "chip_off", 12))
        self.panel_buscador_ojeo.setVisible(self.modo_ojeo == "buscador")
        self.panel_recom_ojeo.setVisible(self.modo_ojeo == "recomendaciones")
        if self.modo_ojeo != "recomendaciones":
            self.caja_form_foco_manual.hide()
        else:
            self.caja_form_foco_manual.setVisible(self.form_manual_abierto)

    def _actualizar_estilo_chollos_ojeo(self):
        self.btn_chollos_ojeo.setStyleSheet(estilo_boton("verde" if self.solo_chollos_ojeo else "chip_off", 12))

    def cambiar_modo_ojeo(self, modo):
        self.modo_ojeo = modo
        self._actualizar_estilos_submodo_ojeo()
        self.refrescar_vista_ojeo()

    def toggle_chollos_ojeo(self):
        self.solo_chollos_ojeo = not self.solo_chollos_ojeo
        self._actualizar_estilo_chollos_ojeo()
        self.refrescar_vista_ojeo()

    def _construir_guia_foco_fm26(self, foco):
        titulo = str(foco.get("titulo", ""))
        motivo = str(foco.get("motivo", ""))
        filtros = str(foco.get("filtros", ""))
        pos = str(foco.get("pos", "Cualquiera")).upper()
        rol = str(foco.get("rol", "Cualquier rol"))

        m_edad = re.search(r"Edad\s*m[aá]x:\s*(\d+)", titulo)
        if not m_edad:
            m_edad = re.search(r"<=?\s*(\d+)\s*a[nñ]os", filtros)
        edad_max = int(m_edad.group(1)) if m_edad else 24

        es_promesa = ("promesa" in titulo.lower()) or ("promesa" in motivo.lower()) or (edad_max <= 21)
        es_urgente = ("sin titulares" in motivo.lower()) or ("sin efectivos" in motivo.lower()) \
            or ("urgente" in motivo.lower()) or ("refuerzo" in motivo.lower())

        if es_promesa:
            edad_txt = f"15 a {min(edad_max, 20)} años"
            ca_txt = "1.5 ⭐ – 2.0 ⭐ (flexible para jóvenes)"
            cp_txt = "4.0 ⭐ – 4.5 ⭐ (alto techo)"
            prio_txt = "Estándar (o Máxima si falta fondo)"
        elif es_urgente:
            edad_txt = f"18 a {edad_max} años"
            ca_txt = "3.0 ⭐ – 3.5 ⭐ (rendimiento inmediato)"
            cp_txt = "3.5 ⭐ – 4.0 ⭐"
            prio_txt = "Máxima"
        else:
            edad_txt = f"17 a {edad_max} años"
            ca_txt = "2.5 ⭐ – 3.0 ⭐"
            cp_txt = "3.5 ⭐ – 4.0 ⭐"
            prio_txt = "Estándar"

        pos_detalle = f"{pos} (o 'Cualquier posición' si buscas amplitud)" if pos != "CUALQ" else "Cualquier posición"
        return {"posicion": pos_detalle, "rol": rol, "edad": edad_txt, "calidad_actual": ca_txt,
                "calidad_potencial": cp_txt, "prioridad": prio_txt}

    def _ir_a_pantalla_focos_fm(self, foco):
        hwnd = self._buscar_ventana_fm(forzar=True)
        if not hwnd:
            self._estado("Abre Football Manager primero", "warn")
            return
        if hasattr(self, "hilo_ir_focos_fm") and self.hilo_ir_focos_fm.isRunning():
            return
        self._estado("Abriendo focos de contratación en FM26…", "info")
        self.hilo_ir_focos_fm = IrAFocosEnFMThread(hwnd)
        self.hilo_ir_focos_fm.solicitar_escudo.connect(self._gestionar_escudo)
        self.hilo_ir_focos_fm.terminado.connect(self._on_ir_focos_fm_resultado)
        self.hilo_ir_focos_fm.start()

    def _on_ir_focos_fm_resultado(self, ok, mensaje):
        self._restaurar_tras_automatismo()
        self._estado(mensaje if ok else mensaje, "ok" if ok else "warn")

    def _confirmar_foco_creado_por_usuario(self, foco):
        registrado = self.engine.registrar_foco_creado(foco)
        self.refrescar_vista_ojeo()
        self._invalidar(2)
        self._estado(f"Foco registrado: {registrado.get('titulo', '')}", "ok")

    def _quitar_foco_creado(self, foco_id):
        self.engine.eliminar_foco_creado(foco_id)
        self.refrescar_vista_ojeo()
        self._invalidar(2)

    def refrescar_vista_ojeo(self):
        if not hasattr(self, "lista_ojeo"):
            return
        self._reconstruir(self.lista_ojeo, self._llenar_ojeo)

    def _llenar_ojeo(self, lista):
        if not self.engine.tiene_partida_cargada():
            lista.vacio("Carga una partida (.fm) para buscar jugadores, ver guías de focos o gestionar preselección.")
            return

        if self.modo_ojeo == "buscador":
            texto = self.txt_buscar_ojeo.text().strip()
            if not texto:
                self.lbl_info_ojeo.setText("Escribe un nombre o club para comprobar viabilidad directa.")
                lista.vacio("Empieza a escribir para filtrar entre los jugadores de la partida.")
                return
            try:
                candidatos = self.engine.buscar_candidatos_ojeo(texto_busqueda=texto)
            except Exception as e:
                self.lbl_info_ojeo.setText("Error en la búsqueda")
                lista.vacio(f"No se pudo completar la búsqueda: {e}", C["rojo"])
                return
            candidatos = list(candidatos or [])[:80]
            self.lbl_info_ojeo.setText(f"Resultados para '{texto}': {len(candidatos)}")
            if not candidatos:
                lista.vacio("Sin coincidencias en la base de datos de la partida.")
                return
            for cand in candidatos:
                self._agregar_tarjeta_candidato_ojeo(lista, cand)

        elif self.modo_ojeo == "recomendaciones":
            if self.solo_chollos_ojeo:
                try:
                    chollos = self.engine.buscar_candidatos_ojeo(solo_chollos=True)
                except Exception as e:
                    self.lbl_info_ojeo.setText("Error al buscar agentes libres o último año")
                    lista.vacio(f"No se pudo completar la búsqueda: {e}", C["rojo"])
                    return
                chollos = list(chollos or [])[:80]
                self.lbl_info_ojeo.setText(f"Agentes libres / último año útiles: {len(chollos)}")
                if not chollos:
                    lista.vacio("No se han detectado agentes libres o contratos por acabar que mejoren tu plantilla.")
                    return
                for cand in chollos:
                    self._agregar_tarjeta_candidato_ojeo(lista, cand)
                return

            focos_creados = self.engine.obtener_focos_creados()
            recomendaciones = self.engine.generar_recomendaciones_focos()
            creados_ids = {(f.get("id") or f"{f.get('pos')}|{f.get('rol')}") for f in focos_creados}
            pendientes = [f for f in recomendaciones
                          if (f.get("id") or f"{f.get('pos')}|{f.get('rol')}") not in creados_ids]
            self.lbl_info_ojeo.setText(f"Activos: {len(focos_creados)}  ·  Guías listas: {len(pendientes)}")

            lista.add(lbl("FOCOS ACTIVOS EN SEGUIMIENTO", 11.5, C["verde"], True), full=True)
            if not focos_creados:
                lista.add(lbl("Sin focos registrados. Despliega una guía abajo o usa '+ Añadir foco'.", 12,
                              C["txt3"], wrap=True, extra="padding: 4px 2px;"), full=True)
            else:
                for fc in focos_creados:
                    caja = self._caja("FocoActivo", C["verde"])
                    lay = QVBoxLayout(caja)
                    lay.setContentsMargins(13, 9, 10, 9)
                    lay.setSpacing(3)
                    top_c = QHBoxLayout()
                    top_c.addWidget(lbl(f"✅ {fc.get('titulo', '')}", 12.5, C["txt"], True))
                    top_c.addStretch()
                    foco_id = fc.get("id", "")
                    top_c.addWidget(boton("✕", "peligro", 24, "Quitar foco del seguimiento", 28, 11,
                                          cb=lambda _=False, fid=foco_id: self._quitar_foco_creado(fid)))
                    lay.addLayout(top_c)
                    lay.addWidget(lbl(f"[{fc.get('pos', 'CUALQ')}] {fc.get('rol', '')}  ·  {fc.get('filtros', '')}",
                                      11.5, "#A7F3D0", wrap=True))
                    lista.add(caja)

            lista.add(lbl("GUÍAS DE FOCOS PARA CREAR EN FM26", 11.5, "#A855F7", True, extra="padding-top: 6px;"),
                      full=True)
            if not pendientes:
                lista.add(lbl("No hay más guías pendientes. Pulsa '🎯 Foco' en Planificador o '+ Añadir foco'.", 12.5,
                              C["verde"], wrap=True, extra="padding: 8px;"), full=True)
            else:
                for foco in pendientes:
                    tarjeta = TarjetaFocoRecomendado(foco, self._construir_guia_foco_fm26(foco))
                    tarjeta.ir_a_focos.connect(self._ir_a_pantalla_focos_fm)
                    tarjeta.marcar_creado.connect(self._confirmar_foco_creado_por_usuario)
                    lista.add(tarjeta)

        elif self.modo_ojeo == "preseleccion":
            lista_pre = self.engine.obtener_preseleccion_detallada()
            self.lbl_info_ojeo.setText(f"Jugadores en tu preselección: {len(lista_pre)}")
            if not lista_pre:
                lista.vacio("Aún no tienes jugadores guardados. Abre cualquier jugador externo y pulsa '+ Preselección'.")
                return
            for cand in lista_pre:
                self._agregar_tarjeta_candidato_ojeo(lista, cand, en_preseleccion=True)

    def _agregar_tarjeta_candidato_ojeo(self, lista, cand, en_preseleccion=False):
        uid = cand["uid"]
        nombre_completo = cand.get("full_name") or cand["nombre"]
        stats = "  ".join(f"{k}:{v}" for k, v in cand["top3"])
        botones = [
            ("Perfil ➔", "fantasma", lambda _=False, u=uid: self.abrir_perfil_desde_ojeo(u), ""),
            ("🎮 FM", "verde", lambda _=False, u=uid, n=nombre_completo: self.abrir_desde_ojeo_y_fm(u, n),
             "Abrir jugador en Football Manager"),
        ]
        if en_preseleccion:
            botones.append(("✕", "peligro", lambda _=False, u=uid: self._quitar_de_preseleccion(u),
                            "Quitar de preselección"))
        card = TarjetaJugador(
            uid, cand["estado_color"], cand["posicion"], f"{cand['nombre']} ({cand['edad']})",
            f"{cand['club']}  ·  {stats}  ·  ~{cand['valor_m']}M", cand["estado_txt"], cand["estado_color"],
            botones=botones)
        card.clic_jugador.connect(self.abrir_perfil_desde_ojeo)
        lista.add(card)

    def _quitar_de_preseleccion(self, uid_jugador):
        self.engine.alternar_preseleccion(uid_jugador)
        self.refrescar_vista_ojeo()
        if self.jugador_actual and str(self.uid_jugador_actual) == str(uid_jugador):
            self._refrescar_boton_preseleccion()

    def abrir_perfil_desde_ojeo(self, uid_jugador, saltar_a_fm=False):
        self._abrir_perfil(uid_jugador, 4, "⬅ Volver a Ojeo", saltar_a_fm)

    def abrir_desde_ojeo_y_fm(self, uid_jugador, nombre_completo):
        self.abrir_perfil_desde_ojeo(uid_jugador, saltar_a_fm=True)

    def toggle_preseleccion_jugador_actual(self):
        if not self.uid_jugador_actual:
            return
        self.engine.alternar_preseleccion(self.uid_jugador_actual)
        self._refrescar_boton_preseleccion()
        self._invalidar(4)

    def _refrescar_boton_preseleccion(self):
        es_externo = bool(self.jugador_actual and self.jugador_actual.get("es_externo"))
        if not es_externo or not self.uid_jugador_actual:
            self.btn_preseleccion_ficha.hide()
            return
        if self.engine.esta_en_preseleccion(self.uid_jugador_actual):
            self.btn_preseleccion_ficha.setText("★ Preseleccionado")
            self.btn_preseleccion_ficha.setStyleSheet(estilo_boton("fantasma", 12))
        else:
            self.btn_preseleccion_ficha.setText("+ Preselección")
            self.btn_preseleccion_ficha.setStyleSheet(estilo_boton("cian", 12))
        self.btn_preseleccion_ficha.show()

    # ------------------------------------------------------------------ automatización de FM26
    def lanzar_jugador_actual_en_fm(self):
        if not self.jugador_actual:
            return
        nombre_obj = self.jugador_actual.get("full_name") or self.jugador_actual.get("nombre")
        if not nombre_obj or nombre_obj == "Jugador Detectado":
            self._estado("Nombre no detectado para buscar en FM", "warn")
            return
        self.ejecutar_salto_a_fm(nombre_obj, escanear_contrato_tras_abrir=True)

    def _gestionar_escudo(self, mostrar):
        if mostrar:
            self.automatismo_activo = True
            self._actualizar_bloqueo_clics(False)
            self._detener_animaciones()
            self.hide()
            self.orbe.hide()
            self.escudo_bloqueo.show()
            self.escudo_bloqueo.raise_()
            QApplication.processEvents()
        else:
            self._restaurar_tras_automatismo()

    def _restaurar_tras_automatismo(self):
        """Idempotente: libera el ratón y devuelve el panel expandido tras automatizar FM26."""
        self.automatismo_activo = False
        _liberar_cursor()
        self.escudo_bloqueo.hide()
        self.plegado = False
        self.orbe.hide()
        self._detener_animaciones()
        self.setGeometry(self._rect_destino())
        self.setWindowOpacity(0.0)
        self.show()
        self.raise_()
        a = QPropertyAnimation(self, b"windowOpacity", self)
        a.setDuration(220)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.finished.connect(lambda: self.setWindowOpacity(1.0))
        a.start()
        self._anim_ventana = a

    def ejecutar_salto_a_fm(self, nombre_jugador, escanear_contrato_tras_abrir=False):
        if not nombre_jugador:
            return
        if hasattr(self, "hilo_salto_fm") and self.hilo_salto_fm.isRunning():
            return
        hwnd = self._buscar_ventana_fm(forzar=True)
        if not hwnd:
            self._estado("Abre Football Manager primero", "warn")
            return
        self._escanear_contrato_pendiente = escanear_contrato_tras_abrir
        self._estado(f"Buscando a {nombre_jugador.upper()} en FM…", "info")
        self.hilo_salto_fm = AbrirJugadorEnFMThread(nombre_jugador, hwnd)
        self.hilo_salto_fm.solicitar_escudo.connect(self._gestionar_escudo)
        self.hilo_salto_fm.terminado.connect(self._on_salto_fm_resultado)
        self.hilo_salto_fm.start()

    def _on_salto_fm_resultado(self, ok, mensaje):
        self._restaurar_tras_automatismo()
        if ok:
            self._estado(mensaje, "ok")
            if (getattr(self, "_escanear_contrato_pendiente", False) and self.jugador_actual
                    and self.jugador_actual.get("contrato_fin") == "--" and self.uid_jugador_actual):
                self._lanzar_ocr_contrato_fondo(self.uid_jugador_actual, delay_seg=1.2)
        else:
            self._estado(mensaje, "warn")
        self._escanear_contrato_pendiente = False

    def _lanzar_ocr_contrato_fondo(self, uid_jugador, delay_seg=2.4):
        if hasattr(self, "hilo_contrato_fondo") and self.hilo_contrato_fondo.isRunning():
            return
        self.hilo_contrato_fondo = EscanearContratoFondoThread(uid_jugador, delay_seg=delay_seg)
        self.hilo_contrato_fondo.antes_captura.connect(self._ocultar_para_captura)
        self.hilo_contrato_fondo.despues_captura.connect(self._restaurar_tras_captura)
        self.hilo_contrato_fondo.contrato_detectado.connect(self._on_contrato_detectado)
        self.hilo_contrato_fondo.start()

    def _on_contrato_detectado(self, uid_jugador, contrato_nuevo):
        for item in self.engine.players_cache:
            if str(item.get("uid")) == str(uid_jugador):
                item["contrato_fin"] = contrato_nuevo
                break
        self.engine.invalidar_cache_derivada()
        if self.jugador_actual and str(self.uid_jugador_actual) == str(uid_jugador):
            self.jugador_actual["contrato_fin"] = contrato_nuevo
            self._refrescar_micro_info(self.jugador_actual)

    # ------------------------------------------------------------------ pestaña PLANTILLA
    def crear_tab_plantilla(self):
        widget = QWidget()
        v = QVBoxLayout(widget)
        v.setContentsMargins(2, 2, 2, 2)
        v.setSpacing(7)
        self.lbl_resumen_plantilla = lbl("Cargando tu plantilla desde la partida guardada…", 12, C["cian"], True)
        v.addWidget(self.lbl_resumen_plantilla)
        self.lista_plantilla = ListaScroll(columnas_max=2, ancho_col=430)
        v.addWidget(self.lista_plantilla, 1)
        return widget

    def seleccionar_archivo_fm(self):
        inicio = sugerir_partida(self.engine.ruta_fm)  # detecta Documentos/OneDrive y el guardado más reciente
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar partida guardada de FM26", inicio, "Partidas FM (*.fm);;Todos los archivos (*.*)")
        if not ruta:
            return
        self._estado("Leyendo y guardando en memoria…", "warn")
        self.hilo_carga = CargarPartidaThread(self.engine, ruta)
        self.hilo_carga.terminado.connect(self._on_partida_cargada)
        self.hilo_carga.error.connect(self._on_error_partida)
        self.hilo_carga.start()

    # ------------------------------------------------------------------ vigilancia del guardado
    UMBRAL_AVISO_GUARDADO_H = 6      # a partir de cuántas horas se avisa de que el guardado es antiguo

    def iniciar_vigilancia_guardado(self):
        self._marca_guardado = None      # (mtime, tamaño) visto en la última comprobación
        self._ultimo_auto = 0.0
        self._timer_guardado = QTimer(self)
        self._timer_guardado.timeout.connect(self._vigilar_guardado)
        self._timer_guardado.start(5000)

    def _on_autorecarga(self, activo):
        self.engine.config["autorecarga"] = bool(activo)
        try:
            guardar_config(self.engine.config)
        except Exception:
            pass

    @staticmethod
    def _texto_antiguedad(horas):
        if horas < 1:
            return "menos de 1 h"
        if horas < 48:
            return f"{int(horas)} h"
        return f"{int(horas // 24)} días"

    def _vigilar_guardado(self):
        ruta = self.engine.ruta_fm
        try:
            st = Path(ruta).stat() if ruta else None
        except OSError:
            st = None
        if st is None:
            self.lbl_aviso_guardado.setVisible(False)
            return

        # 1) aviso discreto si el guardado es viejo
        horas = (time.time() - st.st_mtime) / 3600.0
        if horas >= self.UMBRAL_AVISO_GUARDADO_H:
            self.lbl_aviso_guardado.setText(f"⚠ Guardado de hace {self._texto_antiguedad(horas)}")
            self.lbl_aviso_guardado.setToolTip("Si has jugado desde entonces, guarda en FM: el panel solo ve lo guardado.")
            self.lbl_aviso_guardado.setVisible(True)
        else:
            self.lbl_aviso_guardado.setVisible(False)

        # 2) recarga automática al detectar un guardado nuevo (cuando el archivo ya no cambia)
        if not self.engine.config.get("autorecarga", True) or not self._db_lista:
            return
        if self.automatismo_activo or self.escaneando or self._en_captura:
            return
        hilo = getattr(self, "hilo_carga", None)
        if hilo is not None and hilo.isRunning():
            return
        if st.st_mtime <= (self.engine.ultima_modificacion or 0) + 0.5:
            self._marca_guardado = None
            return
        marca = (st.st_mtime, st.st_size)
        if marca != self._marca_guardado:
            self._marca_guardado = marca    # FM puede seguir escribiendo: se espera a la siguiente comprobación
            return
        if time.monotonic() - self._ultimo_auto < 60:
            return                          # tras un fallo no se reintenta en bucle
        self._ultimo_auto = time.monotonic()
        self._estado("Guardado nuevo detectado · actualizando…", "warn")
        self.recargar_partida_actual()

    def recargar_partida_actual(self):
        if not self.engine.ruta_fm:
            self.seleccionar_archivo_fm()
            return
        self._estado("Sincronizando con nuevo guardado…", "warn")
        self.hilo_carga = CargarPartidaThread(self.engine, None)
        self.hilo_carga.terminado.connect(self._on_partida_cargada)
        self.hilo_carga.error.connect(self._on_error_partida)
        self.hilo_carga.start()

    def _on_partida_cargada(self, club_detectado):
        self._db_lista = True
        self._invalidar(8)
        if self._primer_arranque:
            self._primer_arranque = False
            self.tabs.setCurrentIndex(0)
        self._estado("Partida en memoria + OCR listo" if self._ocr_listo else "Partida en memoria", "ok")
        self.actualizar_barra_partida()
        self._refrescar_todo()

    def _on_error_partida(self, msg):
        self._estado("No se pudo leer la partida · mira 🩺 Sistema", "err")
        self.lbl_sem_consejo.setText(f"Error cargando .fm: {msg}")
        self._invalidar(8)
        self.tabs.setCurrentIndex(8)  # el estado del sistema explica qué falta

    def on_cambio_liga(self, nuevo_nivel):
        self.engine.guardar_nivel_liga(nuevo_nivel)
        self._refrescar_todo()

    def renderizar_plantilla(self):
        self._reconstruir(self.lista_plantilla, self._llenar_plantilla)

    def _llenar_plantilla(self, lista):
        club = self.engine.club_dirigido
        self.lbl_mi_club.setText(f"🏟️ {(club or 'MI CLUB').upper()}")
        jugadores = self.engine.obtener_plantilla_club(club, self.combo_liga.currentText())
        if not jugadores:
            self.lbl_resumen_plantilla.setText("")
            lista.vacio("No se encontraron jugadores para tu club en la partida.")
            return
        n_intoc = sum(1 for j in jugadores if j["intocable"])
        self.lbl_resumen_plantilla.setText(f"{len(jugadores)} jugadores  ·  ⭐ {n_intoc} intocables")

        for jug in jugadores:
            uid = jug["uid"]
            nombre_completo = jug.get("full_name") or jug["nombre"]
            color = "#A855F7" if jug["intocable"] else jug["estado_color"]
            stats = "  ".join(f"{k}:{v}" for k, v in jug["top3"])
            card = TarjetaJugador(
                uid, color, jug["posicion"], f"{jug['nombre']} ({jug['edad']})",
                f"{stats}  ·  Cal {jug['media_top3']}  ·  {jug['condicion']}%",
                jug["estado_txt"], jug["estado_color"],
                botones=[
                    ("Perfil ➔", "fantasma", lambda _=False, u=uid: self.abrir_perfil_desde_plantilla(u),
                     "Abrir carta completa en el Copilot"),
                    ("🎮 FM", "verde", lambda _=False, u=uid, n=nombre_completo:
                        self.abrir_desde_plantilla_y_fm(u, n), "Abrir jugador en Football Manager"),
                    ("⭐" if jug["intocable"] else "☆", "ambar" if jug["intocable"] else "neutro",
                     lambda _=False, u=uid: self.toggle_intocable_jugador(u), "Marcar/desmarcar como intocable"),
                ])
            card.clic_jugador.connect(self.abrir_perfil_desde_plantilla)
            lista.add(card)

    def toggle_intocable_jugador(self, uid_jugador):
        self.engine.alternar_intocable(uid_jugador)
        self._invalidar(1, 2)

    def abrir_perfil_desde_plantilla(self, uid_jugador, saltar_a_fm=False):
        self._abrir_perfil(uid_jugador, 1, "⬅ Volver a Plantilla", saltar_a_fm)

    def abrir_desde_plantilla_y_fm(self, uid_jugador, nombre_completo):
        self.abrir_perfil_desde_plantilla(uid_jugador, saltar_a_fm=True)

    # ------------------------------------------------------------------ escaneo (F9)
    def iniciar_escucha(self):
        self.hilo_tecla = HotkeyThread("F9", "F10")
        self.hilo_tecla.tecla_pulsada.connect(self.procesar_pantalla)
        self.hilo_tecla.alternar_panel.connect(self._alternar_panel)
        self.hilo_tecla.error.connect(self._on_error_atajos)
        self.hilo_tecla.start()

    def _on_error_atajos(self, msg):
        self._error_atajos = msg
        self._estado(msg, "warn")
        self._invalidar(8)

    def procesar_pantalla(self):
        if self.escaneando or self.automatismo_activo:
            return
        self.escaneando = True
        self.tabs.setCurrentIndex(0)
        self.tab_origen_jugador = None
        self._estado("Analizando pantalla…", "warn")
        # El panel tapa gran parte del juego: se aparta unos instantes para que el OCR vea FM, no el panel.
        self._ocultar_para_captura()
        QTimer.singleShot(150, self._lanzar_hilo_escaneo)

    def _lanzar_hilo_escaneo(self):
        self.hilo_scan = EscaneoHibridoThread(self.engine)
        self.hilo_scan.captura_lista.connect(self._on_captura_lista)
        self.hilo_scan.terminado.connect(self.on_escaneo_terminado)
        self.hilo_scan.error.connect(self.on_escaneo_error)
        self.hilo_scan.start()

    def _on_captura_lista(self):
        self._restaurar_tras_captura()
        if self.plegado:
            self.desplegar_panel()

    def on_escaneo_terminado(self, datos):
        self.escaneando = False
        self._restaurar_tras_captura()
        if self.plegado:
            self.desplegar_panel()
        if datos.get("tipo") == "staff":
            self.mostrar_candidato_staff(datos)
            self._estado(f"Staff escaneado: {str(datos.get('nombre', '')).upper()} · F9 para re-escanear", "ok")
            return
        self.uid_jugador_actual = str(datos.get("uid")) if datos.get("uid") else None
        self.mostrar_ficha_jugador(datos, mostrar_volver=False)
        coincide = datos.get("coincidencia_txt")
        if coincide:
            nivel = "warn" if datos.get("coincidencia_nivel") == "baja" else "ok"
            self._estado(f"{datos.get('nombre', 'Jugador')} · {coincide}", nivel)
        else:
            self._estado(f"Listo ({datos.get('fuente', 'OCR')}) · F9 para re-escanear", "ok")

    def leer_informe_del_juego(self):
        """Foto de la pantalla con el «Informe del cuerpo técnico» abierto en FM y lectura por OCR."""
        if self.escaneando or self.automatismo_activo:
            return
        if not self._buscar_ventana_fm(forzar=True):
            self._estado("Abre Football Manager con el Informe del cuerpo técnico a la vista", "warn")
            return
        self.escaneando = True
        self._estado("Leyendo el informe del cuerpo técnico…", "warn")
        self._reabrir_ventana_staff = bool(self.ventana_staff is not None and self.ventana_staff.isVisible())
        if self._reabrir_ventana_staff:
            self.ventana_staff.hide()  # taparía el informe del juego
        self._ocultar_para_captura()
        QTimer.singleShot(150, self._lanzar_hilo_informe)

    def _lanzar_hilo_informe(self):
        self.hilo_informe = LeerInformeStaffThread()
        self.hilo_informe.captura_lista.connect(self._on_captura_lista)
        self.hilo_informe.terminado.connect(self._on_informe_staff)
        self.hilo_informe.error.connect(self._on_error_informe)
        self.hilo_informe.start()

    def _tras_informe(self):
        self.escaneando = False
        self._restaurar_tras_captura()
        if self.plegado:
            self.desplegar_panel()
        if getattr(self, "_reabrir_ventana_staff", False) and self.ventana_staff is not None:
            self._reabrir_ventana_staff = False
            self.ventana_staff.show()

    def _on_informe_staff(self, datos):
        self._tras_informe()
        if not datos or not datos.get("departamentos"):
            self._estado("No veo el Informe del cuerpo técnico · ábrelo en FM y repite", "warn")
            return
        self.engine.guardar_informe_staff(datos)
        for ventana in (getattr(self, "widget_staff_embebido", None), self.ventana_staff):
            if ventana is not None:
                ventana.mostrar_informe_juego(datos)
        self._invalidar(8)
        self._estado(f"Informe leído: {datos.get('total_vacantes', 0)} vacantes en tu cuerpo técnico", "ok")

    def _on_error_informe(self, msg):
        self._tras_informe()
        self._estado("No se pudo leer el informe del cuerpo técnico", "err")
        self.lbl_sem_consejo.setText(f"Detalle: {msg}")

    def mostrar_candidato_staff(self, datos):
        self.tabs.setCurrentIndex(6)
        self.widget_staff_embebido.mostrar_candidato(datos)
        if self.ventana_staff is not None and self.ventana_staff.isVisible():
            self.ventana_staff.mostrar_candidato(datos, cambiar_pestana=False)

    def on_escaneo_error(self, msg):
        self.escaneando = False
        self._restaurar_tras_captura()
        if self.plegado:
            self.desplegar_panel()
        self._estado("Error al escanear", "err")
        self.lbl_sem_consejo.setText(f"Detalle: {msg}")

    # ------------------------------------------------------------------ arrastre (solo desde la cabecera)
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            if self.cabecera.rect().contains(self.cabecera.mapFrom(self, pos)):
                self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            destino = event.globalPosition().toPoint() - self.drag_pos
            pantalla = QGuiApplication.primaryScreen().availableGeometry()
            x = max(pantalla.left() - self.width() + 160, min(destino.x(), pantalla.right() - 160))
            y = max(pantalla.top() - MARGEN, min(destino.y(), pantalla.bottom() - 100))
            self.move(x, y)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_pos = None
        super().mouseReleaseEvent(event)


if __name__ == "__main__":
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)
    _mensaje_carga("Abriendo el overlay…")
    ventana = FMOverlay()
    ventana.mostrar_inicial()
    _cerrar_pantalla_carga()
    QTimer.singleShot(700, ventana.mostrar_manual_bienvenida)   # manual de bienvenida (se puede desactivar)
    sys.exit(app.exec())