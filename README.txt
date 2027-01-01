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
- «Abrir Google Photos» abre una ventana aparte para ver fotos; si la
  cierras con la X, el respaldo sigue. Cualquier otra ventana de Google
  Photos que aparezca visible (por ejemplo, al abrir su acceso directo) se
  esconde. Solo la ventana abierta con «Abrir Google Photos» queda visible.
- Si Google Photos pide iniciar sesión, lo avisa: lo mira en el título de
  la ventana y, con la Accesibilidad de Windows, en los textos de la
  página (también con la ventana escondida). Para eso añade la opción
  --force-renderer-accessibility a Chrome cuando arranca Google Photos.
- Cada 15 s mira si existe la carpeta del respaldo (E:\Pictures por
  defecto). Avisa si falta la unidad o cambió de letra, y cuando vuelve.
- Guarda cuándo terminaron la última revisión y la última subida, y los
  muestra en el menú y en el texto del icono.
- Si no hay revisión ni subida en 24 h, con Google Photos abierto y sin
  página de inicio de sesión, manda un aviso de que el respaldo no avanza.
- Al bajar una actualización, comprueba su suma SHA-256 contra SUMAS.txt
  de la release antes de instalar. Si no coincide, no instala y lo dice.
- Lee los textos de la página (Accesibilidad de Windows) para ver si
  Google Photos tiene el respaldo desactivado o en pausa, y lo avisa. Los
  textos de inicio de sesión cubren más idiomas.
- Avisa si queda poco espacio libre en la unidad del respaldo y cuando
  vuelve el espacio.
- Con Google Photos oculto y en espera, lo reinicia una vez al día y una
  vez si el respaldo lleva horas parado. Al actualizar PhotoGuardian no
  se reinicia: el respaldo sigue sin cortes.
- «Probar ahora» muestra si funciona la lectura de página. «Probar la
  actualización» descarga y comprueba la actualización, sin instalarla.
  «Historial» muestra los sucesos del respaldo de los últimos 7 días.


MENÚ (clic derecho en el escudo)
--------------------------------
- Abrir Google Photos: abre una ventana aparte para ver fotos. La ventana
  oculta del respaldo no se toca: si cierras la de ver con la X, el
  respaldo sigue y no reinicia la lectura de carpetas.
- Esconder Google Photos: esconde la ventana del respaldo, si estaba visible.
- Pausar vigilancia / Reanudar: deja de revisar y arrancar sin cerrar
  PhotoGuardian.
- Iniciar con Windows: activa o desactiva el arranque automático.
- Ajustes…: ventana sencilla para cambiar los ajustes sin editar archivos.
- Estado: dice si Google Photos está corriendo y desde cuándo está abierta su ventana.
- Prioridad de Google Photos: dice si los procesos de Chrome de Google
  Photos están en prioridad baja o normal.
- Respaldo: revisando carpetas, subiendo, en espera, falta iniciar sesión,
  no corre o error.
- Última revisión / Última subida: dicen cuándo terminaron.
- Probar la actualización…: baja el último instalador y comprueba su
  SHA-256 contra SUMAS.txt. No lo instala.
- Historial…: ventana con los sucesos del respaldo de los últimos 7 días.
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
  "prioridad_inactiva_escaneo": true,
  "carpeta_respaldo": "E:\\Pictures",
  "horas_sin_actividad": 24,
  "avisos": true,
  "avisos_revision": true,
  "avisos_subida": true,
  "reinicio_seguro": true,
  "reinicio_horas": 24,
  "espacio_minimo_gb": 2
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
- carpeta_respaldo: carpeta del respaldo (por ejemplo E:\Pictures). Cada
  15 s mira si existe; avisa si falta la unidad o cambia de letra, y avisa
  cuando vuelve. Déjala vacía para no revisarla.
- horas_sin_actividad: si Google Photos está abierto, sin página de inicio
  de sesión, y no revisa ni sube en estas horas, avisa una vez. 0 lo
  desactiva. Por defecto 24.
- avisos: true (por defecto) manda notificaciones; false las apaga todas.
- avisos_revision: avisos al empezar y terminar la revisión de carpetas.
- avisos_subida: avisos al empezar y terminar la subida.
- reinicio_seguro: si es true (por defecto), PhotoGuardian cierra y vuelve a
  abrir Google Photos cuando está oculto y en espera: una vez al día y
  una vez si el respaldo lleva horas parado. Al actualizar PhotoGuardian
  no se reinicia. Nunca si la ventana está visible, revisando o subiendo.
- reinicio_horas: cada cuántas horas reinicia en espera (por defecto 24).
- espacio_minimo_gb: avisa si quedan menos GB libres que esto o menos del
  5 % de la unidad del respaldo (por defecto 2; 0 lo desactiva).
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
- "Open Google Photos" (shield menu) opens a separate viewing window; if
  you close it with X, the backup window keeps running. Any other Google
  Photos window that shows up visible (for example, when you open its own
  shortcut) is hidden. Only the window opened with "Open Google Photos"
  stays visible.
- Every 15 s it checks that the backup folder (E:\Pictures by default)
  exists. It warns if the drive is missing or its letter changed, and
  when the folder is back.
- It keeps when the last folder check and the last upload ended, and shows
  them in the menu and in the icon tooltip.
- If there is no check or upload for 24 h, with Google Photos open and no
  sign-in page, it sends one notice that the backup is not moving.
- When it downloads an update, it checks its SHA-256 sum against SUMAS.txt
  from the release before installing. If they do not match, it does not
  install and tells you.
- It reads the page text (Windows Accessibility) to detect when Google
  Photos has backup turned off or paused, and it warns you. The sign-in
  texts cover more languages.
- It warns you when the backup drive has low free space and when space is
  back.
- While Google Photos is hidden and idle, it restarts it once a day and
  once if backup has not moved for hours. Updating PhotoGuardian does not
  restart it: backup keeps running without cuts.
- "Test now" shows whether page reading works. "Test the update"
  downloads and checks the update without installing it. "History" shows
  the backup events of the last 7 days.

MENU (right-click the shield)
-----------------------------
- Open Google Photos: opens a separate window for viewing photos. The
  hidden backup window is not touched: if you close the viewing window
  with X, backup keeps running and does not re-read the folders.
- Hide Google Photos: hides the backup window, if it was visible.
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
- Last folder check / Last upload: when they ended.
- Test the update…: downloads the latest installer and checks its SHA-256
  against SUMAS.txt. It does not install it.
- History…: window with the backup events of the last 7 days.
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
  "prioridad_inactiva_escaneo": true,
  "carpeta_respaldo": "E:\\Pictures",
  "horas_sin_actividad": 24,
  "avisos": true,
  "avisos_revision": true,
  "avisos_subida": true,
  "reinicio_seguro": true,
  "reinicio_horas": 24,
  "espacio_minimo_gb": 2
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
- carpeta_respaldo: backup folder (for example E:\Pictures). Every 15 s
  it checks that it exists; it warns if the drive is missing or its letter
  changed, and when it is back. Leave it empty to skip this check.
- horas_sin_actividad: if Google Photos is open, not asking to sign in, and
  it neither checks folders nor uploads for this many hours, it warns once.
  0 turns it off. Default 24.
- avisos: true (default) sends notifications; false turns all of them off.
- avisos_revision: notifications when the folder check starts and ends.
- avisos_subida: notifications when uploading starts and ends.
- reinicio_seguro: when true (default), PhotoGuardian closes and reopens
  Google Photos when it is hidden and idle: once a day and once if backup
  has not moved for hours. Updating PhotoGuardian does not restart it.
  Never when the window is visible, checking folders or uploading.
- reinicio_horas: how often it restarts while idle (default 24).
- espacio_minimo_gb: warns when less than this many GB or less than 5% of
  the backup drive is free (default 2; 0 turns it off).
- To force the language: environment variable PHOTOGUARDIAN_IDIOMA=en or es.

LOG
---
File: %APPDATA%\PhotoGuardian\registro.log
Records with date and time when Google Photos started, when its window was
hidden, when monitoring was paused, and any error. Above 512 KB, the
previous file is kept as registro.log.1.
