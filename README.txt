PhotoGuardian 1.0
=================

PhotoGuardian vigila que la app oficial de Google Photos (instalada como
app desde Chrome) esté siempre abierta y escondida, para que su respaldo
de carpetas nunca se detenga.

No sube fotos, no toca archivos y no pide cuentas ni contraseñas. Solo abre
y esconde la app oficial. No necesita administrador.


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
- Si está visible, la esconde, salvo que la hayas abierto tú desde el menú.


MENÚ (clic derecho en el escudo)
--------------------------------
- Abrir Google Photos: muestra la ventana por encima. Si no estaba
  corriendo, la arranca y la deja visible hasta que pulses "Esconder" o
  hasta que cierres la app.
- Esconder Google Photos: esconde la ventana ahora mismo.
- Pausar vigilancia / Reanudar: deja de revisar y arrancar sin cerrar
  PhotoGuardian.
- Iniciar con Windows: activa o desactiva el arranque automático.
- Estado: dice si Google Photos está corriendo y desde cuándo está abierta su ventana.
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
  "espera_arranque_segundos": 20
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


REGISTRO
--------
Archivo: %APPDATA%\PhotoGuardian\registro.log
Anota con fecha y hora cuándo arrancó Google Photos, cuándo se escondió su
ventana, cuándo se pausó la vigilancia y cualquier error. Si pasa de
512 KB, se guarda el anterior como registro.log.1.


ARCHIVOS
--------
- PhotoGuardian.exe .......... la app (bandeja del sistema)
- PhotoGuardian Setup.exe .... el instalador (sirve también para actualizar)
- icono.ico, escudo.png ...... el escudo
- compilar.py ................ compila la app y el instalador
- crear_icono.py ............. dibuja el icono
- instalador.py .............. código del instalador
