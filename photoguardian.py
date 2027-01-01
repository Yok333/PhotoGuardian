"""PhotoGuardian: cuida de que la app de Google Photos (PWA de Chrome) esté
siempre abierta y escondida, para que su respaldo de carpetas no se detenga.

Vive en la bandeja del sistema, sin ventana. No sube fotos, no toca archivos
y no pide cuentas ni contraseñas: solo abre y esconde la app oficial.
"""

import ctypes
import ctypes.wintypes as wt
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import winreg
from datetime import datetime
from pathlib import Path

import accesibilidad
import actualizar
import respaldo
from idioma import t

APP = "PhotoGuardian"
URL_PHOTOS = "https://photos.google.com/"
VERSION = "1.11.6"
MUTEX = "Local\\PhotoGuardian"
RUN_CLAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NOMBRE = APP
LOG_MAXIMO = 512 * 1024

AJUSTES_POR_DEFECTO = {
    "app_id": "ncmjhecbjeaamljdfahankockkkdmedg",
    "titulo_ventana": "Google Photos",
    "perfil": "Default",
    "ruta_chrome": "",
    "intervalo_segundos": 60,
    "espera_arranque_segundos": 20,
    "argumentos_chrome": "--disable-gpu",
    "prioridad_baja": True,
    "prioridad_inactiva_escaneo": True,
    "carpeta_respaldo": "E:\\Pictures",
    "horas_sin_actividad": 24,
    "avisos": True,
    "avisos_revision": True,
    "avisos_subida": True,
    "reinicio_seguro": True,
    "reinicio_horas": 24,
    "espacio_minimo_gb": 2,
}

# --- API de Windows -------------------------------------------------------

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.IsWindow.argtypes = [wt.HWND]
user32.IsWindow.restype = wt.BOOL
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsWindowVisible.restype = wt.BOOL
user32.IsIconic.argtypes = [wt.HWND]
user32.IsIconic.restype = wt.BOOL
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.ShowWindow.restype = wt.BOOL
user32.GetForegroundWindow.restype = wt.HWND
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.SetForegroundWindow.restype = wt.BOOL
user32.SetWindowPos.argtypes = [
    wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, ctypes.c_uint,
]
user32.SetWindowPos.restype = wt.BOOL
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostMessageW.restype = wt.BOOL
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
kernel32.CreateMutexW.restype = wt.HANDLE
kernel32.CloseHandle.argtypes = [wt.HANDLE]

_EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [_EnumProc, wt.LPARAM]
user32.EnumWindows.restype = wt.BOOL

SW_HIDE = 0
SW_SHOW = 5
SW_RESTORE = 9
WM_CLOSE = 0x0010
TOPMOST = wt.HWND(-1)
NOTOPMOST = wt.HWND(-2)
SWP_FLAGS = 0x0001 | 0x0002 | 0x0040  # sin tamaño, sin mover, mostrar
ERROR_ALREADY_EXISTS = 183

_MUTEX_HANDLE = None


# --- Rutas y utilidades ---------------------------------------------------

def carpeta_datos():
    """Carpeta de ajustes y registro. Se puede cambiar con PHOTOGUARDIAN_DATOS."""
    propia = os.environ.get("PHOTOGUARDIAN_DATOS", "").strip()
    if propia:
        return Path(propia)
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / APP


def ruta_ajustes():
    return carpeta_datos() / "ajustes.json"


def ruta_registro():
    return carpeta_datos() / "registro.log"


def carpeta_origen():
    """Carpeta con los archivos de la app (también dentro del .exe)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def _entero(valor, defecto, minimo):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return defecto
    return max(minimo, numero)


class Registro:
    """Registro simple en texto, con una línea por suceso."""

    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self._lock = threading.Lock()

    def escribir(self, texto):
        linea = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {texto}\n"
        with self._lock:
            try:
                self.ruta.parent.mkdir(parents=True, exist_ok=True)
                if self.ruta.exists() and self.ruta.stat().st_size > LOG_MAXIMO:
                    viejo = self.ruta.with_name(self.ruta.name + ".1")
                    try:
                        viejo.unlink()
                    except OSError:
                        pass
                    self.ruta.replace(viejo)
                with open(self.ruta, "a", encoding="utf-8") as archivo:
                    archivo.write(linea)
            except OSError:
                pass


def cargar_ajustes(registro=None, crear=True):
    """Lee ajustes.json. Si no existe, lo crea con los valores por defecto."""
    ruta = ruta_ajustes()
    if not ruta.exists():
        datos = dict(AJUSTES_POR_DEFECTO)
        if crear:
            try:
                ruta.parent.mkdir(parents=True, exist_ok=True)
                ruta.write_text(
                    json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                if registro:
                    registro.escribir(t("log_ajustes_creados", ruta=ruta))
            except OSError:
                pass
        return datos
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
        if not isinstance(datos, dict):
            raise ValueError("el archivo no tiene el formato esperado")
    except (OSError, ValueError) as error:
        if registro:
            registro.escribir(t("log_ajustes_error", ruta=ruta, error=error))
        return dict(AJUSTES_POR_DEFECTO)
    final = dict(AJUSTES_POR_DEFECTO)
    final.update(datos)
    return final


def _mtime_ajustes():
    try:
        return ruta_ajustes().stat().st_mtime_ns
    except OSError:
        return None


def ruta_estado():
    """Archivo con la última revisión, la última subida y la última actividad."""
    return carpeta_datos() / "estado.json"


def cargar_estado():
    """Lee estado.json. Si no existe o está mal, devuelve {}."""
    try:
        datos = json.loads(ruta_estado().read_text(encoding="utf-8-sig"))
        if isinstance(datos, dict):
            return datos
    except (OSError, ValueError):
        pass
    return {}


def guardar_estado(datos):
    """Guarda estado.json; si no se puede, lo ignora."""
    try:
        ruta = ruta_estado()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError:
        pass


def _fecha_iso(texto):
    """Convierte una fecha ISO guardada en datetime, o None si no vale."""
    try:
        return datetime.fromisoformat(str(texto))
    except (TypeError, ValueError):
        return None


# --- Detección de la ventana de Google Photos -----------------------------

def _titulo(hwnd):
    bufer = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, bufer, 512)
    return bufer.value


def _clase(hwnd):
    bufer = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, bufer, 256)
    return bufer.value


def _pid(hwnd):
    valor = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(valor))
    return valor.value


def _parece_navegador(titulo):
    """True para ventanas normales de Chrome con pestañas, no para la PWA."""
    bajo = titulo.lower()
    return (" - google chrome" in bajo or " - chrome" in bajo
            or bajo.startswith("chrome"))


def ventanas_chrome():
    """Ventanas visibles u ocultas de Chrome que pueden ser una app (PWA)."""
    salida = []

    def revisar(hwnd, _parametro):
        try:
            if not _clase(hwnd).startswith("Chrome_WidgetWin_"):
                return True
            titulo = _titulo(hwnd)
            if not titulo or _parece_navegador(titulo):
                return True
            salida.append({
                "hwnd": hwnd,
                "pid": _pid(hwnd),
                "titulo": titulo,
                "visible": bool(user32.IsWindowVisible(hwnd)),
            })
        except (OSError, ctypes.ArgumentError):
            pass
        return True

    user32.EnumWindows(_EnumProc(revisar), 0)
    return salida


def _titulos_configurados(valor):
    if isinstance(valor, list):
        partes = [str(v) for v in valor]
    else:
        partes = str(valor or "").replace("|", ",").split(",")
    return [p.strip().lower() for p in partes if p.strip()]


def pids_con_app_id(app_id):
    """Procesos de Chrome lanzados con --app-id=<app_id>. Devuelve pid -> inicio."""
    objetivo = f"--app-id={str(app_id).strip().lower()}"
    resultado = {}
    try:
        import psutil
    except ImportError:
        return resultado
    for proceso in psutil.process_iter(["pid", "name", "cmdline", "create_time"]):
        try:
            nombre = (proceso.info.get("name") or "").lower()
            if nombre not in ("chrome.exe", "chrome_proxy.exe"):
                continue
            linea = proceso.info.get("cmdline") or []
            if any(str(arg).lower() == objetivo for arg in linea):
                resultado[proceso.info["pid"]] = (
                    proceso.info.get("create_time") or time.time()
                )
        except (psutil.Error, OSError):
            continue
    return resultado


def buscar_ventanas(ajustes):
    """Devuelve (ventanas, pids) de la app de Google Photos.

    Detecta por el título de la ventana o, si no coincide, por el proceso de
    Chrome lanzado con el app-id de la PWA.
    """
    titulos = _titulos_configurados(ajustes.get("titulo_ventana"))
    app_id = str(ajustes.get("app_id") or "").strip()
    ventanas = ventanas_chrome()
    encontradas = [
        v for v in ventanas
        if any(t in v["titulo"].lower() for t in titulos)
    ]
    pids = {}
    if app_id:
        pids = pids_con_app_id(app_id)
        vistas = {v["hwnd"] for v in encontradas}
        for v in ventanas:
            if v["pid"] in pids and v["hwnd"] not in vistas:
                encontradas.append(v)
    return encontradas, pids


def familia_chrome(ventanas, pids):
    """PID de Chrome de Google Photos: el proceso principal y todos sus hijos."""
    try:
        import psutil
    except ImportError:
        return set()
    raices = {int(pid) for pid in pids}
    if not raices:
        raices = {int(v["pid"]) for v in ventanas}
    raices = {pid for pid in raices if psutil.pid_exists(pid)}
    if not raices:
        return set()
    hijos = {}
    for proceso in psutil.process_iter(["pid", "ppid", "name"]):
        try:
            nombre = (proceso.info.get("name") or "").lower()
            if nombre in ("chrome.exe", "chrome_proxy.exe"):
                hijos.setdefault(proceso.info.get("ppid"), []).append(
                    proceso.info["pid"]
                )
        except (psutil.Error, OSError):
            continue
    familia = set(raices)
    pila = list(raices)
    while pila:
        for hijo in hijos.get(pila.pop(), []):
            if hijo not in familia:
                familia.add(hijo)
                pila.append(hijo)
    return familia


def estado_prioridad(ventanas, pids):
    """Dice si los procesos de Chrome de Google Photos están en prioridad baja.

    Devuelve "baja" si todos están en prioridad baja (o inactiva), "normal"
    si alguno está más alto, y "" si no corre.
    """
    try:
        import psutil
    except ImportError:
        return ""
    familia = familia_chrome(ventanas, pids)
    if not familia:
        return ""
    vistas = 0
    bajos = 0
    for pid in familia:
        try:
            prioridad = psutil.Process(pid).nice()
        except (psutil.Error, OSError):
            continue
        vistas += 1
        if prioridad in (
            psutil.BELOW_NORMAL_PRIORITY_CLASS, psutil.IDLE_PRIORITY_CLASS,
        ):
            bajos += 1
    if not vistas:
        return ""
    return "baja" if bajos == vistas else "normal"


def subir_prioridad(ventanas, pids):
    """Pone en prioridad normal los procesos de Chrome de Google Photos.

    Se usa mientras la ventana está visible (el usuario la abrió para ver
    sus fotos). Devuelve (cambiados, total).
    """
    try:
        import psutil
    except ImportError:
        return 0, 0
    familia = familia_chrome(ventanas, pids)
    if not familia:
        return 0, 0
    cambiados = 0
    for pid in familia:
        try:
            proceso = psutil.Process(pid)
            if proceso.nice() != psutil.NORMAL_PRIORITY_CLASS:
                proceso.nice(psutil.NORMAL_PRIORITY_CLASS)
                cambiados += 1
        except (psutil.Error, OSError):
            continue
    return cambiados, len(familia)


def alguna_visible(ventanas):
    """True si alguna ventana de Google Photos se ve ahora mismo."""
    for v in ventanas:
        try:
            if user32.IsWindow(v["hwnd"]) and user32.IsWindowVisible(v["hwnd"]):
                return True
        except (OSError, ctypes.ArgumentError, KeyError):
            continue
    return False


# De menor a mayor prioridad (constantes de Windows).
_RANGO_PRIORIDAD = {64: 0, 16384: 1, 32: 2, 32768: 3, 128: 4, 256: 5}


def bajar_prioridad(ventanas, pids, inactiva=False):
    """Baja la prioridad de los procesos de Chrome de Google Photos.

    Pone el proceso principal y todos sus hijos (página, red, GPU...) en
    prioridad «por debajo de lo normal» o, si inactiva es True, en prioridad
    «inactiva» (la más baja, para cuando revisa las carpetas). Solo baja los
    que están por encima; nunca sube. Devuelve (cambiados, total).
    """
    try:
        import psutil
    except ImportError:
        return 0, 0
    familia = familia_chrome(ventanas, pids)
    if not familia:
        return 0, 0
    destino = (
        psutil.IDLE_PRIORITY_CLASS if inactiva
        else psutil.BELOW_NORMAL_PRIORITY_CLASS
    )
    rango_destino = _RANGO_PRIORIDAD.get(int(destino), 1)
    cambiados = 0
    for pid in familia:
        try:
            proceso = psutil.Process(pid)
            rango_actual = _RANGO_PRIORIDAD.get(int(proceso.nice()), 2)
            if rango_actual == rango_destino:
                continue
            if not inactiva or rango_actual > 0:
                # Hacia inactiva: solo baja (rango 0 es el mínimo). Hacia
                # bajo-normal: baja los de más prioridad y sube los que
                # quedaron en inactiva.
                proceso.nice(destino)
                cambiados += 1
        except (psutil.Error, OSError):
            continue
    return cambiados, len(familia)


def esconder_ventana(hwnd):
    if not user32.IsWindow(hwnd):
        return False
    user32.ShowWindow(hwnd, SW_HIDE)
    return not user32.IsWindowVisible(hwnd)


def cerrar_ventana(hwnd):
    """Pide a la ventana que se cierre, como al pulsar su botón de cerrar."""
    try:
        return bool(user32.PostMessageW(hwnd, WM_CLOSE, 0, 0))
    except (OSError, ctypes.ArgumentError):
        return False


def mostrar_ventana(hwnd):
    if not user32.IsWindow(hwnd):
        return False
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    else:
        user32.ShowWindow(hwnd, SW_SHOW)
    user32.SetWindowPos(hwnd, TOPMOST, 0, 0, 0, 0, SWP_FLAGS)
    user32.SetWindowPos(hwnd, NOTOPMOST, 0, 0, 0, 0, SWP_FLAGS)
    if user32.GetForegroundWindow() != hwnd:
        user32.SetForegroundWindow(hwnd)
    if user32.GetForegroundWindow() != hwnd:
        try:
            user32.SwitchToThisWindow(hwnd, True)
        except (AttributeError, OSError):
            pass
    return True


# --- Arranque de la PWA ---------------------------------------------------

def ruta_chrome(ajustes):
    """Ruta de chrome.exe: la de los ajustes o la normal de Windows."""
    propia = str(ajustes.get("ruta_chrome") or "").strip()
    if propia and Path(propia).is_file():
        return Path(propia)
    candidatas = []
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(variable)
        if base:
            candidatas.append(
                Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
            )
    for candidata in candidatas:
        if candidata.is_file():
            return candidata
    return None


def lanzar_pwa(ajustes):
    """Abre la app de Google Photos con Chrome. Lanza OSError si no puede."""
    app_id = str(ajustes.get("app_id") or "").strip()
    if not app_id:
        raise OSError(t("falta_app_id"))
    exe = ruta_chrome(ajustes)
    if exe is None:
        raise OSError(t("falta_chrome"))
    argumentos = [str(exe)]
    perfil = str(ajustes.get("perfil") or "").strip()
    if perfil:
        argumentos.append(f"--profile-directory={perfil}")
    argumentos.append(f"--app-id={app_id}")
    extra = ajustes.get("argumentos_chrome") or ""
    if isinstance(extra, list):
        partes = [str(parte) for parte in extra if str(parte).strip()]
    else:
        partes = str(extra).split()
    argumentos.extend(partes)
    # Deja que Windows lea los textos de la página (Accesibilidad): así
    # PhotoGuardian ve si Google Photos pide iniciar sesión aunque el título
    # de la ventana no cambie.
    if "--force-renderer-accessibility" not in partes:
        argumentos.append("--force-renderer-accessibility")
    # Pide a Chrome que cree su primera ventana ya oculta.
    arranque = subprocess.STARTUPINFO()
    arranque.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    arranque.wShowWindow = 0  # SW_HIDE
    subprocess.Popen(
        argumentos, cwd=str(exe.parent),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, close_fds=True,
        creationflags=0x00000008 | 0x00000200,  # DETACHED | NEW_GROUP
        startupinfo=arranque,
    )


def quitar_inicio_pwa(app_id):
    """Saca de la carpeta Inicio de Windows el acceso de Google Photos.

    Lo guarda en la carpeta de datos de PhotoGuardian. Si se queda en
    Inicio, Windows intenta abrirlo y, si no tiene nombre .lnk, muestra el
    diálogo "Elige una aplicación". Saca también restos .desactivado.
    Devuelve las rutas quitadas.
    """
    app_id = str(app_id or "").strip()
    if not app_id:
        return []
    carpeta = Path(os.environ.get("APPDATA", "")) / (
        r"Microsoft\Windows\Start Menu\Programs\Startup"
    )
    if not carpeta.is_dir():
        return []
    marcas = (app_id.encode("ascii", "ignore"), app_id.encode("utf-16le"))
    guardar = carpeta_datos() / "inicio-desactivado"
    candidatos = [
        *carpeta.glob("*.lnk"),
        *carpeta.glob("*.lnk.desactivado*"),
    ]
    quitados = []
    for acceso in candidatos:
        try:
            datos = acceso.read_bytes()
        except OSError:
            continue
        if not any(marca in datos for marca in marcas):
            continue
        try:
            guardar.mkdir(parents=True, exist_ok=True)
            destino = guardar / acceso.name
            numero = 1
            while destino.exists():
                destino = guardar / f"{acceso.name}.{numero}"
                numero += 1
            shutil.move(str(acceso), str(destino))
            quitados.append(acceso)
        except OSError:
            continue
    return quitados


def lanzar_visor(ajustes):
    """Abre una ventana aparte de Google Photos para ver fotos.

    No es la app del respaldo: es una ventana de Chrome en modo app con la
    misma cuenta. Lanza OSError si no puede.
    """
    exe = ruta_chrome(ajustes)
    if exe is None:
        raise OSError(t("falta_chrome"))
    argumentos = [str(exe)]
    perfil = str(ajustes.get("perfil") or "").strip()
    if perfil:
        argumentos.append(f"--profile-directory={perfil}")
    argumentos.append(f"--app={URL_PHOTOS}")
    extra = ajustes.get("argumentos_chrome") or ""
    if isinstance(extra, list):
        partes = [str(parte) for parte in extra if str(parte).strip()]
    else:
        partes = str(extra).split()
    argumentos.extend(partes)
    subprocess.Popen(
        argumentos, cwd=str(exe.parent),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, close_fds=True,
        creationflags=0x00000008 | 0x00000200,  # DETACHED | NEW_GROUP
    )


def esperar_ventanas(ajustes, segundos, parar=None, excluir=None):
    """Espera a que aparezca una ventana de Google Photos nueva.

    Las ventanas de `excluir` (la del respaldo u otra de ver fotos) no
    cuentan como nuevas.
    """
    fin = time.time() + max(1, segundos)
    excluir = set(excluir or ())
    while True:
        ventanas, _pids = buscar_ventanas(ajustes)
        nuevas = [v for v in ventanas if v["hwnd"] not in excluir]
        if nuevas:
            return nuevas
        if time.time() >= fin:
            return []
        if parar is not None and parar.is_set():
            return []
        time.sleep(0.4)


# --- Inicio con Windows y copia única -------------------------------------

def comando_arranque():
    exe = Path(sys.executable).resolve()
    if getattr(sys, "frozen", False):
        return f'"{exe}" --tray'
    return f'"{exe}" "{Path(__file__).resolve()}" --tray'


def inicio_windows_activo():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_CLAVE) as clave:
            valor, _tipo = winreg.QueryValueEx(clave, RUN_NOMBRE)
            return bool(str(valor).strip())
    except OSError:
        return False


def activar_inicio_windows(activar):
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_CLAVE, 0, winreg.KEY_SET_VALUE
        ) as clave:
            if activar:
                winreg.SetValueEx(
                    clave, RUN_NOMBRE, 0, winreg.REG_SZ, comando_arranque()
                )
            else:
                try:
                    winreg.DeleteValue(clave, RUN_NOMBRE)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def mutex_exclusivo():
    """Toma el mutex de la app. Devuelve None si ya hay otra copia abierta."""
    global _MUTEX_HANDLE
    handle = kernel32.CreateMutexW(None, False, MUTEX)
    if not handle:
        return None
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return None
    _MUTEX_HANDLE = handle
    return handle


def aviso(titulo, texto):
    try:
        ctypes.windll.user32.MessageBoxW(None, texto, titulo, 0x40)
    except (OSError, AttributeError):
        pass


# --- Vigilancia -----------------------------------------------------------

class Guardian:
    """Revisa cada cierto tiempo, arranca la PWA si falta y la esconde."""

    def __init__(self, registro, al_cambiar=None):
        self.registro = registro
        self.al_cambiar = al_cambiar
        self._lock = threading.RLock()
        self._parar = threading.Event()
        self._despertar = threading.Event()
        self.ajustes = cargar_ajustes(registro)
        self._mtime = _mtime_ajustes()
        self.pausado = False
        self.corriendo = False
        self.desde = None
        self.ventana_hwnd = None
        self.mostrada_por_usuario = False
        self.ultimo_error = ""
        self._prioridad_anunciada = None
        self._prioridad_ventanas = []
        self._prioridad_pids = {}
        self.estado_respaldo_val = respaldo.APAGADO
        self.version_nueva = None
        self.version_enlace = None
        self.version_sumas = None
        self.al_notificar = None
        self._detector = respaldo.Detector()
        self._pagina_texto = ""
        self._paso_pagina = 0
        self._inicio = datetime.now()
        self._aviso_estancado = False
        self._carpeta_ok = None
        self._espacio_ok = None
        self._reinicio_atasco_hecho = False
        self._ultimo_intento_reinicio = 0.0
        self.estado_guardado = cargar_estado()
        estado_guardado = self.estado_guardado
        self.hwnd_respaldo = None
        try:
            valor = int(estado_guardado.get("hwnd_respaldo") or 0)
            if valor > 0:
                self.hwnd_respaldo = valor
        except (TypeError, ValueError):
            self.hwnd_respaldo = None
        # Ventanas de ver fotos que abrió «Abrir Google Photos». Son las
        # únicas que se dejan visibles; las demás se esconden. Se guardan
        # en estado.json (hwnds_ver) para no esconderlas al reiniciar
        # PhotoGuardian.
        self.visores = set()
        guardadas = estado_guardado.get("hwnds_ver") or []
        if isinstance(guardadas, (list, tuple)):
            for valor in guardadas:
                try:
                    numero = int(valor)
                except (TypeError, ValueError):
                    continue
                if numero > 0:
                    self.visores.add(numero)
        self.ultima_revision = _fecha_iso(
            estado_guardado.get("ultima_revision")
        )
        self.ultima_subida = _fecha_iso(estado_guardado.get("ultima_subida"))
        self.ultimo_reinicio = _fecha_iso(
            estado_guardado.get("ultimo_reinicio")
        )
        # Actualizar PhotoGuardian no reinicia Google Photos: el respaldo
        # sigue sin cortes. Solo se reinicia en espera (una vez al día o si
        # el respaldo lleva horas parado).
        if self.ultimo_reinicio is None:
            self.ultimo_reinicio = datetime.now().replace(microsecond=0)
        if (
            estado_guardado.get("ultimo_reinicio")
            != self.ultimo_reinicio.isoformat(timespec="seconds")
        ):
            self._guardar_estado()

    def _avisar(self):
        if self.al_cambiar:
            try:
                self.al_cambiar()
            except Exception:
                pass

    def _recargar_si_cambio(self):
        mtime = _mtime_ajustes()
        if mtime != self._mtime:
            self._mtime = mtime
            self.ajustes = cargar_ajustes(self.registro)
            self.registro.escribir(t("log_ajustes_recargados"))

    def intervalo(self):
        return _entero(self.ajustes.get("intervalo_segundos"), 60, 5)

    def espera(self):
        return _entero(self.ajustes.get("espera_arranque_segundos"), 20, 3)

    def _marcar_corriendo(self, ventanas):
        # Se recuerda la ventana vista: si cambia, se reinicia la hora.
        clave = tuple(sorted(v["hwnd"] for v in ventanas))
        if self.corriendo and self.ventana_hwnd == clave and self.desde:
            return
        self.corriendo = True
        self.ventana_hwnd = clave
        self.desde = datetime.now()
        self.ultimo_error = ""
        self.registro.escribir(t(
            "log_corriendo", pid=ventanas[0]["pid"],
            fecha=f"{self.desde:%d/%m %H:%M}",
        ))
        self._avisar()

    def _aplicar_prioridad(self, ventanas, pids):
        """Pone la prioridad de Chrome de Google Photos según el momento.

        Prioridad baja mientras trabaja escondido. Si la ventana está visible
        (abierta desde el menú para ver fotos) o el ajuste prioridad_baja está
        desactivado, los procesos van en prioridad normal.
        """
        bajar = bool(self.ajustes.get("prioridad_baja", True))
        bajar = bajar and not alguna_visible(ventanas)
        inactiva = (
            bajar
            and self.estado_respaldo_val == respaldo.REVISANDO
            and bool(self.ajustes.get("prioridad_inactiva_escaneo", True))
        )
        if bajar:
            cambiados, total = bajar_prioridad(ventanas, pids, inactiva)
        else:
            cambiados, total = subir_prioridad(ventanas, pids)
        if not total:
            return
        self._prioridad_ventanas = list(ventanas)
        self._prioridad_pids = dict(pids)
        deseado = "baja" if bajar else "normal"
        if deseado != self._prioridad_anunciada:
            self._prioridad_anunciada = deseado
            self.registro.escribir(t(
                "log_prioridad_baja" if bajar else "log_prioridad_normal",
                cuantos=total, cambiados=cambiados,
            ))
        if cambiados:
            self._avisar()

    def _elegir_respaldo(self, ventanas):
        """Devuelve la ventana que es el respaldo (la oculta de PhotoGuardian).

        Las ventanas de ver fotos (abiertas con «Abrir Google Photos») no son
        el respaldo y no se tocan. Las demás ventanas de Google Photos se
        esconden como una más del respaldo.
        """
        candidatas = [v for v in ventanas if v["hwnd"] not in self.visores]
        if not candidatas:
            return []
        if self.hwnd_respaldo is not None:
            for v in candidatas:
                if v["hwnd"] == self.hwnd_respaldo:
                    return [v]
        # La ventana conocida ya no está (o no hay): si hay otra oculta, es
        # el respaldo; si no, la primera que no sea de ver fotos.
        ocultas = [v for v in candidatas if not v["visible"]]
        elegida = ocultas[0] if ocultas else candidatas[0]
        if elegida["hwnd"] != self.hwnd_respaldo:
            self.hwnd_respaldo = elegida["hwnd"]
            self._guardar_estado()
        return [elegida]

    def _esconder_recien(self, ajustes, previas, pids_nuevos):
        """Esconde ya las ventanas nuevas de Google Photos. Devuelve las vistas."""
        titulos = _titulos_configurados(ajustes.get("titulo_ventana"))
        nuevas = []
        for v in ventanas_chrome():
            if v["hwnd"] in previas or v["hwnd"] in self.visores:
                continue
            if v["pid"] not in pids_nuevos and not any(
                t in v["titulo"].lower() for t in titulos
            ):
                continue
            if v["visible"]:
                esconder_ventana(v["hwnd"])
            # La aparta fuera de la pantalla: si Chrome la vuelve a mostrar
            # antes de que la escondamos, no se ve.
            user32.SetWindowPos(
                v["hwnd"], 0, -32000, -32000, 0, 0,
                0x0001 | 0x0004 | 0x0010,  # NOSIZE | NOZORDER | NOACTIVATE
            )
            nuevas.append(v)
        return nuevas

    def _esperar_oculta(self, ajustes, segundos, previas, pids_previos=()):
        """Espera la ventana nueva del respaldo y la esconde sin que se vea.

        Mira cada 10 ms y la esconde en cuanto existe. Sigue escondiéndola
        2 s más, porque Chrome puede volver a mostrarla al pintar.
        """
        app_id = str(ajustes.get("app_id") or "").strip()
        pids_previos = set(pids_previos or ())
        pids_nuevos = set()
        ultimo_pid = 0.0
        fin = time.time() + max(1, segundos)
        nuevas = []
        while True:
            ahora = time.time()
            if app_id and ahora - ultimo_pid >= 0.2:
                ultimo_pid = ahora
                pids_nuevos = set(pids_con_app_id(app_id)) - pids_previos
            nuevas = self._esconder_recien(ajustes, previas, pids_nuevos)
            if nuevas:
                break
            if ahora >= fin or self._parar.is_set():
                return []
            time.sleep(0.01)
        fin2 = time.time() + 2.0
        while time.time() < fin2:
            for v in self._esconder_recien(ajustes, previas, pids_nuevos):
                if all(x["hwnd"] != v["hwnd"] for x in nuevas):
                    nuevas.append(v)
            if app_id and time.time() - ultimo_pid >= 0.2:
                ultimo_pid = time.time()
                pids_nuevos = set(pids_con_app_id(app_id)) - pids_previos
            time.sleep(0.01)
        return self._esconder_recien(ajustes, previas, pids_nuevos) or nuevas

    def _esconder_extras(self):
        """Esconde ya una ventana visible de Google Photos que no sea de ver fotos."""
        if self.pausado:
            return
        titulos = _titulos_configurados(self.ajustes.get("titulo_ventana"))
        pids = set(self._prioridad_pids or ())
        for v in ventanas_chrome():
            if v["hwnd"] in self.visores:
                continue
            if v["pid"] not in pids and not any(
                t in v["titulo"].lower() for t in titulos
            ):
                continue
            if v["visible"] and esconder_ventana(v["hwnd"]):
                self.registro.escribir(
                    t("log_extra_escondida", pid=v["pid"])
                )
                self._avisar()

    def bucle_extras(self):
        """Cada 0,25 s: esconde ventanas extra de Google Photos en cuanto salen."""
        while not self._parar.is_set():
            if not self.pausado:
                with self._lock:
                    try:
                        self._recargar_si_cambio()
                        self._esconder_extras()
                    except Exception as error:
                        self.registro.escribir(
                            t("log_error_vigilancia", error=repr(error))
                        )
            self._parar.wait(0.25)

    def _arrancar(self, ajustes, mostrar=False):
        """Lanza la PWA, espera su ventana y la esconde (o la muestra)."""
        ventanas_previas, pids_previos = buscar_ventanas(ajustes)
        previas = {v["hwnd"] for v in ventanas_previas}
        pids_previos = set(pids_previos)
        try:
            lanzar_pwa(ajustes)
        except (OSError, ValueError) as error:
            self.ultimo_error = str(error)
            self.registro.escribir(t("log_no_arranca", error=error))
            self._marcar_error_respaldo()
            return False
        if mostrar:
            ventanas = esperar_ventanas(
                ajustes, self.espera(), self._parar, excluir=previas
            )
        else:
            ventanas = self._esperar_oculta(
                ajustes, self.espera(), previas, pids_previos
            )
        if not ventanas:
            self.ultimo_error = t("ventana_no_aparecio")
            self.registro.escribir(
                t("log_ventana_no_aparece", segundos=self.espera())
            )
            self._marcar_error_respaldo()
            return False
        self.ultimo_error = ""
        self.corriendo = True
        self.ventana_hwnd = tuple(sorted(v["hwnd"] for v in ventanas))
        self.hwnd_respaldo = ventanas[0]["hwnd"]
        self._guardar_estado()
        self.desde = datetime.now()
        pid = ventanas[0]["pid"]
        if mostrar:
            for v in ventanas:
                mostrar_ventana(v["hwnd"])
            self.registro.escribir(t("log_arrancado_mostrado", pid=pid))
        else:
            for v in ventanas:
                esconder_ventana(v["hwnd"])
            self.registro.escribir(t("log_arrancado_escondido", pid=pid))
        self._aplicar_prioridad(ventanas, {})
        self._avisar()
        return True

    def _quitar_inicio_extra(self):
        """Quita el acceso de Google Photos en Inicio de Windows, si existe."""
        app_id = str(self.ajustes.get("app_id") or "").strip()
        for ruta in quitar_inicio_pwa(app_id):
            self.registro.escribir(t("log_inicio_quitado", ruta=ruta.name))
            self._avisar()

    def ciclo(self):
        with self._lock:
            self._recargar_si_cambio()
            self._quitar_inicio_extra()
            if self.pausado:
                return
            todas, pids = buscar_ventanas(self.ajustes)
            vivos = {v["hwnd"] for v in todas}
            if not self.visores <= vivos:
                self.visores &= vivos
                self._guardar_estado()
            # Cualquier ventana de Google Photos que no sea la de ver fotos y
            # esté visible se esconde (acceso directo, inicio de Windows...).
            for v in todas:
                if v["hwnd"] in self.visores:
                    continue
                if v["visible"] and esconder_ventana(v["hwnd"]):
                    self.registro.escribir(
                        t("log_extra_escondida", pid=v["pid"])
                    )
                    self._avisar()
            ventanas = self._elegir_respaldo(todas)
            if ventanas:
                self._marcar_corriendo(ventanas)
                self._aplicar_prioridad(ventanas, pids)
                return
            if self.corriendo:
                self.registro.escribir(t("log_ya_no_corriendo"))
            self.corriendo = False
            self.desde = None
            self.ventana_hwnd = None
            self.mostrada_por_usuario = False
            self._prioridad_ventanas = []
            self._prioridad_pids = {}
            self._prioridad_anunciada = None
            self._detector.olvidar()
            self._aplicar_estado_respaldo(respaldo.APAGADO)
            self._avisar()
            self._arrancar(self.ajustes, mostrar=False)

    def abrir(self):
        """Abre una ventana aparte de Google Photos para ver fotos.

        La ventana oculta del respaldo no se toca: si cierras la de ver con
        la X, el respaldo sigue escondido y no relee las carpetas.
        """
        with self._lock:
            self._recargar_si_cambio()
            todas, pids = buscar_ventanas(self.ajustes)
            respaldo = self._elegir_respaldo(todas)
            if not respaldo:
                # El respaldo no corre: se arranca escondido, como siempre.
                self._arrancar(self.ajustes, mostrar=False)
                todas, pids = buscar_ventanas(self.ajustes)
            visores = [v for v in todas if v["hwnd"] in self.visores]
            if visores:
                # Ya hay una ventana de ver fotos: se pone delante.
                for v in visores:
                    mostrar_ventana(v["hwnd"])
                self.registro.escribir(t("log_mostrada_ver"))
                return True
            previas = {v["hwnd"] for v in todas}
            try:
                lanzar_visor(self.ajustes)
            except (OSError, ValueError) as error:
                self.ultimo_error = str(error)
                self.registro.escribir(t("log_no_abre_ver", error=error))
                return False
            nuevas = esperar_ventanas(
                self.ajustes, self.espera(), self._parar, excluir=previas
            )
            if not nuevas:
                self.ultimo_error = t("ventana_no_aparecio")
                self.registro.escribir(
                    t("log_visor_no_aparece", segundos=self.espera())
                )
                return False
            self.ultimo_error = ""
            for v in nuevas:
                self.visores.add(v["hwnd"])
                mostrar_ventana(v["hwnd"])
            self._guardar_estado()
            self.registro.escribir(t("log_mostrada_ver"))
            return True

    def esconder(self):
        """Esconde la ventana del respaldo, si estaba visible."""
        with self._lock:
            todas, pids = buscar_ventanas(self.ajustes)
            vivos = {v["hwnd"] for v in todas}
            if not self.visores <= vivos:
                self.visores &= vivos
                self._guardar_estado()
            ventanas = self._elegir_respaldo(todas)
            self.mostrada_por_usuario = False
            for v in todas:
                if v["hwnd"] in self.visores:
                    continue
                if esconder_ventana(v["hwnd"]):
                    self.registro.escribir(
                        t("log_escondida_menu", pid=v["pid"])
                    )
            self._aplicar_prioridad(ventanas, pids)
            self._avisar()
            return bool(ventanas)

    def alternar_pausa(self):
        with self._lock:
            self.pausado = not self.pausado
            self.registro.escribir(
                t("log_pausada") if self.pausado else t("log_reanudada")
            )
            self._avisar()
        self._despertar.set()
        return self.pausado

    def texto_estado(self):
        with self._lock:
            if self.pausado:
                return t("estado_pausada")
            if self.corriendo and self.desde:
                return t(
                    "estado_corriendo_desde", fecha=f"{self.desde:%d/%m %H:%M}"
                )
            if self.corriendo:
                return t("estado_corriendo")
            return t("estado_no_corriendo")

    def texto_prioridad(self):
        """Dice si los procesos de Chrome de Google Photos están en prioridad baja."""
        with self._lock:
            ventanas, pids = buscar_ventanas(self.ajustes)
            if not ventanas and not pids:
                return t("estado_prioridad_nada")
            estado = estado_prioridad(ventanas, pids)
            if estado == "baja":
                return t("estado_prioridad_baja")
            if estado == "normal":
                return t("estado_prioridad_normal")
            return t("estado_prioridad_nada")

    def bucle(self):
        self.registro.escribir(t(
            "log_iniciado", app=APP, version=VERSION,
            segundos=self.intervalo(),
        ))
        while not self._parar.is_set():
            if not self.pausado:
                try:
                    self.ciclo()
                except Exception as error:  # nunca debe caerse la vigilancia
                    self.registro.escribir(
                        t("log_error_vigilancia", error=repr(error))
                    )
            fin = time.time() + self.intervalo()
            while not self._parar.is_set():
                restante = fin - time.time()
                if restante <= 0:
                    break
                if self._despertar.wait(min(0.5, restante)):
                    self._despertar.clear()
                    break

    def _notificar(self, texto, categoria=None):
        """Manda un aviso si los ajustes de avisos lo permiten.

        categoria: None (siempre que los avisos estén activos), "revision"
        (inicio y fin de la revisión de carpetas) o "subida".
        """
        if not bool(self.ajustes.get("avisos", True)):
            return
        if categoria == "revision" and not bool(
            self.ajustes.get("avisos_revision", True)
        ):
            return
        if categoria == "subida" and not bool(
            self.ajustes.get("avisos_subida", True)
        ):
            return
        if self.al_notificar:
            try:
                self.al_notificar(texto)
            except Exception:
                pass

    def _guardar_estado(self):
        self.estado_guardado["ultima_revision"] = (
            self.ultima_revision.isoformat(timespec="seconds")
            if self.ultima_revision else ""
        )
        self.estado_guardado["ultima_subida"] = (
            self.ultima_subida.isoformat(timespec="seconds")
            if self.ultima_subida else ""
        )
        self.estado_guardado["ultimo_reinicio"] = (
            self.ultimo_reinicio.isoformat(timespec="seconds")
            if self.ultimo_reinicio else ""
        )
        self.estado_guardado["hwnd_respaldo"] = self.hwnd_respaldo or ""
        self.estado_guardado["hwnds_ver"] = sorted(self.visores)
        self.estado_guardado.pop("version_photo", None)  # clave antigua
        guardar_estado(self.estado_guardado)

    def _texto_fecha(self, fecha):
        if not fecha:
            return t("nunca")
        return f"{fecha:%d/%m %H:%M}"

    def texto_ultima_revision(self):
        with self._lock:
            return t(
                "menu_ultima_revision",
                fecha=self._texto_fecha(self.ultima_revision),
            )

    def texto_ultima_subida(self):
        with self._lock:
            return t(
                "menu_ultima_subida",
                fecha=self._texto_fecha(self.ultima_subida),
            )

    def _comprobar_carpeta(self):
        """Avisa si la carpeta del respaldo no existe (unidad ausente, etc.)."""
        ruta = str(self.ajustes.get("carpeta_respaldo") or "").strip()
        if not ruta:
            self._carpeta_ok = None
            return
        existe = Path(ruta).is_dir()
        if self._carpeta_ok is None:
            self._carpeta_ok = existe
            if not existe:
                self.registro.escribir(t("log_carpeta_falta", ruta=ruta))
                self._notificar(t("aviso_carpeta_falta", ruta=ruta))
            return
        if existe == self._carpeta_ok:
            return
        self._carpeta_ok = existe
        if existe:
            self.registro.escribir(t("log_carpeta_ok", ruta=ruta))
            self._notificar(t("aviso_carpeta_ok", ruta=ruta))
        else:
            self.registro.escribir(t("log_carpeta_falta", ruta=ruta))
            self._notificar(t("aviso_carpeta_falta", ruta=ruta))

    def _comprobar_estancado(self):
        """Avisa una vez si el respaldo no avanza en las horas configuradas.

        Antes de avisar prueba una vez a reiniciar Google Photos (si está
        oculto y en espera). Si tras el reinicio sigue sin avanzar, avisa.
        """
        horas = _entero(self.ajustes.get("horas_sin_actividad"), 24, 0)
        if horas <= 0 or self.pausado or not self.corriendo:
            return
        if self.estado_respaldo_val in (respaldo.REVISANDO, respaldo.SUBIENDO):
            self._aviso_estancado = False
            return
        if self.estado_respaldo_val != respaldo.ESPERA:
            return
        fechas = [
            f for f in (self.ultima_revision, self.ultima_subida,
                        self.ultimo_reinicio) if f
        ]
        referencia = max(fechas) if fechas else self._inicio
        if (datetime.now() - referencia).total_seconds() < horas * 3600:
            return
        if self._aviso_estancado:
            return
        if (
            not self._reinicio_atasco_hecho
            and self._puede_reiniciar()
            and self._reiniciar_pwa(t("motivo_atasco"))
        ):
            return
        self._aviso_estancado = True
        self.registro.escribir(t("log_estancado", horas=horas))
        self._notificar(t("aviso_estancado", horas=horas))

    def _puede_reiniciar(self):
        """Dice si se puede cerrar y reabrir Google Photos sin molestar."""
        if not bool(self.ajustes.get("reinicio_seguro", True)):
            return False
        if self.pausado or not self.corriendo:
            return False
        if self.estado_respaldo_val != respaldo.ESPERA:
            return False
        ventanas = list(self._prioridad_ventanas)
        if not ventanas or alguna_visible(ventanas):
            return False
        # Si hay una ventana de ver fotos abierta, no se reinicia nada.
        todas, _pids = buscar_ventanas(self.ajustes)
        if len(todas) != len(ventanas):
            return False
        return True

    def _reiniciar_pwa(self, motivo):
        """Cierra la ventana oculta de Google Photos y la vuelve a abrir.

        Solo actúa si la ventana está oculta y el respaldo en espera. Nunca
        cierra si el usuario la abrió o si está revisando o subiendo.
        """
        with self._lock:
            if not self._puede_reiniciar():
                return False
            if time.time() - self._ultimo_intento_reinicio < 60:
                return False
            self._ultimo_intento_reinicio = time.time()
            ventanas = list(self._prioridad_ventanas)
            antiguas = {v["hwnd"] for v in ventanas}
            for v in ventanas:
                cerrar_ventana(v["hwnd"])
            fin = time.time() + 15
            while time.time() < fin:
                quedan = [
                    v for v in buscar_ventanas(self.ajustes)[0]
                    if v["hwnd"] in antiguas
                ]
                if not quedan:
                    break
                time.sleep(0.5)
            else:
                self.registro.escribir(t("log_reinicio_falla"))
                return False
            self._detector.olvidar()
            self._pagina_texto = ""
            self._prioridad_ventanas = []
            self._prioridad_pids = {}
            self._prioridad_anunciada = None
            self.corriendo = False
            self.desde = None
            self.ventana_hwnd = None
            self.hwnd_respaldo = None
            ok = self._arrancar(self.ajustes, mostrar=False)
            if ok:
                self.ultimo_reinicio = datetime.now().replace(microsecond=0)
                self._reinicio_atasco_hecho = True
                self._guardar_estado()
                self.registro.escribir(t("log_reiniciado", motivo=motivo))
                self._avisar()
            return ok

    def _comprobar_reinicio(self):
        """Reinicia Google Photos en espera una vez al día."""
        if not self._puede_reiniciar():
            return
        horas = _entero(self.ajustes.get("reinicio_horas"), 24, 1)
        if not self.ultimo_reinicio:
            return
        if (datetime.now() - self.ultimo_reinicio).total_seconds() < horas * 3600:
            return
        self._reiniciar_pwa(t("motivo_diario"))

    def _comprobar_espacio(self):
        """Avisa si queda poco espacio libre en la unidad del respaldo."""
        ruta = str(self.ajustes.get("carpeta_respaldo") or "").strip()
        minimo_gb = _entero(self.ajustes.get("espacio_minimo_gb"), 2, 0)
        if not ruta or minimo_gb <= 0 or not Path(ruta).is_dir():
            if not ruta or minimo_gb <= 0:
                self._espacio_ok = None
            return
        try:
            uso = shutil.disk_usage(ruta)
        except OSError:
            return
        if not uso.total:
            self._espacio_ok = None
            return
        minimo = max(minimo_gb * 1024 ** 3, uso.total * 0.05)
        poco = uso.free < minimo
        libre = f"{uso.free / 1024 ** 3:.1f}"
        total = f"{uso.total / 1024 ** 3:.0f}"
        if self._espacio_ok is None:
            self._espacio_ok = not poco
            if poco:
                self.registro.escribir(
                    t("log_espacio_poco", ruta=ruta, libre=libre, total=total)
                )
                self._notificar(
                    t("aviso_espacio_poco", ruta=ruta, libre=libre, total=total)
                )
            return
        if poco == (not self._espacio_ok):
            return
        self._espacio_ok = not poco
        if poco:
            self.registro.escribir(
                t("log_espacio_poco", ruta=ruta, libre=libre, total=total)
            )
            self._notificar(
                t("aviso_espacio_poco", ruta=ruta, libre=libre, total=total)
            )
        else:
            self.registro.escribir(
                t("log_espacio_ok", ruta=ruta, libre=libre, total=total)
            )
            self._notificar(
                t("aviso_espacio_ok", ruta=ruta, libre=libre, total=total)
            )

    def _marcar_error_respaldo(self):
        self._aplicar_estado_respaldo("error")

    def texto_respaldo(self):
        """Línea del menú: revisando, subiendo, en espera, falta iniciar sesión…"""
        estado = self.estado_respaldo_val
        if estado == "error":
            return t("estado_respaldo_error")
        return t("estado_respaldo_" + estado)

    def _aplicar_estado_respaldo(self, nuevo):
        """Guarda el estado del respaldo, lo anota y avisa si cambió."""
        viejo = self.estado_respaldo_val
        if nuevo == viejo:
            return
        self.estado_respaldo_val = nuevo
        aviso_clave = None
        log_clave = None
        categoria = None
        if nuevo == respaldo.REVISANDO:
            aviso_clave, log_clave = "aviso_revisando", "log_respaldo_revisando"
            categoria = "revision"
            self._aviso_estancado = False
            self._reinicio_atasco_hecho = False
        elif nuevo == respaldo.SESION:
            aviso_clave, log_clave = "aviso_sesion", "log_respaldo_sesion"
        elif nuevo == respaldo.PAUSADO:
            aviso_clave, log_clave = (
                "aviso_respaldo_pausado", "log_respaldo_pausado"
            )
        elif nuevo == "error":
            aviso_clave, log_clave = "aviso_error", "log_respaldo_error"
        elif nuevo == respaldo.SUBIENDO:
            log_clave = "log_respaldo_subiendo"
            self._aviso_estancado = False
            self._reinicio_atasco_hecho = False
            if viejo == respaldo.REVISANDO:
                aviso_clave, categoria = "aviso_revision_a_subida", "revision"
            else:
                aviso_clave, categoria = "aviso_subiendo", "subida"
        elif nuevo == respaldo.ESPERA:
            log_clave = "log_respaldo_espera"
            if viejo == respaldo.REVISANDO:
                aviso_clave, categoria = "aviso_revision_termina", "revision"
            elif viejo == respaldo.SUBIENDO:
                aviso_clave, categoria = "aviso_subida_termina", "subida"
        # Fechas de la última revisión y de la última subida terminadas.
        guardar = False
        ahora = datetime.now().replace(microsecond=0)
        if viejo == respaldo.REVISANDO and nuevo != respaldo.REVISANDO:
            self.ultima_revision = ahora
            guardar = True
        if viejo == respaldo.SUBIENDO and nuevo != respaldo.SUBIENDO:
            self.ultima_subida = ahora
            guardar = True
        if guardar:
            self._guardar_estado()
        if log_clave:
            self.registro.escribir(t(log_clave))
        if aviso_clave:
            self._notificar(t(aviso_clave), categoria)
        self._avisar()

    def _paso_rapido(self):
        """Cada 5 s: estado del respaldo y prioridad según lo que hace."""
        ventanas = list(self._prioridad_ventanas)
        pids = dict(self._prioridad_pids)
        estado = respaldo.APAGADO
        if self._paso_pagina == 0:
            self._comprobar_carpeta()
            self._comprobar_espacio()
        if ventanas:
            familia = familia_chrome(ventanas, pids)
            raices = {int(pid) for pid in pids} or {
                int(v["pid"]) for v in ventanas
            }
            raiz = next(iter(raices)) if raices else None
            try:
                import psutil
                nucleos = psutil.cpu_count(logical=True) or 1
            except ImportError:
                nucleos = 1
            # Cada 15 s se leen los textos de la página con la Accesibilidad de
            # Windows: así se ve si Google Photos pide iniciar sesión aunque el
            # título de la ventana no cambie.
            if self._paso_pagina == 0:
                try:
                    self._pagina_texto = accesibilidad.texto_ventana(
                        ventanas[0]["hwnd"]
                    )
                except Exception:
                    self._pagina_texto = ""
            self._paso_pagina = (self._paso_pagina + 1) % 3
            pagina = self._pagina_texto or None
            estado = self._detector.mirar(
                ventanas, familia, raiz, nucleos, pagina
            )
        else:
            self._pagina_texto = ""
            self._detector.olvidar()
        if estado == respaldo.APAGADO and self.ultimo_error and not self.corriendo:
            estado = "error"
        self._aplicar_estado_respaldo(estado)
        self._comprobar_reinicio()
        self._comprobar_estancado()
        if ventanas:
            self._aplicar_prioridad(ventanas, pids)

    def bucle_rapido(self):
        """Cada 5 s: ajustes, estado del respaldo y prioridad."""
        while not self._parar.is_set():
            if not self.pausado:
                with self._lock:
                    try:
                        self._recargar_si_cambio()
                        self._paso_rapido()
                    except Exception as error:
                        self.registro.escribir(
                            t("log_error_vigilancia", error=repr(error))
                        )
            self._parar.wait(5)

    def bucle_actualizaciones(self):
        """Busca una versión nueva en GitHub al empezar y cada 24 h."""
        self._parar.wait(15)
        while not self._parar.is_set():
            try:
                version, enlace, sumas = actualizar.hay_nueva(VERSION)
            except Exception:
                version, enlace, sumas = None, None, None
            if version:
                self.version_sumas = sumas
            if version and version != self.version_nueva:
                self.version_nueva = version
                self.version_enlace = enlace
                self.registro.escribir(t("log_version_nueva", version=version))
                self._notificar(t("aviso_version", version=version))
                self._avisar()
            self._parar.wait(24 * 3600)

    def diagnostico(self):
        """Revisa Chrome, app_id, perfil y ventana. Devuelve (bien, texto)."""
        lineas = []
        problemas = 0
        exe = ruta_chrome(self.ajustes)
        if exe:
            lineas.append(t("diag_chrome_ok", ruta=exe))
        else:
            problemas += 1
            lineas.append(t("diag_chrome_falta"))
        app_id = str(self.ajustes.get("app_id") or "").strip()
        if app_id:
            lineas.append(t("diag_appid_ok", app_id=app_id))
        else:
            problemas += 1
            lineas.append(t("diag_appid_falta"))
        perfil = str(self.ajustes.get("perfil") or "").strip() or "Default"
        base = os.environ.get("LOCALAPPDATA") or ""
        if base:
            carpeta = Path(base) / "Google" / "Chrome" / "User Data" / perfil
            if carpeta.is_dir():
                lineas.append(t("diag_perfil_ok", perfil=perfil))
            else:
                problemas += 1
                lineas.append(t("diag_perfil_falta", perfil=perfil))
        ventanas, _pids = buscar_ventanas(self.ajustes)
        ventanas = [v for v in ventanas if v["hwnd"] == self.hwnd_respaldo] or ventanas
        if ventanas:
            visible = t("si") if alguna_visible(ventanas) else t("no")
            lineas.append(t("diag_ventana_ok", cuantas=len(ventanas), visible=visible))
            try:
                texto = accesibilidad.texto_ventana(ventanas[0]["hwnd"])
            except Exception:
                texto = ""
            if len(texto) > 250:
                lineas.append(t("diag_pagina_ok"))
            else:
                lineas.append(t("diag_pagina_sin"))
            resumen = " ".join((texto or "").split())[:160]
            if resumen:
                lineas.append(t("diag_pagina_texto", texto=resumen))
            if respaldo.pagina_pide_sesion(texto):
                lineas.append(t("diag_pagina_sesion"))
            if respaldo.pagina_respaldo_pausado(texto):
                lineas.append(t("diag_pagina_pausa"))
        else:
            problemas += 1
            lineas.append(t("diag_ventana_falta"))
        ruta_respaldo = str(self.ajustes.get("carpeta_respaldo") or "").strip()
        if ruta_respaldo:
            if Path(ruta_respaldo).is_dir():
                lineas.append(t("diag_carpeta_ok", ruta=ruta_respaldo))
                minimo_gb = _entero(
                    self.ajustes.get("espacio_minimo_gb"), 2, 0
                )
                if minimo_gb > 0:
                    try:
                        uso = shutil.disk_usage(ruta_respaldo)
                    except OSError:
                        uso = None
                    if uso and uso.total:
                        libre = f"{uso.free / 1024 ** 3:.1f}"
                        total = f"{uso.total / 1024 ** 3:.0f}"
                        minimo = max(
                            minimo_gb * 1024 ** 3, uso.total * 0.05
                        )
                        if uso.free < minimo:
                            problemas += 1
                            lineas.append(t(
                                "diag_espacio_poco", libre=libre, total=total
                            ))
                        else:
                            lineas.append(t(
                                "diag_espacio_ok", libre=libre, total=total
                            ))
            else:
                problemas += 1
                lineas.append(t("diag_carpeta_falta", ruta=ruta_respaldo))
        lineas.append(self.texto_estado())
        lineas.append(self.texto_prioridad())
        lineas.append(self.texto_respaldo())
        lineas.append(self.texto_ultima_revision())
        lineas.append(self.texto_ultima_subida())
        if self.ultimo_error:
            lineas.append(t("diag_ultimo_error", error=self.ultimo_error))
        lineas.append(t("diag_log", ruta=ruta_registro()))
        cabecera = (
            t("diag_bien") if problemas == 0
            else t("diag_problemas", cuantos=problemas)
        )
        return problemas == 0, cabecera + "\n\n" + "\n".join(lineas)

    def detener(self):
        if self._parar.is_set():
            return
        self._parar.set()
        self._despertar.set()
        self.registro.escribir(t("log_cerrado", app=APP))


# --- Bandeja del sistema --------------------------------------------------

def cargar_imagen():
    from PIL import Image
    ruta = carpeta_origen() / "icono.ico"
    if ruta.exists():
        try:
            with Image.open(ruta) as imagen:
                try:
                    imagen.size = max(imagen.ico.sizes())
                except (AttributeError, ValueError):
                    pass
                return imagen.convert("RGBA").copy()
        except Exception:
            pass
    try:
        from crear_icono import dibujar_escudo
        return dibujar_escudo(256)
    except Exception:
        return Image.new("RGBA", (64, 64), (29, 78, 216, 255))


def imagen_con_punto(base, color):
    """Copia del icono con un punto de color abajo a la derecha."""
    from PIL import ImageDraw

    imagen = base.copy().convert("RGBA")
    lado = imagen.size[0]
    dibujo = ImageDraw.Draw(imagen)
    radio = lado * 0.22
    centro_x = lado - radio - lado * 0.05
    centro_y = radio + lado * 0.05
    borde = radio + lado * 0.05
    dibujo.ellipse(
        (centro_x - borde, centro_y - borde,
         centro_x + borde, centro_y + borde),
        fill=(255, 255, 255, 255),
    )
    dibujo.ellipse(
        (centro_x - radio, centro_y - radio,
         centro_x + radio, centro_y + radio),
        fill=color,
    )
    return imagen


def ejecutar():
    if mutex_exclusivo() is None:
        aviso(APP, t("ya_abierto"))
        return 0

    import pystray

    registro = Registro(ruta_registro())
    guardian = Guardian(registro)
    icono_caja = {}

    def notificar(icono, mensaje):
        try:
            icono.notify(mensaje, APP)
        except Exception:
            pass

    def en_hilo(trabajo, icono, avisar_si_falla=False):
        def correr():
            try:
                resultado = trabajo()
                if avisar_si_falla and resultado is False:
                    notificar(icono, t("no_abrir"))
            except Exception as error:
                registro.escribir(
                    t("log_error_menu", error=repr(error))
                )
            finally:
                try:
                    icono.update_menu()
                except Exception:
                    pass
        threading.Thread(target=correr, daemon=True).start()

    def accion_abrir(icono, _item):
        en_hilo(guardian.abrir, icono, avisar_si_falla=True)

    def accion_esconder(icono, _item):
        def trabajo():
            if not guardian.esconder():
                notificar(icono, t("no_corriendo"))
            return True
        en_hilo(trabajo, icono)

    def accion_pausa(_icono, _item):
        guardian.alternar_pausa()

    def accion_inicio(_icono, _item):
        activar_inicio_windows(not inicio_windows_activo())

    def accion_registro(_icono, _item):
        ruta = ruta_registro()
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.touch(exist_ok=True)
        except OSError as error:
            registro.escribir(t("log_error_registro", error=error))
            return
        try:
            # Se abre Notepad con la ruta exacta de registro.log, sin depender
            # de la asociación de archivos .log.
            subprocess.Popen(["notepad.exe", str(ruta)], close_fds=True)
        except OSError:
            try:
                os.startfile(str(ruta))
            except OSError as error:
                registro.escribir(t("log_error_registro", error=error))

    def accion_probar_actualizacion(icono, _item):
        def trabajo():
            notificar(icono, t("act_prueba_inicio"))
            try:
                bien, version, detalle = actualizar.probar_actualizacion()
            except Exception as error:
                bien, version, detalle = False, "", repr(error)
            if bien:
                registro.escribir(t(
                    "log_act_prueba_ok", version=version, suma=detalle
                ))
                aviso(APP, t("act_prueba_ok", version=version, suma=detalle))
            else:
                registro.escribir(t("log_act_prueba_mala", error=detalle))
                aviso(APP, t(
                    "act_prueba_mala", version=version, error=detalle
                ))
            return True
        en_hilo(trabajo, icono)

    def accion_historial(icono, _item):
        def trabajo():
            actualizar.lanzar_historial()
            return True
        en_hilo(trabajo, icono)

    def accion_salir(icono, _item):
        guardian.detener()
        icono.stop()

    def accion_ajustes(icono, _item):
        def trabajo():
            actualizar.lanzar_ajustes()
            return True
        en_hilo(trabajo, icono)

    def accion_probar(icono, _item):
        def trabajo():
            _bien, texto = guardian.diagnostico()
            aviso(t("diag_titulo", app=APP), texto)
            return True
        en_hilo(trabajo, icono)

    def accion_actualizar(icono, _item):
        def trabajo():
            version = guardian.version_nueva
            enlace = guardian.version_enlace
            enlace_sumas = None
            try:
                nueva, enlace_nuevo, sumas_nuevo = actualizar.hay_nueva(VERSION)
            except Exception:
                nueva, enlace_nuevo, sumas_nuevo = None, None, None
            if nueva:
                version, enlace = nueva, enlace_nuevo or enlace
                enlace_sumas = sumas_nuevo
            else:
                enlace_sumas = guardian.version_sumas
            if not version:
                aviso(APP, t("act_ultima", version=VERSION))
                return True
            texto = t("act_pregunta", version=version)
            if ctypes.windll.user32.MessageBoxW(None, texto, APP, 0x44) != 6:
                return True
            if not enlace:
                aviso(APP, t("act_sin_instalador"))
                return True
            notificar(icono, t("act_descargando", version=version))
            try:
                destino = actualizar.descargar(enlace)
            except Exception as error:
                registro.escribir(t("log_error_actualizar", error=repr(error)))
                aviso(APP, t("act_error_descarga", error=error))
                return True
            if enlace_sumas:
                bien, detalle = actualizar.verificar_descarga(
                    destino, enlace_sumas
                )
                if not bien:
                    registro.escribir(
                        t("log_actualizar_suma_mala", error=detalle)
                    )
                    aviso(APP, t("act_suma_mala", error=detalle))
                    try:
                        Path(destino).unlink()
                    except OSError:
                        pass
                    return True
                registro.escribir(t("log_actualizar_suma_ok", suma=detalle))
            else:
                registro.escribir(t("log_actualizar_sin_suma"))
            notificar(icono, t("act_instalando"))
            actualizar.instalar_y_reabrir(actualizar.exe_instalado(), destino)
            guardian.detener()
            icono.stop()
            return True
        en_hilo(trabajo, icono)

    def texto_pausa(_item):
        return t("menu_reanudar") if guardian.pausado else t("menu_pausar")

    menu = pystray.Menu(
        pystray.MenuItem(t("menu_abrir"), accion_abrir, default=True),
        pystray.MenuItem(t("menu_esconder"), accion_esconder),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(texto_pausa, accion_pausa),
        pystray.MenuItem(
            t("menu_inicio"), accion_inicio,
            checked=lambda _item: inicio_windows_activo(),
        ),
        pystray.MenuItem(t("menu_ajustes"), accion_ajustes),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(
            lambda _item: guardian.texto_estado(), None, enabled=False
        ),
        pystray.MenuItem(
            lambda _item: guardian.texto_prioridad(), None, enabled=False
        ),
        pystray.MenuItem(
            lambda _item: guardian.texto_respaldo(), None, enabled=False
        ),
        pystray.MenuItem(
            lambda _item: guardian.texto_ultima_revision(), None, enabled=False
        ),
        pystray.MenuItem(
            lambda _item: guardian.texto_ultima_subida(), None, enabled=False
        ),
        pystray.MenuItem(t("menu_probar"), accion_probar),
        pystray.MenuItem(t("menu_actualizar"), accion_actualizar),
        pystray.MenuItem(
            t("menu_probar_actualizacion"), accion_probar_actualizacion
        ),
        pystray.MenuItem(t("menu_registro"), accion_registro),
        pystray.MenuItem(t("menu_historial"), accion_historial),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(t("menu_salir"), accion_salir),
    )
    base_icono = cargar_imagen()

    def imagen_para(estado_respaldo, pausado):
        if pausado:
            return imagen_con_punto(base_icono, (148, 163, 184, 255))
        if estado_respaldo in (respaldo.REVISANDO, respaldo.SUBIENDO):
            return imagen_con_punto(base_icono, (34, 197, 94, 255))
        if estado_respaldo in (respaldo.SESION, respaldo.PAUSADO, "error"):
            return imagen_con_punto(base_icono, (239, 68, 68, 255))
        return base_icono

    icono = pystray.Icon(
        APP, base_icono, t("tooltip", app=APP), menu
    )
    icono_caja["icono"] = icono

    def refrescar():
        try:
            icono.update_menu()
        except Exception:
            pass
        try:
            icono.title = (
                f"{APP} — {guardian.texto_respaldo()}\n"
                + guardian.texto_ultima_revision() + " · "
                + guardian.texto_ultima_subida()
            )[:120]
        except Exception:
            pass
        try:
            icono.icon = imagen_para(
                guardian.estado_respaldo_val, guardian.pausado
            )
        except Exception:
            pass

    guardian.al_cambiar = refrescar
    guardian.al_notificar = lambda texto: notificar(icono, texto)

    def preparar(icono_listo):
        icono_listo.visible = True
        threading.Thread(target=guardian.bucle, daemon=True).start()
        threading.Thread(target=guardian.bucle_rapido, daemon=True).start()
        threading.Thread(target=guardian.bucle_extras, daemon=True).start()
        threading.Thread(
            target=guardian.bucle_actualizaciones, daemon=True
        ).start()

    icono.run(setup=preparar)
    guardian.detener()
    return 0


def main():
    if "--ajustes" in sys.argv:
        from ajustes_ventana import ventana_ajustes
        ventana_ajustes()
        return
    if "--historial" in sys.argv:
        from historial_ventana import ventana_historial
        ventana_historial()
        return
    sys.exit(ejecutar())


if __name__ == "__main__":
    main()
