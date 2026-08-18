# Building the Windows installer

The installer must be built **on a Windows machine** — PyInstaller cannot cross-compile
from Linux or macOS. Everything needed is in this folder.

## Prerequisites

1. **Python 3.10 – 3.12** for Windows from <https://www.python.org/downloads/windows/>.
   Tick **Add Python to PATH** during installation.
2. **Inno Setup 6** from <https://jrsoftware.org/isdl.php> — only needed for the
   `Setup.exe`. Skip it if a portable folder is enough.

## One command

Double-click **`build_windows.bat`**, or run it from a terminal:

```bat
build_windows.bat
```

It will:

1. create a build virtual environment in `.venv-build`;
2. install the runtime requirements plus PyInstaller;
3. regenerate `assets\icon.ico`;
4. run PyInstaller against `packaging\VoronoiStudio.spec`;
5. call Inno Setup if it is installed.

## What you get

| Path | What it is |
|---|---|
| `dist\VoronoiStudio\VoronoiStudio.exe` | Portable build — copy the whole folder anywhere and run it |
| `Output\VoronoiStudio-Setup-1.3.0.exe` | Installer with Start Menu entry, optional desktop icon and an uninstaller |

The build takes roughly 3–6 minutes and needs about 1.5 GB of free disk space.
The finished folder is around 300–400 MB; the installer compresses to roughly 120–150 MB.

## Diagnosing in ten seconds

Run **`CHECK_BUILD_ENVIRONMENT.bat`**. It reports Python, every place Inno Setup could
be, whether the app has been packaged, and whether `Output` is empty — then saves it
all to `build-environment-report.txt`.

## Don't want to install Inno Setup?

Run **`MAKE_PORTABLE.bat`** after the build. Using only PowerShell, which ships with
Windows, it produces `VoronoiStudio-1.3.0-Portable.zip`: extract anywhere and run
`VoronoiStudio.exe`. No installation, no admin rights, no third-party tools. The build
script now also creates this zip automatically whenever the installer step is skipped.

## If no `Output` folder appears

That means the Inno Setup step did not run. The build script now looks for `ISCC.exe`
in the registry first and then in five common paths, and it reports what it found
**before** the long build starts. Read the third line of its output:

* `Inno Setup found: ...` — the installer will be produced.
* `Inno Setup 6 was NOT found` — install it from <https://jrsoftware.org/isdl.php>
  and run the script again. Everything else still builds; only the `Setup.exe` is
  skipped.

If Inno Setup is installed somewhere unusual, open `packaging\installer.iss` in the
Inno Setup IDE and press F9 — it writes to the `Output` folder either way.

Older Inno Setup releases (6.0–6.2) reject the newer `x64compatible` architecture
keyword, so the script uses plain `x64`, which every 6.x version accepts.

## Checking Persian text in the build

The packaged app has a diagnostic switch:

```bat
dist\VoronoiStudio\VoronoiStudio.exe --selftest
```

It writes `selftest-report.txt` next to the executable (a windowed build has no
console to print to). `Joined correctly: yes` means Persian will render properly.
The build script runs this automatically and prints the report.

## Notes

- The app is not code-signed, so SmartScreen shows *"Windows protected your PC"* the first
  time. Choose **More info → Run anyway**. To remove the warning permanently you need a
  code-signing certificate; if you have one, sign both
  `dist\VoronoiStudio\VoronoiStudio.exe` and the generated setup file with `signtool`.
- The installer writes to `%LOCALAPPDATA%\Programs\VoronoiStudio` and therefore does not
  need administrator rights.
- To change the version number, edit `MyAppVersion` at the top of
  `packaging\installer.iss`.

## Building only the portable folder

```bat
python -m venv .venv-build
.venv-build\Scripts\activate
pip install -r requirements.txt pyinstaller
python tools\make_icon.py
pyinstaller packaging\VoronoiStudio.spec --noconfirm
```
