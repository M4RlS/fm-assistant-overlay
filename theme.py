"""
theme.py · Paleta, estilos y componentes visuales compartidos de FM Tactical Copilot.

Todo el aspecto (colores, botones, animaciones, widgets pintados a mano) vive aquí para que
main.py y staff_ui.py sean más cortos y consistentes.
"""
from PyQt6 import sip
from PyQt6.QtCore import (
    QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QTimer, QVariantAnimation, pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush, QColor, QFont, QGradient, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient,
)
from PyQt6.QtWidgets import (
    QFrame, QGraphicsOpacityEffect, QGridLayout, QLabel, QPushButton, QScrollArea, QSizeGrip, QVBoxLayout,
    QWidget,
)

# Pon esto a False si quieres cero animaciones continuas de fondo (barra aurora y pulso del cuadradito).
ANIMACIONES_FONDO = True

C = {
    "bg": "#0A0B14", "card": "#151828", "card_h": "#1D2138", "borde": "#272B45", "borde_h": "#3A4068",
    "txt": "#F4F5FB", "txt2": "#A3AAC4", "txt3": "#6C7494",
    "violeta": "#8B5CF6", "violeta2": "#6D28D9", "violeta_l": "#C4B5FD",
    "cian": "#22D3EE", "verde": "#10B981", "verde_l": "#6EE7B7",
    "ambar": "#F59E0B", "ambar_l": "#FBBF24", "rojo": "#EF4444", "rojo_l": "#FCA5A5",
    "azul": "#3B82F6", "rosa": "#EC4899",
}
FUENTE = "'Bahnschrift', 'Segoe UI Variable Display', 'Segoe UI', sans-serif"


# ----------------------------------------------------------------------------- colores
def rgba(hex_color, alpha):
    try:
        h = str(hex_color).lstrip("#")
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except (ValueError, IndexError):
        r, g, b = 139, 92, 246
    return f"rgba({r}, {g}, {b}, {int(alpha)})"


def qcolor(hex_color, alpha=255):
    c = QColor(str(hex_color))
    if not c.isValid():
        c = QColor(C["violeta"])
    c.setAlpha(int(alpha))
    return c


def color_pos(pos_texto):
    p = str(pos_texto).split("/")[0].strip().upper()
    if p == "POR":
        return C["ambar"]
    if p in ("DFC", "LI", "LD", "CAI", "CAD"):
        return C["azul"]
    if p in ("MCD", "MC", "MI", "MD", "MCO"):
        return C["verde"]
    return C["rojo"]


# ----------------------------------------------------------------------------- estilos
def _qss_boton(fondo, texto, borde, fondo_h, texto_h, size, radio=8, pad="0 12px", borde_h=None):
    return f"""
        QPushButton {{
            background: {fondo}; color: {texto}; border: 1px solid {borde};
            border-radius: {radio}px; padding: {pad};
            font-family: {FUENTE}; font-size: {size}px; font-weight: bold;
        }}
        QPushButton:hover {{ background: {fondo_h}; color: {texto_h}; border-color: {borde_h or fondo_h}; }}
        QPushButton:pressed {{ padding-top: 1px; }}
        QPushButton:disabled {{ background: #12152A; color: #4A5170; border-color: #1E2238; }}
    """


_GRAD_ON = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8B5CF6, stop:1 #6D28D9)"
_GRAD_ON_H = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #A78BFA, stop:1 #7C3AED)"
_cache_estilos = {}


def estilo_boton(tipo="fantasma", size=12):
    clave = (tipo, size)
    if clave in _cache_estilos:
        return _cache_estilos[clave]
    t = {
        "primario": (_GRAD_ON, "#FFFFFF", "#A78BFA", _GRAD_ON_H, "#FFFFFF"),
        "fantasma": (rgba(C["violeta"], 40), "#DDD6FE", "#7C3AED", "#7C3AED", "#FFFFFF"),
        "verde": (rgba(C["verde"], 36), C["verde_l"], C["verde"], C["verde"], "#04201A"),
        "cian": (rgba(C["cian"], 28), "#67E8F9", C["cian"], C["cian"], "#031A20"),
        "ambar": (rgba(C["ambar"], 34), C["ambar_l"], C["ambar"], C["ambar"], "#241600"),
        "neutro": ("#1B1F35", C["violeta_l"], "#2E3454", "#2B3152", "#FFFFFF"),
        "peligro": ("#1B1F35", "#F87171", "#2E3454", C["rojo"], "#FFFFFF"),
        "chip_on": (_GRAD_ON, "#FFFFFF", "#A78BFA", _GRAD_ON_H, "#FFFFFF"),
        "chip_off": ("#12152A", "#98A0BC", "#262B45", "#1D2138", "#FFFFFF"),
    }[tipo]
    pad = "0 6px" if tipo in ("neutro", "peligro") and size >= 14 else "0 12px"
    qss = _qss_boton(t[0], t[1], t[2], t[3], t[4], size, pad=pad,
                     borde_h=("#3A4068" if tipo in ("neutro", "chip_off") else None))
    _cache_estilos[clave] = qss
    return qss


def boton(texto="", tipo="fantasma", alto=26, tooltip="", ancho=None, size=12, cb=None):
    b = QPushButton(texto)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(estilo_boton(tipo, size))
    if alto:
        b.setFixedHeight(alto)
    if ancho:
        b.setFixedWidth(ancho)
    if tooltip:
        b.setToolTip(tooltip)
    if cb is not None:
        b.clicked.connect(cb)
    return b


def qss_lbl(size=12, color=None, bold=False, extra=""):
    return (f"font-size: {size}px; color: {color or C['txt']}; background: transparent; border: none; "
            f"{'font-weight: bold; ' if bold else ''}{extra}")


def lbl(texto="", size=12, color=None, bold=False, wrap=False, extra="", alinear=None):
    w = QLabel(texto)
    w.setStyleSheet(qss_lbl(size, color, bold, extra))
    if wrap:
        w.setWordWrap(True)
    if alinear is not None:
        w.setAlignment(alinear)
    return w


def badge_pos(texto, ancho=42):
    base = str(texto).split("/")[0]
    c = color_pos(base)
    w = QLabel(base)
    w.setFixedSize(ancho, 22)
    w.setAlignment(Qt.AlignmentFlag.AlignCenter)
    w.setStyleSheet(
        f"background: {rgba(c, 34)}; color: {c}; border: 1px solid {rgba(c, 150)}; "
        f"border-radius: 7px; font-size: 11px; font-weight: bold;"
    )
    return w


def qss_global():
    return f"""
        QToolTip {{
            background-color: #151828; color: {C['txt']}; border: 1px solid #7C3AED;
            border-radius: 6px; padding: 5px 9px; font-family: {FUENTE}; font-size: 12px;
        }}
        QLabel {{ font-family: {FUENTE}; color: {C['txt']}; }}
        QTabWidget::pane {{
            background: rgba(18, 21, 42, 110); border: 1px solid {C['borde']};
            border-radius: 14px; margin-top: 8px; padding: 8px;
        }}
        QTabBar {{ qproperty-drawBase: 0; }}
        QTabBar::tab {{
            background: #12152A; color: #98A0BC; border: 1px solid #22263F;
            padding: 9px 18px; margin-right: 6px; border-radius: 10px;
            font-family: {FUENTE}; font-weight: bold; font-size: 12.5px;
        }}
        QTabBar::tab:hover {{ background: #1D2138; color: #FFFFFF; border-color: #3A4068; }}
        QTabBar::tab:selected {{
            background: {_GRAD_ON}; color: #FFFFFF; border: 1px solid #A78BFA;
        }}
        QComboBox {{
            background-color: #12152A; color: #FFFFFF; border: 1px solid #2E3454; border-radius: 9px;
            padding: 5px 12px; font-family: {FUENTE}; font-size: 12px; font-weight: bold;
        }}
        QComboBox:hover {{ border-color: #8B5CF6; }}
        QComboBox::drop-down {{ border: none; width: 22px; }}
        QComboBox QAbstractItemView {{
            background-color: #12152A; color: #FFFFFF; border: 1px solid #8B5CF6;
            selection-background-color: #7C3AED; selection-color: #FFFFFF; outline: 0px; padding: 4px;
        }}
        QComboBox QAbstractItemView::item {{ color: #FFFFFF; padding: 6px 10px; min-height: 24px; }}
        QLineEdit {{
            background-color: #12152A; color: #FFFFFF; border: 1px solid #2E3454; border-radius: 9px;
            padding: 7px 12px; font-family: {FUENTE}; font-size: 12.5px;
            selection-background-color: #7C3AED;
        }}
        QLineEdit:focus {{ border-color: #8B5CF6; background-color: #161A33; }}
        QScrollArea {{ border: none; background: transparent; }}
        QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
        QScrollBar::handle:vertical {{ background: #3B2A78; min-height: 32px; border-radius: 4px; }}
        QScrollBar::handle:vertical:hover {{ background: #8B5CF6; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    """


# ----------------------------------------------------------------------------- animaciones
def fade_in(w, ms=240, retraso=0):
    """Aparición suave. El efecto de opacidad se retira al terminar para no penalizar el repintado."""
    if w is None or sip.isdeleted(w):
        return
    efecto = QGraphicsOpacityEffect(w)
    efecto.setOpacity(0.0)
    w.setGraphicsEffect(efecto)
    an = QPropertyAnimation(efecto, b"opacity", w)
    an.setDuration(ms)
    an.setStartValue(0.0)
    an.setEndValue(1.0)
    an.setEasingCurve(QEasingCurve.Type.OutCubic)

    def fin():
        try:
            w.setGraphicsEffect(None)
        except RuntimeError:
            pass

    an.finished.connect(fin)
    if retraso > 0:
        t = QTimer(w)
        t.setSingleShot(True)
        t.timeout.connect(an.start)
        t.start(retraso)
    else:
        an.start()


def animar_despliegue(panel, mostrar, ms=190):
    """Despliega / pliega un panel animando su altura máxima."""
    previa = getattr(panel, "_anim_desp", None)
    if previa is not None:
        previa.stop()
    an = QPropertyAnimation(panel, b"maximumHeight", panel)
    an.setDuration(ms)
    an.setEasingCurve(QEasingCurve.Type.OutCubic)
    if mostrar:
        panel.setMaximumHeight(0)
        panel.show()
        lay = panel.layout()
        padre = panel.parentWidget()
        ancho = max(panel.width(), (padre.width() - 24) if padre is not None else 300)
        alto = lay.totalHeightForWidth(ancho) if (lay is not None and lay.hasHeightForWidth()) else 0
        alto = max(alto, panel.sizeHint().height(), 28)
        an.setStartValue(0)
        an.setEndValue(alto)
        an.finished.connect(lambda: panel.setMaximumHeight(16777215))
    else:
        an.setStartValue(max(panel.height(), 1))
        an.setEndValue(0)

        def ocultar():
            panel.hide()
            panel.setMaximumHeight(16777215)

        an.finished.connect(ocultar)
    panel._anim_desp = an
    an.start()


def pintar_resplandor(p, rect, radio, pasos=10, color=(124, 58, 237)):
    """Halo suave alrededor de un rectángulo redondeado (se pinta barato, sin efectos de blur)."""
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(1, pasos + 1):
        alpha = int(40 * (1 - i / (pasos + 1)) ** 2.2)
        if alpha <= 0:
            continue
        p.setPen(QPen(QColor(color[0], color[1], color[2], alpha), 2.2))
        d = i * 1.7
        p.drawRoundedRect(rect.adjusted(-d, -d, d, d), radio + d, radio + d)


# ----------------------------------------------------------------------------- widgets pintados
class PanelCristal(QWidget):
    """Fondo del panel principal: cristal oscuro con brillos de color y borde en degradado."""

    def __init__(self, parent=None, radio=20):
        super().__init__(parent)
        self.radio = radio

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, self.radio, self.radio)

        base = QLinearGradient(0, 0, 0, r.height())
        base.setColorAt(0, QColor(17, 19, 36, 246))
        base.setColorAt(1, QColor(9, 10, 20, 250))
        p.fillPath(path, QBrush(base))

        brillo1 = QRadialGradient(QPointF(r.width() * 0.9, 0), r.width() * 0.55)
        brillo1.setColorAt(0, QColor(139, 92, 246, 52))
        brillo1.setColorAt(1, QColor(139, 92, 246, 0))
        p.fillPath(path, QBrush(brillo1))

        brillo2 = QRadialGradient(QPointF(0, r.height()), r.width() * 0.5)
        brillo2.setColorAt(0, QColor(34, 211, 238, 30))
        brillo2.setColorAt(1, QColor(34, 211, 238, 0))
        p.fillPath(path, QBrush(brillo2))

        borde = QLinearGradient(0, 0, r.width(), r.height())
        borde.setColorAt(0, QColor(139, 92, 246, 210))
        borde.setColorAt(0.5, QColor(70, 76, 120, 120))
        borde.setColorAt(1, QColor(34, 211, 238, 180))
        p.setPen(QPen(QBrush(borde), 1.3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)


class AuroraBar(QWidget):
    """Línea de color animada bajo la cabecera."""

    def __init__(self, parent=None, alto=3):
        super().__init__(parent)
        self.setFixedHeight(alto)
        self._fase = 0.0
        self._t = QTimer(self)
        self._t.setInterval(45)
        self._t.timeout.connect(self._tick)

    def showEvent(self, e):
        if ANIMACIONES_FONDO:
            self._t.start()
        super().showEvent(e)

    def hideEvent(self, e):
        self._t.stop()
        super().hideEvent(e)

    def _tick(self):
        self._fase = (self._fase + 0.011) % 1.0
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        w = max(1, self.width())
        g = QLinearGradient(w * (self._fase * 2 - 1), 0, w * (self._fase * 2), 0)
        g.setSpread(QGradient.Spread.ReflectSpread)
        g.setColorAt(0.0, QColor(139, 92, 246, 40))
        g.setColorAt(0.35, QColor(139, 92, 246, 255))
        g.setColorAt(0.65, QColor(34, 211, 238, 255))
        g.setColorAt(1.0, QColor(236, 72, 153, 40))
        p.fillRect(self.rect(), QBrush(g))


class LogoMini(QWidget):
    def __init__(self, tam=38, parent=None):
        super().__init__(parent)
        self.setFixedSize(tam, tam)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        g = QLinearGradient(0, 0, r.width(), r.height())
        g.setColorAt(0, QColor(167, 139, 250))
        g.setColorAt(0.55, QColor(109, 40, 217))
        g.setColorAt(1, QColor(34, 211, 238))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawRoundedRect(r, 11, 11)
        f = QFont("Bahnschrift", 1)
        f.setPixelSize(int(self.height() * 0.42))
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, "FM")


class Orbe(QWidget):
    """El 'cuadradito' al que se minimiza el panel: flotante, arrastrable, con pulso."""
    expandir = pyqtSignal()
    movido = pyqtSignal()
    TAM = 78
    CUERPO = 54

    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.TAM, self.TAM)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("FM Tactical Copilot · clic para abrir (F10)")
        self._pulso = 0.0
        self._hover = False
        self._color = QColor(C["verde"])
        self._drag = None
        self._movido = False
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(2000)
        self._anim.setLoopCount(-1)
        self._anim.valueChanged.connect(self._on_pulso)

    def set_color_estado(self, hex_color):
        self._color = qcolor(hex_color)
        self.update()

    def showEvent(self, e):
        if ANIMACIONES_FONDO:
            self._anim.start()
        super().showEvent(e)

    def hideEvent(self, e):
        self._anim.stop()
        super().hideEvent(e)

    def _on_pulso(self, v):
        self._pulso = float(v)
        self.update()

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        m = (self.TAM - self.CUERPO) / 2
        cuerpo = QRectF(m, m, self.CUERPO, self.CUERPO)
        if self._hover:
            cuerpo = cuerpo.adjusted(-2.5, -2.5, 2.5, 2.5)

        k = self._pulso
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(139, 92, 246, int(120 * (1 - k))), 2))
        p.drawRoundedRect(cuerpo.adjusted(-k * 10, -k * 10, k * 10, k * 10), 18 + k * 6, 18 + k * 6)

        g = QLinearGradient(cuerpo.topLeft(), cuerpo.bottomRight())
        g.setColorAt(0, QColor(167, 139, 250))
        g.setColorAt(0.55, QColor(109, 40, 217))
        g.setColorAt(1, QColor(34, 211, 238))
        p.setPen(QPen(QColor(255, 255, 255, 90), 1.2))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(cuerpo, 17, 17)

        f = QFont("Bahnschrift", 1)
        f.setPixelSize(20)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(cuerpo, Qt.AlignmentFlag.AlignCenter, "FM")

        p.setPen(QPen(QColor(10, 11, 20), 2.4))
        p.setBrush(self._color)
        p.drawEllipse(QPointF(cuerpo.right() - 5, cuerpo.top() + 5), 6.2, 6.2)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._movido = False
            e.accept()

    def mouseMoveEvent(self, e):
        if self._drag is not None and (e.buttons() & Qt.MouseButton.LeftButton):
            destino = e.globalPosition().toPoint() - self._drag
            if (destino - self.frameGeometry().topLeft()).manhattanLength() > 3:
                self._movido = True
            self.move(destino)
            e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self._drag is not None:
            self._drag = None
            if self._movido:
                self.movido.emit()
            else:
                self.expandir.emit()
            e.accept()


class EstadoPill(QLabel):
    COLORES = {"ok": C["verde"], "warn": C["ambar"], "err": C["rojo"], "info": C["cian"]}

    def set_estado(self, texto, nivel="ok"):
        c = self.COLORES.get(nivel, C["verde"])
        self.setText(f"●  {texto}")
        self.setStyleSheet(
            f"color: {c}; background: {rgba(c, 26)}; border: 1px solid {rgba(c, 90)}; "
            f"border-radius: 11px; padding: 3px 12px; font-size: 11.5px; font-weight: bold;"
        )


class StatBox(QFrame):
    """Caja de estadística con número que 'cuenta' hasta su valor y barra de progreso."""

    def __init__(self, titulo="", parent=None):
        super().__init__(parent)
        self.setObjectName("StatBox")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumHeight(92)
        self.setStyleSheet(
            "QFrame#StatBox { background: #12152A; border: 1px solid #272B45; border-radius: 13px; }"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 10, 8, 18)
        lay.setSpacing(1)
        self.lbl_val = lbl("--", 28, C["txt3"], True, alinear=Qt.AlignmentFlag.AlignCenter)
        self.lbl_tit = lbl(titulo, 11, C["txt2"], True, alinear=Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.lbl_val)
        lay.addWidget(self.lbl_tit)
        self._val = 0.0
        self._color = QColor(C["txt3"])
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(560)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_valor)

    def set_titulo(self, texto):
        self.lbl_tit.setText(texto)

    def set_valor(self, valor):
        self._anim.stop()
        if isinstance(valor, int) and not isinstance(valor, bool):
            hexc = C["verde"] if valor >= 80 else (C["ambar"] if valor >= 65 else C["rojo"])
            self._color = qcolor(hexc)
            self.lbl_val.setStyleSheet(qss_lbl(28, hexc, True))
            self._anim.setStartValue(float(self._val))
            self._anim.setEndValue(float(valor))
            self._anim.start()
        else:
            self._color = qcolor(C["txt3"])
            self._val = 0.0
            self.lbl_val.setStyleSheet(qss_lbl(28, C["txt3"], True))
            self.lbl_val.setText(str(valor))
            self.update()

    def _on_valor(self, v):
        self._val = float(v)
        self.lbl_val.setText(str(int(round(self._val))))
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        x, w, y, h = 14.0, self.width() - 28.0, self.height() - 13.0, 5.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 20))
        p.drawRoundedRect(QRectF(x, y, w, h), 2.5, 2.5)
        frac = max(0.0, min(1.0, self._val / 99.0))
        if frac > 0:
            g = QLinearGradient(x, 0, x + w, 0)
            g.setColorAt(0, self._color)
            g.setColorAt(1, self._color.lighter(140))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(QRectF(x, y, w * frac, h), 2.5, 2.5)


class ListaScroll(QScrollArea):
    """Lista desplazable en rejilla que pasa de 1 a N columnas según el ancho disponible.

    Uso:  lista.limpiar() · lista.add(widget, full=False) · lista.fin()
    `full=True` ocupa todo el ancho (cabeceras, mensajes). Hay que llamar siempre a fin() al terminar.
    """

    def __init__(self, columnas_max=2, ancho_col=430, parent=None):
        super().__init__(parent)
        self.columnas_max = columnas_max
        self.ancho_col = ancho_col
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.viewport().setStyleSheet("background: transparent;")
        self._cont = QWidget()
        self._cont.setObjectName("ListaCont")
        self._cont.setStyleSheet("QWidget#ListaCont { background: transparent; }")
        self._grid = QGridLayout(self._cont)
        self._grid.setContentsMargins(0, 0, 8, 0)
        self._grid.setSpacing(9)
        self.setWidget(self._cont)
        self._items = []
        self._cols = 1
        self._r = 0
        self._c = 0
        self._animar = False

    # -- construcción
    def limpiar(self):
        self._items = []
        while self._grid.count():
            it = self._grid.takeAt(0)
            w = it.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self._reset_stretch()
        self._r = 0
        self._c = 0
        self._animar = True
        self._cols = self._cols_actuales()

    def add(self, w, full=False):
        self._items.append((w, full))
        self._poner(w, full)

    def fin(self):
        self._aplicar_stretch()
        if self._animar:
            self._animar = False
            for i, (w, _full) in enumerate(self._items[:12]):
                fade_in(w, 210, i * 30)

    def widgets(self):
        return [w for w, _full in self._items]

    def vacio(self, texto, color=None):
        self.add(lbl(texto, 12.5, color or C["txt3"], wrap=True, extra="padding: 16px;"), full=True)

    # -- colocación
    def _cols_actuales(self):
        ancho = self.viewport().width()
        if ancho < 60:
            return self._cols
        return max(1, min(self.columnas_max, ancho // self.ancho_col))

    def _poner(self, w, full):
        top = Qt.AlignmentFlag.AlignTop
        if full:
            if self._c != 0:
                self._r += 1
                self._c = 0
            self._grid.addWidget(w, self._r, 0, 1, max(1, self._cols), top)
            self._r += 1
        else:
            self._grid.addWidget(w, self._r, self._c, top)
            self._c += 1
            if self._c >= self._cols:
                self._c = 0
                self._r += 1

    def _reset_stretch(self):
        for r in range(self._grid.rowCount() + 1):
            self._grid.setRowStretch(r, 0)
        for c in range(6):
            self._grid.setColumnStretch(c, 0)

    def _aplicar_stretch(self):
        for c in range(6):
            self._grid.setColumnStretch(c, 1 if c < self._cols else 0)
        self._grid.setRowStretch(self._r + (1 if self._c else 0), 1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._cols_actuales() != self._cols:
            QTimer.singleShot(0, self._reflow)

    def _reflow(self):
        nuevo = self._cols_actuales()
        if nuevo == self._cols or not self._items:
            self._cols = nuevo
            return
        self._cols = nuevo
        self.setUpdatesEnabled(False)
        try:
            for w, _full in self._items:
                self._grid.removeWidget(w)
            self._reset_stretch()
            self._r = 0
            self._c = 0
            for w, full in self._items:
                self._poner(w, full)
            self._aplicar_stretch()
        finally:
            self.setUpdatesEnabled(True)


class Agarre(QSizeGrip):
    """Tirador de redimensionado (esquina inferior derecha) con aspecto acorde al tema."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(18, 18)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(139, 92, 246, 210), 1.7)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        w, h = self.width(), self.height()
        for d in (4, 9, 14):
            p.drawLine(w - 2, h - d, w - d, h - 2)


class Fantasma(QWidget):
    """Ventana transparente con una 'foto' del panel: sirve para animar minimizar/expandir sin recolocar
    toda la interfaz en cada fotograma (solo se escala una imagen)."""

    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._pix = None

    def set_pixmap(self, pix):
        self._pix = pix

    def paintEvent(self, _e):
        if self._pix is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(self.rect(), self._pix)