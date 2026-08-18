"""Where the bundled assets live.

Running from source, they sit next to the package. Inside a PyInstaller bundle they are
unpacked beside the frozen modules, which `sys._MEIPASS` points at. Everything that needs
a file on disk goes through here so both cases behave the same.
"""
from __future__ import annotations

import os
import sys


def base_dir() -> str:
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass and os.path.isdir(os.path.join(meipass, "assets")):
            return meipass
        return os.path.dirname(os.path.abspath(sys.executable))
    # .../voronoi_studio/core/resources.py -> project root
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def asset_dir() -> str:
    return os.path.join(base_dir(), "assets")


def font_dir() -> str:
    return os.path.join(asset_dir(), "fonts")


def sample_dir() -> str:
    return os.path.join(base_dir(), "samples")


def icon_path() -> str:
    return os.path.join(asset_dir(), "icon.ico")
