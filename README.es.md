# PhotoGuardian

![Escudo de PhotoGuardian](escudo.png)

*[Read in English](README.md)*

Mantiene abierta y escondida la app oficial de Google Photos en Windows para que el respaldo de carpetas nunca se detenga.

Google Photos para Windows se puede instalar como app desde Chrome. Su respaldo automático de carpetas solo funciona mientras la app está abierta. PhotoGuardian la vigila cada 60 segundos: si se cerró, la vuelve a abrir y esconde su ventana. No aparece una ventana ni un icono extra en la barra de tareas: solo un escudo azul junto al reloj.

- **No sube fotos.** Solo abre y esconde la app oficial de Google Photos.
- **No toca archivos.** No lee ni copia tus fotos.
- **No pide cuentas ni contraseñas.** Usa la sesión que ya tienes en Chrome.
- **No necesita administrador.** Se instala por usuario.
- **Nunca abre dos copias.** Si Google Photos ya está corriendo, no hace nada.

La interfaz de la app y del instalador usa el idioma de pantalla de Windows: español o inglés. Si Windows está en otro idioma, la interfaz va en inglés. Se puede forzar con la variable `PHOTOGUARDIAN_IDIOMA=es` o `en`.

## Capturas

| Instalador | Menú del escudo (clic derecho) |
| --- | --- |
| ![Ventana del instalador de PhotoGuardian](docs/installer-es.png) | ![Menú de la bandeja de PhotoGuardian](docs/menu-es.png) |

Las capturas en inglés están en [README.md](README.md#screenshots).

## Instalar

1. Descarga [PhotoGuardian-Setup.exe](https://github.com/Yok333/PhotoGuardian/releases/latest/download/PhotoGuardian-Setup.exe) y ábrelo.
2. Pulsa **Instalar**. Puedes marcar "Crear acceso directo en el Escritorio" y "Arrancar solo al iniciar Windows".
3. Pulsa **Abrir PhotoGuardian**. Verás un escudo azul junto al reloj.

PhotoGuardian necesita que la app de Google Photos ya esté instalada desde Chrome. Si no la tienes, ábrela desde Google Photos en Chrome y elige "Instalar página como aplicación".

> El archivo no tiene firma de código, así que Windows SmartScreen puede pedir confirmación: pulsa "Más información" y luego "Ejecutar de todas formas". Puedes comprobar el archivo con [SUMAS.txt](SUMAS.txt) (`certutil -hashfile "PhotoGuardian-Setup.exe" SHA256`).

Para quitarlo: Configuración de Windows > Aplicaciones > PhotoGuardian > Desinstalar. También puedes ejecutar `Uninstall PhotoGuardian.exe` en `%LOCALAPPDATA%\Programs\PhotoGuardian`.

## Cómo funciona

- Cada 60 segundos revisa si la ventana de Google Photos existe.
- La reconoce por el título de la ventana o por el proceso de Chrome que se abrió con el app-id de la app.
- Avisa si Google Photos pide iniciar sesión. Lo mira en el título de la ventana y, con la Accesibilidad de Windows, en los textos de la página (también con la ventana escondida). Para eso añade `--force-renderer-accessibility` a Chrome cuando arranca Google Photos.
- Cada 15 s mira si existe la carpeta del respaldo (`E:\Pictures` por defecto). Si falta la unidad o cambió de letra, avisa; y avisa cuando la carpeta vuelve.
- Recuerda cuándo terminaron la última revisión de carpetas y la última subida. El menú y el texto del icono muestran esas fechas.
- Si Google Photos está abierto, sin página de inicio de sesión, y no revisa ni sube en 24 h, manda un aviso de que el respaldo no avanza.
- Al bajar una actualización, compara su suma SHA-256 con `SUMAS.txt` de la release antes de instalar. Si no coinciden, no instala y lo dice.
- Lee los textos de la página (Accesibilidad de Windows) para ver si Google Photos tiene el respaldo desactivado o en pausa, y lo avisa. Los textos de inicio de sesión cubren más idiomas: español, inglés, portugués, francés, alemán, italiano, neerlandés, polaco y ruso.
- Avisa si queda poco espacio libre en la unidad del respaldo (por defecto menos de 2 GB o del 5 %) y cuando vuelve el espacio.
- Con Google Photos oculto y en espera, lo reinicia una vez al día y una vez si el respaldo lleva horas parado. Así libera memoria y aplica las opciones de Chrome. Al actualizar PhotoGuardian no se reinicia: el respaldo sigue sin cortes.
- «Probar ahora» muestra si funciona la lectura de página y un trozo de lo que lee. «Probar la actualización» descarga y comprueba la actualización, pero no la instala. «Historial» muestra los sucesos del respaldo de los últimos 7 días.
- Si no está corriendo, la arranca con Chrome oculta: no aparece en la barra de tareas ni se ve al arrancar el PC (la esconde cada 10 ms desde que existe y durante 2 s más). Si sale otra ventana de Google Photos, la esconde en 0,25 s.
- Si Chrome dejó un acceso de Google Photos en la carpeta Inicio de Windows (abre una ventana visible al iniciar Windows), PhotoGuardian lo saca de Inicio y lo guarda en su propia carpeta. Un archivo renombrado que queda en Inicio hace que Windows muestre el diálogo «Elige una aplicación». Google Photos solo lo abre PhotoGuardian, oculto.
- Si ya corre, no hace nada.
- «Abrir Google Photos» del menú abre una ventana aparte para ver fotos; si la cierras con la X, la ventana oculta del respaldo sigue. Cualquier otra ventana de Google Photos que aparezca visible (por ejemplo, al abrir su acceso directo) se esconde: Google Photos queda oculto igual que el respaldo. Solo la ventana abierta con «Abrir Google Photos» queda visible.

## Menú (clic derecho en el escudo)

| Opción | Qué hace |
| --- | --- |
| Abrir Google Photos | Abre una ventana aparte de Google Photos para ver fotos. La ventana oculta del respaldo no se toca: si cierras esta con la X, el respaldo sigue y no reinicia la lectura de carpetas. |
| Esconder Google Photos | Esconde la ventana del respaldo ahora mismo, si estaba visible. |
| Pausar vigilancia / Reanudar | Deja de revisar y arrancar sin cerrar PhotoGuardian. |
| Iniciar con Windows | Activa o desactiva el arranque automático. |
| Ajustes… | Abre una ventana sencilla para cambiar los ajustes sin editar archivos. |
| Estado | Dice si Google Photos está corriendo y desde cuándo está abierta su ventana. |
| Prioridad de Google Photos | Dice si los procesos de Chrome de Google Photos están en prioridad baja o normal. |
| Respaldo | Dice qué está haciendo Google Photos: revisando carpetas, subiendo, en espera, falta iniciar sesión, no corre o error. |
| Última revisión / Última subida | Dicen cuándo terminaron la última revisión de carpetas y la última subida. |
| Probar la actualización… | Baja el último instalador y comprueba su SHA-256 contra SUMAS.txt. No lo instala. |
| Historial… | Abre una ventana con los sucesos del respaldo de los últimos 7 días. |
| Probar ahora | Revisa Chrome, app_id, perfil y ventana, y dice en palabras simples qué falla. |
| Buscar actualización… | Busca una versión nueva en GitHub Releases y ofrece descargarla e instalarla. |
| Abrir registro | Abre el archivo de registro. |
| Salir | Cierra PhotoGuardian (Google Photos sigue corriendo y escondido). |

Con doble clic en el escudo también se abre Google Photos.

El escudo además muestra un punto: verde mientras revisa carpetas o sube, rojo si falta iniciar sesión o no pudo abrir Google Photos, gris mientras la vigilancia está pausada.

PhotoGuardian también manda un aviso cuando empieza y termina la revisión de carpetas, cuando empieza y termina la subida, cuando Google Photos pide iniciar sesión otra vez, cuando el respaldo está desactivado o en pausa en Google Photos, cuando falta la carpeta del respaldo, cuando queda poco espacio en la unidad del respaldo, cuando el respaldo no avanza, cuando no se pudo abrir y cuando hay una versión nueva (revisa GitHub una vez al día). En Ajustes puedes apagar los avisos, o solo los de la revisión de carpetas o los de la subida.

## Ajustes

Archivo: `%APPDATA%\PhotoGuardian\ajustes.json`

Se crea solo la primera vez. Puedes cambiarlo en la ventana **Ajustes…** del menú, o editarlo con el Bloc de notas; los cambios se aplican en la siguiente revisión, sin reiniciar.

```json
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
```

- `app_id`: identificador de la app de Google Photos en Chrome (el del acceso directo: `--app-id=...`). Déjalo vacío si quieres detectar solo por título.
- `titulo_ventana`: texto que debe tener el título de la ventana. Puedes poner varios separados por comas.
- `perfil`: perfil de Chrome (por ejemplo `Default` o `Profile 1`).
- `ruta_chrome`: ruta de `chrome.exe`. Si está vacío, se busca solo.
- `intervalo_segundos`: cada cuánto revisa (mínimo 5).
- `espera_arranque_segundos`: cuánto espera a que aparezca la ventana después de arrancarla (mínimo 3).
- `argumentos_chrome`: opciones extra para Chrome al abrir Google Photos. Por defecto `--disable-gpu`, para que la app escondida no use la tarjeta gráfica. Déjalo vacío si quieres la aceleración por hardware de vuelta (se aplica la próxima vez que arranque Google Photos).
- `prioridad_baja`: si es `true` (por defecto), PhotoGuardian baja la prioridad de los procesos de Chrome de Google Photos, para que la PC siga ágil mientras el respaldo revisa las carpetas. Cuando abres Google Photos desde el menú del escudo, sus procesos pasan a prioridad normal mientras la ventana está visible, y vuelven a prioridad baja cuando se esconde. Ponlo en `false` si quieres la prioridad normal siempre.
- `prioridad_inactiva_escaneo`: si es `true` (por defecto), mientras Google Photos revisa las carpetas sus procesos pasan a prioridad «inactiva» (la más baja), para que la PC siga ágil durante la revisión. Al terminar vuelven a «por debajo de lo normal».
- `carpeta_respaldo`: la carpeta del respaldo (por ejemplo `E:\Pictures`). Cada 15 s mira si existe. Avisa si falta la unidad o cambia de letra, y avisa cuando la carpeta vuelve. Déjala vacía para no revisarla.
- `horas_sin_actividad`: si Google Photos está abierto, sin página de inicio de sesión, y no revisa ni sube en estas horas, PhotoGuardian manda un aviso una vez. `0` lo desactiva. Por defecto: 24.
- `avisos`: `true` (por defecto) manda notificaciones. `false` las apaga todas (los sucesos siguen en el registro).
- `avisos_revision`: avisos al empezar y terminar la revisión de carpetas.
- `avisos_subida`: avisos al empezar y terminar la subida.
- `estado.json` (en la misma carpeta) guarda las fechas de la última revisión, de la última subida y del último reinicio seguro, la ventana del respaldo (`hwnd_respaldo`) y las ventanas de ver fotos abiertas (`hwnds_ver`). Así, al reiniciar PhotoGuardian, la ventana de ver fotos sigue visible y el respaldo no la toca.
- `reinicio_seguro`: `true` (por defecto) deja que PhotoGuardian cierre y vuelva a abrir Google Photos cuando su ventana está oculta y el respaldo en espera: una vez al día y una vez antes de avisar de que el respaldo no avanza. Al actualizar PhotoGuardian no se reinicia. Nunca si la ventana está visible, revisando carpetas o subiendo.
- `reinicio_horas`: cada cuántas horas reinicia Google Photos en espera (por defecto 24, mínimo 1).
- `espacio_minimo_gb`: avisa si en la unidad del respaldo quedan menos GB libres que esto o menos del 5 % del total (por defecto 2; `0` lo desactiva).

## Registro

Archivo: `%APPDATA%\PhotoGuardian\registro.log`

Anota con fecha y hora cuándo arrancó Google Photos, cuándo se escondió su ventana, cuándo se pausó la vigilancia y cualquier error. Si pasa de 512 KB, se guarda el anterior como `registro.log.1`.

## Compilar

Necesitas Windows, Python 3.10 o superior y las dependencias:

```bash
pip install -r requirements-build.txt
python compilar.py
```

`compilar.py` dibuja el icono, compila `PhotoGuardian.exe` y `PhotoGuardian Setup.exe` con PyInstaller, llena la carpeta `salida/` con `SUMAS.txt` y actualiza la copia instalada si existe.

## Archivos del proyecto

| Archivo | Qué es |
| --- | --- |
| `photoguardian.py` | La app (bandeja del sistema). |
| `instalador.py` | Instalador y desinstalador con ventana. |
| `compilar.py` | Compila la app y el instalador. |
| `crear_icono.py` | Dibuja el icono. |
| `icono.ico`, `escudo.png` | El escudo. |
| `README.txt` | Guía breve bilingüe que se instala junto a la app. |
| `idioma.py` | Idioma de la interfaz: español o inglés, según Windows. |

## Licencia

MIT. Ver [LICENSE](LICENSE).
