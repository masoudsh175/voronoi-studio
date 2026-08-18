@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv" (
    echo نصب اولیه... این کار فقط یک بار انجام می‌شود.
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)

REM --- Check that PySide6 is importable ---
python -c "from PySide6.QtWidgets import QApplication" 2>nul
if errorlevel 1 (
    echo.
    echo ERROR: PySide6/Qt could not be loaded.
    echo This usually means the venv is broken. Try deleting .venv and running again.
    echo.
    pause
    exit /b 1
)

python -m voronoi_studio.app
if errorlevel 1 pause
