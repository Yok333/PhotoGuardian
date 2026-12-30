"""Comprueba e instala versiones nuevas de PhotoGuardian desde GitHub Releases."""

import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

API = "https://api.github.com/repos/Yok333/PhotoGuardian/releases/latest"
ASSET = "PhotoGuardian-Setup.exe"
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


def ultima_version(url=API, tiempo=8):
    """Devuelve (version, url_del_instalador) de la última release, o (None, None)."""
    try:
        peticion = urllib.request.Request(url, headers=CABECERAS)
        with urllib.request.urlopen(peticion, timeout=tiempo) as respuesta:
            datos = json.loads(respuesta.read().decode("utf-8"))
    except Exception:
        return None, None
    etiqueta = str(datos.get("tag_name") or "").strip()
    if not etiqueta:
        return None, None
    enlace = None
    for activo in datos.get("assets") or []:
        if activo.get("name") == ASSET:
            enlace = activo.get("browser_download_url")
            break
    return etiqueta.lstrip("vV"), enlace


def hay_nueva(actual, url=API):
    """Devuelve (version_nueva, url_del_instalador) si hay una más nueva."""
    version, enlace = ultima_version(url)
    if not version:
        return None, None
    if _tupla(version) > _tupla(actual):
        return version, enlace
    return None, None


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


def lanzar_ajustes():
    """Abre la ventana de ajustes en un proceso aparte."""
    if getattr(sys, "frozen", False):
        orden = [sys.executable, "--ajustes"]
    else:
        orden = [sys.executable, str(Path(__file__).with_name("photoguardian.py")), "--ajustes"]
    subprocess.Popen(orden, close_fds=True)
