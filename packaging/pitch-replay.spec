
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules


# Ruta principal del proyecto.
root = Path(__file__).resolve().parent.parent

datas = []
binaries = []
hiddenimports = []

# Incluir los módulos internos del extractor,
# incluido el localizador de puntos y la calibración.
hiddenimports += collect_submodules("pitch_replay.extract")

# Módulos principales de PitchReplay.
hiddenimports += [
    "pitch_replay.app",
    "pitch_replay.cli",
]

# Dependencias de la aplicación principal.
# PyTorch y RF-DETR pertenecen al extractor independiente.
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


# Analizar la aplicación.
a = Analysis(
    [str(root / "packaging" / "Launcher.py")],
    pathex=[str(root / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "torch",
        "torchvision",
        "rfdetr",
        "transformers",
        "supervision",
        "sklearn",
        "scipy",
    ],
    noarchive=False,
    optimize=0,
)

# Crear el archivo PYZ.
pyz = PYZ(a.pure)

# Generar el ejecutable.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PitchReplay",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

# Construir la carpeta final de distribución.
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="PitchReplay",
)
