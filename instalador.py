"""Instalador y desinstalador de PhotoGuardian, para el usuario de Windows.

Un solo programa hace las dos cosas: si se llama «Uninstall PhotoGuardian.exe»
o recibe «--uninstall», quita la app; si no, la instala. No necesita
administrador: todo va a la carpeta del usuario.
"""

import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import winreg
from pathlib import Path

APP = "PhotoGuardian"
VERSION = "1.0"
LEMA = "SIEMPRE ABIERTO · SIEMPRE ESCONDIDO"
EXE_APP = "PhotoGuardian.exe"
EXE_QUITAR = "Uninstall PhotoGuardian.exe"
ARCHIVOS = ("PhotoGuardian.exe", "icono.ico", "README.txt")
CLAVE_DESINSTALACION = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PhotoGuardian"
)
RUN_CLAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NOMBRE = APP
FONDO = "#05070f"
TARJETA = "#0a1424"
TEXTO = "#eef7fb"
TEXTO_SUAVE = "#8aa8c4"
ACENTO = "#1db9dd"
ACENTO_CLARO = "#5cd8f0"
ACENTO_TEXTO = "#04111c"


def activar_dpi():
    """Pide a Windows la escala real, para que la ventana no salga borrosa."""
    if sys.platform != "win32":
        return False
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        return True
    except (AttributeError, OSError):
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
        return True
    except (AttributeError, OSError):
        return False


def carpeta_origen():
    """Carpeta con los archivos de la app (también dentro del instalador)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def carpeta_app():
    """Donde se instala: la carpeta del usuario, sin administrador."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "Programs" / APP


def carpeta_datos():
    """Ajustes y registro de PhotoGuardian (no se borran al desinstalar)."""
    propia = os.environ.get("PHOTOGUARDIAN_DATOS", "").strip()
    if propia:
        return Path(propia)
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / APP


def carpeta_inicio():
    """Menú Inicio: Programs."""
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def carpeta_escritorio():
    """Escritorio real, también si Windows lo tiene en OneDrive."""
    bufer = ctypes.create_unicode_buffer(260)
    try:
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, bufer)
    except (AttributeError, OSError):
        pass
    return Path(bufer.value) if bufer.value else Path.home() / "Desktop"


def crear_acceso(destino, exe):
    """Crea un acceso directo (.lnk) al programa, con su icono."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    guion = (
        "$w = New-Object -ComObject WScript.Shell\n"
        f"$s = $w.CreateShortcut('{destino}')\n"
        f"$s.TargetPath = '{exe}'\n"
        f"$s.WorkingDirectory = '{exe.parent}'\n"
        f"$s.IconLocation = '{exe},0'\n"
        f"$s.Description = '{APP} — cuida de Google Photos'\n"
        "$s.Save()\n"
    )
    try:
        proceso = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", guion],
            capture_output=True, timeout=60, creationflags=0x08000000,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return proceso.returncode == 0 and destino.exists()


def registrar(destino, exe):
    """Pone PhotoGuardian en la lista de programas de Windows, con su quitar."""
    quitar = destino / EXE_QUITAR
    tamano = sum(
        archivo.stat().st_size for archivo in destino.glob("*")
        if archivo.is_file()
    ) // 1024
    datos = {
        "DisplayName": (APP, winreg.REG_SZ),
        "DisplayVersion": (VERSION, winreg.REG_SZ),
        "Publisher": (APP, winreg.REG_SZ),
        "DisplayIcon": (f"{exe},0", winreg.REG_SZ),
        "InstallLocation": (str(destino), winreg.REG_SZ),
        "UninstallString": (f'"{quitar}" --uninstall', winreg.REG_SZ),
        "QuietUninstallString": (f'"{quitar}" --uninstall --quiet', winreg.REG_SZ),
        "NoModify": (1, winreg.REG_DWORD),
        "NoRepair": (1, winreg.REG_DWORD),
        "EstimatedSize": (tamano, winreg.REG_DWORD),
    }
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CLAVE_DESINSTALACION) as clave:
        for nombre, (valor, tipo) in datos.items():
            winreg.SetValueEx(clave, nombre, 0, tipo, valor)


def quitar_registro():
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CLAVE_DESINSTALACION)
    except OSError:
        pass


def quitar_accesos():
    for ruta in (carpeta_inicio() / f"{APP}.lnk",
                 carpeta_escritorio() / f"{APP}.lnk"):
        try:
            ruta.unlink()
        except OSError:
            pass


def inicio_windows_activo():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_CLAVE) as clave:
            valor, _tipo = winreg.QueryValueEx(clave, RUN_NOMBRE)
            return bool(str(valor).strip())
    except OSError:
        return False


def poner_inicio_windows(exe, activar):
    """Activa o quita el arranque automático con Windows para esta copia."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_CLAVE, 0, winreg.KEY_SET_VALUE
        ) as clave:
            if activar:
                winreg.SetValueEx(
                    clave, RUN_NOMBRE, 0, winreg.REG_SZ,
                    f'"{Path(exe).resolve()}" --tray',
                )
            else:
                try:
                    winreg.DeleteValue(clave, RUN_NOMBRE)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def quitar_inicio_windows(destino=None):
    """Quita el arranque con Windows, si apunta a esta instalación."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_CLAVE, 0,
            winreg.KEY_READ | winreg.KEY_SET_VALUE,
        ) as clave:
            try:
                valor, _tipo = winreg.QueryValueEx(clave, RUN_NOMBRE)
            except OSError:
                return True
            texto = str(valor).lower()
            if destino is None:
                borrar = True
            else:
                try:
                    normal = str(Path(destino).resolve()).lower()
                except OSError:
                    normal = str(destino).lower()
                borrar = (normal in texto) or (normal == str(carpeta_app()).lower())
            if borrar:
                try:
                    winreg.DeleteValue(clave, RUN_NOMBRE)
                except OSError:
                    pass
    except OSError:
        return False
    return True


def cerrar_app():
    """Cierra PhotoGuardian si está corriendo, para poder copiar los archivos."""
    for _ in range(3):
        try:
            salida = subprocess.run(
                ["taskkill", "/f", "/im", EXE_APP],
                capture_output=True, timeout=30, creationflags=0x08000000,
            )
        except (OSError, subprocess.SubprocessError):
            break
        if salida.returncode != 0:
            break
        time.sleep(0.6)


def instalar(destino, acceso_escritorio, inicio_windows=True):
    """Copia la app, hace los accesos y apunta el quitar. Devuelve un texto."""
    origen = carpeta_origen()
    destino.mkdir(parents=True, exist_ok=True)
    exe = destino / EXE_APP
    cerrar_app()
    copiados = 0
    for nombre in ARCHIVOS:
        archivo = origen / nombre
        if archivo.exists():
            shutil.copy2(archivo, destino / nombre)
            copiados += 1
    if not exe.exists():
        raise OSError(f"Falta {EXE_APP} dentro del instalador")
    quitar = destino / EXE_QUITAR
    if getattr(sys, "frozen", False):
        # El propio instalador sirve de desinstalador. Si ya se está
        # ejecutando desde esa ruta, no se copia encima de sí mismo.
        try:
            mismo = Path(sys.executable).resolve() == quitar.resolve()
        except OSError:
            mismo = False
        if not mismo:
            shutil.copy2(Path(sys.executable), quitar)
    crear_acceso(carpeta_inicio() / f"{APP}.lnk", exe)
    if acceso_escritorio:
        crear_acceso(carpeta_escritorio() / f"{APP}.lnk", exe)
    registrar(destino, exe)
    poner_inicio_windows(exe, bool(inicio_windows))
    return f"{copiados} archivo(s) copiados a {destino}"


def quitar_archivos(destino, propio=None):
    """Borra lo instalado. Deja este programa si se está ejecutando."""
    if not destino.exists():
        return
    for hijo in list(destino.iterdir()):
        if propio is not None:
            try:
                if hijo.resolve() == propio.resolve():
                    continue
            except OSError:
                pass
        try:
            if hijo.is_dir():
                shutil.rmtree(hijo)
            else:
                hijo.unlink()
        except OSError:
            pass


def borrar_datos():
    """Borra ajustes y registro de PhotoGuardian."""
    carpeta = carpeta_datos()
    try:
        if carpeta.is_dir():
            shutil.rmtree(carpeta)
    except OSError:
        pass


def limpiar_carpeta(destino):
    """Termina de borrar la carpeta desde una copia en la carpeta temporal."""
    if not getattr(sys, "frozen", False):
        try:
            if destino.exists():
                shutil.rmtree(destino, ignore_errors=True)
        except OSError:
            pass
        return
    copia = Path(tempfile.gettempdir()) / "photoguardian_limpiar.exe"
    try:
        shutil.copy2(Path(sys.executable), copia)
        subprocess.Popen(
            [str(copia), "--limpiar", str(destino)],
            creationflags=0x08000000,
        )
    except OSError:
        pass


def borrar_cuando_cierre(destino):
    """Espera a que el desinstalador cierre y borra su carpeta."""
    for _ in range(60):
        time.sleep(1)
        try:
            if destino.exists():
                shutil.rmtree(destino)
            return
        except OSError:
            pass


class Ventana:
    """La ventana del instalador y del desinstalador."""

    def __init__(self, quitar):
        self.quitar = quitar
        self.destino = carpeta_app()
        self.raiz = tk.Tk()
        self.raiz.title(
            f"Quitar {APP}" if quitar else f"Instalador de {APP}"
        )
        self.raiz.configure(bg=FONDO)
        self.raiz.resizable(False, False)
        try:
            self.raiz.iconbitmap(default=str(carpeta_origen() / "icono.ico"))
        except tk.TclError:
            pass
        self._crear()
        self.raiz.mainloop()

    def _crear(self):
        marco = tk.Frame(self.raiz, bg=TARJETA, padx=24, pady=20)
        marco.pack(padx=16, pady=16)
        logo = carpeta_origen() / "escudo.png"
        self._imagen = None
        if logo.exists():
            from PIL import Image, ImageTk
            with Image.open(logo) as original:
                imagen = original.convert("RGBA")
            alto = 64
            ancho = max(1, round(imagen.width * alto / imagen.height))
            self._imagen = ImageTk.PhotoImage(
                imagen.resize((ancho, alto), Image.Resampling.LANCZOS)
            )
            tk.Label(marco, image=self._imagen, bg=TARJETA).pack(anchor="w")
        tk.Label(
            marco, text=LEMA, bg=TARJETA, fg=ACENTO,
            font=("Segoe UI", 9, "bold"), anchor="w",
        ).pack(anchor="w", pady=(6, 0))
        tk.Label(
            marco,
            text=f"Quitar {APP} de este equipo" if self.quitar
            else f"Instalar {APP} para este usuario",
            bg=TARJETA, fg=TEXTO, font=("Segoe UI", 15, "bold"), anchor="w",
        ).pack(anchor="w", pady=(10, 4))
        tk.Label(
            marco,
            text=(
                "Se quita la app y sus accesos. Tus ajustes y tu registro "
                "se pueden conservar."
                if self.quitar
                else "Cuida de que Google Photos siga abierto y escondido "
                "para que su respaldo no se detenga."
            ),
            bg=TARJETA, fg=TEXTO_SUAVE, font=("Segoe UI", 9), anchor="w",
            justify="left", wraplength=470,
        ).pack(anchor="w")
        tk.Label(
            marco, text=str(self.destino), bg=TARJETA, fg=TEXTO_SUAVE,
            font=("Consolas", 8), anchor="w", justify="left", wraplength=470,
        ).pack(anchor="w", pady=(6, 10))
        self.var_escritorio = tk.BooleanVar(value=False if self.quitar else True)
        self.var_inicio = tk.BooleanVar(value=self._inicio_por_defecto())
        if self.quitar:
            self.var_botones = tk.BooleanVar(value=False)
            tk.Checkbutton(
                marco,
                text="Borrar también los ajustes y el registro",
                variable=self.var_botones, bg=TARJETA, fg=TEXTO,
                selectcolor=FONDO, activebackground=TARJETA,
                activeforeground=TEXTO, anchor="w", font=("Segoe UI", 9),
                highlightthickness=0, bd=0,
            ).pack(anchor="w")
        else:
            tk.Checkbutton(
                marco,
                text="Crear acceso directo en el Escritorio",
                variable=self.var_escritorio, bg=TARJETA, fg=TEXTO,
                selectcolor=FONDO, activebackground=TARJETA,
                activeforeground=TEXTO, anchor="w", font=("Segoe UI", 9),
                highlightthickness=0, bd=0,
            ).pack(anchor="w")
            tk.Checkbutton(
                marco,
                text="Arrancar solo al iniciar Windows",
                variable=self.var_inicio, bg=TARJETA, fg=TEXTO,
                selectcolor=FONDO, activebackground=TARJETA,
                activeforeground=TEXTO, anchor="w", font=("Segoe UI", 9),
                highlightthickness=0, bd=0,
            ).pack(anchor="w")
        self.estado = tk.Label(
            marco, text="", bg=TARJETA, fg=TEXTO_SUAVE, font=("Segoe UI", 9),
            anchor="w", wraplength=470, justify="left",
        )
        self.estado.pack(anchor="w", pady=(10, 0))
        botones = tk.Frame(marco, bg=TARJETA)
        botones.pack(fill="x", pady=(14, 0))
        self.boton = tk.Button(
            botones, text="Quitar" if self.quitar else "Instalar",
            command=self._hacer, bg=ACENTO, fg=ACENTO_TEXTO, bd=0,
            activebackground=ACENTO_CLARO, activeforeground=ACENTO_TEXTO,
            font=("Segoe UI", 10, "bold"), padx=18, pady=6, cursor="hand2",
        )
        self.boton.pack(side="right")
        self.boton_abrir = tk.Button(
            botones, text=f"Abrir {APP}", command=self._abrir, bg="#16324d",
            fg=TEXTO, bd=0, activebackground="#1d4563", activeforeground=TEXTO,
            font=("Segoe UI", 10), padx=14, pady=6, cursor="hand2",
            state="disabled",
        )
        self.boton_abrir.pack(side="right", padx=(0, 8))

    def _inicio_por_defecto(self):
        # Si ya está instalado, respeta lo que el usuario eligió en la bandeja.
        if (self.destino / EXE_APP).is_file():
            return inicio_windows_activo()
        return True

    def _hacer(self):
        self.boton.configure(state="disabled")
        self.raiz.update_idletasks()
        try:
            if self.quitar:
                self._quitar()
            else:
                texto = instalar(
                    self.destino, self.var_escritorio.get(),
                    self.var_inicio.get(),
                )
                self.estado.configure(
                    text=(
                        f"{APP} se instaló. Pulsa «Abrir {APP}» para empezar; "
                        f"verás el escudo junto al reloj."
                    )
                )
                self.boton_abrir.configure(state="normal")
        except OSError as error:
            self.estado.configure(text=f"No se pudo hacer: {error}")
            self.boton.configure(state="normal")
            return
        self.boton.configure(text="Cerrar", state="normal", command=self._cerrar)

    def _quitar(self):
        propio = Path(sys.executable) if getattr(sys, "frozen", False) else None
        cerrar_app()
        quitar_accesos()
        quitar_registro()
        quitar_inicio_windows(self.destino)
        borrar_datos_usuario = bool(self.var_botones.get())
        if borrar_datos_usuario:
            borrar_datos()
        # Si el desinstalador vive dentro de la carpeta, se deja para el final.
        queda_dentro = False
        if propio is not None:
            try:
                queda_dentro = propio.resolve().parent == self.destino.resolve()
            except OSError:
                queda_dentro = False
        quitar_archivos(self.destino, propio if queda_dentro else None)
        self.estado.configure(text=f"{APP} se quitó del equipo.")
        self.boton_abrir.pack_forget()
        if queda_dentro:
            limpiar_carpeta(self.destino)

    def _cerrar(self):
        self.raiz.destroy()

    def _abrir(self):
        exe = self.destino / EXE_APP
        try:
            subprocess.Popen([str(exe), "--tray"], cwd=str(self.destino))
        except OSError as error:
            self.estado.configure(text=f"No se pudo abrir {APP}: {error}")


def aviso(titulo, texto, error=False):
    """Cartel de Windows, sin ventana propia."""
    try:
        ctypes.windll.user32.MessageBoxW(
            None, texto, titulo, 0x10 if error else 0x40
        )
    except (OSError, AttributeError):
        pass


def es_desinstalacion():
    if "--uninstall" in sys.argv:
        return True
    return Path(sys.argv[0]).name.lower().startswith("uninstall")


def destino_argumentos():
    """Carpeta de --dest CARPETA, si es una ruta absoluta."""
    if "--dest" in sys.argv:
        indice = sys.argv.index("--dest") + 1
        if indice < len(sys.argv):
            candidato = Path(sys.argv[indice])
            if candidato.is_absolute():
                return candidato
    return None


def instalar_silencioso(destino=None, acceso_escritorio=True, inicio_windows=True):
    """Instala sin ventana (--quiet o --install). Devuelve 0 si va bien."""
    destino = destino or carpeta_app()
    try:
        instalar(destino, acceso_escritorio, inicio_windows)
    except OSError as error:
        aviso(f"Instalador de {APP}", f"No se pudo instalar {APP}: {error}", True)
        return 1
    return 0


def desinstalar_silencioso(destino=None, borrar_datos_usuario=False):
    """Quita la app sin ventana (--uninstall --quiet). Devuelve 0 si va bien."""
    destino = destino or carpeta_app()
    propio = Path(sys.executable) if getattr(sys, "frozen", False) else None
    cerrar_app()
    quitar_accesos()
    quitar_registro()
    quitar_inicio_windows(destino)
    if borrar_datos_usuario:
        borrar_datos()
    try:
        queda_dentro = False
        if propio is not None:
            try:
                queda_dentro = propio.resolve().parent == destino.resolve()
            except OSError:
                queda_dentro = False
        if destino.exists():
            quitar_archivos(destino, propio if queda_dentro else None)
        if queda_dentro:
            limpiar_carpeta(destino)
    except OSError as error:
        aviso(f"Quitar {APP}", f"No se pudo quitar {APP}: {error}", True)
        return 1
    return 0


def main():
    activar_dpi()
    argumentos = [str(arg).lower() for arg in sys.argv[1:]]
    if "--limpiar" in sys.argv:
        indice = sys.argv.index("--limpiar") + 1
        destino = Path(sys.argv[indice]) if indice < len(sys.argv) else None
        if destino is not None:
            borrar_cuando_cierre(destino)
        return
    if "--quiet" in argumentos and es_desinstalacion():
        sys.exit(desinstalar_silencioso(
            destino_argumentos(), "--remove-data" in argumentos
        ))
    if "--quiet" in argumentos or "--install" in argumentos:
        sys.exit(instalar_silencioso(
            destino_argumentos(),
            "--no-desktop" not in argumentos,
            "--no-startup" not in argumentos,
        ))
    Ventana(es_desinstalacion())


if __name__ == "__main__":
    main()
