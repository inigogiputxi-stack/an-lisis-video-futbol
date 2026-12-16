"""Command-line entry point for the viewer half of pitch-replay."""

import argparse
import json
from pathlib import Path
import re
import sys

from .export import render_video
from .fetch import download_video
from .renderer import RenderOptions
from .report import write_report
from .stats import summary
from .timeparse import parse_time
from .tracking import load_clip
from .viewer import run_viewer


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def _size(value):
    if not re.fullmatch(r"[1-9]\d*x[1-9]\d*", value):
        raise ValueError("size must be WIDTHxHEIGHT with positive even dimensions")
    width, height = map(int, value.split("x"))
    if width % 2 or height % 2:
        raise ValueError("size must have even dimensions")
    return width, height


def _parser():
    parser = _Parser(prog="pitch-replay", description="Replay football tracking data")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("gui", help="abrir la ventana de inicio (en español)")
    sub.add_parser("doctor", help="comprobar que el extractor está listo")
    fetch = sub.add_parser("fetch", help="descargar un vídeo desde un enlace")
    fetch.add_argument("url")
    fetch.add_argument("-o", type=Path, required=True, help="carpeta de destino")
    fetch.add_argument("--max-height", type=int, default=720)
    report = sub.add_parser("report", help="exportar estadísticas a Excel o CSV")
    report.add_argument("folder", type=Path)
    report.add_argument("-o", type=Path, required=True, help=".xlsx o .csv")
    for command in ("view", "stats", "render"):
        p = sub.add_parser(command)
        p.add_argument("folder", type=Path)
        if command in ("view", "render"):
            p.add_argument("--control", action="store_true")
            p.add_argument("--lines", action="store_true")
            p.add_argument("--labels", choices=("id", "speed", "off"), default="id")
            p.add_argument(
                "--no-labels", dest="labels", action="store_const", const="off"
            )
            p.add_argument("--trails", action="store_true")
            p.add_argument("--shape", action="store_true")
            p.add_argument("--heatmap", choices=("home", "away"))
        if command == "render":
            p.add_argument("-o", type=Path, required=True)
            p.add_argument("--size")
            p.add_argument("--side-by-side", action="store_true")
            p.add_argument("--video", type=Path)
            p.add_argument("--start", type=parse_time, default=0.0)
            p.add_argument("--end", type=parse_time)
            p.add_argument("--no-hud", action="store_true")

    for command in ("calibrate", "extract"):
        p = sub.add_parser(command)
        p.add_argument("video", type=Path)
        p.add_argument("-o", type=Path, required=True)
        p.add_argument("--start", type=parse_time, default=0.0)
        p.add_argument("--end", type=parse_time)
        if command == "calibrate":
            p.add_argument("--every", type=float, default=4.0)
        else:
            group = p.add_mutually_exclusive_group(required=True)
            group.add_argument("--calibration", type=Path)
            group.add_argument("--pitch-weights", type=Path)
            p.add_argument(
                "--detector", choices=["rfdetr", "ultralytics"], default="rfdetr"
            )
            p.add_argument("--detector-weights", type=Path)
            p.add_argument("--model-size", default="nano")
            p.add_argument("--resolution", type=int, default=768)
            p.add_argument(
                "--device", choices=["auto", "mps", "cuda", "cpu"], default="auto"
            )
            p.add_argument("--no-cache", action="store_true")
            p.add_argument("--home-attacks", choices=["left", "right"])
    return parser


def _extract_command(args):
    if not args.video.is_file():
        raise ValueError(f"Unreadable video: {args.video}")
    from .extract import require_extract

    require_extract()
    from .extract.video import VideoReader

    # Read the video first so an invalid source has one clear diagnostic.
    with VideoReader(args.video, args.start, args.end) as reader:
        if args.command == "calibrate":
            from .extract.calibrate_ui import _run_calibrate

            _run_calibrate(reader, args.o, args.every)
            return
    fps = reader.info.fps
    from .extract.calibration import load_calibration, KeyframeFlowMapper
    from .extract.auto_pitch import KeypointModelMapper
    from .extract.detect import RFDetrDetector, UltralyticsDetector
    from .extract.pipeline import run_extract, ExtractConfig

    mapper = (
        KeyframeFlowMapper(load_calibration(args.calibration))
        if args.calibration
        else KeypointModelMapper(args.pitch_weights, args.device)
    )
    if isinstance(mapper, KeyframeFlowMapper) and not __import__("math").isclose(
        mapper.calibration.fps, fps, rel_tol=0.001
    ):
        raise ValueError(
            f"calibration fps {mapper.calibration.fps:g} does not match video fps {fps:g}"
        )
    if args.detector == "ultralytics":
        if args.detector_weights is None:
            raise ValueError("--detector-weights required for ultralytics")
        detector = UltralyticsDetector(args.detector_weights, args.device)
    else:
        detector = RFDetrDetector(
            args.model_size, args.resolution, args.device, weights=args.detector_weights
        )
    cfg = ExtractConfig(
        args.start,
        args.end,
        args.device,
        detector,
        mapper,
        home_attacks=args.home_attacks,
    )

    def progress(stage, i, n):
        print(f"{stage}: {i}/{n}", flush=True)

    if args.no_cache:
        import tempfile

        with tempfile.TemporaryDirectory(prefix="pitch-replay-") as temp:
            cfg.cache_dir = Path(temp)
            run_extract(args.video, args.o, cfg, progress)
    else:
        run_extract(args.video, args.o, cfg, progress)


def _doctor() -> int:
    """Diagnóstico del extractor: qué está instalado y con qué acelerador."""
    import importlib
    import importlib.metadata as metadata

    missing = 0
    for name, dist in (
        ("cv2", "opencv-python"), ("torch", "torch"), ("rfdetr", "rfdetr"),
        ("sklearn", "scikit-learn"), ("scipy", "scipy"), ("supervision", "supervision"),
    ):
        try:
            importlib.import_module(name)
            try:
                version = metadata.version(dist)
            except metadata.PackageNotFoundError:
                version = "?"
            print(f"OK       {name} {version}")
        except Exception as exc:  # noqa: BLE001 - un diagnóstico debe seguir
            missing += 1
            print(f"FALTA    {name}: {' '.join(str(exc).split())[:100]}")
    if not missing:
        from .extract.device import select_device

        print(f"OK       dispositivo automático: {select_device('auto')}")
    print("Extractor listo." if not missing else "Extractor NO disponible.")
    return 0 if not missing else 1


def _utf8_streams() -> None:
    """Windows redirige stdout/stderr a cp1252: un emoji en un título lo rompería."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def main(argv: list[str] | None = None) -> int:
    _utf8_streams()
    try:
        args = _parser().parse_args(argv)
        if args.command == "gui":
            from .gui import run_gui

            return run_gui()
        elif args.command == "doctor":
            return _doctor()
        elif args.command == "fetch":
            print(
                download_video(
                    args.url,
                    args.o,
                    args.max_height,
                    on_progress=lambda pct: print(f"PROGRESO {pct}", flush=True),
                )
            )
        elif args.command == "report":
            print(write_report(load_clip(args.folder), args.o))
        elif args.command in ("calibrate", "extract"):
            _extract_command(args)
        else:
            dimensions = (
                _size(args.size or ("3840x1080" if args.side_by_side else "1920x1080"))
                if args.command == "render"
                else None
            )
            clip = load_clip(args.folder)
            if args.command == "view":
                run_viewer(
                    clip,
                    RenderOptions(
                        control=args.control,
                        lines=args.lines,
                        labels=args.labels,
                        trails=args.trails,
                        shape=args.shape,
                        heatmap=args.heatmap,
                    ),
                )
            elif args.command == "stats":
                result = summary(clip)
                print(json.dumps(result, indent=2, allow_nan=False))
                source = result["attack_directions"]["source"]
                print(
                    "Attack directions: "
                    + (
                        "metadata"
                        if source == "metadata"
                        else "inferred"
                        if source
                        else "unknown"
                    ),
                    file=sys.stderr,
                )
            else:
                opts = RenderOptions(
                    width=dimensions[0],
                    height=dimensions[1],
                    trails=args.trails,
                    shape=args.shape,
                    heatmap=args.heatmap,
                    hud=not args.no_hud,
                    labels=args.labels,
                    control=args.control,
                    lines=args.lines,
                )
                render_video(
                    clip,
                    args.o,
                    opts,
                    args.start,
                    args.end,
                    side_by_side=args.side_by_side,
                    video=args.video,
                )
        return 0
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"pitch-replay: {' '.join(str(exc).split())}", file=sys.stderr)
        return 2
    except SystemExit as exc:
        return int(exc.code or 0)


if __name__ == "__main__":
    sys.exit(main())
