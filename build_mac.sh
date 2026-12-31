#!/usr/bin/env bash
# Builds compile/mac/SmarterGameNPCs.app with the system Python 3.10. Run on a Mac.
# Needs: python3.10 -m pip install pygame==2.6.1 pyinstaller
set -e
cd "$(dirname "$0")"
python3.10 -m PyInstaller game.spec --noconfirm --distpath mac --workpath "$(mktemp -d)"
echo "Done: compile/mac/SmarterGameNPCs.app"
