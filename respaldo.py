"""Detecta qué está haciendo Google Photos: revisar carpetas, subir o esperar.

Mira la actividad de los procesos de Chrome de Google Photos (CPU y disco del
proceso principal), la red del equipo, el título de la ventana y, si se la
pasan, los textos de la página leídos con la Accesibilidad de Windows. No lee
archivos. Es una estimación, suficiente para avisar.
"""

import time

import psutil

REVISANDO = "revisando"
SUBIENDO = "subiendo"
ESPERA = "espera"
SESION = "sesion"
PAUSADO = "pausado"
APAGADO = "apagado"

# Umbrales (calculados con Google Photos en esta PC).
CPU_REVISANDO = 15.0      # % del equipo entero
LECTURA_REVISANDO = 50.0  # MB/s leídos por el proceso principal
LECTURA_SUBIENDO = 2.0    # MB/s
RED_SUBIENDO = 2.0        # MB/s enviados por el equipo
CPU_SUBIENDO = 3.0        # % del equipo
MUESTRAS_CONFIRMA = 2     # 10 s seguidos de actividad para cambiar de estado
MUESTRAS_QUIETAS = 4      # 20 s sin actividad para decir «en espera»
MUESTRAS_SUBIENDO = 24    # 2 min de subida seguida para avisar desde «en espera»

# Textos del título de la ventana que indican que hay que iniciar sesión.
TITULOS_SESION = (
    "sign in", "signin", "sign-in", "log in", "login",
    "iniciar sesión", "iniciar sesion", "inicia sesión", "inicia sesion",
    "iniciar sessão", "iniciar sessao", "fazer login",
    "google accounts", "accounts.google", "cuentas de google",
    "accede a tu cuenta", "identifícate", "identificate", "conéctate",
    "conectate", "se connecter", "connexion", "comptes google",
    "anmelden", "google-konten", "accedi", "account google",
    "inloggen", "google-accounts", "zaloguj", "konta google",
    "войдите", "аккаунты google",
)

# Textos de la página (leídos con la Accesibilidad de Windows) que indican
# que Google Photos pide iniciar sesión.
TEXTOS_SESION_PAGINA = (
    # Español e inglés
    "use your google account", "usa tu cuenta de google",
    "email or phone", "correo electrónico o teléfono", "correo o teléfono",
    "forgot email", "¿olvidaste tu correo",
    "to continue to google photos", "para continuar a google photos",
    "sign in", "iniciar sesión", "iniciar sesion", "inicia sesión",
    "accede a tu cuenta", "identifícate", "log in",
    # Portugués
    "use sua conta do google", "usar sua conta do google",
    "e-mail ou telefone", "esqueceu seu e-mail", "fazer login",
    "para continuar no google fotos", "criar conta",
    # Francés
    "utilisez votre compte google", "adresse e-mail ou numéro de téléphone",
    "adresse e-mail ou téléphone", "e-mail ou téléphone",
    "mot de passe oublié", "pour continuer vers google photos",
    "se connecter", "créer un compte",
    # Alemán
    "melde dich mit deinem google-konto an", "mit deinem google-konto",
    "e-mail-adresse oder telefonnummer", "e-mail oder telefonnummer",
    "passwort vergessen", "weiter zu google fotos", "anmelden",
    "konto erstellen",
    # Italiano
    "usa il tuo account google", "utilizza il tuo account google",
    "email o numero di telefono", "email o telefono",
    "password dimenticata", "per continuare su google foto",
    "accedi", "crea account",
    # Neerlandés
    "gebruik je google-account", "e-mailadres of telefoonnummer",
    "wachtwoord vergeten", "inloggen", "account maken",
    # Polaco
    "użyj konta google", "adres e-mail lub numer telefonu",
    "nie pamiętasz adresu e-mail", "zaloguj się", "utwórz konto",
    # Ruso
    "используйте аккаунт google",
    "адрес электронной почты или номер телефона",
    "забыли адрес электронной почты", "войдите", "создать аккаунт",
)

# Textos de la página que indican que el respaldo está desactivado o en pausa.
TEXTOS_PAUSA_PAGINA = (
    # Inglés
    "backup is off", "backup is paused", "backup paused",
    "turn on backup", "backup is turned off", "backup off",
    # Español
    "respaldo está desactivado", "respaldo desactivado",
    "respaldo está en pausa", "respaldo en pausa",
    "activar respaldo", "activa el respaldo",
    "copia de seguridad está desactivada", "copia de seguridad desactivada",
    "copia de seguridad está en pausa", "copia de seguridad en pausa",
    "activar copia de seguridad", "activa la copia de seguridad",
    # Portugués
    "backup desativado", "fazer backup está desativado",
    "backup está pausado", "backup pausado", "ativar backup",
    # Francés
    "sauvegarde est désactivée", "sauvegarde désactivée",
    "sauvegarde est en pause", "sauvegarde en pause",
    "activer la sauvegarde",
    # Alemán
    "sicherung ist deaktiviert", "sicherung deaktiviert",
    "sicherung ist pausiert", "sicherung pausiert",
    "sicherung aktivieren",
    # Italiano
    "backup è disattivato", "backup disattivato",
    "backup è in pausa", "backup in pausa", "attiva backup",
    # Neerlandés
    "back-up is uitgeschakeld", "back-up uitgeschakeld",
    "back-up is gepauzeerd", "back-up gepauzeerd",
    "back-up inschakelen",
)


def pagina_pide_sesion(texto):
    """True si los textos de la página son los de la pantalla de inicio de sesión."""
    bajo = (texto or "").lower()
    return bool(bajo) and any(parte in bajo for parte in TEXTOS_SESION_PAGINA)


def pagina_respaldo_pausado(texto):
    """True si los textos de la página dicen que el respaldo está desactivado o en pausa."""
    bajo = (texto or "").lower()
    return bool(bajo) and any(parte in bajo for parte in TEXTOS_PAUSA_PAGINA)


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

    def mirar(self, ventanas, familia, raiz, nucleos, pagina=None):
        """Devuelve el estado (REVISANDO, SUBIENDO, ESPERA, SESION, PAUSADO, APAGADO).

        `pagina` son los textos de la página leídos con la Accesibilidad de
        Windows (o None si no se pudieron leer).
        """
        ahora = time.time()
        pide_sesion = pagina_pide_sesion(pagina)
        for v in ventanas or []:
            titulo = (v.get("titulo") or "").lower()
            if pide_sesion or any(parte in titulo for parte in TITULOS_SESION):
                self.olvidar()
                self.estado = SESION
                return self.estado
        if pagina_respaldo_pausado(pagina):
            self.olvidar()
            self.estado = PAUSADO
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
                # Desde «en espera» una subida debe durar 2 min (no 10 s):
                # así un pico corto no manda avisos de «subiendo» y «al día».
                necesarias = MUESTRAS_CONFIRMA
                if activo == SUBIENDO and self.estado not in (
                    REVISANDO, SUBIENDO,
                ):
                    necesarias = MUESTRAS_SUBIENDO
                if self._cand_n >= necesarias:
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
