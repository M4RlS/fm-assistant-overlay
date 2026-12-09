import threading
import time

import keyboard
from PyQt6.QtCore import QThread, pyqtSignal


class HotkeyThread(QThread):
    """Atajos globales que funcionan incluso con FM26 en primer plano.

    · tecla       (F9 por defecto)  -> tecla_pulsada : escanear la pantalla
    · tecla_panel (F10 por defecto) -> alternar_panel: mostrar / minimizar el panel

    El hilo duerme en un Event (cero consumo) y se despierta al pedir la interrupción.
    """
    tecla_pulsada = pyqtSignal()
    alternar_panel = pyqtSignal()
    error = pyqtSignal(str)

    ANTIRREBOTE_S = 0.35  # evita disparos repetidos si mantienes la tecla pulsada

    def __init__(self, tecla="F9", tecla_panel="F10"):
        super().__init__()
        self.tecla = tecla
        self.tecla_panel = tecla_panel
        self._parar = threading.Event()
        self._ultimo = {}

    def requestInterruption(self):
        super().requestInterruption()
        self._parar.set()

    def _lanzar(self, nombre, senal):
        ahora = time.monotonic()
        if ahora - self._ultimo.get(nombre, 0.0) < self.ANTIRREBOTE_S:
            return
        self._ultimo[nombre] = ahora
        senal.emit()

    def disparar(self):
        self._lanzar("scan", self.tecla_pulsada)

    def disparar_panel(self):
        self._lanzar("panel", self.alternar_panel)

    def run(self):
        manejadores = []
        try:
            manejadores.append(keyboard.add_hotkey(self.tecla, self.disparar))
            if self.tecla_panel:
                manejadores.append(keyboard.add_hotkey(self.tecla_panel, self.disparar_panel))
        except Exception as e:  # p. ej. falta de permisos en el hook de teclado
            self.error.emit(f"No se pudieron registrar los atajos de teclado: {e}")
            return

        self._parar.wait()

        for m in manejadores:
            try:
                keyboard.remove_hotkey(m)
            except Exception:
                pass