@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo   Voronoi Studio - portable package
echo   Developed by Masoud Shahryari Sarhadi
echo ============================================================
echo.
echo   This needs no Inno Setup. It packages the app into one zip
echo   that runs anywhere without installation.
echo.

if not exist "dist\VoronoiStudio\VoronoiStudio.exe" (
    echo   The app has not been packaged yet.
    echo   Run build_windows.bat first, then run this script.
    echo.
    pause
    exit /b 1
)

echo   Compressing, this takes a minute...
powershell -NoProfile -Command "Compress-Archive -Path 'dist\VoronoiStudio\*' -DestinationPath 'VoronoiStudio-1.3.0-Portable.zip' -Force"
if errorlevel 1 goto :fail
if not exist "VoronoiStudio-1.3.0-Portable.zip" goto :fail

echo.
echo   Done: %CD%\VoronoiStudio-1.3.0-Portable.zip
echo.
echo   To use it: extract anywhere, then run VoronoiStudio.exe.
echo   Copy the whole folder, not just the exe.
echo.
pause
exit /b 0

:fail
echo.
echo   Compression failed. You can also just copy the folder
echo   dist\VoronoiStudio\ to wherever you need it.
echo.
pause
exit /b 1
