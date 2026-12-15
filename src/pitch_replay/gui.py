"""Ventana de inicio en español: importar datos, ver el replay, exportar vídeo y Excel.

Cada acción pesada se lanza como subproceso del propio programa (``pitch-replay ...``),
así la ventana no se bloquea y pygame nunca comparte proceso con Tk.
"""

import os
from pathlib import Path
import queue
import subprocess
import sys
import threading

PROVIDERS = {"Metrica (partido 1, 2 o 3)": "metrica", "SkillCorner": "skillcorner"}
SIZES = ("1280x720", "1920x1080", "3840x2160")
ETIQUETAS = {"Número de pista": "id", "Velocidad (km/h)": "speed", "Sin etiquetas": "off"}


def workspace() -> Path:
    """Carpeta de trabajo por defecto (se crea al usarla)."""
    return Path.home() / "PitchReplay"


def cli_command(*args: str) -> list[str]:
    """Comando para ejecutar la CLI con el mismo intérprete o el mismo .exe."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *args]
    return [sys.executable, "-m", "pitch_replay.cli", *args]


def demo_args(folder: Path) -> list[str]:
    return ["demo", "--offline", "--no-view", "-o", str(folder)]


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
    control=False,
    lines=False,
    trails=False,
    shape=False,
    heatmap: str | None = None,
    labels="id",
) -> list[str]:
    args = view_args(
        folder,
        control=control,
        lines=lines,
        trails=trails,
        shape=shape,
        heatmap=heatmap,
        labels=labels,
    )
    args[0] = "render"
    return args + ["-o", str(out), "--size", size]


def report_args(folder: Path, out: Path) -> list[str]:
    return ["report", str(folder), "-o", str(out)]


def _popen(args: list[str], **kwargs) -> subprocess.Popen:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    return subprocess.Popen(
        cli_command(*args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        creationflags=flags,
        **kwargs,
    )


def _friendly_error(stderr: str) -> str:
    text = " ".join(stderr.split())
    if not text:
        return "La operación falló sin mensaje."
    if "Open data unavailable" in text or "URLError" in text or "urlopen" in text:
        return "No hay conexión a los datos abiertos. Prueba con la demo sin conexión."
    return text[-600:]


def run_gui() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Pitch Replay")
    root.minsize(560, 560)
    state = {"clip": None, "busy": False}
    done: queue.Queue = queue.Queue()  # los hilos solo encolan; Tk se toca en el principal

    def poll():
        try:
            while True:
                done.get_nowait()()
        except queue.Empty:
            pass
        root.after(100, poll)

    status = tk.StringVar(value="Elige un clip para empezar.")
    clip_label = tk.StringVar(value="Ningún clip cargado")

    def set_clip(folder: Path | None):
        state["clip"] = folder
        clip_label.set(str(folder) if folder else "Ningún clip cargado")
        for button in needs_clip:
            button.state(["!disabled"] if folder else ["disabled"])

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

    # ---------- datos ----------
    data = ttk.LabelFrame(root, text="1. Datos")
    data.pack(fill="x", padx=12, pady=(12, 6))

    def load_demo():
        folder = workspace() / "clips" / "demo"
        run_task(demo_args(folder), "Creando demo", lambda _: set_clip(folder))

    ttk.Button(data, text="Demo sin conexión", command=load_demo).grid(
        row=0, column=0, columnspan=2, sticky="we", padx=8, pady=6
    )

    provider = tk.StringVar(value=next(iter(PROVIDERS)))
    match_id = tk.StringVar(value="1")
    start = tk.StringVar(value="0")
    end = tk.StringVar(value="60")
    ttk.Label(data, text="Datos abiertos").grid(row=1, column=0, sticky="w", padx=8)
    ttk.Combobox(
        data, textvariable=provider, values=list(PROVIDERS), state="readonly"
    ).grid(row=1, column=1, sticky="we", padx=8, pady=2)
    for row, (text, var) in enumerate(
        (("ID del partido", match_id), ("Inicio (s)", start), ("Fin (s)", end)), start=2
    ):
        ttk.Label(data, text=text).grid(row=row, column=0, sticky="w", padx=8)
        ttk.Entry(data, textvariable=var).grid(
            row=row, column=1, sticky="we", padx=8, pady=2
        )

    def import_open():
        try:
            s, e = float(start.get().replace(",", ".")), float(end.get().replace(",", "."))
            key = PROVIDERS[provider.get()]
            folder = workspace() / "clips" / f"{key}_{match_id.get().strip()}_{s:g}-{e:g}"
            args = import_args(key, match_id.get(), s, e, folder)
        except ValueError as exc:
            messagebox.showwarning("Pitch Replay", str(exc) or "Revisa los números.")
            return
        run_task(args, "Importando datos", lambda _: set_clip(folder))

    ttk.Button(data, text="Importar datos abiertos", command=import_open).grid(
        row=5, column=0, columnspan=2, sticky="we", padx=8, pady=6
    )

    def open_folder():
        chosen = filedialog.askdirectory(title="Carpeta del clip (con match.json)")
        if not chosen:
            return
        folder = Path(chosen)
        if not (folder / "match.json").is_file():
            messagebox.showwarning(
                "Pitch Replay", "Esa carpeta no tiene match.json: no es un clip."
            )
            return
        set_clip(folder)

    ttk.Button(data, text="Abrir carpeta de un clip…", command=open_folder).grid(
        row=6, column=0, columnspan=2, sticky="we", padx=8, pady=(0, 8)
    )
    data.columnconfigure(1, weight=1)
    ttk.Label(root, textvariable=clip_label, foreground="#555").pack(
        fill="x", padx=14
    )

    # ---------- opciones ----------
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
    heat_map = {"Sin mapa de calor": None, "Mapa de calor local": "home", "Mapa de calor visitante": "away"}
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

    # ---------- acciones ----------
    act = ttk.LabelFrame(root, text="3. Acciones")
    act.pack(fill="x", padx=12, pady=6)
    size = tk.StringVar(value=SIZES[1])

    def view():
        proc = _popen(view_args(state["clip"], **current()))
        status.set("Replay abierto en otra ventana (Esc para cerrar).")

        def watch():
            _, err = proc.communicate()
            if proc.returncode:
                done.put(
                    lambda: messagebox.showerror("Pitch Replay", _friendly_error(err))
                )

        threading.Thread(target=watch, daemon=True).start()

    def export_video():
        out = filedialog.asksaveasfilename(
            defaultextension=".mp4",
            filetypes=[("Vídeo MP4", "*.mp4")],
            initialfile="replay.mp4",
        )
        if out:
            run_task(
                render_args(state["clip"], Path(out), size.get(), **current()),
                "Exportando vídeo",
            )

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
    b_view.grid(row=0, column=0, sticky="we", padx=8, pady=6)
    b_video.grid(row=0, column=1, sticky="we", padx=8, pady=6)
    ttk.Combobox(act, textvariable=size, values=SIZES, state="readonly", width=10).grid(
        row=1, column=1, sticky="e", padx=8
    )
    ttk.Label(act, text="Resolución del vídeo").grid(row=1, column=0, sticky="w", padx=8)
    b_xlsx.grid(row=2, column=0, columnspan=2, sticky="we", padx=8, pady=6)
    act.columnconfigure((0, 1), weight=1)

    bar = ttk.Progressbar(root, mode="indeterminate")
    bar.pack(fill="x", padx=12, pady=(6, 0))
    ttk.Label(root, textvariable=status).pack(fill="x", padx=12, pady=(2, 10))
    set_clip(None)
    root.after(100, poll)
    root.mainloop()
    return 0
