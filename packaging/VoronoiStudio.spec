# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Voronoi Studio.

Build from the project root:
    pyinstaller packaging/VoronoiStudio.spec --noconfirm

Produces dist/VoronoiStudio/VoronoiStudio.exe together with its support files.
The one-folder layout is deliberate: it starts noticeably faster than one-file and
keeps the bundled font and samples visible to the user.
"""
import os
import sys

from PyInstaller.utils.hooks import (collect_all, collect_data_files,
                                     collect_submodules)

BASE = os.path.abspath(os.getcwd())

datas = [
    (os.path.join(BASE, "assets"), "assets"),
    (os.path.join(BASE, "samples"), "samples"),
    (os.path.join(BASE, "README_fa.md"), "."),
    (os.path.join(BASE, "README.md"), "."),
]
datas += collect_data_files("matplotlib", subdir="mpl-data")

# Text shaping is easy to lose in a frozen build: these packages carry data files
# and a compiled extension, so collect them whole rather than by module name.
binaries = []
for package in ("arabic_reshaper", "bidi"):
    try:
        pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    except Exception:
        continue
    datas += pkg_datas
    binaries += pkg_binaries

hiddenimports = [
    "shapely", "shapely.geometry", "shapely.ops",
    "openpyxl", "openpyxl.cell._writer",
    "pandas", "arabic_reshaper", "bidi", "bidi.algorithm",
    "matplotlib.backends.backend_qtagg",
    "matplotlib.backends.backend_svg",
    "matplotlib.backends.backend_pdf",
    "matplotlib.backends.backend_agg",
]
hiddenimports += collect_submodules("voronoi_studio")
hiddenimports += collect_submodules("voronoi_studio.core.charts")
for package in ("arabic_reshaper", "bidi"):
    try:
        hiddenimports += collect_all(package)[2]
    except Exception:
        pass

# Qt modules the app never touches; dropping them saves roughly 150 MB.
excludes = [
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
    "PySide6.QtQuick", "PySide6.QtQuick3D", "PySide6.QtQml", "PySide6.Qt3DCore",
    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtCharts",
    "PySide6.QtDataVisualization", "PySide6.QtNetworkAuth", "PySide6.QtPdf",
    "PySide6.QtBluetooth", "PySide6.QtPositioning", "PySide6.QtSensors",
    "PySide6.QtSerialPort", "PySide6.QtTest", "PySide6.QtSql", "PySide6.QtDesigner",
    "tkinter", "PyQt5", "PyQt6", "IPython", "jupyter", "notebook", "pytest",
    "scipy", "sqlalchemy",
]

a = Analysis(
    [os.path.join(BASE, "packaging", "entry.py")],
    pathex=[BASE],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

pyz = PYZ(a.pure)

icon_path = os.path.join(BASE, "assets", "icon.ico")

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VoronoiStudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,                     # no console window on Windows
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_path if os.path.exists(icon_path) else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="VoronoiStudio",
)
