# PhotoGuardian

![PhotoGuardian shield](escudo.png)

*[Leer en español](README.es.md)*

Keeps the official Google Photos app for Windows **running and hidden**, so its folder backup never stops.

Google Photos for Windows can be installed as an app from Chrome. Its automatic folder backup only works while the app is open. PhotoGuardian checks every 60 seconds: if the app was closed, it opens it again and hides its window. No window pops up and no extra taskbar button appears — just a blue shield next to the clock.

- **It does not upload photos.** It only opens and hides the official Google Photos app.
- **It does not touch your files.** It never reads or copies your photos.
- **It does not ask for accounts or passwords.** It uses the session you already have in Chrome.
- **No administrator needed.** It installs per user.
- **Never two copies.** If Google Photos is already running, it does nothing.

> The app and installer interface follow the Windows display language: Spanish or English. Any other language uses English. To force one, set the environment variable `PHOTOGUARDIAN_IDIOMA=es` or `en`.

## Screenshots

| Installer | Tray menu (right-click the shield) |
| --- | --- |
| ![PhotoGuardian Setup window](docs/installer-en.png) | ![PhotoGuardian tray menu](docs/menu-en.png) |

Spanish screenshots are in [README.es.md](README.es.md#capturas).

## Install

1. Download [PhotoGuardian-Setup.exe](https://github.com/Yok333/PhotoGuardian/releases/latest/download/PhotoGuardian-Setup.exe) and run it.
2. Click **Install**. You can tick "Create Desktop shortcut" and "Start with Windows".
3. Click **Open PhotoGuardian**. A blue shield appears next to the clock.

PhotoGuardian needs the Google Photos app installed from Chrome. If you don't have it, open Google Photos in Chrome and choose "Install page as app" ("Instalar página como aplicación").

> The file is not code-signed, so Windows SmartScreen may ask for confirmation: click "More info" and then "Run anyway". You can check the file against [SUMAS.txt](SUMAS.txt) (`certutil -hashfile "PhotoGuardian-Setup.exe" SHA256`).

To remove it: Windows Settings > Apps > PhotoGuardian > Uninstall. You can also run `Uninstall PhotoGuardian.exe` in `%LOCALAPPDATA%\Programs\PhotoGuardian`.

## How it works

- Every 60 seconds it checks whether the Google Photos window exists.
- It finds the window by title, or by the Chrome process started with the app's app-id.
- It warns you when Google Photos asks to sign in. It looks at the window title and, with Windows Accessibility, at the page text (also while the window is hidden). For that it adds `--force-renderer-accessibility` to Chrome when it starts Google Photos.
- It checks every 15 s that the backup folder (`E:\Pictures` by default) exists. If the drive is missing or its letter changed, it warns you, and warns again when the folder is back.
- It remembers when the last folder check and the last upload ended. The menu and the tooltip show those dates.
- If Google Photos is open, not asking to sign in, and neither checks folders nor uploads for 24 h, it sends one notice that the backup is not moving.
- When it downloads an update, it compares its SHA-256 sum with `SUMAS.txt` from the release before installing. If they do not match, it does not install and tells you.
- It reads the page text (Windows Accessibility) to detect when Google Photos has backup turned off or paused, and it warns you. The sign-in texts cover more languages: Spanish, English, Portuguese, French, German, Italian, Dutch, Polish and Russian.
- It warns you when the backup drive has low free space (less than 2 GB or 5% by default) and when space is back.
- While Google Photos is hidden and idle, it restarts it once a day and once if the backup has not moved for hours. This frees memory and applies Chrome options. Updating PhotoGuardian does not restart it: backup keeps running without cuts.
- "Test now" shows whether the page reading works and a short sample of the text it reads. "Test the update" downloads and checks the update but does not install it. "History" shows the backup events of the last 7 days.
- If it is not running, it starts it with Chrome hidden: no taskbar button and it is not seen at PC startup (it hides the window every 10 ms from the moment it exists and for 2 s more). If another Google Photos window shows up, it hides it within 0.25 s.
- If Chrome left a Google Photos shortcut in the Windows Startup folder (it opens a visible window at Windows login), PhotoGuardian moves it out of Startup to its own folder. A renamed file left in Startup makes Windows show a "Pick an application" dialog. Only PhotoGuardian opens Google Photos, hidden.
- If it is already running, it does nothing.
- "Open Google Photos" in the shield menu opens a separate viewing window; closing it with X does not stop the hidden backup window. Any other Google Photos window that shows up visible (for example, when you open its own shortcut) is hidden: Google Photos stays hidden like the backup. Only the window opened with "Open Google Photos" stays visible.

## Menu (right-click the shield)

| Item | What it does |
| --- | --- |
| Open Google Photos | Opens a separate Google Photos window for viewing. The hidden backup window is not touched: closing this window with X does not stop the backup or restart the folder check. |
| Hide Google Photos | Hides the backup window right away, if it was visible. |
| Pause monitoring / Resume monitoring | Stops checking and launching without closing PhotoGuardian. |
| Start with Windows | Turns automatic startup on or off. |
| Settings… | Opens a simple window to change the settings without editing files. |
| Status | Shows whether Google Photos is running and since when its window has been open. |
| Google Photos priority | Shows whether the Google Photos Chrome processes are at low priority or normal. |
| Backup | Shows what Google Photos is doing: checking folders, uploading, idle, sign-in needed, not running, or error. |
| Last folder check / Last upload | Show when the last check of folders and the last upload ended. |
| Test the update… | Downloads the latest installer and checks its SHA-256 against SUMAS.txt. It does not install it. |
| History… | Shows a window with the backup events of the last 7 days. |
| Test now | Checks Chrome, app_id, profile and window, and says in plain words what is wrong. |
| Check for updates… | Looks for a new version on GitHub Releases and offers to download and install it. |
| Open log | Opens the log file. |
| Quit | Closes PhotoGuardian (Google Photos stays running and hidden). |

Double-clicking the shield also opens Google Photos.

The shield also shows a dot: green while it checks folders or uploads, red if sign-in is needed or Google Photos could not be opened, grey while monitoring is paused.

PhotoGuardian also sends a notification when the folder check starts and ends, when the upload starts and ends, when Google Photos asks to sign in again, when backup is paused or off in Google Photos, when the backup folder is missing, when the backup drive has low free space, when the backup is not moving, when it cannot be opened, and when a new version is available (it checks GitHub once a day). In Settings you can turn notifications off, or turn off only the folder check or upload ones.

## Settings

File: `%APPDATA%\PhotoGuardian\ajustes.json`

It is created the first time. You can change it in the **Settings…** window of the menu, or edit it with Notepad; changes apply on the next check, no restart needed.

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

- `app_id`: Google Photos app identifier in Chrome (from the shortcut's `--app-id=...`). Leave it empty to detect by title only.
- `titulo_ventana`: text the window title must contain. You can list several, separated by commas.
- `perfil`: Chrome profile (for example `Default` or `Profile 1`).
- `ruta_chrome`: path to `chrome.exe`. If empty, it is found automatically.
- `intervalo_segundos`: how often it checks (minimum 5).
- `espera_arranque_segundos`: how long it waits for the window after launching (minimum 3).
- `argumentos_chrome`: extra flags for Chrome when it opens Google Photos. By default `--disable-gpu`, so the hidden app does not use the graphics card. Empty it if you want hardware acceleration back (it takes effect the next time Google Photos starts).
- `prioridad_baja`: when `true` (default), PhotoGuardian lowers the priority of the Google Photos Chrome processes, so the PC stays responsive while the backup scans the folders. When you open Google Photos from the shield menu, its processes go back to normal priority while the window is visible, and return to low priority when it is hidden. Set it to `false` to keep normal priority always.
- `prioridad_inactiva_escaneo`: when `true` (default), while Google Photos is checking the folders its processes go down to «Idle» priority (the lowest), so the PC stays agile during the check. Back to below normal when the check ends.
- `carpeta_respaldo`: the backup folder (for example `E:\Pictures`). Every 15 s it checks that it exists. It warns if the drive is missing or its letter changed, and warns again when the folder is back. Leave it empty to skip this check.
- `horas_sin_actividad`: if Google Photos is open, not asking to sign in, and it neither checks folders nor uploads for this many hours, PhotoGuardian sends one notice. `0` turns it off. Default: 24.
- `avisos`: `true` (default) sends notifications. `false` turns all of them off (events still go to the log).
- `avisos_revision`: notifications when the folder check starts and ends.
- `avisos_subida`: notifications when uploading starts and ends.
- `estado.json` (in the same folder) keeps the dates of the last folder check, the last upload and the last safe restart, the backup window (`hwnd_respaldo`) and the open viewing windows (`hwnds_ver`). So, when PhotoGuardian restarts, the viewing window stays visible and the backup does not touch it.
- `reinicio_seguro`: `true` (default) lets PhotoGuardian close and reopen Google Photos when its window is hidden and the backup is idle: once a day, and once before warning that the backup is not moving. Updating PhotoGuardian does not restart it. Never when the window is visible, checking folders or uploading.
- `reinicio_horas`: how often it restarts Google Photos while idle (default 24, minimum 1).
- `espacio_minimo_gb`: warns when the backup drive has less free space than this or less than 5% of its total (default 2; `0` turns it off).

## Log

File: `%APPDATA%\PhotoGuardian\registro.log`

It records with date and time when Google Photos started, when its window was hidden, when monitoring was paused, and any error. Above 512 KB, the previous file is kept as `registro.log.1`.

## Build

You need Windows, Python 3.10 or newer, and the dependencies:

```bash
pip install -r requirements-build.txt
python compilar.py
```

`compilar.py` draws the icon, builds `PhotoGuardian.exe` and `PhotoGuardian Setup.exe` with PyInstaller, fills `salida/` with `SUMAS.txt`, and updates the installed copy if it exists.

## Project files

| File | What it is |
| --- | --- |
| `photoguardian.py` | The app (system tray). |
| `instalador.py` | Installer and uninstaller with a window. |
| `compilar.py` | Builds the app and the installer. |
| `crear_icono.py` | Draws the icon. |
| `icono.ico`, `escudo.png` | The shield. |
| `README.txt` | Short bilingual guide installed next to the app. |
| `idioma.py` | Interface language: Spanish or English, from Windows. |
| `README.es.md` | Spanish README. |

## License

MIT. See [LICENSE](LICENSE).
