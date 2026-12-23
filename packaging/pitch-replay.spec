

# -*- mode: python ; coding: utf-8 -*-

# PitchReplay - Aplicación principal
# Aplicación ligera, sin PyTorch ni RF-DETR.

from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules

root = Path(SPECPATH).parent

datas = []
binaries = []
hiddenimports = []

# Módulos internos necesarios para calibración y localización.
hiddenimports += collect_submodules("pitch_replay.extract")

# Dependencias de la aplicación principal.
packages = [
    "pygame",
    "skia",
    "imageio_ffmpeg",
    "openpyxl",
    "yt_dlp",
    "cv2",
    "numpy",
]

for package in packages:
    try:
        d, b, h = collect_all(package)
        datas += d
        binaries += b
        hiddenimports += h
        print(f"OK: recopilado {package}")
    except Exception as exc:
        print(f"AVISO: no se pudo recopilar {package}: {exc}")

analysis = Analysis(
    [str(root / "packaging" / "launcher.py")],
    pathex=[str(root / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + [
        "pitch_replay.app",
        "pitch_replay.cli",
        "pitch_replay.extract",
        "pitch_replay.extract.calibrate_ui",
    ],
    excludes=[
        "matplotlib",
        "IPython",
        "pytest",
        "tensorboard",
        "torch",
        "torchvision",
        "rfdetr",
        "ultralytics",
    ],
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="PitchReplay",
    console=False,
)

COLLECT(
    exe,
    analysis.binaries,
    analysis.datas,
    name="PitchReplay",
)
