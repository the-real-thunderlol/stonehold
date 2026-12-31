# PyInstaller spec for Windows and Mac. Builds a folder, not a single executable.
# Run it through build_windows.sh or build_mac.sh.
import sys
from pathlib import Path

if not (3, 9) <= sys.version_info[:2] <= (3, 12):
    raise SystemExit("Python 3.9–3.12 is required")

NAME = "SmarterGameNPCs"
SOURCE = Path(SPECPATH)

# The game needs only pygame and the standard library. matplotlib is used by analysis.py
# to draw the report plots, never while playing, and numpy is an optional extra of pygame.
# The rest are networking and encryption parts of the standard library.
UNUSED = ["matplotlib", "numpy", "PIL", "tkinter",
          "ssl", "_ssl", "_hashlib", "asyncio", "multiprocessing"]

analysis = Analysis(
    [str(SOURCE / "main.py")],
    pathex=[str(SOURCE)],
    excludes=UNUSED,
)
executable = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name=NAME,
    console=False,
)
folder = COLLECT(executable, analysis.binaries, analysis.datas, name=NAME)

if sys.platform == "darwin":
    BUNDLE(folder, name=f"{NAME}.app", bundle_identifier="game.smarternpcs")
