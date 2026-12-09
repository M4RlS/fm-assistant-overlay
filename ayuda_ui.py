"""Pestaña ❓ Ayuda de FM Tactical Copilot.

No importa el tema de la app: recibe sus helpers de estilo (lbl, boton, C, caja, scroll) desde main.py,
así usa exactamente el mismo aspecto y se puede probar sin la ventana principal.
"""
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QApplication, QCheckBox, QDialog, QHBoxLayout, QVBoxLayout, QWidget

from ayuda import (
    ATAJOS,
    MANUAL,
    MANUAL_RESUMEN,
    CONSEJOS_NOVATO,
    GLOSARIO,
    PASOS_INICIO,
    PROBLEMAS,
    SEMAFOROS,
    diagnostico_sistema,
    informe_texto,
    resumen_diagnostico,
)

ICONO_NIVEL = {"ok": "✅", "warn": "⚠️", "err": "❌", "info": "ℹ️"}


class DialogoManual(QDialog):
    """Ventana de bienvenida con el manual. Se muestra al arrancar salvo que se marque «No volver a mostrar»."""

    def __init__(self, h, parent=None, al_cerrar=None):
        super().__init__(parent)
        self.h = h
        self._al_cerrar = al_cerrar
        C, lbl = h["C"], h["lbl"]
        self.setWindowTitle("Bienvenido · Manual de instrucciones")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setModal(False)
        self.resize(780, 660)
        self.setStyleSheet(f"QDialog {{ background: {C['bg']}; }}")

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(18, 16, 18, 14)
        raiz.setSpacing(10)
        raiz.addWidget(lbl("📖  BIENVENIDO A FM TACTICAL COPILOT", 18, C["txt"], True, extra="letter-spacing: 1px;"))
        raiz.addWidget(lbl(MANUAL_RESUMEN, 12.5, C["txt2"], wrap=True))

        cont = QWidget()
        v = QVBoxLayout(cont)
        v.setContentsMargins(2, 2, 8, 2)
        v.setSpacing(8)
        v.addWidget(lbl("🚀  EMPEZAR EN 4 PASOS", 12, C["violeta_l"], True, extra="letter-spacing: 1.2px;"))
        for num, titulo, texto in PASOS_INICIO:
            marco = self._tarjeta(C["violeta"])
            l = marco.layout()
            l.addWidget(lbl(f"{num}.  {titulo}", 13, C["txt"], True, wrap=True))
            l.addWidget(lbl(texto, 12, C["txt2"], wrap=True))
            v.addWidget(marco)
        v.addWidget(lbl("📚  QUÉ HACE CADA PESTAÑA", 12, C["violeta_l"], True,
                        extra="letter-spacing: 1.2px; padding-top: 8px;"))
        for titulo, sirve, pasos in MANUAL:
            marco = self._tarjeta(C["borde_h"])
            l = marco.layout()
            l.addWidget(lbl(titulo, 13, C["txt"], True, wrap=True))
            l.addWidget(lbl(sirve, 12.5, C["cian"], True, wrap=True))
            for paso in pasos:
                l.addWidget(lbl(f"•  {paso}", 12, C["txt2"], wrap=True))
            v.addWidget(marco)
        v.addStretch()
        raiz.addWidget(h["scroll"](cont), 1)

        self.chk = QCheckBox("No volver a mostrar este manual al iniciar  (lo tienes siempre en ❓ Ayuda)")
        self.chk.setStyleSheet(f"QCheckBox {{ color: {C['txt2']}; font-size: 12px; }}")
        raiz.addWidget(self.chk)
        fila = QHBoxLayout()
        fila.addStretch()
        fila.addWidget(h["boton"]("Entendido", "verde", 34, "Cerrar el manual", 150, 13, cb=self.accept))
        raiz.addLayout(fila)

    def _tarjeta(self, color):
        marco = self.h["caja"]("TarjetaManual", color)
        lay = QVBoxLayout(marco)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(4)
        return marco

    def no_volver_a_mostrar(self):
        return self.chk.isChecked()

    def done(self, resultado):
        try:
            if self._al_cerrar is not None:
                self._al_cerrar(not self.no_volver_a_mostrar())
        finally:
            super().done(resultado)


class PestanaAyuda:
    """`h` es un dict con: lbl, boton, C, caja(nombre, color) y scroll(widget).

    `obtener_estado()` devuelve los argumentos de ayuda.diagnostico_sistema; `al_cambiar_modo(bool)` se llama
    al activar o desactivar el modo principiante.
    """

    def __init__(self, h, obtener_estado, al_cambiar_modo, modo_novato=True,
                 al_cambiar_inicio=None, manual_al_inicio=True,
                 al_cambiar_autorecarga=None, autorecarga=True):
        self.h = h
        self.obtener_estado = obtener_estado
        self.al_cambiar_modo = al_cambiar_modo
        self.modo_novato = bool(modo_novato)
        self.al_cambiar_inicio = al_cambiar_inicio
        self.manual_al_inicio = bool(manual_al_inicio)
        self.al_cambiar_autorecarga = al_cambiar_autorecarga
        self.autorecarga = bool(autorecarga)
        self._items = []
        self.widget = self._construir()

    # ------------------------------------------------------------------ utilidades
    @staticmethod
    def _limpiar(layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _tarjeta(self, nombre, color=None):
        marco = self.h["caja"](nombre, color)
        lay = QVBoxLayout(marco)
        lay.setContentsMargins(14, 11, 14, 11)
        lay.setSpacing(6)
        return marco, lay

    def _seccion(self, destino, titulo, rellenar, abierta=False):
        """Bloque plegable: botón de cabecera + contenido que se muestra u oculta."""
        h = self.h
        contenido = QWidget()
        lay = QVBoxLayout(contenido)
        lay.setContentsMargins(4, 4, 4, 8)
        lay.setSpacing(8)
        rellenar(lay)
        contenido.setVisible(abierta)

        boton_cab = h["boton"]("", "neutro", 34, size=12.5)
        boton_cab.setStyleSheet(boton_cab.styleSheet() + "QPushButton { text-align: left; padding-left: 14px; }")

        def pintar():
            boton_cab.setText(f"{'▼' if contenido.isVisible() else '▶'}   {titulo}")

        def alternar():
            contenido.setVisible(not contenido.isVisible())
            pintar()

        boton_cab.clicked.connect(alternar)
        pintar()
        destino.addWidget(boton_cab)
        destino.addWidget(contenido)

    # ------------------------------------------------------------------ construcción
    def _construir(self):
        h, C = self.h, self.h["C"]
        lbl = h["lbl"]
        contenido = QWidget()
        v = QVBoxLayout(contenido)
        v.setContentsMargins(4, 4, 8, 4)
        v.setSpacing(10)

        v.addWidget(lbl("AYUDA Y PRIMEROS PASOS", 20, C["txt"], True, extra="letter-spacing: 1px;"))
        v.addWidget(lbl("Todo lo que necesitas para empezar, aunque sea tu primera vez con Football Manager.",
                        12.5, C["txt2"], wrap=True))

        # el estado del sistema vive en su propia pestaña
        cont_sistema = QWidget()
        vs = QVBoxLayout(cont_sistema)
        vs.setContentsMargins(4, 4, 8, 4)
        vs.setSpacing(10)
        vs.addWidget(lbl("ESTADO DEL SISTEMA", 20, C["txt"], True, extra="letter-spacing: 1px;"))
        vs.addWidget(lbl("Comprueba que la partida, el lector de pantalla y los atajos funcionan.",
                         12.5, C["txt2"], wrap=True))

        # ---- modo principiante
        caja_modo, lay_m = self._tarjeta("CajaModoNovato", C["verde"])
        fila = QHBoxLayout()
        textos = QVBoxLayout()
        textos.setSpacing(2)
        textos.addWidget(lbl("MODO PRINCIPIANTE", 11.5, C["verde_l"], True, extra="letter-spacing: 1.2px;"))
        textos.addWidget(lbl("Añade una explicación en lenguaje llano a cada diagnóstico de jugador "
                             "(qué significa y qué hacer).", 12, C["txt2"], wrap=True))
        fila.addLayout(textos, 1)
        self.btn_modo = h["boton"]("", "verde", 30, "Activar o desactivar las explicaciones", 150, 12,
                                   cb=self._alternar_modo)
        fila.addWidget(self.btn_modo)
        lay_m.addLayout(fila)
        v.addWidget(caja_modo)
        self._pintar_boton_modo()

        # ---- manual de instrucciones (lo primero que se ve)
        caja_manual, lay_man = self._tarjeta("CajaManual", C["violeta"])
        fila_m = QHBoxLayout()
        fila_m.addWidget(lbl("📖  MANUAL DE INSTRUCCIONES", 13, C["violeta_l"], True, extra="letter-spacing: 1.2px;"), 1)
        if self.al_cambiar_inicio is not None:
            self.btn_inicio = h["boton"]("", "neutro", 26, "Mostrar este manual en una ventana cada vez que se abre la app",
                                         210, 11.5, cb=self._alternar_inicio)
            fila_m.addWidget(self.btn_inicio)
        lay_man.addLayout(fila_m)
        lay_man.addWidget(lbl(MANUAL_RESUMEN, 12, C["txt2"], wrap=True))
        v.addWidget(caja_manual)
        for i, (titulo, sirve, pasos) in enumerate(MANUAL):
            self._seccion(v, titulo, lambda lay, sirve=sirve, pasos=pasos: self._rellenar_manual(lay, sirve, pasos),
                          abierta=(i == 0))
        if self.al_cambiar_inicio is not None:
            self._pintar_boton_inicio()

        # ---- estado del sistema (siempre visible)
        self.caja_estado, lay_e = self._tarjeta("CajaEstadoSistema", C["cian"])
        lay_e.addWidget(lbl("COMPROBACIONES", 11.5, C["cian"], True, extra="letter-spacing: 1.2px;"))
        self.lbl_resumen = lbl("Comprobando…", 14, C["txt"], True, wrap=True)
        lay_e.addWidget(self.lbl_resumen)
        self.lay_items = QVBoxLayout()
        self.lay_items.setSpacing(7)
        lay_e.addLayout(self.lay_items)
        vs.addWidget(self.caja_estado)

        caja_nota, lay_n = self._tarjeta("CajaNotaAutomatismos", C["ambar"])
        lay_n.addWidget(lbl("💡  NOTA", 11.5, C["ambar_l"], True, extra="letter-spacing: 1.2px;"))
        lay_n.addWidget(lbl("Si los automatismos fallan, espera 5 segundos y vuelve a intentarlo.", 13, C["txt"],
                            wrap=True))
        vs.addWidget(caja_nota)

        # ---- recarga automática al guardar en FM
        caja_auto, lay_a = self._tarjeta("CajaAutorecarga", C["verde"])
        fila_a = QHBoxLayout()
        txt_a = QVBoxLayout()
        txt_a.setSpacing(2)
        txt_a.addWidget(lbl("RECARGA AUTOMÁTICA", 11.5, C["verde_l"], True, extra="letter-spacing: 1.2px;"))
        txt_a.addWidget(lbl("Cuando guardas la partida en FM, el panel se actualiza solo en unos segundos "
                            "(sin pulsar 🔄).", 12, C["txt2"], wrap=True))
        fila_a.addLayout(txt_a, 1)
        self.btn_auto = h["boton"]("", "verde", 30, "Actualizar el panel al detectar un guardado nuevo", 150, 12,
                                   cb=self._alternar_auto)
        fila_a.addWidget(self.btn_auto)
        lay_a.addLayout(fila_a)
        vs.addWidget(caja_auto)
        self._pintar_boton_auto()

        # ---- reportar un problema
        caja_rep, lay_r = self._tarjeta("CajaReporte", C["rojo"])
        fila_r = QHBoxLayout()
        txt_r = QVBoxLayout()
        txt_r.setSpacing(2)
        txt_r.addWidget(lbl("¿ALGO NO FUNCIONA?", 11.5, C["rojo_l"], True, extra="letter-spacing: 1.2px;"))
        txt_r.addWidget(lbl("Copia un resumen de cómo está todo para pegarlo en tu mensaje y que se pueda ayudar "
                            "mejor. Solo incluye datos técnicos del programa y de tu partida.", 12, C["txt2"], wrap=True))
        fila_r.addLayout(txt_r, 1)
        self.btn_reporte = h["boton"]("🆘 Reportar un problema", "neutro", 30,
                                      "Copia el diagnóstico al portapapeles", 190, 12, cb=self.reportar_problema)
        fila_r.addWidget(self.btn_reporte)
        lay_r.addLayout(fila_r)
        vs.addWidget(caja_rep)
        vs.addStretch()
        self.widget_sistema = self.h["scroll"](cont_sistema)

        # ---- secciones plegables
        self._seccion(v, "🚀  Empezar en 4 pasos", self._rellenar_pasos)
        self._seccion(v, "🎨  Qué significan las etiquetas y colores", self._rellenar_semaforos)
        self._seccion(v, "📚  Glosario para novatos", self._rellenar_glosario)
        self._seccion(v, "🎓  Consejos para tus primeras temporadas", self._rellenar_consejos)
        self._seccion(v, "⌨️  Atajos de teclado", self._rellenar_atajos)
        self._seccion(v, "🛠️  Si algo no funciona", self._rellenar_problemas)
        v.addStretch()
        return self.h["scroll"](contenido)

    def _rellenar_manual(self, lay, sirve, pasos):
        h, C = self.h, self.h["C"]
        marco, l = self._tarjeta("ManualPestana", C["violeta"])
        l.setSpacing(5)
        l.addWidget(h["lbl"](sirve, 12.5, C["txt"], True, wrap=True))
        for paso in pasos:
            l.addWidget(h["lbl"](f"•  {paso}", 12, C["txt2"], wrap=True))
        lay.addWidget(marco)

    def _pintar_boton_inicio(self):
        self.btn_inicio.setText("✔ Mostrar al iniciar" if self.manual_al_inicio else "No mostrar al iniciar")
        self.btn_inicio.setStyleSheet(self.h["estilo_boton"]("verde" if self.manual_al_inicio else "neutro", 11.5))

    def fijar_manual_al_inicio(self, activo):
        """Lo llama la ventana de bienvenida al marcar o desmarcar «No volver a mostrar»."""
        self.manual_al_inicio = bool(activo)
        if self.al_cambiar_inicio is not None:
            self._pintar_boton_inicio()

    def _alternar_inicio(self):
        self.manual_al_inicio = not self.manual_al_inicio
        self._pintar_boton_inicio()
        self.al_cambiar_inicio(self.manual_al_inicio)

    def _rellenar_pasos(self, lay):
        h, C = self.h, self.h["C"]
        for num, titulo, texto in PASOS_INICIO:
            marco, l = self._tarjeta(f"Paso{num}", C["violeta"])
            l.setSpacing(3)
            l.addWidget(h["lbl"](f"{num}.  {titulo}", 13, C["txt"], True, wrap=True))
            l.addWidget(h["lbl"](texto, 12, C["txt2"], wrap=True))
            lay.addWidget(marco)

    def _rellenar_semaforos(self, lay):
        h, C = self.h, self.h["C"]
        lay.addWidget(h["lbl"]("Cada ficha de jugador lleva una etiqueta. Esto es lo que quiere decir cada una:",
                               12, C["txt2"], wrap=True))
        for _clave, visible, texto in SEMAFOROS:
            marco, l = self._tarjeta("Semaforo", C["borde_h"])
            l.setSpacing(3)
            l.addWidget(h["lbl"](visible, 12.5, C["txt"], True, wrap=True))
            l.addWidget(h["lbl"](texto, 12, C["txt2"], wrap=True))
            lay.addWidget(marco)

    def _rellenar_glosario(self, lay):
        h, C = self.h, self.h["C"]
        for termino, texto in GLOSARIO:
            marco, l = self._tarjeta("Termino", C["violeta"])
            l.setSpacing(3)
            l.addWidget(h["lbl"](termino, 12.5, C["violeta_l"], True, wrap=True))
            l.addWidget(h["lbl"](texto, 12, C["txt2"], wrap=True))
            lay.addWidget(marco)

    def _rellenar_consejos(self, lay):
        h, C = self.h, self.h["C"]
        marco, l = self._tarjeta("Consejos", C["ambar"])
        for i, texto in enumerate(CONSEJOS_NOVATO, 1):
            l.addWidget(h["lbl"](f"{i}.  {texto}", 12, C["txt2"], wrap=True))
        lay.addWidget(marco)

    def _rellenar_atajos(self, lay):
        h, C = self.h, self.h["C"]
        marco, l = self._tarjeta("Atajos", C["azul"])
        for tecla, texto in ATAJOS:
            fila = QHBoxLayout()
            fila.addWidget(h["lbl"](tecla, 12.5, C["cian"], True), 0)
            fila.addWidget(h["lbl"](texto, 12, C["txt2"], wrap=True), 1)
            l.addLayout(fila)
        lay.addWidget(marco)

    def _rellenar_problemas(self, lay):
        h, C = self.h, self.h["C"]
        for problema, solucion in PROBLEMAS:
            marco, l = self._tarjeta("Problema", C["rojo"])
            l.setSpacing(3)
            l.addWidget(h["lbl"](problema, 12.5, C["rojo_l"], True, wrap=True))
            l.addWidget(h["lbl"](solucion, 12, C["txt2"], wrap=True))
            lay.addWidget(marco)

    # ------------------------------------------------------------------ estado y modo
    def refrescar(self):
        """Vuelve a comprobar el sistema y repinta la tarjeta de estado."""
        h, C = self.h, self.h["C"]
        try:
            self._items = diagnostico_sistema(**self.obtener_estado())
        except Exception as e:  # nunca debe romper la ventana por un fallo al diagnosticar
            self._items = [{"nivel": "err", "titulo": "No se pudo comprobar el estado", "detalle": str(e),
                            "solucion": "Reinicia el programa."}]
        nivel, texto = resumen_diagnostico(self._items)
        color = {"ok": C["verde"], "warn": C["ambar_l"], "err": C["rojo_l"]}.get(nivel, C["txt"])
        self.lbl_resumen.setText(f"{ICONO_NIVEL.get(nivel, '')}  {texto}")
        self.lbl_resumen.setStyleSheet(h["qss_lbl"](14, color, True))
        self._limpiar(self.lay_items)
        orden = {"err": 0, "warn": 1, "info": 2, "ok": 3}
        colores = {"ok": C["verde_l"], "warn": C["ambar_l"], "err": C["rojo_l"], "info": C["cian"]}
        for item in sorted(self._items, key=lambda i: orden.get(i["nivel"], 9)):
            bloque = QWidget()
            lb = QVBoxLayout(bloque)
            lb.setContentsMargins(0, 0, 0, 0)
            lb.setSpacing(1)
            lb.addWidget(h["lbl"](f"{ICONO_NIVEL.get(item['nivel'], '')}  {item['titulo']}", 12.5,
                                  colores.get(item["nivel"], C["txt"]), True, wrap=True))
            if item["detalle"]:
                lb.addWidget(h["lbl"](item["detalle"], 12, C["txt2"], wrap=True))
            if item["solucion"] and item["nivel"] in ("warn", "err"):
                lb.addWidget(h["lbl"](f"➜  {item['solucion']}", 12, C["txt"], wrap=True))
            self.lay_items.addWidget(bloque)

    # ------------------------------------------------------------------ recarga automática y reporte
    def _pintar_boton_auto(self):
        self.btn_auto.setText("✔ ACTIVADA" if self.autorecarga else "DESACTIVADA")
        self.btn_auto.setStyleSheet(self.h["estilo_boton"]("verde" if self.autorecarga else "neutro", 12))

    def _alternar_auto(self):
        self.autorecarga = not self.autorecarga
        self._pintar_boton_auto()
        if self.al_cambiar_autorecarga is not None:
            self.al_cambiar_autorecarga(self.autorecarga)

    def reportar_problema(self):
        """Copia el diagnóstico (y, si hay, el resumen técnico del staff) al portapapeles y lo guarda en un archivo."""
        if not self._items:
            self.refrescar()
        partes = ["REPORTE DE PROBLEMA · FM Tactical Copilot", "", informe_texto(self._items)]
        extra = self.h.get("informe_staff")
        if extra:
            try:
                partes += ["", extra()]
            except Exception as e:
                partes += ["", f"(No se pudo generar el resumen del staff: {e})"]
        texto = "\n".join(partes)
        QApplication.clipboard().setText(texto)
        try:
            with open("reporte_problema.txt", "w", encoding="utf-8") as f:
                f.write(texto)
        except OSError:
            pass
        self.btn_reporte.setText("✔ Copiado · pégalo en tu mensaje")
        QTimer.singleShot(3500, lambda: self.btn_reporte.setText("🆘 Reportar un problema"))

    def _pintar_boton_modo(self):
        self.btn_modo.setText("✔ ACTIVADO" if self.modo_novato else "DESACTIVADO")
        self.btn_modo.setStyleSheet(self.h["estilo_boton"]("verde" if self.modo_novato else "neutro", 12))

    def _alternar_modo(self):
        self.modo_novato = not self.modo_novato
        self._pintar_boton_modo()
        self.al_cambiar_modo(self.modo_novato)