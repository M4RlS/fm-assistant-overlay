from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from data_engine import AREAS_STAFF_FM, CATEGORIAS_STAFF, limpiar_valor
from theme import C, ListaScroll, boton, fade_in, lbl, qss_global, qss_lbl, rgba

ICONOS_CATEGORIA = {"Preparadores": "🏋️", "Captación": "🔭", "Médico": "🩺"}
ORDEN_AREAS = {area: i for i, area in enumerate(AREAS_STAFF_FM)}
MAX_COMPANEROS_VISIBLES = 3

ESTILO_CABECERA_SECCION = f"""
    QPushButton {{
        background: transparent; color: {C['txt2']}; border: none;
        border-bottom: 1px solid {C['borde']}; border-radius: 0px;
        padding: 7px 4px; font-size: 12.5px; font-weight: bold; text-align: left;
    }}
    QPushButton:hover {{ color: #FFFFFF; background: transparent; border-bottom-color: {C['violeta']}; }}
"""


class TarjetaStaff(QWidget):
    """Tarjeta de fila. Si es clicable, emite su uid al pulsarla y puede marcarse como seleccionada."""
    clicado = pyqtSignal(str)

    def __init__(self, uid, titulo, subtitulo, badge_txt, badge_color, clicable=False, parent=None):
        super().__init__(parent)
        self.uid = str(uid)
        self.badge_color = badge_color
        self.clicable = clicable
        self.setObjectName("TarjetaStaff")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        if clicable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip("Haz clic para compararlo con tu staff (otro clic lo cierra)")

        h = QHBoxLayout(self)
        h.setContentsMargins(14, 10, 14, 10)
        v = QVBoxLayout()
        v.setSpacing(2)
        v.addWidget(lbl(titulo, 13.5, C["txt"], True, wrap=True))
        v.addWidget(lbl(subtitulo, 11.5, C["txt2"], wrap=True))
        h.addLayout(v, stretch=1)
        h.addWidget(lbl(badge_txt, 11.5, badge_color, True))
        self.set_seleccionada(False)

    def set_seleccionada(self, activa):
        c = self.badge_color
        fondo = rgba(c, 38) if activa else C["card"]
        borde = rgba(c, 190) if activa else C["borde"]
        hover = C["card_h"] if not activa else rgba(c, 48)
        self.setStyleSheet(f"""
            QWidget#TarjetaStaff {{
                background-color: {fondo}; border: 1px solid {borde};
                border-left: 4px solid {c}; border-radius: 11px;
            }}
            QWidget#TarjetaStaff:hover {{ background-color: {hover}; border-color: {C['violeta']}; border-left: 4px solid {c}; }}
        """)

    def mousePressEvent(self, event):
        if self.clicable and event.button() == Qt.MouseButton.LeftButton:
            self.clicado.emit(self.uid)
        super().mousePressEvent(event)


class FilaHuecoStaff(QWidget):
    """Un área del staff: estado (vacante / mejorable / cubierto) y plazas ideales editables."""
    cambiar_ideal = pyqtSignal(str, int)

    def __init__(self, fila, parent=None):
        super().__init__(parent)
        self.area = fila["area"]
        self.ideal = fila["ideal"]
        color = fila["color"]
        self.setObjectName("FilaHueco")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"""
            QWidget#FilaHueco {{
                background-color: {C['card']}; border: 1px solid {C['borde']};
                border-left: 4px solid {color}; border-radius: 11px;
            }}
        """)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(4)

        arriba = QHBoxLayout()
        v = QVBoxLayout()
        v.setSpacing(0)
        v.addWidget(lbl(fila["area"], 13.5, C["txt"], True))
        v.addWidget(lbl(fila["puesto"], 11.5, C["txt3"]))
        arriba.addLayout(v, stretch=1)
        arriba.addWidget(lbl(fila["estado_txt"], 11.5, color, True))
        lay.addLayout(arriba)

        flojo = fila["mas_flojo"]
        if fila["ideal"] == 0:
            detalle = "No cuentas con plazas en esta área."
        elif flojo is not None:
            detalle = (
                f"Competentes {fila['competentes']}/{fila['ideal']} · "
                f"titular más flojo: {flojo['nombre']} ({flojo['nota_20']}/20)"
            )
        else:
            detalle = f"Competentes {fila['competentes']}/{fila['ideal']} · sin titulares en el área"
        lay.addWidget(lbl(detalle, 11.5, C["txt2"], wrap=True))

        fila_ideal = QHBoxLayout()
        fila_ideal.setSpacing(7)
        fila_ideal.addWidget(lbl("Plazas ideales:", 11.5, C["txt3"]))
        btn_menos = boton("−", "neutro", 24, ancho=28, size=14)
        btn_mas = boton("+", "neutro", 24, ancho=28, size=14)
        btn_menos.setEnabled(self.ideal > 0)
        btn_mas.setEnabled(self.ideal < 10)
        btn_menos.clicked.connect(lambda: self.cambiar_ideal.emit(self.area, self.ideal - 1))
        btn_mas.clicked.connect(lambda: self.cambiar_ideal.emit(self.area, self.ideal + 1))
        fila_ideal.addWidget(btn_menos)
        fila_ideal.addWidget(lbl(str(self.ideal), 13, C["txt"], True))
        fila_ideal.addWidget(btn_mas)
        fila_ideal.addStretch()
        lay.addLayout(fila_ideal)


class VentanaStaffPrimerEquipo(QWidget):
    # Se emite con el nombre ya limpio (full_name o nombre) para que main.py lo busque en FM26
    solicitar_buscar_en_fm = pyqtSignal(str)
    # Pide a main.py leer el «Informe del cuerpo técnico» que el jugador tiene abierto en FM26
    solicitar_leer_informe = pyqtSignal()

    def __init__(self, engine, parent=None, embebido=False):
        super().__init__(parent)
        self.engine = engine
        self.embebido = embebido
        self.uid_seleccionado = None
        self.tarjetas_mio = {}
        self._nombre_busqueda = ""
        self._comp_actual = None
        self._candidato = None
        self._secciones_colapsadas = set()
        self._detalle_colapsado = False
        self._ver_todos = False
        self.setObjectName("VentanaStaff")
        self.setWindowTitle("FM26 Copilot · Staff Primer Equipo y Comparación")
        self.resize(980, 700)
        if embebido:
            self.setStyleSheet("")
        else:
            self.setStyleSheet(
                qss_global()
                + f"QWidget#VentanaStaff {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
                  f" stop:0 #0E1020, stop:1 #090A14); }}"
            )
        self._construir_ui()
        if not embebido:  # embebido: lo refresca main.py cuando abres la pestaña (arranque más rápido)
            self.refrescar_todo()

    # ------------------------------------------------------------------ UI
    def _construir_ui(self):
        layout_principal = QVBoxLayout(self)
        margen = 2 if self.embebido else 16
        layout_principal.setContentsMargins(margen, margen, margen, margen)
        layout_principal.setSpacing(8)

        cabecera = QHBoxLayout()
        self.lbl_titulo = lbl("STAFF PRIMER EQUIPO", 18, C["cian"], True)
        self.btn_refrescar = boton("🔄 Actualizar", "neutro", 28, cb=self.refrescar_todo)
        cabecera.addWidget(self.lbl_titulo)
        cabecera.addStretch()
        cabecera.addWidget(self.btn_refrescar)
        layout_principal.addLayout(cabecera)
        if self.embebido:
            # En el overlay el club y el total ya salen arriba: se ahorra la cabecera
            self.lbl_titulo.hide()
            self.btn_refrescar.setText("🔄")
            self.btn_refrescar.setToolTip("Actualizar staff")
            self.btn_refrescar.setFixedWidth(36)

        self.tabs = QTabWidget()
        self.tab_mio = self._crear_pestana_mio()
        self.tab_huecos = self._crear_pestana_huecos()
        self.tab_candidato = self._crear_pestana_candidato()
        self.tab_comparar = self._crear_pestana_comparar()
        etiquetas = ("Equipo", "Huecos", "Candidato", "Vs rival") if self.embebido else \
                    ("Primer Equipo", "Huecos", "Candidato", "Comparar Staff")
        self.tabs.addTab(self.tab_mio, etiquetas[0])
        self.tabs.addTab(self.tab_huecos, etiquetas[1])
        self.tabs.addTab(self.tab_candidato, etiquetas[2])
        self.tabs.addTab(self.tab_comparar, etiquetas[3])
        self.tabs.currentChanged.connect(lambda _i: fade_in(self.tabs.currentWidget(), 170))
        layout_principal.addWidget(self.tabs)

    def _crear_pestana_mio(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(8)

        self.lbl_resumen_mio = lbl("", 12, C["txt2"])
        lay.addWidget(self.lbl_resumen_mio)

        self.lista_mio = ListaScroll(columnas_max=2, ancho_col=420)
        lay.addWidget(self.lista_mio, stretch=1)

        # ---- Panel de comparativa rápida: compacto, minimizable y cerrable
        self.panel_detalle = QFrame()
        self.panel_detalle.setObjectName("PanelDetalleStaff")
        pd_lay = QVBoxLayout(self.panel_detalle)
        pd_lay.setContentsMargins(12, 10, 12, 10)
        pd_lay.setSpacing(4)

        fila_cab = QHBoxLayout()
        fila_cab.setSpacing(5)
        self.lbl_det_titulo = lbl("", 15, C["txt"], True)
        self.lbl_det_titulo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        self.btn_buscar_fm = boton("🎮 Buscar en FM", "verde", 26,
                                   "Busca a este miembro del staff en Football Manager 26",
                                   cb=self._emitir_buscar_en_fm)
        self.btn_toggle_det = boton("▾", "neutro", 26, "Minimizar / expandir comparativa", 30,
                                    cb=self._alternar_detalle)
        self.btn_cerrar_det = boton("✕", "peligro", 26, "Cerrar perfil", 30,
                                    cb=lambda: self._seleccionar_staff(None))

        fila_cab.addWidget(self.lbl_det_titulo, stretch=1)
        fila_cab.addWidget(self.btn_buscar_fm)
        fila_cab.addWidget(self.btn_toggle_det)
        fila_cab.addWidget(self.btn_cerrar_det)
        pd_lay.addLayout(fila_cab)

        self.lbl_det_resumen = lbl("", 12, C["txt2"], wrap=True)
        pd_lay.addWidget(self.lbl_det_resumen)

        self.cuerpo_detalle = QWidget()
        self.cuerpo_detalle.setStyleSheet("background: transparent;")
        cd_lay = QVBoxLayout(self.cuerpo_detalle)
        cd_lay.setContentsMargins(0, 2, 0, 0)
        cd_lay.setSpacing(3)

        self.lbl_det_puesto = lbl("", 12, C["txt3"], wrap=True)
        cd_lay.addWidget(self.lbl_det_puesto)

        self.lbl_det_lista = lbl("", 12, C["txt2"])
        self.scroll_det = QScrollArea()
        self.scroll_det.setWidgetResizable(True)
        self.scroll_det.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_det.setStyleSheet("border: none; background: transparent;")
        self.scroll_det.viewport().setStyleSheet("background: transparent;")
        self.scroll_det.setWidget(self.lbl_det_lista)
        cd_lay.addWidget(self.scroll_det)

        self.btn_ver_todos = QPushButton("")
        self.btn_ver_todos.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ver_todos.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {C['cian']}; border: none; padding: 0; "
            f"font-size: 12px; font-weight: bold; text-align: left; }}"
            f"QPushButton:hover {{ color: #A5F3FC; }}"
        )
        self.btn_ver_todos.clicked.connect(self._alternar_ver_todos)
        cd_lay.addWidget(self.btn_ver_todos, alignment=Qt.AlignmentFlag.AlignLeft)

        pd_lay.addWidget(self.cuerpo_detalle)
        lay.addWidget(self.panel_detalle, stretch=0)

        self._estilo_panel_detalle(C["borde"])
        self.panel_detalle.hide()
        return w

    def _estilo_panel_detalle(self, color):
        self.panel_detalle.setStyleSheet(f"""
            QFrame#PanelDetalleStaff {{
                background-color: {C['card']}; border: 1px solid {C['borde']};
                border-left: 4px solid {color}; border-radius: 12px;
            }}
        """)

    def _crear_pestana_huecos(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(8)
        # Fuente de verdad: lo que cuenta el propio juego en «Club ▸ Informe del cuerpo técnico»
        self.caja_informe = QFrame()
        self.caja_informe.setObjectName("CajaInformeJuego")
        self.caja_informe.setStyleSheet(
            f"QFrame#CajaInformeJuego {{ background: {rgba(C['cian'], 0.07)}; "
            f"border: 1px solid {rgba(C['cian'], 0.35)}; border-radius: 12px; }}"
        )
        li = QVBoxLayout(self.caja_informe)
        li.setContentsMargins(12, 9, 12, 10)
        li.setSpacing(5)
        cab_i = QHBoxLayout()
        cab_i.addWidget(lbl("SEGÚN EL JUEGO", 11.5, C["cian"], True, extra="letter-spacing: 1.2px;"))
        cab_i.addStretch()
        cab_i.addWidget(boton("📋 Leer informe del juego", "neutro", 26,
                              "Abre en FM «Club ▸ Informe del cuerpo técnico» y pulsa aquí", size=11.5,
                              cb=lambda: self.solicitar_leer_informe.emit()))
        li.addLayout(cab_i)
        self.lbl_informe = lbl("", 12, C["txt2"], wrap=True)
        li.addWidget(self.lbl_informe)
        lay.addWidget(self.caja_informe)

        self.lbl_resumen_huecos = lbl("", 12, C["txt2"], wrap=True)
        lay.addWidget(self.lbl_resumen_huecos)
        self.lista_huecos = ListaScroll(columnas_max=2, ancho_col=420)
        lay.addWidget(self.lista_huecos, stretch=1)
        return w

    def _crear_pestana_candidato(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(8)

        self.lbl_cand_vacio = lbl(
            "🔍 Abre en FM26 el perfil de un miembro del staff y pulsa F9 (o ⚡ Escanear). "
            "Te diré si te interesa, en qué puesto encaja y si mejora a quien ya tienes.",
            13, C["txt2"], wrap=True, alinear=Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
        )
        lay.addWidget(self.lbl_cand_vacio)

        self.scroll_cand = QScrollArea()
        self.scroll_cand.setWidgetResizable(True)
        self.scroll_cand.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_cand.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_cand.setStyleSheet("border: none; background: transparent;")

        self.panel_cand = QFrame()
        self.panel_cand.setObjectName("PanelCandidato")
        pc = QVBoxLayout(self.panel_cand)
        pc.setContentsMargins(16, 14, 16, 14)
        pc.setSpacing(7)

        self.lbl_cand_titulo = lbl("", 17, C["txt"], True, wrap=True)
        self.lbl_cand_sub = lbl("", 12, C["txt3"], wrap=True)
        self.lbl_cand_veredicto = lbl("", 14, C["txt"], True, wrap=True)
        self.lbl_cand_lineas = lbl("", 12.5, C["txt2"], wrap=True)
        self.lbl_cand_rank_tit = lbl("ENCAJE POR PUESTO", 11, C["txt3"], True)
        self.lbl_cand_rank = lbl("", 12.5, C["txt2"], wrap=True)

        for w_ in (self.lbl_cand_titulo, self.lbl_cand_sub, self.lbl_cand_veredicto,
                   self.lbl_cand_lineas, self.lbl_cand_rank_tit, self.lbl_cand_rank):
            pc.addWidget(w_)
        pc.addStretch(1)

        self.scroll_cand.setWidget(self.panel_cand)
        self.scroll_cand.hide()
        lay.addWidget(self.scroll_cand, stretch=1)
        self._estilo_panel_candidato(C["borde"])
        return w

    def _estilo_panel_candidato(self, color):
        self.panel_cand.setStyleSheet(f"""
            QFrame#PanelCandidato {{
                background-color: {C['card']}; border: 1px solid {C['borde']};
                border-left: 4px solid {color}; border-radius: 12px;
            }}
        """)

    def _crear_pestana_comparar(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(8)

        barra = QHBoxLayout()
        self.txt_rival_staff = QLineEdit()
        self.txt_rival_staff.setPlaceholderText("Club rival a comparar (ej. Tottenham Hotspur)...")
        self.txt_rival_staff.returnPressed.connect(self.ejecutar_comparacion_staff)
        self.btn_comparar_staff = boton("Comparar", "primario", 32, cb=self.ejecutar_comparacion_staff)
        barra.addWidget(self.txt_rival_staff, stretch=2)
        barra.addWidget(self.btn_comparar_staff)
        lay.addLayout(barra)

        self.lista_comp = ListaScroll(columnas_max=2, ancho_col=420)
        lay.addWidget(self.lista_comp, stretch=1)
        return w

    def _tarjeta_fila(self, titulo, subtitulo, badge_txt, badge_color):
        return TarjetaStaff("", titulo, subtitulo, badge_txt, badge_color, clicable=False)

    # ------------------------------------------------------------- Datos
    def refrescar_todo(self):
        self.setUpdatesEnabled(False)
        try:
            club = limpiar_valor(self.engine.club_dirigido) or "Tu club"
            self.lbl_titulo.setText(f"STAFF PRIMER EQUIPO · {club.upper()}")
            if not self.txt_rival_staff.text().strip():
                self.txt_rival_staff.setText(limpiar_valor(self.engine.obtener_proximo_rival()))
            self.cargar_staff_mio()
            self.cargar_huecos()
            self._reevaluar_candidato()
            self.ejecutar_comparacion_staff()
        finally:
            self.setUpdatesEnabled(True)

    def cargar_staff_mio(self):
        self.lista_mio.limpiar()
        self.tarjetas_mio = {}
        lista = self.engine.obtener_staff_primer_equipo()
        self._actualizar_resumen_mio(len(lista))
        if not lista:
            self.lista_mio.vacio("No se encontró staff del primer equipo en esta partida.")
            self.lista_mio.fin()
            self._seleccionar_staff(None)
            return

        por_categoria = {nombre: [] for nombre, _ in CATEGORIAS_STAFF}
        for item in lista:
            cat = item.get("categoria")
            if cat not in por_categoria:
                cat = CATEGORIAS_STAFF[0][0]
            por_categoria[cat].append(item)

        for nombre_cat, _areas in CATEGORIAS_STAFF:
            items = por_categoria[nombre_cat]
            if not items:
                continue
            items.sort(key=lambda x: (ORDEN_AREAS.get(x["area"], 99), -x["nota_20"], x["nombre"]))
            self._agregar_seccion(nombre_cat, items)
        self.lista_mio.fin()

        # Mantiene la selección tras actualizar si esa persona sigue en el staff
        self._seleccionar_staff(self.uid_seleccionado)

    def _agregar_seccion(self, nombre_cat, items):
        icono = ICONOS_CATEGORIA.get(nombre_cat, "👔")

        cabecera = QPushButton()
        cabecera.setCursor(Qt.CursorShape.PointingHandCursor)
        cabecera.setStyleSheet(ESTILO_CABECERA_SECCION)

        contenedor = QWidget()
        contenedor.setStyleSheet("background: transparent;")
        grid = QGridLayout(contenedor)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(9)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        for i, item in enumerate(items):
            sub = (
                f"{item.get('puesto') or item['area']} · {item['edad']}a · "
                f"Nota {item['nota_20']}/20 ({item['nota_100']}) · Contrato {item['contrato_fin']}"
            )
            tarjeta = TarjetaStaff(
                item["uid"], item["nombre"], sub, item["estado_txt"], item["estado_color"], clicable=True
            )
            tarjeta.clicado.connect(self._on_tarjeta_clicada)
            self.tarjetas_mio[item["uid"]] = tarjeta
            grid.addWidget(tarjeta, i // 2, i % 2, Qt.AlignmentFlag.AlignTop)

        def pintar_cabecera():
            flecha = "▶" if nombre_cat in self._secciones_colapsadas else "▼"
            cabecera.setText(f"{flecha}  {icono} {nombre_cat.upper()} ({len(items)})")

        def alternar():
            if nombre_cat in self._secciones_colapsadas:
                self._secciones_colapsadas.discard(nombre_cat)
            else:
                self._secciones_colapsadas.add(nombre_cat)
            contenedor.setVisible(nombre_cat not in self._secciones_colapsadas)
            pintar_cabecera()

        cabecera.clicked.connect(alternar)
        contenedor.setVisible(nombre_cat not in self._secciones_colapsadas)
        pintar_cabecera()

        self.lista_mio.add(cabecera, full=True)
        self.lista_mio.add(contenedor, full=True)

    def _on_tarjeta_clicada(self, uid):
        # Un segundo clic sobre la misma tarjeta cierra el perfil
        self._seleccionar_staff(None if uid == self.uid_seleccionado else uid)

    def _seleccionar_staff(self, uid):
        nuevo = uid if uid in self.tarjetas_mio else None
        if nuevo != self.uid_seleccionado:
            self._ver_todos = False
        self.uid_seleccionado = nuevo
        for u, tarjeta in self.tarjetas_mio.items():
            tarjeta.set_seleccionada(u == nuevo)

        comp = self.engine.comparar_miembro_staff(nuevo) if nuevo else None
        if not comp:
            self.uid_seleccionado = None
            self._comp_actual = None
            self._nombre_busqueda = ""
            self.panel_detalle.hide()
            return

        self._comp_actual = comp
        self._pintar_detalle()
        if not self.panel_detalle.isVisible():
            self.panel_detalle.show()
            fade_in(self.panel_detalle, 220)

    def _pintar_detalle(self):
        comp = self._comp_actual
        if not comp:
            return
        m = comp["miembro"]
        self._estilo_panel_detalle(m["estado_color"])
        self.lbl_det_titulo.setText(m["nombre"])
        self.lbl_det_resumen.setText(
            f"{m['area']} · Nota {m['nota_20']}/20 ({m['nota_100']}) · "
            f"Contrato {m['contrato_fin']} · {m['estado_txt']}"
        )

        lista = []
        self.btn_ver_todos.hide()
        if comp["modo"] == "area":
            companeros = comp["companeros"]
            self.lbl_det_puesto.setText(
                f"Puesto {comp['puesto_area']}º de {comp['total_area']} en {m['area']} · "
                f"media del área {comp['media_area']}/20"
            )
            visibles = companeros if self._ver_todos else companeros[:MAX_COMPANEROS_VISIBLES]
            for c in visibles:
                signo = "+" if c["diff"] >= 0 else ""
                lista.append(f"{signo}{c['diff']} vs {c['nombre']} ({c['nota_20']}/20)")
            if len(companeros) > MAX_COMPANEROS_VISIBLES:
                self.btn_ver_todos.setText("Ver menos" if self._ver_todos else f"Ver todos ({len(companeros)})")
                self.btn_ver_todos.show()
        elif comp["modo"] == "media_club":
            signo = "+" if comp["diff_media"] >= 0 else ""
            self.lbl_det_puesto.setText(
                f"Único en su área · {signo}{comp['diff_media']} vs la media del resto del staff ({comp['media_club']}/20)"
            )
        else:
            self.lbl_det_puesto.setText("Es el único miembro del primer equipo: no hay con quién compararlo.")

        self.lbl_det_lista.setText("\n".join(lista))
        self.scroll_det.setVisible(bool(lista))
        if lista:
            self.scroll_det.setFixedHeight(min(130, self.lbl_det_lista.sizeHint().height() + 6))

        self.cuerpo_detalle.setVisible(not self._detalle_colapsado)
        self.btn_toggle_det.setText("▸" if self._detalle_colapsado else "▾")

        self._nombre_busqueda = limpiar_valor(m.get("nombre_busqueda"))
        self.btn_buscar_fm.setEnabled(bool(self._nombre_busqueda))

    def _alternar_detalle(self):
        self._detalle_colapsado = not self._detalle_colapsado
        self._pintar_detalle()

    def _alternar_ver_todos(self):
        self._ver_todos = not self._ver_todos
        self._pintar_detalle()

    def _emitir_buscar_en_fm(self):
        nombre = limpiar_valor(self._nombre_busqueda)
        if nombre:
            self.solicitar_buscar_en_fm.emit(nombre)

    def _actualizar_resumen_mio(self, n):
        texto = f"Primer equipo: {n} miembros"
        con = self.engine.conciliar_staff_con_informe()
        if con and not con["coincide"]:
            texto += f"  ·  ⚠ el informe del juego cuenta {con['total_juego']} (detalle en Huecos)"
        self.lbl_resumen_mio.setText(texto)

    def _pintar_informe(self):
        """Plazas, ocupados y vacantes reales por departamento, tal y como los muestra el juego."""
        con = self.engine.conciliar_staff_con_informe()
        if not con:
            self.lbl_informe.setText(
                "Todavía no has leído el informe del juego. Abre en FM «Club ▸ Informe del cuerpo técnico» y pulsa "
                "el botón: así verás tus plazas y vacantes reales, en vez de una estimación."
            )
            return
        lineas = []
        for f in con["filas"]:
            icono = ICONOS_CATEGORIA.get(f["clave"], "👔")
            cap = f"{f['juego_ocupados']}/{f['capacidad']}" if f["capacidad"] else f"{f['juego_ocupados']}"
            vac = f["vacantes"] or 0
            texto_vac = f"{vac} vacante{'s' if vac != 1 else ''}"
            if f["roles_vacantes"]:
                texto_vac += f" ({', '.join(f['roles_vacantes'])})"
            lineas.append(f"{icono} {f['nombre'] or f['clave']}: {cap} · {texto_vac}")
        lineas.append(
            f"Total {con['total_juego']}/{con['total_plazas']} · {con['total_vacantes']} vacantes · leído {con['fecha']}"
        )
        if not con["coincide"]:
            desglose = ", ".join(f"{f['clave']} {f['guardado']}" for f in con["filas"])
            lineas.append(
                f"⚠ Tu guardado cuenta {con['total_guardado']} personas en el primer equipo ({desglose}); el juego, "
                f"{con['total_juego']}. El guardado no indica a qué departamento pertenece cada una, así que el "
                f"reparto del panel es una estimación."
            )
        self.lbl_informe.setText("\n".join(lineas))

    def mostrar_informe_juego(self, datos=None):
        """Lo llama main.py tras leer el informe del juego (ya guardado en el motor)."""
        self._pintar_informe()
        self._actualizar_resumen_mio(len(self.engine.obtener_staff_primer_equipo()))

    def cargar_huecos(self):
        self.lista_huecos.limpiar()
        self._pintar_informe()
        datos = self.engine.obtener_huecos_staff()
        if not datos["total_staff"]:
            self.lbl_resumen_huecos.setText(
                "No hay staff del primer equipo cargado: carga una partida y pulsa Actualizar."
            )
            self.lista_huecos.fin()
            return

        v, m = datos["total_vacantes"], datos["total_mejorables"]
        if v == 0 and m == 0:
            estado = "✅ Sin huecos: tu staff cumple la estructura ideal."
        else:
            partes = []
            if v:
                partes.append(f"{v} vacante{'s' if v != 1 else ''}")
            if m:
                partes.append(f"{m} titular{'es' if m != 1 else ''} mejorable{'s' if m != 1 else ''}")
            estado = " · ".join(partes)
        self.lbl_resumen_huecos.setText(
            f"{estado}\nCompetente ≥ {datos['umbral_rev']}/20 · óptimo ≥ {datos['umbral_ok']}/20. "
            f"Ajusta las plazas ideales con − y +."
        )

        categoria_actual = None
        for fila in datos["filas"]:
            if fila["categoria"] != categoria_actual:
                categoria_actual = fila["categoria"]
                icono = ICONOS_CATEGORIA.get(categoria_actual, "👔")
                cab = lbl(f"{icono} {categoria_actual.upper()}", 12.5, C["txt2"], True,
                          extra=f"padding: 7px 4px 3px 4px; border-bottom: 1px solid {C['borde']};")
                self.lista_huecos.add(cab, full=True)
            tarjeta = FilaHuecoStaff(fila)
            tarjeta.cambiar_ideal.connect(self._on_cambiar_ideal)
            self.lista_huecos.add(tarjeta)
        self.lista_huecos.fin()

    def _on_cambiar_ideal(self, area, cantidad):
        self.engine.guardar_staff_ideal(area, cantidad)
        self.cargar_huecos()
        self._reevaluar_candidato()

    def mostrar_candidato(self, ev, cambiar_pestana=True):
        """Pinta la evaluación de un miembro del staff escaneado (la genera engine.evaluar_staff_por_nombre)."""
        if not ev:
            return
        self._candidato = ev
        color = ev.get("veredicto_color", C["cian"])
        self._estilo_panel_candidato(color)

        self.lbl_cand_titulo.setText(limpiar_valor(ev.get("nombre")) or "Staff sin nombre")
        partes = []
        if ev.get("edad"):
            partes.append(f"{ev['edad']} años")
        partes.append(limpiar_valor(ev.get("club")) or "Agente libre")
        partes.append(f"contrato {limpiar_valor(ev.get('contrato_fin'), '--')}")
        self.lbl_cand_sub.setText(" · ".join(partes))

        self.lbl_cand_veredicto.setText(limpiar_valor(ev.get("veredicto_txt")))
        self.lbl_cand_veredicto.setStyleSheet(qss_lbl(15, color, True))
        self.lbl_cand_lineas.setText("\n\n".join(ev.get("lineas", [])))

        ranking = ev.get("ranking", [])
        self.lbl_cand_rank_tit.setVisible(bool(ranking))
        self.lbl_cand_rank.setVisible(bool(ranking))
        self.lbl_cand_rank.setText(
            "\n".join(f"{r['icono']} {r['puesto']} · {r['nota']}/20" for r in ranking)
        )

        self.lbl_cand_vacio.hide()
        self.scroll_cand.show()
        fade_in(self.panel_cand, 260)
        if cambiar_pestana:
            self.tabs.setCurrentWidget(self.tab_candidato)

    def _reevaluar_candidato(self):
        if not self._candidato or not self._candidato.get("uid"):
            return
        nuevo = self.engine.evaluar_staff_por_uid(self._candidato["uid"])
        if nuevo:
            self.mostrar_candidato(nuevo, cambiar_pestana=False)

    def ejecutar_comparacion_staff(self):
        self.lista_comp.limpiar()
        rival = self.txt_rival_staff.text().strip() or limpiar_valor(self.engine.obtener_proximo_rival())
        datos = self.engine.comparar_staff_primer_equipo(rival)

        cab = (
            f"{datos['mi_club'] or 'Tu club'} ({datos['total_mio']} staff)  vs  "
            f"{datos['rival_club'] or 'Sin rival seleccionado'} ({datos['total_rival']} staff)"
        )
        self.lista_comp.add(lbl(cab, 13.5, C["cian"], True, extra="padding: 2px 2px 4px 2px;"), full=True)

        for fila in datos["areas"]:
            m_val = f"{fila['mi_nota']}/20" if fila["mi_nota"] is not None else "--"
            r_val = f"{fila['rival_nota']}/20" if fila["rival_nota"] is not None else "--"
            if fila["diff"] is not None:
                signo = "+" if fila["diff"] >= 0 else ""
                badge = f"{signo}{fila['diff']}"
                color = C["verde"] if fila["diff"] >= 0.5 else (C["rojo"] if fila["diff"] <= -0.5 else C["ambar"])
            else:
                badge = "N/A"
                color = C["txt3"]

            sub = f"Tu primer equipo: {m_val}   |   Rival primer equipo: {r_val}"
            self.lista_comp.add(self._tarjeta_fila(fila["area"], sub, badge, color))
        self.lista_comp.fin()