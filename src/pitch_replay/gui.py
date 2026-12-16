"""Ventana de inicio en español: cargar datos o vídeo, ver el replay, exportar vídeo y Excel.

Cada acción pesada se lanza como subproceso del propio programa (``pitch-replay ...``),
así la ventana no se bloquea y pygame nunca comparte proceso con Tk.
"""

import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading

from .fetch import VIDEO_SUFFIXES, is_url
from .timeparse import format_time, parse_time

QUALITIES = {
    "360p (el más rápido)": 360,
    "480p": 480,
    "720p (recomendado)": 720,
    "1080p (el más pesado)": 1080,
}
SIZES = ("1280x720", "1920x1080", "3840x2160")
ETIQUETAS = {"Número de pista": "id", "Velocidad (km/h)": "speed", "Sin etiquetas": "off"}
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
FASE2 = "Siguiente paso: bloque 2, «Convertir el vídeo en replay»."


def workspace() -> Path:
    """Carpeta de trabajo por defecto (se crea al usarla)."""
    return Path.home() / "PitchReplay"


EXTRACTOR_EXE = "PitchReplay-Extractor-cli" + (".exe" if os.name == "nt" else "")
ETAPAS = {
    "segments": "Buscando cortes de cámara",
    "detections": "Detectando jugadores y balón",
    "people tracks": "Siguiendo a los jugadores",
    "pitch mapping": "Ajustando el campo en cada fotograma",
    "visible area": "Calculando la zona visible",
    "projection": "Proyectando al campo",
    "torso colours": "Leyendo colores de camiseta",
    "roles": "Asignando equipos",
    "stitching": "Uniendo trayectorias",
    "clean-up": "Limpiando trayectorias",
    "ball": "Siguiendo el balón",
    "assemble": "Montando el clip",
}
ATAQUE = {"No lo sé": None, "Hacia la derecha": "right", "Hacia la izquierda": "left"}
DISPOSITIVOS = {"Automático": "auto", "Procesador (CPU)": "cpu", "Tarjeta NVIDIA (CUDA)": "cuda"}


def extractor_exe() -> Path | None:
    """El extractor empaquetado, instalado junto al programa (carpeta ``extractor``)."""
    base = Path(sys.executable).parent
    for candidate in (base / "extractor" / EXTRACTOR_EXE, base / EXTRACTOR_EXE):
        if candidate.is_file():
            return candidate
    return None


def extractor_command(*args: str) -> list[str] | None:
    """Comando de calibrate/extract, o None si el extractor no está instalado."""
    if getattr(sys, "frozen", False):
        exe = extractor_exe()
        return [str(exe), *args] if exe else None
    return [sys.executable, "-m", "pitch_replay.cli", *args]


def extractor_available() -> bool:
    if getattr(sys, "frozen", False):
        return extractor_exe() is not None
    from .extract import ExtractNotInstalled, require_extract

    try:
        require_extract()
    except ExtractNotInstalled:
        return False
    return True


def window_tag(start: float, end: float) -> str:
    return f"{format_time(start)}-{format_time(end)}".replace(":", "")


def project_dir(video: Path) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(video).stem).strip("_")[:60] or "video"
    return workspace() / "projects" / safe


def calibration_path(video: Path, start: float, end: float) -> Path:
    return project_dir(video) / f"calibracion_{window_tag(start, end)}.json"


def clip_folder(video: Path, start: float, end: float) -> Path:
    return project_dir(video) / f"clip_{window_tag(start, end)}"


def check_window(start: float, end: float) -> None:
    if end <= start:
        raise ValueError("'Hasta' debe ser posterior a 'Desde'.")


def calibrate_args(video: Path, start: float, end: float, out: Path) -> list[str]:
    check_window(start, end)
    return ["calibrate", str(video), "-o", str(out), "--start", str(start), "--end", str(end)]


def extract_args(
    video: Path,
    start: float,
    end: float,
    calibration: Path,
    out: Path,
    home_attacks: str | None = None,
    device: str = "auto",
) -> list[str]:
    check_window(start, end)
    args = [
        "extract", str(video), "-o", str(out), "--calibration", str(calibration),
        "--start", str(start), "--end", str(end), "--device", device,
    ]
    if home_attacks in ("left", "right"):
        args += ["--home-attacks", home_attacks]
    return args


STAGE_LINE = re.compile(r"^(?P<stage>[^:]+?)(?: \([\d.]+s\))?: (?P<i>\d+)/(?P<n>\d+)\s*$")


def parse_stage(line: str) -> tuple[str, int] | None:
    """'detections: 50/200' -> ('Detectando jugadores y balón', 25)."""
    match = STAGE_LINE.match(line.strip())
    if not match:
        return None
    total = int(match["n"])
    pct = 100 if total == 0 else min(100, int(100 * int(match["i"]) / total))
    return ETAPAS.get(match["stage"], match["stage"]), pct


def cli_command(*args: str) -> list[str]:
    """Comando para ejecutar la CLI con el mismo intérprete o el mismo .exe."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *args]
    return [sys.executable, "-m", "pitch_replay.cli", *args]


def classify_source(text: str) -> tuple[str, str]:
    """Reconoce lo que el usuario ha escrito: ('url'|'clip'|'video', valor)."""
    text = text.strip().strip('"')
    if not text:
        raise ValueError("Escribe una ruta o un enlace, o usa los botones Carpeta / Vídeo.")
    if is_url(text):
        return "url", text
    path = Path(text).expanduser()
    if not path.exists():
        raise ValueError(f"No existe: {text}")
    if path.is_dir():
        if (path / "match.json").is_file():
            return "clip", str(path)
        raise ValueError("Esa carpeta no tiene match.json: no es un clip.")
    if path.suffix.lower() in VIDEO_SUFFIXES:
        return "video", str(path)
    raise ValueError(
        "Formato no soportado: usa una carpeta de clip, un vídeo "
        f"({', '.join(VIDEO_SUFFIXES)}) o un enlace http(s)."
    )


def clip_summary(folder: Path) -> str:
    """'Local vs Visitante · 00:01:00' a partir de match.json."""
    meta = json.loads((Path(folder) / "match.json").read_text())
    duration = meta["n_frames"] / meta["fps"]
    return f"{meta['home']['name']} vs {meta['away']['name']} · {format_time(duration)}"


def fetch_args(url: str, folder: Path, height: int = 720) -> list[str]:
    return ["fetch", url, "-o", str(folder), "--max-height", str(height)]


def progress_percent(line: str) -> int | None:
    """'PROGRESO 42' -> 42; cualquier otra línea -> None."""
    match = re.search(r"PROGRESO (\d+)\s*$", line)
    return min(100, int(match.group(1))) if match else None


def clean_path_line(text: str) -> str:
    """Última línea no vacía sin códigos ANSI ni retornos de carro."""
    lines = [ANSI.sub("", ln).replace("\r", "").strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    if not lines:
        raise ValueError("La descarga no devolvió ninguna ruta.")
    return lines[-1]




def view_args(
    folder: Path,
    *,
    control=False,
    lines=False,
    trails=False,
    shape=False,
    heatmap: str | None = None,
    labels="id",
) -> list[str]:
    args = ["view", str(folder), "--labels", labels]
    for flag, on in (
        ("--control", control),
        ("--lines", lines),
        ("--trails", trails),
        ("--shape", shape),
    ):
        if on:
            args.append(flag)
    if heatmap in ("home", "away"):
        args += ["--heatmap", heatmap]
    return args


def render_args(
    folder: Path,
    out: Path,
    size: str,
    *,
    start: float | None = None,
    end: float | None = None,
    **layers,
) -> list[str]:
    if start is not None and end is not None and end <= start:
        raise ValueError("'Hasta' debe ser posterior a 'Desde'.")
    args = view_args(folder, **layers)
    args[0] = "render"
    args += ["-o", str(out), "--size", size]
    if start is not None:
        args += ["--start", str(start)]
    if end is not None:
        args += ["--end", str(end)]
    return args


def report_args(folder: Path, out: Path) -> list[str]:
    return ["report", str(folder), "-o", str(out)]


def _popen(args: list[str], extractor: bool = False, **kwargs) -> subprocess.Popen:
    command = extractor_command(*args) if extractor else cli_command(*args)
    if command is None:
        raise OSError(NO_EXTRACTOR)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    return subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        creationflags=flags,
        **kwargs,
    )


def run_streaming(
    args: list[str], on_percent=None, on_stage=None, extractor: bool = False
) -> tuple[str, str, int]:
    """Ejecuta la CLI y devuelve (stdout, stderr, código), avisando del progreso."""
    proc = _popen(args, extractor=extractor)
    err_parts: list[str] = []
    drain = threading.Thread(
        target=lambda: err_parts.append(proc.stderr.read()), daemon=True
    )
    drain.start()
    out_lines: list[str] = []
    for line in proc.stdout:
        pct = progress_percent(line)
        stage = None if pct is not None else parse_stage(line)
        if pct is not None:
            if on_percent is not None:
                on_percent(pct)
        elif stage is not None:
            if on_stage is not None:
                on_stage(*stage)
        else:
            out_lines.append(line)
    proc.wait()
    drain.join()
    return "".join(out_lines), "".join(err_parts), proc.returncode


NO_EXTRACTOR = (
    "El extractor no está instalado. Instala PitchReplay-Extractor-Setup.exe "
    "(GitHub Actions → Artifacts) en la carpeta del programa. Ver docs/extractor.md."
)


def _friendly_error(stderr: str) -> str:
    text = " ".join(stderr.split())
    if not text:
        return "La operación falló sin mensaje."
    if "Install extraction support" in text or "extractor no está instalado" in text:
        return NO_EXTRACTOR
    if "URLError" in text or "urlopen" in text or "Name or service not known" in text:
        return "No hay conexión a internet. Compruébala e inténtalo de nuevo."
    return text[-600:]


def run_gui() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Pitch Replay")
    root.minsize(620, 860)
    state = {"clip": None, "video": None, "busy": False}
    done: queue.Queue = queue.Queue()  # los hilos solo encolan; Tk se toca en el principal

    def poll():
        try:
            while True:
                done.get_nowait()()
        except queue.Empty:
            pass
        root.after(100, poll)

    status = tk.StringVar(value="Carga un clip, un vídeo o un enlace para empezar.")
    clip_label = tk.StringVar(value="Clip: ninguno")
    video_label = tk.StringVar(value="")

    def set_clip(folder: Path | None):
        state["clip"] = folder
        try:
            clip_label.set(f"Clip: {clip_summary(folder)}" if folder else "Clip: ninguno")
        except (OSError, ValueError, KeyError):
            clip_label.set(f"Clip: {folder}")
        for button in needs_clip:
            button.state(["!disabled"] if folder else ["disabled"])

    def set_video(path: Path):
        state["video"] = path
        video_label.set(f"Vídeo: {path.name}\n{FASE2}")
        for button in needs_video:
            button.state(["!disabled"])

    def run_task(args, label, on_done=None, extractor=False):
        if state["busy"]:
            return
        state["busy"] = True
        status.set(label + "…")
        bar.start(12)

        def worker():
            try:
                out, err, code = run_streaming(
                    args,
                    lambda pct: done.put(
                        lambda pct=pct: status.set(f"{label}: {pct} %")
                    ),
                    lambda stage, pct: done.put(
                        lambda st=stage, pct=pct: status.set(f"{label} · {st}: {pct} %")
                    ),
                    extractor=extractor,
                )
            except OSError as exc:
                out, err, code = "", str(exc), 2

            def finish():
                state["busy"] = False
                bar.stop()
                if code == 0:
                    status.set(label + ": listo.")
                    if on_done:
                        on_done(out)
                else:
                    status.set("Error.")
                    messagebox.showerror("Pitch Replay", _friendly_error(err))

            done.put(finish)

        threading.Thread(target=worker, daemon=True).start()

    # ---------- 1. fuente ----------
    data = ttk.LabelFrame(root, text="1. Cargar")
    data.pack(fill="x", padx=12, pady=(12, 6))
    source = tk.StringVar()
    ttk.Label(data, text="Archivo, carpeta o enlace (YouTube, web…)").grid(
        row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(6, 0)
    )
    ttk.Entry(data, textvariable=source).grid(
        row=1, column=0, columnspan=3, sticky="we", padx=8, pady=2
    )

    def browse_folder():
        chosen = filedialog.askdirectory(title="Carpeta del clip (con match.json)")
        if chosen:
            source.set(chosen)
            load_source()

    def browse_video():
        chosen = filedialog.askopenfilename(
            title="Vídeo",
            filetypes=[("Vídeo", " ".join("*" + s for s in VIDEO_SUFFIXES)), ("Todos", "*.*")],
        )
        if chosen:
            source.set(chosen)
            load_source()

    def load_source():
        try:
            kind, value = classify_source(source.get())
        except ValueError as exc:
            messagebox.showwarning("Pitch Replay", str(exc))
            return
        if kind == "clip":
            set_clip(Path(value))
            status.set("Clip cargado.")
        elif kind == "video":
            set_video(Path(value))
            status.set("Vídeo cargado.")
        else:
            run_task(
                fetch_args(value, workspace() / "videos", QUALITIES[quality.get()]),
                "Descargando vídeo (puede tardar)",
                lambda out: set_video(Path(clean_path_line(out))),
            )

    quality = tk.StringVar(value="720p (recomendado)")
    ttk.Label(data, text="Calidad al descargar un enlace").grid(
        row=2, column=0, sticky="w", padx=8
    )
    ttk.Combobox(
        data, textvariable=quality, values=list(QUALITIES), state="readonly"
    ).grid(row=2, column=1, columnspan=2, sticky="we", padx=8, pady=2)
    ttk.Button(data, text="Carpeta de clip…", command=browse_folder).grid(
        row=3, column=0, sticky="we", padx=8, pady=6
    )
    ttk.Button(data, text="Archivo de vídeo…", command=browse_video).grid(
        row=3, column=1, sticky="we", padx=8, pady=6
    )
    ttk.Button(data, text="Cargar", command=load_source).grid(
        row=3, column=2, sticky="we", padx=8, pady=6
    )
    data.columnconfigure((0, 1, 2), weight=1)


    ttk.Label(root, textvariable=clip_label, foreground="#333").pack(fill="x", padx=14)
    ttk.Label(root, textvariable=video_label, foreground="#555", wraplength=560).pack(
        fill="x", padx=14
    )

    # ---------- 2. vídeo -> replay ----------
    conv = ttk.LabelFrame(root, text="2. Convertir el vídeo en replay (extractor)")
    conv.pack(fill="x", padx=12, pady=6)
    c_from, c_to = tk.StringVar(value="00:00:00"), tk.StringVar(value="00:01:00")
    attack, device = tk.StringVar(value="No lo sé"), tk.StringVar(value="Automático")
    for row, (text, var) in enumerate(
        (("Desde (hh:mm:ss)", c_from), ("Hasta (hh:mm:ss)", c_to))
    ):
        ttk.Label(conv, text=text).grid(row=row, column=0, sticky="w", padx=8, pady=2)
        ttk.Entry(conv, textvariable=var, width=12).grid(
            row=row, column=1, sticky="we", padx=8, pady=2
        )
    ttk.Label(conv, text="El equipo local ataca").grid(row=2, column=0, sticky="w", padx=8)
    ttk.Combobox(conv, textvariable=attack, values=list(ATAQUE), state="readonly").grid(
        row=2, column=1, sticky="we", padx=8, pady=2
    )
    ttk.Label(conv, text="Calcular con").grid(row=3, column=0, sticky="w", padx=8)
    ttk.Combobox(
        conv, textvariable=device, values=list(DISPOSITIVOS), state="readonly"
    ).grid(row=3, column=1, sticky="we", padx=8, pady=2)

    def convert_window():
        s, e = parse_time(c_from.get()), parse_time(c_to.get())
        check_window(s, e)
        return s, e

    def convert_ready():
        if not extractor_available():
            messagebox.showinfo("Pitch Replay", NO_EXTRACTOR)
            return None
        try:
            return convert_window()
        except ValueError as exc:
            messagebox.showwarning("Pitch Replay", str(exc))
            return None

    def calibrate():
        window = convert_ready()
        if window is None:
            return
        out = calibration_path(state["video"], *window)
        out.parent.mkdir(parents=True, exist_ok=True)

        def after(_):
            status.set(
                "Calibración guardada. Pulsa «Extraer»."
                if out.is_file()
                else "No se guardó la calibración (¿cerraste la ventana sin confirmar?)."
            )

        run_task(
            calibrate_args(state["video"], *window, out),
            "Calibrando el campo",
            after,
            extractor=True,
        )

    def extract():
        window = convert_ready()
        if window is None:
            return
        cal = calibration_path(state["video"], *window)
        if not cal.is_file():
            messagebox.showwarning(
                "Pitch Replay",
                "Primero calibra el campo con este mismo Desde/Hasta (botón 1).",
            )
            return
        folder = clip_folder(state["video"], *window)
        folder.parent.mkdir(parents=True, exist_ok=True)
        run_task(
            extract_args(
                state["video"], *window, cal, folder, ATAQUE[attack.get()], DISPOSITIVOS[device.get()]
            ),
            "Extrayendo jugadores",
            lambda _: set_clip(folder),
            extractor=True,
        )

    b_cal = ttk.Button(conv, text="1) Calibrar el campo (se abre otra ventana)", command=calibrate)
    b_ext = ttk.Button(conv, text="2) Extraer jugadores y balón (tarda)", command=extract)
    needs_video = (b_cal, b_ext)
    b_cal.grid(row=4, column=0, columnspan=2, sticky="we", padx=8, pady=(6, 2))
    b_ext.grid(row=5, column=0, columnspan=2, sticky="we", padx=8, pady=2)
    ttk.Label(
        conv,
        text="Extractor: " + ("instalado" if extractor_available() else "NO instalado (ver docs/extractor.md)"),
        foreground="#555",
    ).grid(row=6, column=0, columnspan=2, sticky="w", padx=8, pady=(2, 6))
    conv.columnconfigure(1, weight=1)

    # ---------- 3. capas ----------
    opts = ttk.LabelFrame(root, text="3. Capas del replay")
    opts.pack(fill="x", padx=12, pady=6)
    v_control, v_lines, v_trails, v_shape = (tk.BooleanVar() for _ in range(4))
    for i, (text, var) in enumerate(
        (
            ("Control del espacio", v_control),
            ("Líneas defensivas", v_lines),
            ("Estelas", v_trails),
            ("Forma del equipo", v_shape),
        )
    ):
        ttk.Checkbutton(opts, text=text, variable=var).grid(
            row=i // 2, column=i % 2, sticky="w", padx=8, pady=2
        )
    heat = tk.StringVar(value="Sin mapa de calor")
    heat_map = {
        "Sin mapa de calor": None,
        "Mapa de calor local": "home",
        "Mapa de calor visitante": "away",
    }
    ttk.Combobox(opts, textvariable=heat, values=list(heat_map), state="readonly").grid(
        row=2, column=0, sticky="we", padx=8, pady=2
    )
    label = tk.StringVar(value="Número de pista")
    ttk.Combobox(opts, textvariable=label, values=list(ETIQUETAS), state="readonly").grid(
        row=2, column=1, sticky="we", padx=8, pady=2
    )
    opts.columnconfigure((0, 1), weight=1)

    def current():
        return dict(
            control=v_control.get(),
            lines=v_lines.get(),
            trails=v_trails.get(),
            shape=v_shape.get(),
            heatmap=heat_map[heat.get()],
            labels=ETIQUETAS[label.get()],
        )

    # ---------- 4. acciones ----------
    act = ttk.LabelFrame(root, text="4. Acciones")
    act.pack(fill="x", padx=12, pady=6)
    size = tk.StringVar(value=SIZES[1])
    t_from, t_to = tk.StringVar(), tk.StringVar()

    def view():
        proc = _popen(view_args(state["clip"], **current()))
        status.set("Replay abierto en otra ventana (Esc para cerrar).")

        def watch():
            _, err = proc.communicate()
            if proc.returncode:
                done.put(lambda: messagebox.showerror("Pitch Replay", _friendly_error(err)))

        threading.Thread(target=watch, daemon=True).start()

    def export_video():
        try:
            s = parse_time(t_from.get()) if t_from.get().strip() else None
            e = parse_time(t_to.get()) if t_to.get().strip() else None
            args_for = lambda out: render_args(  # noqa: E731
                state["clip"], Path(out), size.get(), start=s, end=e, **current()
            )
            args_for("x")  # valida el rango antes de pedir el archivo
        except ValueError as exc:
            messagebox.showwarning("Pitch Replay", str(exc))
            return
        out = filedialog.asksaveasfilename(
            defaultextension=".mp4",
            filetypes=[("Vídeo MP4", "*.mp4")],
            initialfile="replay.mp4",
        )
        if out:
            run_task(args_for(out), "Exportando vídeo")

    def export_excel():
        out = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx"), ("CSV (solo jugadores)", "*.csv")],
            initialfile="estadisticas.xlsx",
        )
        if out:
            run_task(report_args(state["clip"], Path(out)), "Exportando estadísticas")

    b_view = ttk.Button(act, text="Ver replay", command=view)
    b_video = ttk.Button(act, text="Exportar vídeo MP4", command=export_video)
    b_xlsx = ttk.Button(act, text="Estadísticas a Excel", command=export_excel)
    needs_clip = (b_view, b_video, b_xlsx)
    b_view.grid(row=0, column=0, columnspan=2, sticky="we", padx=8, pady=6)
    ttk.Label(act, text="Vídeo: resolución").grid(row=1, column=0, sticky="w", padx=8)
    ttk.Combobox(act, textvariable=size, values=SIZES, state="readonly", width=10).grid(
        row=1, column=1, sticky="e", padx=8
    )
    ttk.Label(act, text="Desde (hh:mm:ss, vacío = inicio)").grid(
        row=2, column=0, sticky="w", padx=8
    )
    ttk.Entry(act, textvariable=t_from, width=10).grid(row=2, column=1, sticky="e", padx=8)
    ttk.Label(act, text="Hasta (hh:mm:ss, vacío = final)").grid(
        row=3, column=0, sticky="w", padx=8
    )
    ttk.Entry(act, textvariable=t_to, width=10).grid(row=3, column=1, sticky="e", padx=8)
    b_video.grid(row=4, column=0, columnspan=2, sticky="we", padx=8, pady=6)
    b_xlsx.grid(row=5, column=0, columnspan=2, sticky="we", padx=8, pady=(0, 8))
    act.columnconfigure((0, 1), weight=1)

    bar = ttk.Progressbar(root, mode="indeterminate")
    bar.pack(fill="x", padx=12, pady=(6, 0))
    ttk.Label(root, textvariable=status).pack(fill="x", padx=12, pady=(2, 10))
    set_clip(None)
    for button in needs_video:
        button.state(["disabled"])
    root.after(100, poll)
    root.mainloop()
    return 0
