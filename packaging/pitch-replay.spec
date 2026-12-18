
# -*- mode: python ; coding: utf-8 -*-

# PitchReplay Extractor
# PyTorch + Torchvision + RF-DETR + OpenCV

from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata

root = Path(SPECPATH).parent

datas = []
binaries = []
hiddenimports = []

# Paquetes que deben incluirse en el ejecutable
packages = [
    "torch",
    "torchvision",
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

# Incluir todos los submódulos del extractor.
# Esto evita que PyInstaller omita módulos importados dinámicamente.
extract_modules = [
    "pitch_replay.extract",
    "pitch_replay.extract.calibrate_ui",
]

for package in extract_modules:
    try:
        hiddenimports += collect_submodules(package)
        print(f"OK: submódulos recopilados: {package}")
    except Exception as exc:
        print(f"AVISO: no se pudieron recopilar submódulos de {package}: {exc}")

# Metadatos de paquetes
distributions = [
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
]

for dist in distributions:
    try:
        datas += copy_metadata(dist)
    except Exception as exc:
        print(f"AVISO metadatos {dist}: {exc}")

# Análisis del programa
analysis = Analysis(
    [str(root / "packaging" / "launcher.py")],
    pathex=[str(root / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports + [
        "pitch_replay.cli",
        "pitch_replay.extract.calibrate_ui",
        "pitch_replay.extract.pipeline",
        "torch",
        "torchvision",
        "torchvision.ops",
        "torchvision._C",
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
