#!/usr/bin/env bash
# Builds compile/windows/SmarterGameNPCs/ with the system Python 3.10. Run in Git Bash.
# Needs: python -m pip install pygame==2.6.1 pyinstaller
set -e
cd "$(dirname "$0")"
python -m PyInstaller game.spec --noconfirm --distpath windows --workpath "$(mktemp -d)"
echo "Done: compile/windows/SmarterGameNPCs/SmarterGameNPCs.exe"
