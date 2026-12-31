"""Ventana con el historial corto del respaldo: los últimos 7 días del registro.

Se abre desde el menú del escudo o con «PhotoGuardian.exe --historial».
"""

import tkinter as tk
from datetime import datetime, timedelta

from idioma import t

DIAS = 7

# Claves del idioma cuyos sucesos se muestran en el historial.
CLAVES = (
    "log_respaldo_revisando", "log_respaldo_subiendo", "log_respaldo_espera",
    "log_respaldo_sesion", "log_respaldo_pausado", "log_respaldo_error",
    "log_carpeta_falta", "log_carpeta_ok",
    "log_espacio_poco", "log_espacio_ok",
    "log_estancado", "log_reiniciado", "log_reinicio_falla",
    "log_version_nueva",
)


def prefijos():
    """Inicios de texto de los sucesos del respaldo, en el idioma actual."""
    salida = []
    for clave in CLAVES:
        texto = t(clave).split("{")[0].strip()
        if texto:
            salida.append(texto.lower())
    return salida


def lineas_historial(texto, dias=DIAS, ahora=None):
    """Líneas del registro de los últimos `dias` días, de la más nueva a la más vieja."""
    ahora = ahora or datetime.now()
    desde = ahora - timedelta(days=dias)
    pref = prefijos()
    salida = []
    for linea in (texto or "").splitlines():
        if len(linea) < 21:
            continue
        try:
            fecha = datetime.strptime(linea[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        if fecha < desde or fecha > ahora:
            continue
        mensaje = linea[21:].strip().lower()
        if any(mensaje.startswith(p) for p in pref):
            salida.append(linea.strip())
    salida.reverse()
    return salida


def leer_registro():
    """Texto de registro.log y del anterior (registro.log.1), si existe."""
    import photoguardian as pg

    ruta = pg.ruta_registro()
    trozos = []
    for archivo in (ruta.with_name(ruta.name + ".1"), ruta):
        try:
            trozos.append(archivo.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            pass
    return "\n".join(trozos)


def texto_fecha(valor):
    try:
        return f"{datetime.fromisoformat(valor):%d/%m %H:%M}"
    except (TypeError, ValueError):
        return t("nunca")


def ventana_historial():
    """Muestra el historial del respaldo y espera a que la cierren."""
    import photoguardian as pg

    raiz = tk.Tk()
    raiz.title(t("hist_titulo", dias=DIAS))
    raiz.geometry("780x430")
    marco = tk.Frame(raiz, padx=14, pady=12)
    marco.pack(fill="both", expand=True)

    estado = pg.cargar_estado()
    resumen = (
        t(
            "menu_ultima_revision",
            fecha=texto_fecha(estado.get("ultima_revision")),
        )
        + " · "
        + t(
            "menu_ultima_subida",
            fecha=texto_fecha(estado.get("ultima_subida")),
        )
    )
    tk.Label(marco, text=resumen, anchor="w").pack(fill="x")

    caja = tk.Frame(marco)
    caja.pack(fill="both", expand=True, pady=(8, 0))
    barra = tk.Scrollbar(caja)
    barra.pack(side="right", fill="y")
    texto = tk.Text(
        caja, wrap="word", height=16, width=92, yscrollcommand=barra.set
    )
    texto.pack(side="left", fill="both", expand=True)
    barra.config(command=texto.yview)
    lineas = lineas_historial(leer_registro())
    if lineas:
        texto.insert("1.0", "\n".join(lineas))
    else:
        texto.insert("1.0", t("hist_ninguno", dias=DIAS))
    texto.configure(state="disabled")

    botones = tk.Frame(marco)
    botones.pack(fill="x", pady=(10, 0))
    tk.Button(botones, text=t("btn_cerrar"), command=raiz.destroy).pack(
        side="right"
    )
    raiz.mainloop()
