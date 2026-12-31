"""Comprueba e instala versiones nuevas de PhotoGuardian desde GitHub Releases."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

API = "https://api.github.com/repos/Yok333/PhotoGuardian/releases/latest"
ASSET = "PhotoGuardian-Setup.exe"
SUMAS = "SUMAS.txt"
CABECERAS = {
    "User-Agent": "PhotoGuardian",
    "Accept": "application/vnd.github+json",
}


def _tupla(texto):
    numeros = []
    for parte in str(texto).strip().lstrip("vV").split("."):
        try:
            numeros.append(int(parte))
        except ValueError:
            numeros.append(0)
    while len(numeros) < 3:
        numeros.append(0)
    return tuple(numeros)


def _enlace_asset(datos, nombre):
    for activo in datos.get("assets") or []:
        if activo.get("name") == nombre:
            return activo.get("browser_download_url")
    return None


def ultima_info(url=API, tiempo=8):
    """Datos de la última release: version, instalador y SUMAS.txt."""
    try:
        peticion = urllib.request.Request(url, headers=CABECERAS)
        with urllib.request.urlopen(peticion, timeout=tiempo) as respuesta:
            datos = json.loads(respuesta.read().decode("utf-8"))
    except Exception:
        return {}
    etiqueta = str(datos.get("tag_name") or "").strip()
    if not etiqueta:
        return {}
    return {
        "version": etiqueta.lstrip("vV"),
        "instalador": _enlace_asset(datos, ASSET),
        "sumas": _enlace_asset(datos, SUMAS),
    }


def ultima_version(url=API, tiempo=8):
    """Devuelve (version, url_del_instalador) de la última release, o (None, None)."""
    info = ultima_info(url, tiempo)
    version = info.get("version")
    if not version:
        return None, None
    return version, info.get("instalador")


def hay_nueva(actual, url=API):
    """Devuelve (version_nueva, url_instalador, url_sumas) si hay una más nueva."""
    info = ultima_info(url)
    version = info.get("version")
    if not version:
        return None, None, None
    if _tupla(version) > _tupla(actual):
        return version, info.get("instalador"), info.get("sumas")
    return None, None, None


def descargar(enlace, destino=None, progreso=None):
    """Baja el instalador a la carpeta temporal. Devuelve la ruta."""
    destino = Path(
        destino
        or (Path(tempfile.gettempdir()) / "PhotoGuardian-Actualizacion.exe")
    )
    peticion = urllib.request.Request(enlace, headers={"User-Agent": "PhotoGuardian"})
    with urllib.request.urlopen(peticion, timeout=60) as respuesta, open(destino, "wb") as archivo:
        total = int(respuesta.headers.get("Content-Length") or 0)
        leido = 0
        while True:
            trozo = respuesta.read(256 * 1024)
            if not trozo:
                break
            archivo.write(trozo)
            leido += len(trozo)
            if progreso:
                progreso(leido, total)
    return destino


def descargar_texto(enlace, tiempo=15):
    """Baja un archivo de texto pequeño (SUMAS.txt) y lo devuelve."""
    peticion = urllib.request.Request(
        enlace, headers={"User-Agent": "PhotoGuardian"}
    )
    with urllib.request.urlopen(peticion, timeout=tiempo) as respuesta:
        return respuesta.read(65536).decode("utf-8", errors="replace")


def sha256_archivo(ruta):
    """SHA-256 en hexadecimal minúscula de un archivo."""
    resumen = hashlib.sha256()
    with open(ruta, "rb") as archivo:
        for trozo in iter(lambda: archivo.read(1024 * 1024), b""):
            resumen.update(trozo)
    return resumen.hexdigest().lower()


def suma_publicada(texto, nombre=ASSET):
    """Saca de SUMAS.txt la suma SHA-256 de `nombre`, o None si no está."""
    for linea in (texto or "").splitlines():
        partes = linea.split()
        if len(partes) < 2 or partes[1].lstrip("*") != nombre:
            continue
        valor = partes[0].strip().lower()
        if len(valor) == 64 and all(c in "0123456789abcdef" for c in valor):
            return valor
    return None


def verificar_descarga(ruta, enlace_sumas):
    """Compara el SHA-256 del archivo con el de SUMAS.txt de la release.

    Devuelve (bien, detalle). Si no se puede leer la suma publicada, bien es
    False y detalle dice por qué.
    """
    try:
        texto = descargar_texto(enlace_sumas)
    except Exception as error:
        return False, f"no se pudo leer SUMAS.txt ({error})"
    publicado = suma_publicada(texto)
    if not publicado:
        return False, "SUMAS.txt no trae la suma del instalador"
    real = sha256_archivo(ruta)
    if real != publicado:
        return False, (
            f"la suma no coincide (publicada {publicado[:12]}…, "
            f"descargada {real[:12]}…)"
        )
    return True, real


def exe_instalado():
    """Ruta de la app instalada (donde el instalador silencioso la copia)."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "Programs" / "PhotoGuardian" / "PhotoGuardian.exe"


def instalar_y_reabrir(exe_app, setup):
    """Instala en silencio (el instalador cierra la app) y vuelve a abrirla."""
    guion = Path(tempfile.gettempdir()) / "photoguardian_actualizar.ps1"
    guion.write_text(
        f"Start-Process -FilePath '{setup}' -ArgumentList '--quiet' -Wait\n"
        f"Start-Process -FilePath '{exe_app}' -ArgumentList '--tray'\n",
        encoding="utf-8",
    )
    subprocess.Popen(
        [
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-WindowStyle", "Hidden", "-File", str(guion),
        ],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=0x08000000,
    )


def probar_actualizacion(url=API, progreso=None):
    """Baja el instalador de la última release, comprueba su SHA-256 y lo borra.

    No instala nada. Devuelve (bien, version, detalle).
    """
    info = ultima_info(url)
    version = info.get("version") or ""
    if not version:
        return False, "", "no se pudo leer la última release de GitHub"
    if not info.get("instalador"):
        return False, version, "la última release no trae instalador"
    if not info.get("sumas"):
        return False, version, "la última release no trae SUMAS.txt"
    destino = (
        Path(tempfile.gettempdir())
        / "PhotoGuardian-Prueba-Actualizacion.exe"
    )
    try:
        archivo = descargar(info["instalador"], destino, progreso)
        bien, detalle = verificar_descarga(archivo, info["sumas"])
        return bien, version, detalle
    except Exception as error:
        return False, version, f"no se pudo descargar: {error}"
    finally:
        try:
            destino.unlink()
        except OSError:
            pass


def lanzar_ventana(argumento):
    """Abre una ventana auxiliar (--ajustes, --historial) en otro proceso."""
    if getattr(sys, "frozen", False):
        orden = [sys.executable, argumento]
    else:
        orden = [
            sys.executable,
            str(Path(__file__).with_name("photoguardian.py")),
            argumento,
        ]
    subprocess.Popen(orden, close_fds=True)


def lanzar_ajustes():
    """Abre la ventana de ajustes en un proceso aparte."""
    lanzar_ventana("--ajustes")


def lanzar_historial():
    """Abre la ventana del historial en un proceso aparte."""
    lanzar_ventana("--historial")
