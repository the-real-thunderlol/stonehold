# macOS build

From this folder, run

```bash
./build_mac.sh run
```

This installs build dependencies into a local virtual environment, builds
`mac/SmarterGameNPCs.app`, and opens the game. Use `./build_mac.sh` to build
without opening it. If executable permission was lost when extracting a ZIP,
run `chmod +x build_mac.sh` first.

An internet connection is needed for the first build. The script uses an
installed Python 3.9–3.12 when available. Otherwise it downloads uv and a
local Python 3.12 runtime into `.build-tools`. The build targets the
architecture of the Python interpreter used. The app is ad-hoc signed and
not notarized by Apple.
