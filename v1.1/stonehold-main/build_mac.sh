#!/usr/bin/env bash
# Build the macOS app with Python 3.12 and PyInstaller.
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3.12}"
"$PYTHON" -m PyInstaller game.spec --noconfirm --distpath mac --workpath "$(mktemp -d)"
echo "Done: mac/SmarterGameNPCs.app"
