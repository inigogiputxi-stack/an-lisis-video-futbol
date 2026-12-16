# -*- mode: python ; coding: utf-8 -*-
# Extractor de vídeo (torch + RF-DETR + OpenCV...). SIN PROBAR en Windows: el primer
# build puede pedir módulos ocultos o metadatos; añádelos a las listas de abajo.
#   pyinstaller packaging/pitch-replay-extractor.spec --noconfirm
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, copy_metadata

root = Path(SPECPATH).parent
datas, binaries, hiddenimports = [], [], []
for package in (
    "skia", "pygame", "imageio_ffmpeg", "openpyxl", "yt_dlp",
    "rfdetr", "transformers", "supervision", "sklearn", "scipy", "cv2",
):
    try:
        d, b, h = collect_all(package)
    except Exception as exc:  # paquete ausente: el build seguirá y fallará al usarlo
        print(f"AVISO: no se pudo recoger {package}: {exc}")
        continue
    datas += d
    binaries += b
    hiddenimports += h
for dist in (
    "torch", "torchvision", "transformers", "tokenizers", "huggingface_hub",
    "safetensors", "tqdm", "regex", "requests", "packaging", "filelock", "numpy",
    "pyyaml", "rfdetr", "supervision",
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
    hiddenimports=hiddenimports + ["pitch_replay.cli", "pitch_replay.extract.pipeline"],
    excludes=["matplotlib", "IPython", "pytest", "tensorboard", "ultralytics"],
)
pyz = PYZ(analysis.pure)
cli = EXE(
    pyz, analysis.scripts, [], exclude_binaries=True,
    name="PitchReplay-Extractor-cli", console=True,
)
COLLECT(cli, analysis.binaries, analysis.datas, name="PitchReplayExtractor")
