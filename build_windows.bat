@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo   Voronoi Studio - Windows build
echo   Developed by Masoud Shahryari Sarhadi
echo ============================================================
echo.

REM ---------------------------------------------------------------- python
where python >nul 2>nul
if errorlevel 1 (
    echo [X] Python was not found on PATH.
    echo     Install Python 3.10-3.12 from python.org and tick
    echo     "Add Python to PATH" on the first screen of the installer.
    goto :fail
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set "PYVER=%%v"
echo     Python %PYVER% found.

REM Resolve the Program Files paths once: the ")" inside the variable name
REM can terminate a parenthesised block early on some Windows builds.
set "PF86=%ProgramFiles(x86)%"
set "PF64=%ProgramFiles%"
set "PFW=%ProgramW6432%"
set "LAPP=%LOCALAPPDATA%"

REM ------------------------------------------------- locate Inno Setup now
REM Checked up front so a missing compiler is reported before the long build,
REM not after it. The registry key is the reliable source; the fixed paths are
REM a fallback for portable or unusual installs.
set "ISCC="
for /f "usebackq tokens=2,*" %%a in (`reg query "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1" /v InstallLocation 2^>nul`) do set "INNODIR=%%b"
if not defined INNODIR for /f "usebackq tokens=2,*" %%a in (`reg query "HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1" /v InstallLocation 2^>nul`) do set "INNODIR=%%b"
if not defined INNODIR for /f "usebackq tokens=2,*" %%a in (`reg query "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1" /v InstallLocation 2^>nul`) do set "INNODIR=%%b"
if defined INNODIR (
    if exist "!INNODIR!ISCC.exe" set "ISCC=!INNODIR!ISCC.exe"
    if exist "!INNODIR!\ISCC.exe" set "ISCC=!INNODIR!\ISCC.exe"
)
if not defined ISCC (
    for %%P in (
        "%PF86%\Inno Setup 6\ISCC.exe"
        "%PF64%\Inno Setup 6\ISCC.exe"
        "%PFW%\Inno Setup 6\ISCC.exe"
        "%LAPP%\Programs\Inno Setup 6\ISCC.exe"
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
        "C:\Program Files\Inno Setup 6\ISCC.exe"
    ) do if not defined ISCC if exist %%P set "ISCC=%%~P"
)
if not defined ISCC where iscc >nul 2>nul && for /f "delims=" %%P in ('where iscc') do set "ISCC=%%P"

if defined ISCC (
    echo     Inno Setup found: !ISCC!
) else (
    echo.
    echo   ------------------------------------------------------------
    echo     Inno Setup 6 was NOT found, so no Setup.exe can be built.
    echo     Download it free from https://jrsoftware.org/isdl.php
    echo     install it, then run this script again.
    echo.
    echo     The build will continue and still produce the portable
    echo     version in dist\VoronoiStudio\.
    echo   ------------------------------------------------------------
    echo.
    timeout /t 6 >nul
)

REM ------------------------------------------------------- build environment
if not exist ".venv-build\Scripts\python.exe" (
    echo [1/5] Creating the build environment...
    python -m venv .venv-build || goto :fail
) else (
    echo [1/5] Reusing the existing build environment.
)
call .venv-build\Scripts\activate.bat

echo [2/5] Installing dependencies...
python -m pip install --upgrade pip --quiet || goto :fail
python -m pip install -r requirements.txt --quiet || goto :fail
python -m pip install pyinstaller pillow --quiet || goto :fail

echo [3/5] Rendering the application icon...
python tools\make_icon.py || goto :fail

echo       Checking Persian text shaping...
python -c "from voronoi_studio.core.textutil import diagnose; [print('      ' + l) for l in diagnose()]" || goto :fail

echo [4/5] Packaging the executable, this takes a few minutes...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
pyinstaller packaging\VoronoiStudio.spec --noconfirm || goto :fail

if not exist "dist\VoronoiStudio\VoronoiStudio.exe" (
    echo [X] PyInstaller did not produce the executable. See the messages above.
    goto :fail
)
echo       Verifying the packaged app...
if exist "dist\VoronoiStudio\selftest-report.txt" del "dist\VoronoiStudio\selftest-report.txt"
start /wait "" "dist\VoronoiStudio\VoronoiStudio.exe" --selftest
if exist "dist\VoronoiStudio\selftest-report.txt" (
    type "dist\VoronoiStudio\selftest-report.txt"
) else (
    echo [!] The self-test produced no report. The app may still work,
    echo     but Persian text could render unshaped.
)

REM -------------------------------------------------------------- installer
echo [5/5] Building the installer...

if defined ISCC (
    if not exist "Output" mkdir "Output"
    "!ISCC!" "packaging\installer.iss"
    if errorlevel 1 (
        echo.
        echo [X] Inno Setup reported an error - see its message above.
        echo     The portable build in dist\VoronoiStudio\ is still usable.
        goto :portable
    )
) else (
    echo     Skipped: Inno Setup 6 is not installed, so there is nothing
    echo     to put in an Output folder.
    goto :portable
)

:portable
echo.
echo       Packing the portable version into a single zip...
powershell -NoProfile -Command "Compress-Archive -Path 'dist\VoronoiStudio\*' -DestinationPath 'VoronoiStudio-1.3.0-Portable.zip' -Force" 2>nul
if exist "VoronoiStudio-1.3.0-Portable.zip" (
    echo       Created VoronoiStudio-1.3.0-Portable.zip
)

echo.
echo ============================================================
if exist "Output\VoronoiStudio-Setup-1.3.0.exe" (
    echo   DONE.
    echo   Installer : %CD%\Output\VoronoiStudio-Setup-1.3.0.exe
    echo   Portable  : %CD%\dist\VoronoiStudio\VoronoiStudio.exe
) else (
    echo   Portable build ready:
    echo   %CD%\dist\VoronoiStudio\VoronoiStudio.exe
    echo.
    echo   Shareable : %CD%\VoronoiStudio-1.3.0-Portable.zip
    echo.
    echo   No Setup.exe was produced because Inno Setup 6 is missing.
    echo   Install it from https://jrsoftware.org/isdl.php and run this
    echo   script again, or just use the portable zip above - it needs
    echo   no installation at all.
)
echo ============================================================
echo.
pause
exit /b 0

:fail
echo.
echo [X] The build failed. The last message above explains why.
echo     Send that message and it can be diagnosed.
echo.
pause
exit /b 1
