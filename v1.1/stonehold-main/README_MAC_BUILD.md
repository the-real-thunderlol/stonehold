# Stonehold v1.1 macOS build

The game code is copied from v1.0. The build script and spec use Python 3.12 and resolve the source directory correctly. The included app targets Apple Silicon (arm64).

Open mac/SmarterGameNPCs.app to play.

To rebuild on macOS with Python 3.12 installed

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install pygame==2.6.1 pyinstaller==6.22.3
PYTHON="$PWD/.venv/bin/python" bash build_mac.sh
```

The app is ad-hoc signed and has not been notarized by Apple. macOS may ask for approval when opening a downloaded copy.
