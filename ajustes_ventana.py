"""Ventana sencilla de ajustes de PhotoGuardian.

Se abre desde el menú del escudo o con «PhotoGuardian.exe --ajustes».
Guarda los cambios en ajustes.json; la app que ya corre los toma sola en
la siguiente revisión.
"""

import json
import tkinter as tk
from tkinter import messagebox

from idioma import t

CAMPOS = (
    ("app_id", "ajuste_app_id", "ajuste_app_id_ayuda"),
    ("perfil", "ajuste_perfil", "ajuste_perfil_ayuda"),
    ("ruta_chrome", "ajuste_chrome", "ajuste_chrome_ayuda"),
    ("argumentos_chrome", "ajuste_argumentos", "ajuste_argumentos_ayuda"),
    ("intervalo_segundos", "ajuste_intervalo", "ajuste_intervalo_ayuda"),
    ("espera_arranque_segundos", "ajuste_espera", "ajuste_espera_ayuda"),
    ("carpeta_respaldo", "ajuste_carpeta", "ajuste_carpeta_ayuda"),
    ("horas_sin_actividad", "ajuste_horas", "ajuste_horas_ayuda"),
    ("espacio_minimo_gb", "ajuste_espacio", "ajuste_espacio_ayuda"),
    ("reinicio_horas", "ajuste_reinicio_horas", "ajuste_reinicio_horas_ayuda"),
)
MINIMOS = {
    "intervalo_segundos": 5, "espera_arranque_segundos": 3,
    "horas_sin_actividad": 0, "espacio_minimo_gb": 0, "reinicio_horas": 1,
}
INTERRUPTORES = (
    ("prioridad_baja", "ajuste_prioridad"),
    ("prioridad_inactiva_escaneo", "ajuste_inactiva"),
    ("avisos", "ajuste_avisos"),
    ("avisos_revision", "ajuste_avisos_revision"),
    ("avisos_subida", "ajuste_avisos_subida"),
    ("reinicio_seguro", "ajuste_reinicio"),
)


def ventana_ajustes():
    """Muestra la ventana de ajustes y espera a que la cierren."""
    import photoguardian as pg

    titulo = t("ajustes_titulo", app=pg.APP)
    raiz = tk.Tk()
    raiz.title(titulo)
    raiz.resizable(False, False)
    datos = pg.cargar_ajustes(crear=False)
    variables = {}
    marco = tk.Frame(raiz, padx=18, pady=14)
    marco.pack(fill="both", expand=True)
    fila = 0
    for clave, etiqueta, ayuda in CAMPOS:
        tk.Label(marco, text=t(etiqueta) + ":", anchor="w").grid(
            row=fila, column=0, sticky="w", pady=(8 if fila else 0, 0)
        )
        variable = tk.StringVar(value=str(datos.get(clave, "")))
        variables[clave] = variable
        tk.Entry(marco, textvariable=variable, width=54).grid(
            row=fila, column=1, sticky="we", padx=(10, 0), pady=(8 if fila else 0, 0)
        )
        fila += 1
        tk.Label(marco, text=t(ayuda), fg="#666666", anchor="w").grid(
            row=fila, column=1, sticky="w", padx=(10, 0)
        )
        fila += 1
    interruptores = {}
    for clave, etiqueta in INTERRUPTORES:
        variable = tk.BooleanVar(value=bool(datos.get(clave, True)))
        interruptores[clave] = variable
        tk.Checkbutton(marco, text=t(etiqueta), variable=variable, anchor="w").grid(
            row=fila, column=0, columnspan=2, sticky="w", pady=(10, 0)
        )
        fila += 1
    inicio = tk.BooleanVar(value=pg.inicio_windows_activo())
    tk.Checkbutton(
        marco, text=t("menu_inicio"), variable=inicio, anchor="w"
    ).grid(row=fila, column=0, columnspan=2, sticky="w")
    fila += 1

    def guardar():
        nuevos = {}
        for clave, etiqueta, _ayuda in CAMPOS:
            valor = variables[clave].get().strip()
            if clave in MINIMOS:
                try:
                    numero = int(valor)
                except ValueError:
                    messagebox.showerror(
                        titulo, t("ajuste_error_numero", campo=t(etiqueta))
                    )
                    return
                valor = max(MINIMOS[clave], numero)
            nuevos[clave] = valor
        for clave, variable in interruptores.items():
            nuevos[clave] = bool(variable.get())
        datos.update(nuevos)
        ruta = pg.ruta_ajustes()
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(
                json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError as error:
            messagebox.showerror(titulo, t("ajuste_error_guardar", error=error))
            return
        pg.activar_inicio_windows(bool(inicio.get()))
        raiz.destroy()

    botones = tk.Frame(marco)
    botones.grid(row=fila, column=0, columnspan=2, sticky="e", pady=(14, 0))
    tk.Button(botones, text=t("ajustes_guardar"), command=guardar).pack(
        side="left", padx=(0, 8)
    )
    tk.Button(botones, text=t("ajustes_cancelar"), command=raiz.destroy).pack(
        side="left"
    )
    raiz.mainloop()
