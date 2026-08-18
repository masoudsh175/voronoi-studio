@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"

set "LOG=%CD%\build-environment-report.txt"
if exist "%LOG%" del "%LOG%"

call :both "Voronoi Studio - build environment report"
call :both "Generated: %DATE% %TIME%"
call :both "Folder: %CD%"
call :both "------------------------------------------------------------"
call :both ""

REM ------------------------------------------------------------ Python ----
where python >nul 2>nul
if errorlevel 1 (
    call :both "Python          : NOT FOUND on PATH"
    call :both "                  Fix: reinstall from python.org and tick"
    call :both "                  'Add Python to PATH' on the first screen."
) else (
    for /f "tokens=*" %%v in ('python --version 2^>^&1') do call :both "Python          : %%v"
    for /f "tokens=*" %%p in ('where python') do call :both "                  %%p"
)
call :both ""

REM Resolve the Program Files paths once: the ")" inside the variable name
REM can terminate a parenthesised block early on some Windows builds.
set "PF86=%ProgramFiles(x86)%"
set "PF64=%ProgramFiles%"
set "PFW=%ProgramW6432%"
set "LAPP=%LOCALAPPDATA%"

REM -------------------------------------------------------- Inno Setup ----
set "ISCC="
set "INNODIR="
for %%K in (
    "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1"
    "HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1"
    "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1"
    "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 5_is1"
) do (
    if not defined INNODIR for /f "usebackq tokens=2,*" %%a in (`reg query %%K /v InstallLocation 2^>nul`) do set "INNODIR=%%b"
)
if defined INNODIR (
    call :both "Registry entry  : !INNODIR!"
    if exist "!INNODIR!ISCC.exe" set "ISCC=!INNODIR!ISCC.exe"
    if exist "!INNODIR!\ISCC.exe" set "ISCC=!INNODIR!\ISCC.exe"
) else (
    call :both "Registry entry  : none found"
)

for %%P in (
    "%PF86%\Inno Setup 6\ISCC.exe"
    "%PF64%\Inno Setup 6\ISCC.exe"
    "%PFW%\Inno Setup 6\ISCC.exe"
    "%LAPP%\Programs\Inno Setup 6\ISCC.exe"
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    "C:\Program Files\Inno Setup 6\ISCC.exe"
) do (
    if exist %%P (
        call :both "Found on disk   : %%~P"
        if not defined ISCC set "ISCC=%%~P"
    )
)
where iscc >nul 2>nul && (
    for /f "delims=" %%P in ('where iscc') do (
        call :both "Found on PATH   : %%P"
        if not defined ISCC set "ISCC=%%P"
    )
)

if defined ISCC (
    call :both "Inno Setup      : OK  -> !ISCC!"
    for /f "tokens=*" %%v in ('"!ISCC!" /? 2^>^&1 ^| findstr /i "Inno Setup"') do call :both "                  %%v"
) else (
    call :both "Inno Setup      : NOT FOUND"
    call :both "                  This is why no Setup.exe appears and the"
    call :both "                  Output folder stays empty."
    call :both "                  Download: https://jrsoftware.org/isdl.php"
    call :both "                  Install the normal 'Inno Setup 6' package,"
    call :both "                  not the unicode-only or portable variant."
)
call :both ""

REM --------------------------------------------------------- build state --
if exist "dist\VoronoiStudio\VoronoiStudio.exe" (
    call :both "Packaged app    : present (dist\VoronoiStudio\VoronoiStudio.exe)"
) else (
    call :both "Packaged app    : not built yet"
)
if exist "Output" (
    dir /b "Output" 2>nul | findstr . >nul && (
        call :both "Output folder   : has files"
    ) || (
        call :both "Output folder   : exists but EMPTY - Inno Setup never ran"
    )
) else (
    call :both "Output folder   : does not exist"
)
if exist "packaging\installer.iss" (
    call :both "Installer script: found"
) else (
    call :both "Installer script: MISSING - the zip was not extracted fully"
)
call :both ""

for /f "tokens=3" %%s in ('dir /-c "%CD%" ^| findstr /i "bytes free"') do call :both "Free disk space : %%s bytes"
call :both ""
call :both "------------------------------------------------------------"
call :both "Report saved to: %LOG%"

echo.
echo Send build-environment-report.txt if you need help.
echo.
pause
exit /b 0

:both
echo %~1
echo %~1>>"%LOG%"
exit /b 0
