# -*- mode: python ; coding: utf-8 -*-
# Compilación ligera: visor + estadísticas + exportación. NO incluye el extractor
# de vídeo (torch, rfdetr, opencv...), que pesaría varios GB.
#   pyinstaller packaging/pitch-replay.spec --noconfirm
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH).parent
datas, binaries, hiddenimports = [], [], []
for package in ("skia", "pygame", "kloppy", "imageio_ffmpeg", "openpyxl", "yt_dlp"):
    d, b, h = collect_all(package)
    if package == "kloppy":
        # La wheel de kloppy incluye ~210 MB de tests y datos de ejemplo: fuera.
        d = [x for x in d if not x[1].replace("\\", "/").startswith("kloppy/tests")]
        h = [x for x in h if not x.startswith("kloppy.tests")]
    datas += d
    binaries += b
    hiddenimports += h

analysis = Analysis(
    [str(root / "packaging" / "launcher.py")],
    pathex=[str(root / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + ["pitch_replay.cli", "pitch_replay.gui"],
    excludes=[
        "torch", "torchvision", "rfdetr", "cv2", "sklearn", "scipy", "supervision",
        "tensorflow", "matplotlib", "IPython", "pytest", "ultralytics", "kloppy.tests",
    ],
)
pyz = PYZ(analysis.pure)

# Ventana (sin consola): doble clic.
gui = EXE(
    pyz, analysis.scripts, [], exclude_binaries=True,
    name="PitchReplay", console=False,
)
# Consola: para la línea de comandos y para ver mensajes de error.
cli = EXE(
    pyz, analysis.scripts, [], exclude_binaries=True,
    name="PitchReplay-cli", console=True,
)
COLLECT(
    gui, cli, analysis.binaries, analysis.datas,
    name="PitchReplay",
)
