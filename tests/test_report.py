import pandas as pd
import pytest

from pitch_replay.cli import main
from pitch_replay.report import build_tables, write_report
from pitch_replay.synthetic import synthetic_clip
from pitch_replay.tracking import save_clip


def test_tables_have_spanish_sheets_and_kmh():
    tables = build_tables(synthetic_clip(2.0))
    assert list(tables) == ["Resumen", "Jugadores", "Equipos"]
    players = tables["Jugadores"]
    assert set(players.Equipo) <= {"Local", "Visitante", "Árbitro", "Otro"}
    assert (players["Distancia (m)"].dropna() >= 0).all()
    assert "Aviso" in set(tables["Resumen"].Concepto)
    assert list(tables["Equipos"].Equipo) == ["Local", "Visitante"]


def test_xlsx_roundtrip(tmp_path):
    out = write_report(synthetic_clip(2.0), tmp_path / "r.xlsx")
    sheets = pd.read_excel(out, sheet_name=None)
    assert set(sheets) == {"Resumen", "Jugadores", "Equipos"}
    assert len(sheets["Jugadores"]) > 0


def test_csv_uses_semicolon_and_bom(tmp_path):
    out = write_report(synthetic_clip(1.0), tmp_path / "r.csv")
    raw = out.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and b";" in raw.splitlines()[0]


def test_rejects_other_extensions(tmp_path):
    with pytest.raises(ValueError):
        write_report(synthetic_clip(0.5), tmp_path / "r.txt")


def test_cli_report(tmp_path, capsys):
    save_clip(synthetic_clip(1.0), tmp_path / "clip")
    assert main(["report", str(tmp_path / "clip"), "-o", str(tmp_path / "x.xlsx")]) == 0
    assert (tmp_path / "x.xlsx").is_file()
    assert main(["report", str(tmp_path / "missing"), "-o", str(tmp_path / "y.xlsx")]) == 2
