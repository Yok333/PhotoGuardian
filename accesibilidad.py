"""Lee la página de Google Photos con la Accesibilidad de Windows (UI Automation).

Sirve para ver si Google Photos pide iniciar sesión aunque el título de la
ventana no cambie. Solo lee textos de la ventana de Google Photos: no pulsa
botones, no escribe y no toca archivos. Si Windows no da acceso a la página,
devuelve una cadena vacía y la app sigue con la detección por título.
"""

import ctypes
import ctypes.wintypes as wt
import threading

_ole32 = ctypes.WinDLL("ole32", use_last_error=True)
_oleaut32 = ctypes.WinDLL("oleaut32", use_last_error=True)

_CLSID_CUIAUTOMATION = "{FF48DBA4-60EF-4201-AA87-54103EEF594E}"
_IID_IUIAUTOMATION = "{30CBE57D-D9D0-452A-AB13-7AC5AC4825EE}"
_COINIT_MULTITHREADED = 0x0
_RPC_E_CHANGED_MODE = -2147417850
_CLSCTX_INPROC_SERVER = 0x1
_TREE_DESCENDANTS = 4
_PATRON_TEXTO = 10014       # UIA_TextPatternId
_TIPO_DOCUMENTO = 50030     # UIA_DocumentControlTypeId
_ELEMENTOS_MAX = 800
_TEXTO_MAXIMO = 20000


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


_ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wt.DWORD]
_ole32.CoInitializeEx.restype = ctypes.c_long
_ole32.CoCreateInstance.argtypes = [
    ctypes.POINTER(_GUID), ctypes.c_void_p, wt.DWORD,
    ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p),
]
_ole32.CoCreateInstance.restype = ctypes.c_long
_ole32.CLSIDFromString.argtypes = [wt.LPCWSTR, ctypes.POINTER(_GUID)]
_ole32.CLSIDFromString.restype = ctypes.c_long
_oleaut32.SysFreeString.argtypes = [ctypes.c_void_p]

_por_hilo = threading.local()
_tipos_llamada = {}


def _guid(texto):
    valor = _GUID()
    if _ole32.CLSIDFromString(texto, ctypes.byref(valor)) < 0:
        raise OSError("GUID no válido: " + texto)
    return valor


def _vtable(puntero):
    return ctypes.cast(
        puntero, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
    ).contents


def _llamar(puntero, indice, *tipos):
    """Función COM del método `indice` de la interfaz de `puntero`."""
    clave = (indice, tipos)
    tipo = _tipos_llamada.get(clave)
    if tipo is None:
        tipo = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *tipos)
        _tipos_llamada[clave] = tipo
    return tipo(_vtable(puntero)[indice])


def _soltar(puntero):
    if puntero:
        try:
            _llamar(puntero, 2)(puntero)  # IUnknown::Release
        except OSError:
            pass


def _automacion():
    """Devuelve IUIAutomation para este hilo, o None si no se puede."""
    guardado = getattr(_por_hilo, "uia", None)
    if guardado is not None:
        return guardado or None
    _por_hilo.uia = False
    resultado = _ole32.CoInitializeEx(None, _COINIT_MULTITHREADED)
    if resultado < 0 and resultado != _RPC_E_CHANGED_MODE:
        return None
    try:
        clsid = _guid(_CLSID_CUIAUTOMATION)
        iid = _guid(_IID_IUIAUTOMATION)
    except OSError:
        return None
    puntero = ctypes.c_void_p()
    hr = _ole32.CoCreateInstance(
        ctypes.byref(clsid), None, _CLSCTX_INPROC_SERVER,
        ctypes.byref(iid), ctypes.byref(puntero),
    )
    if hr < 0 or not puntero.value:
        return None
    _por_hilo.uia = puntero
    return puntero


def _bstr(puntero):
    if not puntero:
        return ""
    try:
        texto = ctypes.wstring_at(puntero)
    finally:
        _oleaut32.SysFreeString(puntero)
    return texto or ""


def _nombre(elemento):
    """Nombre accesible del elemento (la etiqueta que lee un lector de pantalla)."""
    salida = ctypes.c_void_p()
    hr = _llamar(elemento, 23, ctypes.POINTER(ctypes.c_void_p))(
        elemento, ctypes.byref(salida)
    )
    return _bstr(salida.value) if hr >= 0 else ""


def _texto_documento(elemento):
    """Texto completo de la página del elemento Document, si lo expone."""
    patron = ctypes.c_void_p()
    hr = _llamar(elemento, 16, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(
        elemento, _PATRON_TEXTO, ctypes.byref(patron)
    )
    if hr < 0 or not patron.value:
        return ""
    try:
        rango = ctypes.c_void_p()
        # get_DocumentRange es el metodo 7 de la vtable (3..7), no el 8
        # (ese es get_SupportedTextSelection).
        hr = _llamar(patron, 7, ctypes.POINTER(ctypes.c_void_p))(
            patron, ctypes.byref(rango)
        )
        if hr < 0 or not rango.value:
            return ""
        try:
            salida = ctypes.c_void_p()
            hr = _llamar(
                rango, 12, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)
            )(rango, _TEXTO_MAXIMO, ctypes.byref(salida))
            if hr < 0:
                return ""
            return _bstr(salida.value)
        finally:
            _soltar(rango)
    finally:
        _soltar(patron)


def _leer_pagina(raiz, uia):
    condicion = ctypes.c_void_p()
    hr = _llamar(uia, 21, ctypes.POINTER(ctypes.c_void_p))(
        uia, ctypes.byref(condicion)
    )
    if hr < 0 or not condicion.value:
        return ""
    try:
        todos = ctypes.c_void_p()
        hr = _llamar(
            raiz, 6, ctypes.c_int, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
        )(raiz, _TREE_DESCENDANTS, condicion, ctypes.byref(todos))
        if hr < 0 or not todos.value:
            return ""
        try:
            largo = ctypes.c_int(0)
            hr = _llamar(todos, 3, ctypes.POINTER(ctypes.c_int))(
                todos, ctypes.byref(largo)
            )
            total = largo.value if hr >= 0 else 0
            if total > _ELEMENTOS_MAX:
                total = _ELEMENTOS_MAX
            trozos = []
            texto_doc = ""
            for indice in range(total):
                hijo = ctypes.c_void_p()
                hr = _llamar(
                    todos, 4, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)
                )(todos, indice, ctypes.byref(hijo))
                if hr < 0 or not hijo.value:
                    continue
                try:
                    if not texto_doc:
                        tipo = ctypes.c_int(0)
                        _llamar(hijo, 21, ctypes.POINTER(ctypes.c_int))(
                            hijo, ctypes.byref(tipo)
                        )
                        if tipo.value == _TIPO_DOCUMENTO:
                            texto_doc = _texto_documento(hijo)
                    nombre = _nombre(hijo)
                    if nombre:
                        trozos.append(nombre)
                finally:
                    _soltar(hijo)
            if texto_doc:
                trozos.append(texto_doc)
            return "\n".join(trozos)
        finally:
            _soltar(todos)
    finally:
        _soltar(condicion)


def texto_ventana(hwnd):
    """Devuelve los textos de la página de la ventana `hwnd` ("" si no se puede)."""
    uia = _automacion()
    if uia is None or not hwnd:
        return ""
    elemento = ctypes.c_void_p()
    hr = _llamar(uia, 6, wt.HWND, ctypes.POINTER(ctypes.c_void_p))(
        uia, wt.HWND(hwnd), ctypes.byref(elemento)
    )
    if hr < 0 or not elemento.value:
        return ""
    try:
        return _leer_pagina(elemento, uia)
    except (OSError, ctypes.ArgumentError, ValueError):
        return ""
    finally:
        _soltar(elemento)
