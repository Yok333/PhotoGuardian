"""Detecta qué está haciendo Google Photos: revisar carpetas, subir o esperar.

No lee la página ni los archivos: solo mira la actividad de los procesos de
Chrome de Google Photos (CPU y disco del proceso principal), la red del equipo
y el título de la ventana. Es una estimación, suficiente para avisar.
"""

import time

import psutil

REVISANDO = "revisando"
SUBIENDO = "subiendo"
ESPERA = "espera"
SESION = "sesion"
APAGADO = "apagado"

# Umbrales (calculados con Google Photos en esta PC).
CPU_REVISANDO = 15.0      # % del equipo entero
LECTURA_REVISANDO = 50.0  # MB/s leídos por el proceso principal
LECTURA_SUBIENDO = 2.0    # MB/s
RED_SUBIENDO = 2.0        # MB/s enviados por el equipo
CPU_SUBIENDO = 3.0        # % del equipo
MUESTRAS_CONFIRMA = 2     # 10 s seguidos de actividad para cambiar de estado
MUESTRAS_QUIETAS = 4      # 20 s sin actividad para decir «en espera»

# Textos del título de la ventana que indican que hay que iniciar sesión.
TITULOS_SESION = (
    "sign in", "iniciar sesión", "iniciar sesion",
    "google accounts", "accounts.google", "cuentas de google",
)


class Detector:
    """Mira la actividad entre dos llamadas a mirar() y da el estado."""

    def __init__(self):
        self.prev = None
        self.estado = APAGADO
        self._quietos = 0
        self._cand = None
        self._cand_n = 0

    def olvidar(self):
        """Se olvida de la actividad anterior (Google Photos no corre)."""
        self.prev = None
        self.estado = APAGADO
        self._quietos = 0
        self._cand = None
        self._cand_n = 0

    def mirar(self, ventanas, familia, raiz, nucleos):
        """Devuelve el estado (REVISANDO, SUBIENDO, ESPERA, SESION, APAGADO)."""
        ahora = time.time()
        for v in ventanas or []:
            titulo = (v.get("titulo") or "").lower()
            if any(parte in titulo for parte in TITULOS_SESION):
                self.olvidar()
                self.estado = SESION
                return self.estado
        if not familia or not raiz:
            self.olvidar()
            return self.estado
        try:
            cpu = 0.0
            for pid in familia:
                try:
                    cpu += sum(psutil.Process(pid).cpu_times()[:2])
                except psutil.Error:
                    continue
            lectura = psutil.Process(raiz).io_counters().read_bytes
            red = psutil.net_io_counters().bytes_sent
        except psutil.Error:
            return self.estado
        if self.prev is None:
            self.prev = (ahora, cpu, lectura, red)
            return self.estado
        t0, c0, l0, n0 = self.prev
        dt = max(ahora - t0, 0.1)
        self.prev = (ahora, cpu, lectura, red)
        pct = 100.0 * (cpu - c0) / dt / max(1, nucleos)
        lee = (lectura - l0) / dt / 1e6
        envia = (red - n0) / dt / 1e6
        # Un pico aislado (una lectura corta, una tarea de JavaScript) no
        # cambia el estado: la actividad debe durar MUESTRAS_CONFIRMA muestras.
        activo = None
        if pct >= CPU_REVISANDO or lee >= LECTURA_REVISANDO:
            activo = REVISANDO
        elif lee >= LECTURA_SUBIENDO or pct >= CPU_SUBIENDO or (
            envia >= RED_SUBIENDO and pct >= 0.5
        ):
            activo = SUBIENDO
        if activo:
            self._quietos = 0
            if activo == self.estado:
                self._cand = None
                self._cand_n = 0
            else:
                if activo == self._cand:
                    self._cand_n += 1
                else:
                    self._cand = activo
                    self._cand_n = 1
                if self._cand_n >= MUESTRAS_CONFIRMA:
                    self.estado = activo
                    self._cand = None
                    self._cand_n = 0
        else:
            self._cand = None
            self._cand_n = 0
            self._quietos += 1
            if self.estado in (APAGADO, SESION) or self._quietos >= MUESTRAS_QUIETAS:
                self.estado = ESPERA
        return self.estado
