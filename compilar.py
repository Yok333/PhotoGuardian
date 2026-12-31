"""Compila PhotoGuardian, su instalador y actualiza la app instalada.

Uso:
    python compilar.py

Hace, en orden: icono, PhotoGuardian.exe, PhotoGuardian Setup.exe, la carpeta
salida con SUMAS.txt y la copia a la app instalada. No reinicia explorer.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "salida"
PRODUCTOS = ("PhotoGuardian.exe", "PhotoGuardian-Setup.exe")


def correr(orden, registro):
    """Ejecuta una orden y guarda la salida; si falla, muestra el final."""
    with open(registro, "a", encoding="utf-8", errors="replace") as archivo:
        archivo.write("\n$ " + " ".join(str(p) for p in orden) + "\n")
        proceso = subprocess.run(
            [str(p) for p in orden], cwd=RAIZ, stdout=archivo,
            stderr=subprocess.STDOUT,
        )
    if proceso.returncode != 0:
        lineas = Path(registro).read_text(
            encoding="utf-8", errors="replace"
        ).splitlines()[-30:]
        raise RuntimeError(
            f"Fallo: {' '.join(str(p) for p in orden)}\n" + "\n".join(lineas)
        )


def sha256(ruta):
    """SHA256 en hexadecimal minúscula."""
    resumen = hashlib.sha256()
    with open(ruta, "rb") as archivo:
        for trozo in iter(lambda: archivo.read(1024 * 1024), b""):
            resumen.update(trozo)
    return resumen.hexdigest()


def main():
    registro = Path(tempfile.gettempdir()) / "photoguardian_compilar.log"
    registro.write_text("", encoding="utf-8")
    python = sys.executable
    print("PhotoGuardian - compilar todo")
    print("[1/5] Dibujar el icono")
    correr([python, "crear_icono.py"], registro)
    print("[2/5] Cerrar PhotoGuardian.exe si está abierto")
    subprocess.run(
        ["taskkill", "/f", "/im", "PhotoGuardian.exe"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    time.sleep(0.8)
    print("[3/5] Compilar PhotoGuardian.exe")
    correr([
        python, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
        "--windowed", "--name", "PhotoGuardian", "--icon", "icono.ico",
        "--add-data", "icono.ico;.", "--add-data", "README.txt;.",
        "--hidden-import", "crear_icono",
        "--hidden-import", "respaldo",
        "--hidden-import", "accesibilidad",
        "--hidden-import", "actualizar",
        "--hidden-import", "ajustes_ventana",
        "--hidden-import", "historial_ventana",
        "--collect-all", "pystray",
        "photoguardian.py",
    ], registro)
    shutil.copy2(RAIZ / "dist" / "PhotoGuardian.exe", RAIZ / "PhotoGuardian.exe")
    print("[4/5] Compilar PhotoGuardian Setup.exe")
    correr([
        python, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
        "--windowed", "--name", "PhotoGuardian Setup", "--icon", "icono.ico",
        "--add-data", "PhotoGuardian.exe;.", "--add-data", "icono.ico;.",
        "--add-data", "escudo.png;.", "--add-data", "README.txt;.",
        "instalador.py",
    ], registro)
    shutil.copy2(
        RAIZ / "dist" / "PhotoGuardian Setup.exe",
        RAIZ / "PhotoGuardian Setup.exe",
    )
    print("[5/5] Carpeta salida, SUMAS.txt y app instalada")
    SALIDA.mkdir(exist_ok=True)
    shutil.copy2(RAIZ / "PhotoGuardian.exe", SALIDA / "PhotoGuardian.exe")
    shutil.copy2(
        RAIZ / "PhotoGuardian Setup.exe", SALIDA / "PhotoGuardian-Setup.exe"
    )
    sumas = "".join(
        f"{sha256(SALIDA / nombre)}  {nombre}\n" for nombre in PRODUCTOS
    )
    (RAIZ / "SUMAS.txt").write_text(sumas, encoding="utf-8")
    print(sumas.rstrip())
    instalada = (
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "PhotoGuardian"
    )
    if (instalada / "PhotoGuardian.exe").is_file():
        subprocess.run(
            ["taskkill", "/f", "/im", "PhotoGuardian.exe"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        time.sleep(0.8)
        shutil.copy2(RAIZ / "PhotoGuardian.exe", instalada / "PhotoGuardian.exe")
        shutil.copy2(RAIZ / "README.txt", instalada / "README.txt")
        shutil.copy2(
            RAIZ / "PhotoGuardian Setup.exe",
            instalada / "Uninstall PhotoGuardian.exe",
        )
        for nombre, destino in (
            ("PhotoGuardian.exe", "PhotoGuardian.exe"),
            ("README.txt", "README.txt"),
            ("PhotoGuardian Setup.exe", "Uninstall PhotoGuardian.exe"),
        ):
            if sha256(RAIZ / nombre) != sha256(instalada / destino):
                print(f"La copia no coincide: {destino}")
                return 1
        print(f"App instalada actualizada en {instalada}")
    else:
        print("No hay app instalada en Programs/PhotoGuardian; no se copió.")
    print("Listo. No se reinició explorer.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as error:
        print(error)
        sys.exit(1)
