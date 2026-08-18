#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

# --- Check and install system-level Qt dependencies on Linux ---------------
if [ "$(uname -s)" = "Linux" ]; then
  # Check if libEGL is available; if not, try to install it
  if ! ldconfig -p 2>/dev/null | grep -q "libEGL.so.1"; then
    echo "⚠  libEGL.so.1 not found — PySide6/Qt needs it on Linux."
    echo "   Attempting to install system packages..."
    if command -v apt-get &>/dev/null; then
      echo "   sudo apt-get install -y libegl1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxkbcommon-x11-0"
      sudo apt-get install -y libegl1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxkbcommon-x11-0 2>/dev/null || {
        echo ""
        echo "   Could not install automatically (need sudo)."
        echo "   Please run this command yourself:"
        echo "     sudo apt-get install -y libegl1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxkbcommon-x11-0"
        echo ""
        echo "   Or use the CLI instead (no GUI needed):"
        echo "     python -m voronoi_studio.cli data.xlsx -o chart.png"
        echo ""
        # Don't exit — let the app's own guard() give the final message
      }
    elif command -v dnf &>/dev/null; then
      sudo dnf install -y mesa-libEGL 2>/dev/null || true
    elif command -v pacman &>/dev/null; then
      sudo pacman -S --noconfirm mesa 2>/dev/null || true
    fi
  fi
fi
# ---------------------------------------------------------------------------

if [ ! -d .venv ]; then
  echo "نصب اولیه... این کار فقط یک بار انجام می‌شود."
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install --upgrade pip
  python -m pip install -r requirements.txt
else
  source .venv/bin/activate
fi
python -m voronoi_studio.app
