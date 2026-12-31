PhotoGuardian 1.1
=================

PhotoGuardian vigila que la app oficial de Google Photos (instalada como
app desde Chrome) esté siempre abierta y escondida, para que su respaldo
de carpetas nunca se detenga.

No sube fotos, no toca archivos y no pide cuentas ni contraseñas. Solo abre
y esconde la app oficial. No necesita administrador.

La interfaz usa el idioma de pantalla de Windows: español o inglés. Si
Windows está en otro idioma, la interfaz va en inglés.


INSTALAR
--------
1. Abre "PhotoGuardian Setup.exe".
2. Pulsa "Instalar". Puedes marcar "Crear acceso directo en el Escritorio"
   y "Arrancar solo al iniciar Windows".
3. Pulsa "Abrir PhotoGuardian". Verás un escudo azul junto al reloj.

Para quitarlo: Configuración de Windows > Aplicaciones > PhotoGuardian >
Desinstalar. También puedes ejecutar "Uninstall PhotoGuardian.exe" en la
carpeta de instalación.


CÓMO FUNCIONA
-------------
- Cada 60 segundos revisa si la ventana de Google Photos existe.
- La reconoce por el título de la ventana o por el proceso de Chrome que
  se abrió con el app-id de la PWA.
- Si no está corriendo, la arranca con Chrome y esconde su ventana: no
  aparece en la barra de tareas.
- Si ya corre, no hace nada (nunca abre dos copias).
- Si abres Google Photos tú mismo (desde el menú del escudo o desde su
  propio acceso directo), deja la ventana visible. Solo esconde la
  ventana que ella misma abre al arrancar.
- Si Google Photos pide iniciar sesión, lo avisa: lo mira en el título de
  la ventana y, con la Accesibilidad de Windows, en los textos de la
  página (también con la ventana escondida). Para eso añade la opción
  --force-renderer-accessibility a Chrome cuando arranca Google Photos.


MENÚ (clic derecho en el escudo)
--------------------------------
- Abrir Google Photos: muestra la ventana por encima. Si no estaba
  corriendo, la arranca y la deja visible hasta que pulses "Esconder" o
  hasta que cierres la app.
- Esconder Google Photos: esconde la ventana ahora mismo.
- Pausar vigilancia / Reanudar: deja de revisar y arrancar sin cerrar
  PhotoGuardian.
- Iniciar con Windows: activa o desactiva el arranque automático.
- Ajustes…: ventana sencilla para cambiar los ajustes sin editar archivos.
- Estado: dice si Google Photos está corriendo y desde cuándo está abierta su ventana.
- Prioridad de Google Photos: dice si los procesos de Chrome de Google
  Photos están en prioridad baja o normal.
- Respaldo: revisando carpetas, subiendo, en espera, falta iniciar sesión,
  no corre o error.
- Probar ahora: revisa Chrome, app_id, perfil y ventana, y dice qué falla.
- Buscar actualización…: busca una versión nueva en GitHub Releases y
  ofrece descargarla e instalarla.
- Abrir registro: abre el archivo de registro.
- Salir: cierra PhotoGuardian (Google Photos sigue corriendo y escondido).

Con doble clic en el escudo también se abre Google Photos.


AJUSTES
-------
Archivo: %APPDATA%\PhotoGuardian\ajustes.json
Se crea solo la primera vez. Se puede editar con el Bloc de notas; los
cambios se aplican en la siguiente revisión, sin reiniciar.

{
  "app_id": "ncmjhecbjeaamljdfahankockkkdmedg",
  "titulo_ventana": "Google Photos",
  "perfil": "Default",
  "ruta_chrome": "",
  "intervalo_segundos": 60,
  "espera_arranque_segundos": 20,
  "argumentos_chrome": "--disable-gpu",
  "prioridad_baja": true,
  "prioridad_inactiva_escaneo": true
}

- app_id: identificador de la app de Google Photos en Chrome (el del acceso
  directo: --app-id=...). Déjalo vacío si quieres detectar solo por título.
- titulo_ventana: texto que debe tener el título de la ventana. Puedes
  poner varios separados por comas.
- perfil: perfil de Chrome (por ejemplo "Default" o "Profile 1").
- ruta_chrome: ruta de chrome.exe. Si está vacío, se busca solo.
- intervalo_segundos: cada cuánto revisa (mínimo 5).
- espera_arranque_segundos: cuánto espera a que aparezca la ventana
  después de arrancarla (mínimo 3).
- argumentos_chrome: opciones extra para Chrome al abrir Google Photos. Por
  defecto --disable-gpu, para que la app escondida no use la tarjeta
  gráfica. Déjalo vacío si quieres la aceleración por hardware de vuelta.
- prioridad_baja: si es true (por defecto), PhotoGuardian baja la prioridad
  de los procesos de Chrome de Google Photos, para que la PC siga ágil
  mientras el respaldo revisa las carpetas. Si abres Google Photos desde el
  menú, sus procesos van en prioridad normal mientras la ventana está
  visible, y vuelven a prioridad baja al esconderse. Ponlo en false para
  prioridad normal siempre.
- prioridad_inactiva_escaneo: si es true (por defecto), mientras Google
  Photos revisa las carpetas sus procesos pasan a prioridad inactiva (la
  más baja) y vuelven a bajo-normal al terminar.
- Para forzar el idioma: variable de entorno PHOTOGUARDIAN_IDIOMA=es o en.


REGISTRO
--------
Archivo: %APPDATA%\PhotoGuardian\registro.log
Anota con fecha y hora cuándo arrancó Google Photos, cuándo se escondió su
ventana, cuándo se pausó la vigilancia y cualquier error. Si pasa de
512 KB, se guarda el anterior como registro.log.1.


=====================================================================
ENGLISH
=====================================================================

PhotoGuardian 1.1
-----------------

PhotoGuardian makes sure the official Google Photos app (installed as an
app from Chrome) is always running and hidden, so its folder backup never
stops.

It does not upload photos, does not touch files, and does not ask for
accounts or passwords. It only opens and hides the official app. No
administrator needed.

The interface follows the Windows display language: Spanish or English.
Any other language uses English.

INSTALL
-------
1. Open "PhotoGuardian Setup.exe".
2. Click "Install". You can tick "Create Desktop shortcut" and
   "Start with Windows".
3. Click "Open PhotoGuardian". You will see a blue shield next to the
   clock.

To remove it: Windows Settings > Apps > PhotoGuardian > Uninstall. You can
also run "Uninstall PhotoGuardian.exe" in the install folder.

HOW IT WORKS
------------
- Every 60 seconds it checks whether the Google Photos window exists.
- It finds it by window title, or by the Chrome process started with the
  PWA app-id.
- If it is not running, it starts it with Chrome and hides the window: no
  taskbar button.
- If it is already running, it does nothing (never two copies).
- If you open Google Photos yourself (from the shield menu or from its
  own shortcut), it leaves the window visible. It only hides the window
  it opens at startup.

MENU (right-click the shield)
-----------------------------
- Open Google Photos: shows the window on top. If it was not running, it
  starts it and leaves it visible until you click "Hide" or quit the app.
- Hide Google Photos: hides the window right now.
- Pause monitoring / Resume: stops checking and starting without closing
  PhotoGuardian.
- Start with Windows: turns automatic startup on or off.
- Settings…: simple window to change settings without editing files.
- Status: says whether Google Photos is running and since when its window
  has been open.
- Google Photos priority: shows whether the Google Photos Chrome processes
  are at low priority or normal.
- Backup: checking folders, uploading, idle, sign-in needed, not running,
  or error.
- Test now: checks Chrome, app_id, profile and window and says what is wrong.
- Check for updates…: looks for a new version on GitHub Releases and
  offers to download and install it.
- Open log: opens the log file.
- Quit: closes PhotoGuardian (Google Photos stays running and hidden).

Double-clicking the shield also opens Google Photos.

SETTINGS
--------
File: %APPDATA%\PhotoGuardian\ajustes.json
Created the first time. Edit it with Notepad; changes apply on the next
check, no restart needed.

{
  "app_id": "ncmjhecbjeaamljdfahankockkkdmedg",
  "titulo_ventana": "Google Photos",
  "perfil": "Default",
  "ruta_chrome": "",
  "intervalo_segundos": 60,
  "espera_arranque_segundos": 20,
  "argumentos_chrome": "--disable-gpu",
  "prioridad_baja": true,
  "prioridad_inactiva_escaneo": true
}

- app_id: Google Photos app identifier in Chrome (from the shortcut's
  --app-id=...). Leave empty to detect by title only.
- titulo_ventana: text the window title must contain. You can list several,
  separated by commas.
- perfil: Chrome profile (for example "Default" or "Profile 1").
- ruta_chrome: path to chrome.exe. If empty, it is found automatically.
- intervalo_segundos: how often it checks (minimum 5).
- espera_arranque_segundos: how long it waits for the window after
  launching (minimum 3).
- argumentos_chrome: extra flags for Chrome when it opens Google Photos.
  By default --disable-gpu, so the hidden app does not use the graphics
  card. Empty it if you want hardware acceleration back.
- prioridad_baja: when true (default), PhotoGuardian lowers the priority of
  the Google Photos Chrome processes, so the PC stays responsive while the
  backup scans the folders. If you open Google Photos from the menu, its
  processes use normal priority while the window is visible and return to
  low priority when hidden. Set it to false for normal priority always.
- prioridad_inactiva_escaneo: when true (default), while Google Photos is
  checking the folders its processes go down to Idle priority (the lowest)
  and return to below normal when the check ends.
- To force the language: environment variable PHOTOGUARDIAN_IDIOMA=en or es.

LOG
---
File: %APPDATA%\PhotoGuardian\registro.log
Records with date and time when Google Photos started, when its window was
hidden, when monitoring was paused, and any error. Above 512 KB, the
previous file is kept as registro.log.1.
