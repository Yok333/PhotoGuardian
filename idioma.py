"""Idioma de la interfaz de PhotoGuardian: español o inglés.

Se usa el idioma de pantalla de Windows. Si es español, la interfaz va en
español; en cualquier otro caso, en inglés. Se puede forzar con la variable
de entorno PHOTOGUARDIAN_IDIOMA=es o PHOTOGUARDIAN_IDIOMA=en.
"""

import ctypes
import os


def idioma_windows():
    """Devuelve "es" o "en" según Windows (o la variable de entorno)."""
    forzado = os.environ.get("PHOTOGUARDIAN_IDIOMA", "").strip().lower()
    if forzado:
        return "es" if forzado.startswith("es") else "en"
    try:
        lang = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        if (lang & 0x3FF) == 0x0A:  # LANG_SPANISH
            return "es"
    except (AttributeError, OSError):
        pass
    return "en"


IDIOMA = idioma_windows()
ES = IDIOMA == "es"

TEXTOS = {
    "es": {
        # --- App ---
        "ya_abierto": "PhotoGuardian ya está abierto.\nBúscalo junto al reloj.",
        "no_abrir": "No se pudo abrir Google Photos. Revisa el registro.",
        "no_corriendo": "Google Photos no está corriendo.",
        "menu_abrir": "Abrir Google Photos",
        "menu_esconder": "Esconder Google Photos",
        "menu_pausar": "Pausar vigilancia",
        "menu_reanudar": "Reanudar vigilancia",
        "menu_inicio": "Iniciar con Windows",
        "menu_registro": "Abrir registro",
        "menu_salir": "Salir",
        "estado_pausada": "Estado: vigilancia pausada",
        "estado_corriendo_desde": "Estado: corriendo desde {fecha}",
        "estado_corriendo": "Estado: corriendo",
        "estado_no_corriendo": "Estado: no está corriendo",
        "estado_prioridad_baja": "Prioridad de Google Photos: baja",
        "estado_prioridad_normal": "Prioridad de Google Photos: normal",
        "estado_prioridad_nada": "Prioridad de Google Photos: —",
        "tooltip": "{app} — cuida de Google Photos",
        "falta_app_id": "falta 'app_id' en los ajustes",
        "falta_chrome": "no se encontró chrome.exe; indica 'ruta_chrome' en los ajustes",
        "ventana_no_aparecio": "la ventana no apareció",
        # --- Registro ---
        "log_ajustes_creados": "Ajustes creados en {ruta}",
        "log_ajustes_error": "No se pudo leer {ruta} ({error}). Se usan los ajustes por defecto.",
        "log_ajustes_recargados": "Ajustes recargados.",
        "log_corriendo": "Google Photos está corriendo (PID {pid}), ventana abierta desde {fecha}.",
        "log_no_arranca": "No se pudo arrancar Google Photos: {error}",
        "log_ventana_no_aparece": "Se lanzó Google Photos, pero su ventana no apareció en {segundos} s.",
        "log_arrancado_mostrado": "Google Photos arrancado y mostrado (PID {pid}).",
        "log_arrancado_escondido": "Google Photos arrancado y escondido (PID {pid}).",
        "log_ventana_escondida": "Ventana de Google Photos escondida (PID {pid}).",
        "log_abierta_usuario": "Ventana de Google Photos abierta por el usuario; se deja visible.",
        "log_ya_no_corriendo": "Google Photos ya no está corriendo; se intenta arrancar.",
        "log_mostrada_menu": "Ventana de Google Photos mostrada (desde el menú).",
        "log_escondida_menu": "Ventana de Google Photos escondida (desde el menú, PID {pid}).",
        "log_pausada": "Vigilancia pausada.",
        "log_reanudada": "Vigilancia reanudada.",
        "log_iniciado": "{app} {version} iniciado. Revisa cada {segundos} s.",
        "log_error_vigilancia": "Error en la vigilancia: {error}",
        "log_cerrado": "{app} cerrado.",
        "log_error_menu": "Error en una acción del menú: {error}",
        "log_error_registro": "No se pudo abrir el registro: {error}",
        "log_prioridad_baja": "Google Photos en prioridad baja ({cuantos} procesos de Chrome, {cambiados} cambiados).",
        "log_prioridad_normal": "Google Photos en prioridad normal mientras la ventana está visible ({cuantos} procesos de Chrome, {cambiados} cambiados).",
        # --- Instalador ---
        "lema": "SIEMPRE ABIERTO · SIEMPRE ESCONDIDO",
        "titulo_instalar": "Instalador de {app}",
        "titulo_quitar": "Quitar {app}",
        "quitar_de_equipo": "Quitar {app} de este equipo",
        "instalar_para_usuario": "Instalar {app} para este usuario",
        "desc_quitar": "Se quita la app y sus accesos. Tus ajustes y tu registro se pueden conservar.",
        "desc_instalar": "Cuida de que Google Photos siga abierto y escondido para que su respaldo no se detenga.",
        "chk_borrar_datos": "Borrar también los ajustes y el registro",
        "chk_escritorio": "Crear acceso directo en el Escritorio",
        "chk_inicio": "Arrancar solo al iniciar Windows",
        "btn_quitar": "Quitar",
        "btn_instalar": "Instalar",
        "btn_abrir": "Abrir {app}",
        "btn_cerrar": "Cerrar",
        "instalado": "{app} se instaló. Pulsa «Abrir {app}» para empezar; verás el escudo junto al reloj.",
        "error_hacer": "No se pudo hacer: {error}",
        "quitado": "{app} se quitó del equipo.",
        "error_abrir": "No se pudo abrir {app}: {error}",
        "error_instalar": "No se pudo instalar {app}: {error}",
        "error_quitar": "No se pudo quitar {app}: {error}",
        "falta_exe": "Falta {exe} dentro del instalador",
        "acceso_desc": "{app} — cuida de Google Photos",
    },
    "en": {
        # --- App ---
        "ya_abierto": "PhotoGuardian is already running.\nLook for it next to the clock.",
        "no_abrir": "Could not open Google Photos. Check the log.",
        "no_corriendo": "Google Photos is not running.",
        "menu_abrir": "Open Google Photos",
        "menu_esconder": "Hide Google Photos",
        "menu_pausar": "Pause monitoring",
        "menu_reanudar": "Resume monitoring",
        "menu_inicio": "Start with Windows",
        "menu_registro": "Open log",
        "menu_salir": "Quit",
        "estado_pausada": "Status: monitoring paused",
        "estado_corriendo_desde": "Status: running since {fecha}",
        "estado_corriendo": "Status: running",
        "estado_no_corriendo": "Status: not running",
        "estado_prioridad_baja": "Google Photos priority: low",
        "estado_prioridad_normal": "Google Photos priority: normal",
        "estado_prioridad_nada": "Google Photos priority: —",
        "tooltip": "{app} — looks after Google Photos",
        "falta_app_id": "'app_id' is missing from settings",
        "falta_chrome": "chrome.exe was not found; set 'ruta_chrome' in settings",
        "ventana_no_aparecio": "the window did not appear",
        # --- Log ---
        "log_ajustes_creados": "Settings created at {ruta}",
        "log_ajustes_error": "Could not read {ruta} ({error}). Using default settings.",
        "log_ajustes_recargados": "Settings reloaded.",
        "log_corriendo": "Google Photos is running (PID {pid}), window open since {fecha}.",
        "log_no_arranca": "Could not start Google Photos: {error}",
        "log_ventana_no_aparece": "Google Photos was launched, but its window did not appear within {segundos} s.",
        "log_arrancado_mostrado": "Google Photos started and shown (PID {pid}).",
        "log_arrancado_escondido": "Google Photos started and hidden (PID {pid}).",
        "log_ventana_escondida": "Google Photos window hidden (PID {pid}).",
        "log_abierta_usuario": "Google Photos window opened by the user; left visible.",
        "log_ya_no_corriendo": "Google Photos is no longer running; trying to start it.",
        "log_mostrada_menu": "Google Photos window shown (from the menu).",
        "log_escondida_menu": "Google Photos window hidden (from the menu, PID {pid}).",
        "log_pausada": "Monitoring paused.",
        "log_reanudada": "Monitoring resumed.",
        "log_iniciado": "{app} {version} started. Checks every {segundos} s.",
        "log_error_vigilancia": "Monitoring error: {error}",
        "log_cerrado": "{app} closed.",
        "log_error_menu": "Error in a menu action: {error}",
        "log_error_registro": "Could not open the log: {error}",
        "log_prioridad_baja": "Google Photos set to low priority ({cuantos} Chrome processes, {cambiados} changed).",
        "log_prioridad_normal": "Google Photos set to normal priority while the window is visible ({cuantos} Chrome processes, {cambiados} changed).",
        # --- Installer ---
        "lema": "ALWAYS OPEN · ALWAYS HIDDEN",
        "titulo_instalar": "{app} Setup",
        "titulo_quitar": "Remove {app}",
        "quitar_de_equipo": "Remove {app} from this computer",
        "instalar_para_usuario": "Install {app} for this user",
        "desc_quitar": "Removes the app and its shortcuts. Your settings and log can be kept.",
        "desc_instalar": "Keeps Google Photos open and hidden so its backup never stops.",
        "chk_borrar_datos": "Also delete settings and log",
        "chk_escritorio": "Create Desktop shortcut",
        "chk_inicio": "Start with Windows",
        "btn_quitar": "Remove",
        "btn_instalar": "Install",
        "btn_abrir": "Open {app}",
        "btn_cerrar": "Close",
        "instalado": "{app} is installed. Click \"Open {app}\" to start; you will see the shield next to the clock.",
        "error_hacer": "Could not complete: {error}",
        "quitado": "{app} was removed from this computer.",
        "error_abrir": "Could not open {app}: {error}",
        "error_instalar": "Could not install {app}: {error}",
        "error_quitar": "Could not remove {app}: {error}",
        "falta_exe": "{exe} is missing inside the installer",
        "acceso_desc": "{app} — looks after Google Photos",
    },
}


def t(clave, **datos):
    """Texto en el idioma de la interfaz, con los datos ya puestos."""
    textos = TEXTOS[IDIOMA]
    texto = textos.get(clave) or TEXTOS["es"][clave]
    return texto.format(**datos) if datos else texto
