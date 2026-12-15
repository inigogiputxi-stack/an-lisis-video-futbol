"""Ventana de inicio en español: cargar datos o vídeo, ver el replay, exportar vídeo y Excel.

Cada acción pesada se lanza como subproceso del propio programa (``pitch-replay ...``),
así la ventana no se bloquea y pygame nunca comparte proceso con Tk.
"""

import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading

from .fetch import VIDEO_SUFFIXES, is_url
from .timeparse import format_time, parse_time

PROVIDERS = {"Metrica (partido 1, 2 o 3)": "metrica", "SkillCorner": "skillcorner"}
SIZES = ("1280x720", "1920x1080", "3840x2160")
ETIQUETAS = {"Número de pista": "id", "Velocidad (km/h)": "speed", "Sin etiquetas": "off"}
FASE2 = "Convertir el vídeo en replay con jugadores (extractor) llega en la fase 2."


def workspace() -> Path:
    """Carpeta de trabajo por defecto (se crea al usarla)."""
    return Path.home() / "PitchReplay"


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


def fetch_args(url: str, folder: Path) -> list[str]:
    return ["fetch", url, "-o", str(folder)]


def import_args(
    provider: str, match_id: str, start: float, end: float, folder: Path
) -> list[str]:
    if not match_id.strip():
        raise ValueError("Escribe el identificador del partido.")
    if end <= start:
        raise ValueError("El final debe ser posterior al inicio.")
    return [
        "import",
        provider,
        "--match-id",
        match_id.strip(),
        "--start",
        str(start),
        "--end",
        str(end),
        "-o",
        str(folder),
    ]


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


def _popen(args: list[str], **kwargs) -> subprocess.Popen:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    return subprocess.Popen(
        cli_command(*args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        creationflags=flags,
        **kwargs,
    )


def _friendly_error(stderr: str) -> str:
    text = " ".join(stderr.split())
    if not text:
        return "La operación falló sin mensaje."
    if "Open data unavailable" in text or "URLError" in text or "urlopen" in text:
        return "No hay conexión con los datos abiertos. Comprueba tu internet."
    return text[-600:]


def run_gui() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Pitch Replay")
    root.minsize(600, 640)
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

    def run_task(args, label, on_done=None):
        if state["busy"]:
            return
        state["busy"] = True
        status.set(label + "…")
        bar.start(12)

        def worker():
            try:
                proc = _popen(args)
                out, err = proc.communicate()
                code = proc.returncode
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
                fetch_args(value, workspace() / "videos"),
                "Descargando vídeo (puede tardar)",
                lambda out: set_video(Path(out.strip().splitlines()[-1])),
            )

    ttk.Button(data, text="Carpeta de clip…", command=browse_folder).grid(
        row=2, column=0, sticky="we", padx=8, pady=6
    )
    ttk.Button(data, text="Archivo de vídeo…", command=browse_video).grid(
        row=2, column=1, sticky="we", padx=8, pady=6
    )
    ttk.Button(data, text="Cargar", command=load_source).grid(
        row=2, column=2, sticky="we", padx=8, pady=6
    )
    data.columnconfigure((0, 1, 2), weight=1)

    imp = ttk.LabelFrame(data, text="O importa datos de tracking abiertos (no usa el vídeo de arriba)")
    imp.grid(row=3, column=0, columnspan=3, sticky="we", padx=8, pady=(0, 8))
    provider = tk.StringVar(value=next(iter(PROVIDERS)))
    match_id = tk.StringVar(value="1")
    start = tk.StringVar(value="00:00:00")
    end = tk.StringVar(value="00:01:00")
    ttk.Label(imp, text="Fuente").grid(row=0, column=0, sticky="w", padx=8)
    ttk.Combobox(imp, textvariable=provider, values=list(PROVIDERS), state="readonly").grid(
        row=0, column=1, sticky="we", padx=8, pady=2
    )
    for row, (text, var) in enumerate(
        (
            ("ID del partido", match_id),
            ("Inicio (hh:mm:ss)", start),
            ("Fin (hh:mm:ss)", end),
        ),
        start=1,
    ):
        ttk.Label(imp, text=text).grid(row=row, column=0, sticky="w", padx=8)
        ttk.Entry(imp, textvariable=var).grid(row=row, column=1, sticky="we", padx=8, pady=2)

    def import_open():
        try:
            s, e = parse_time(start.get()), parse_time(end.get())
            key = PROVIDERS[provider.get()]
            tag = f"{format_time(s)}-{format_time(e)}".replace(":", "")
            folder = workspace() / "clips" / f"{key}_{match_id.get().strip()}_{tag}"
            args = import_args(key, match_id.get(), s, e, folder)
        except ValueError as exc:
            messagebox.showwarning("Pitch Replay", str(exc))
            return
        run_task(args, "Importando datos", lambda _: set_clip(folder))

    ttk.Button(imp, text="Importar", command=import_open).grid(
        row=4, column=0, columnspan=2, sticky="we", padx=8, pady=6
    )
    imp.columnconfigure(1, weight=1)

    ttk.Label(root, textvariable=clip_label, foreground="#333").pack(fill="x", padx=14)
    ttk.Label(root, textvariable=video_label, foreground="#555", wraplength=560).pack(
        fill="x", padx=14
    )

    # ---------- 2. capas ----------
    opts = ttk.LabelFrame(root, text="2. Capas del replay")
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

    # ---------- 3. acciones ----------
    act = ttk.LabelFrame(root, text="3. Acciones")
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
    root.after(100, poll)
    root.mainloop()
    return 0
