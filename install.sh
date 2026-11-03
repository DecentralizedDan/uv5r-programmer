#!/bin/sh
# Adds a "UV-5R Programmer" icon to the app menu and Desktop (Linux).
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
chmod +x "$DIR/program_radios.py" "$DIR/make_guides.py"

if ! "$DIR/program_radios.py" --help >/dev/null 2>&1; then
  echo "CHIRP isn't installed yet. See README.md, section Install." >&2
  exit 1
fi

ENTRY="[Desktop Entry]
Type=Application
Name=UV-5R Programmer
Comment=Program Baofeng UV-5R radios with one click
Exec=$DIR/program_radios.py
Path=$DIR
Icon=network-wireless
Terminal=false
Categories=Utility;HamRadio;"

mkdir -p "$HOME/.local/share/applications"
printf '%s\n' "$ENTRY" > "$HOME/.local/share/applications/uv5r-programmer.desktop"
if [ -d "$HOME/Desktop" ]; then
  printf '%s\n' "$ENTRY" > "$HOME/Desktop/uv5r-programmer.desktop"
  chmod +x "$HOME/Desktop/uv5r-programmer.desktop"
  gio set "$HOME/Desktop/uv5r-programmer.desktop" metadata::trusted true 2>/dev/null || true
fi

if ! id -nG | grep -qw dialout; then
  echo "Note: add yourself to the dialout group so you can use the cable:"
  echo "  sudo usermod -aG dialout \$USER   (then log out and back in)"
fi
echo "Installed. Look for 'UV-5R Programmer' in your app menu or on the Desktop."
