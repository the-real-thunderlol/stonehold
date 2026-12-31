#!/usr/bin/env bash
# Build Stonehold for this Mac. Use ./build_mac.sh run to build and launch.
set -euo pipefail
cd "$(dirname "$0")"

ACTION="${1:-build}"
case "$ACTION" in
  build|run) ;;
  *) echo "Usage: ./build_mac.sh [build|run]" >&2; exit 2 ;;
esac
if [ "$(uname -s)" != "Darwin" ]; then
  echo "This script builds a macOS app and must run on a Mac." >&2
  exit 1
fi

DOWNLOAD=""
BUILD_DIR=""
cleanup() {
  if [ -n "$BUILD_DIR" ]; then rm -rf "$BUILD_DIR"; fi
  if [ -n "$DOWNLOAD" ]; then rm -rf "$DOWNLOAD"; fi
}
trap cleanup EXIT

TOOLS="$PWD/.build-tools"
VENV="$PWD/.venv-build"
mkdir -p "$TOOLS" mac
export PYINSTALLER_CONFIG_DIR="$TOOLS/pyinstaller-cache"

# Prefer an installed compatible Python. The game build supports 3.9–3.12.
PY=""
for candidate in "${PYTHON:-}" python3.12 python3.11 python3.10 python3.9 python3; do
  if [ -n "$candidate" ] && command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(not ((3, 9) <= sys.version_info[:2] <= (3, 12)))' >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ]; then
  echo "No compatible Python found. Downloading a local Python runtime via uv..."
  case "$(uname -m)" in
    arm64) ARCH=aarch64 ;;
    x86_64) ARCH=x86_64 ;;
    *) echo "Unsupported Mac architecture." >&2; exit 1 ;;
  esac
  UV_VERSION=0.8.22
  UV_NAME="uv-${ARCH}-apple-darwin"
  UV_URL="https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/${UV_NAME}.tar.gz"
  if [ ! -x "$TOOLS/uv" ]; then
    DOWNLOAD=$(mktemp -d)
    curl -fL --retry 3 "$UV_URL" -o "$DOWNLOAD/uv.tar.gz"
    curl -fL --retry 3 "$UV_URL.sha256" -o "$DOWNLOAD/checksum"
    EXPECTED=$(awk 'NR==1 {print $1}' "$DOWNLOAD/checksum")
    ACTUAL=$(shasum -a 256 "$DOWNLOAD/uv.tar.gz" | awk '{print $1}')
    if [ "$EXPECTED" != "$ACTUAL" ]; then
      echo "uv download checksum mismatch." >&2; exit 1
    fi
    tar -xzf "$DOWNLOAD/uv.tar.gz" -C "$DOWNLOAD"
    cp "$DOWNLOAD/$UV_NAME/uv" "$TOOLS/uv"
    chmod +x "$TOOLS/uv"
  fi
  export UV_PYTHON_INSTALL_DIR="$TOOLS/python"
  export UV_CACHE_DIR="$TOOLS/uv-cache"
  "$TOOLS/uv" python install 3.12
  PY=$("$TOOLS/uv" python find --managed-python 3.12)
fi

if [ ! -x "$VENV/bin/python" ]; then
  echo "Creating isolated build environment..."
  "$PY" -m venv "$VENV"
fi
echo "Installing build dependencies..."
"$VENV/bin/python" -m pip install --disable-pip-version-check pygame==2.6.1 pyinstaller==6.22.3

BUILD_DIR=$(mktemp -d "${TMPDIR:-/tmp}/stonehold-build.XXXXXX")
echo "Building macOS app..."
"$VENV/bin/python" -m PyInstaller game.spec --noconfirm --distpath "$PWD/mac" --workpath "$BUILD_DIR"
APP="$PWD/mac/SmarterGameNPCs.app"
if [ ! -d "$APP" ]; then
  echo "Build did not produce $APP" >&2; exit 1
fi
echo "Built: $APP"
if [ "$ACTION" = run ]; then
  open "$APP"
fi
