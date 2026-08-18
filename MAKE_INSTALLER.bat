@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo   Voronoi Studio - one-click Windows installer build
echo   Developed by Masoud Shahryari Sarhadi
echo.
echo   This downloads Inno Setup automatically if it is missing, then builds
echo   Output\VoronoiStudio-Setup-1.3.0.exe
echo.
pause
call build_windows.bat
