"""Pre-flight check for system-level dependencies.

PySide6 on Linux requires several shared libraries (libEGL, libxcb-*, etc.)
that are not installed by pip.  This module detects the missing ones and
prints a helpful message so the user knows exactly what to install before
the GUI can start.

It is deliberately lightweight — it only uses ctypes / subprocess, never
Qt itself — so it can run at the very top of the entry point before any
Qt import that would crash.
"""
from __future__ import annotations

import platform
import subprocess
import sys


def _is_linux() -> bool:
    return platform.system() == "Linux"


def _check_shared_lib(lib: str) -> bool:
    """Return True if *lib* can be loaded by the dynamic linker."""
    if not _is_linux():
        return True
    try:
        import ctypes
        ctypes.CDLL(lib)
        return True
    except OSError:
        return False


def _apt_package_for(lib: str) -> str:
    """Best-guess Debian/Ubuntu package for a given .so name."""
    mapping = {
        "libEGL.so.1": "libegl1",
        "libxcb-cursor.so.0": "libxcb-cursor0",
        "libxcb-icccm.so.4": "libxcb-icccm4",
        "libxcb-util.so.1": "libxcb-util1",
        "libxcb-image.so.0": "libxcb-image0",
        "libxcb-keysyms.so.1": "libxcb-keysyms1",
        "libxcb-render-util.so.0": "libxcb-render-util0",
        "libxcb-xkb.so.1": "libxcb-xkb1",
        "libxkbcommon-x11.so.0": "libxkbcommon-x11-0",
        "libxkbcommon.so.0": "libxkbcommon0",
    }
    return mapping.get(lib, "")


# Libraries that PySide6 QtGui + QtWidgets need on Linux
REQUIRED_LIBS = [
    "libEGL.so.1",
]

# Libraries that the XCB platform plugin needs (only under X11)
XCB_LIBS = [
    "libxcb-cursor.so.0",
    "libxcb-icccm.so.4",
    "libxcb-image.so.0",
    "libxcb-keysyms.so.1",
    "libxkbcommon-x11.so.0",
]


def check(fail_fast: bool = False, check_xcb: bool = False) -> list[str]:
    """Return a list of missing shared libraries.

    If *fail_fast* is True, stop after the first missing lib.
    If *check_xcb* is True, also check the XCB plugins (needed under X11).
    """
    if not _is_linux():
        return []

    libs = list(REQUIRED_LIBS)
    if check_xcb:
        libs += XCB_LIBS

    missing = []
    for lib in libs:
        if not _check_shared_lib(lib):
            missing.append(lib)
            if fail_fast:
                break
    return missing


def report(missing: list[str] | None = None) -> str:
    """Human-readable report.  If *missing* is None, runs check() first."""
    if missing is None:
        missing = check()
    if not missing:
        return "All system dependencies are satisfied."

    lines = [
        "Missing system libraries (required by PySide6/Qt on Linux):",
    ]
    pkgs = []
    for lib in missing:
        pkg = _apt_package_for(lib)
        pkgs.append(pkg)
        lines.append(f"  • {lib}  →  install: sudo apt-get install {pkg}")

    lines.append("")
    lines.append("Fix (Debian/Ubuntu):")
    lines.append(f"  sudo apt-get install {' '.join(p for p in pkgs if p)}")
    lines.append("")
    lines.append("Fix (Fedora/RHEL):")
    lines.append("  sudo dnf install mesa-libEGL")
    lines.append("")
    lines.append("Fix (Arch):")
    lines.append("  sudo pacman -S mesa")

    return "\n".join(lines)


def try_install(missing: list[str] | None = None) -> bool:
    """Attempt to install missing libraries via apt (needs sudo).

    Returns True if all installs succeeded, False otherwise.
    """
    if not _is_linux():
        return True

    if missing is None:
        missing = check()

    if not missing:
        return True

    pkgs = [_apt_package_for(lib) for lib in missing]
    pkgs = [p for p in pkgs if p]

    if not pkgs:
        return False

    cmd = ["sudo", "apt-get", "install", "-y"] + pkgs
    print(f"Running: {' '.join(cmd)}")
    try:
        result = subprocess.run(cmd, check=True)
        return result.returncode == 0
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def guard() -> None:
    """Run the check and exit with a clear message if libraries are missing.

    Call this at the very top of the GUI entry point, before any Qt import.
    """
    missing = check()
    if missing:
        print(report(missing), file=sys.stderr)
        print("", file=sys.stderr)
        print("The GUI cannot start without these libraries.", file=sys.stderr)
        print("Either install them (see above) or use the CLI:", file=sys.stderr)
        print("  python -m voronoi_studio.cli data.xlsx -o chart.png", file=sys.stderr)
        sys.exit(1)
