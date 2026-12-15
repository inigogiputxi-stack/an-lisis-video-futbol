"""Informe de estadísticas en Excel (.xlsx) o CSV a partir de un clip."""

from pathlib import Path

import pandas as pd

from .stats import summary
from .tracking import Clip

MS_TO_KMH = 3.6
ROLES_ES = {"home": "Local", "away": "Visitante", "referee": "Árbitro", "other": "Otro"}
AVISO = (
    "Las medidas cubren solo a los jugadores mientras están en pantalla (o en los "
    "datos de tracking). No son totales de partido ni de un jugador con nombre. "
    "Posesión y pases usan una heurística de cercanía al balón: orientativos, "
    "no son anotaciones de eventos."
)


def _kmh(value):
    return None if value is None else round(value * MS_TO_KMH, 2)


def _round(value, digits=2):
    return None if value is None else round(value, digits)


def build_tables(clip: Clip) -> dict[str, pd.DataFrame]:
    """Devuelve las hojas del informe como DataFrames (Resumen, Jugadores, Equipos)."""
    s = summary(clip)
    meta = clip.meta
    directions = s["attack_directions"]
    source = directions.get("source")
    resumen = pd.DataFrame(
        [
            ("Fuente", meta.source),
            ("Equipo local", meta.home.name),
            ("Equipo visitante", meta.away.name),
            ("Duración (s)", round(clip.duration, 1)),
            ("Fotogramas por segundo", meta.fps),
            ("Posesión local (%)", _round(_pct(s["possession_share"].get("home")), 1)),
            (
                "Posesión visitante (%)",
                _round(_pct(s["possession_share"].get("away")), 1),
            ),
            ("Pases local", s["pass_count"].get("home")),
            ("Pases visitante", s["pass_count"].get("away")),
            (
                "Dirección de ataque",
                {"metadata": "según metadatos", "inferred": "inferida"}.get(
                    source, "desconocida"
                ),
            ),
            ("Aviso", AVISO),
        ],
        columns=["Concepto", "Valor"],
    )
    jugadores = pd.DataFrame(
        [
            {
                "Track": int(track),
                "Equipo": ROLES_ES.get(t["role"], t["role"]),
                "Distancia (m)": _round(t["distance_m"]),
                "Velocidad máx. suavizada (km/h)": _kmh(t["top_speed_smoothed_mps"]),
                "Velocidad media (km/h)": _kmh(t["mean_speed_mps"]),
                "Sprints": t["sprints"],
                "Fotogramas observados": t["observed_frames"],
            }
            for track, t in s["tracks"].items()
        ]
    )
    equipos = pd.DataFrame(
        [
            {
                "Equipo": ROLES_ES[role],
                "Anchura media (m)": _round(t["mean_width_m"]),
                "Longitud media (m)": _round(t["mean_length_m"]),
                "Área media (m²)": _round(t["mean_area_m2"]),
                "Altura línea defensiva (m)": _round(t["mean_line_height_m"]),
                "Control del espacio (%)": _round(_pct(t["mean_space_share"]), 1),
                "Fotogramas con forma": t["frames_measured"],
                "Fotogramas con línea": t["line_frames"],
                "Fotogramas con espacio": t["space_frames"],
            }
            for role, t in s["teams"].items()
        ]
    )
    return {"Resumen": resumen, "Jugadores": jugadores, "Equipos": equipos}


def _pct(value):
    return None if value is None else value * 100


def write_report(clip: Clip, path: Path) -> Path:
    """Escribe .xlsx (3 hojas) o .csv (solo la hoja Jugadores)."""
    path = Path(path)
    if path.suffix.lower() not in (".xlsx", ".csv"):
        raise ValueError("el informe debe terminar en .xlsx o .csv")
    tables = build_tables(clip)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".csv":
        # utf-8-sig y ';' para que Excel en español lo abra bien
        tables["Jugadores"].to_csv(path, index=False, sep=";", encoding="utf-8-sig")
        return path
    from openpyxl.styles import Alignment, Font, PatternFill

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for name, table in tables.items():
            table.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "A2"
            for cell in sheet[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="1F3A5F")
                cell.alignment = Alignment(horizontal="center", vertical="center")
            for column in sheet.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in column)
                sheet.column_dimensions[column[0].column_letter].width = min(
                    max(12, width + 2), 60 if name != "Resumen" else 48
                )
            if name == "Resumen":
                for row in sheet.iter_rows(min_row=2):
                    for cell in row:
                        cell.alignment = Alignment(wrap_text=True, vertical="top")
    return path
