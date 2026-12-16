
# -*- mode: python ; coding: utf-8 -*-
# Extractor de vídeo: PyTorch + Torchvision + RF-DETR + OpenCV

from pathlib import Path
from PyInstaller.utils.hooks import collect_all, copy_metadata

root = Path(SPECPATH).parent

datas, binaries, hiddenimports = [], [], []

# Recopilar módulos, datos y binarios necesarios
for package in (
    "torchvision",  # IMPORTANTE: añadido
    "skia",
    "pygame",
    "imageio_ffmpeg",
    "openpyxl",
    "yt_dlp",
    "rfdetr",
    "transformers",
    "supervision",
    "sklearn",
    "scipy",
    "cv2",
):
    try:
        d, b, h = collect_all(package)
        datas += d
        binaries += b
        hiddenimports += h
        print(f"OK: recopilado {package}")
    except Exception as exc:
        print(f"AVISO: no se pudo recoger {package}: {exc}")

# Metadatos de dependencias
for dist in (
    "torch",
    "torchvision",
    "transformers",
    "tokenizers",
    "huggingface_hub",
    "safetensors",
    "tqdm",
    "regex",
    "requests",
    "packaging",
    "filelock",
    "numpy",
    "pyyaml",
    "rfdetr",
    "supervision",
):
    try:
        datas += copy_metadata(dist)
    except Exception:
        pass

analysis = Analysis(
    [str(root / "packaging" / "launcher.py")],
    pathex=[str(root / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + [
        "pitch_replay.cli",
        "pitch_replay.extract.pipeline",
    ],
    excludes=[
        "matplotlib",
        "IPython",
        "pytest",
        "tensorboard",
        "ultralytics",
    ],
)

pyz = PYZ(analysis.pure)

cli = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="PitchReplay-Extractor-cli",
    console=True,
)

COLLECT(
    cli,
    analysis.binaries,
    analysis.datas,
    name="PitchReplayExtractor",
)
