import json
from pathlib import Path

import pytest

from pitch_replay import gui
from pitch_replay.synthetic import synthetic_clip
from pitch_replay.tracking import save_clip


def test_view_args_only_enabled_flags():
    args = gui.view_args(Path("c"), control=True, heatmap="home", labels="speed")
    assert args == ["view", "c", "--labels", "speed", "--control", "--heatmap", "home"]


def test_render_args_swaps_command_size_and_range():
    args = gui.render_args(Path("c"), Path("o.mp4"), "1280x720", trails=True, start=5, end=65)
    assert args[0] == "render" and "--trails" in args
    assert args[-8:] == ["-o", "o.mp4", "--size", "1280x720", "--start", "5", "--end", "65"]
    assert "--start" not in gui.render_args(Path("c"), Path("o.mp4"), "1280x720")
    with pytest.raises(ValueError):
        gui.render_args(Path("c"), Path("o.mp4"), "1280x720", start=9, end=9)




def test_classify_source(tmp_path):
    clip = tmp_path / "clip"
    save_clip(synthetic_clip(0.5), clip)
    video = tmp_path / "partido.MP4"
    video.write_bytes(b"x")
    (tmp_path / "vacia").mkdir()
    (tmp_path / "notas.txt").write_text("x")
    assert gui.classify_source(str(clip)) == ("clip", str(clip))
    assert gui.classify_source(f'"{video}"') == ("video", str(video))
    assert gui.classify_source(" https://youtu.be/abc ") == ("url", "https://youtu.be/abc")
    for bad in ("", str(tmp_path / "nada"), str(tmp_path / "vacia"), str(tmp_path / "notas.txt")):
        with pytest.raises(ValueError):
            gui.classify_source(bad)


def test_clip_summary_uses_hh_mm_ss(tmp_path):
    save_clip(synthetic_clip(2.0), tmp_path)
    meta = json.loads((tmp_path / "match.json").read_text())
    summary = gui.clip_summary(tmp_path)
    assert summary.endswith("· 00:00:02") and meta["home"]["name"] in summary


def test_cli_command_uses_module_when_not_frozen():
    assert gui.cli_command("stats", "x")[-3:] == ["pitch_replay.cli", "stats", "x"]


def test_friendly_error_for_network_failure():
    assert "internet" in gui._friendly_error("URLError: <urlopen error>")


def test_fetch_args_include_quality_and_default_720():
    assert gui.fetch_args("https://x.y/v", Path("v"), 360)[-2:] == ["--max-height", "360"]
    assert gui.fetch_args("https://x.y/v", Path("v"))[-1] == "720"
    assert 720 in gui.QUALITIES.values() and 1080 in gui.QUALITIES.values()


def test_progress_percent_parsing():
    assert gui.progress_percent("PROGRESO 42\n") == 42
    assert gui.progress_percent("PROGRESO 250") == 100
    assert gui.progress_percent("\r\x1b[K[download] 4.4% of 22KiB PROGRESO 4\n") == 4
    for other in ("C:\\videos\\a.mp4", "PROGRESO x", "PROGRESO", ""):
        assert gui.progress_percent(other) is None


def test_clean_path_line_strips_ansi_and_blank_lines():
    assert gui.clean_path_line("\x1b[K/tmp/v [a].mp4\r\n\n") == "/tmp/v [a].mp4"
    with pytest.raises(ValueError):
        gui.clean_path_line(" \n ")




def test_run_streaming_reports_progress_and_keeps_last_line(monkeypatch):
    import subprocess
    import sys

    script = (
        "import sys\n"
        "print('PROGRESO 10', flush=True)\n"
        "print('PROGRESO 100', flush=True)\n"
        "print('C:/videos/partido.mp4')\n"
        "print('aviso', file=sys.stderr)\n"
    )
    monkeypatch.setattr(
        gui,
        "_popen",
        lambda args, **kw: subprocess.Popen(
            [sys.executable, "-c", script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ),
    )
    seen = []
    out, err, code = gui.run_streaming(["fetch"], seen.append)
    assert seen == [10, 100] and code == 0
    assert out.strip().splitlines()[-1] == "C:/videos/partido.mp4"
    assert "aviso" in err and "PROGRESO" not in out


def test_parse_stage_translates_and_computes_percent():
    assert gui.parse_stage("detections: 50/200\n") == ("Detectando jugadores y balón", 25)
    assert gui.parse_stage("people tracks (1.234s): 10/10") == ("Siguiendo a los jugadores", 100)
    assert gui.parse_stage("etapa nueva: 0/0") == ("etapa nueva", 100)
    for other in ("C:/clips/a", "usable 10/20; people tracks 3", "PROGRESO 4", ""):
        assert gui.parse_stage(other) is None


def test_project_paths_are_ascii_and_keyed_by_window(tmp_path, monkeypatch):
    monkeypatch.setattr(gui, "workspace", lambda: tmp_path)
    video = Path("C:/Vídeos/🔴 EN VIVO Ñandú [x].mp4")
    folder = gui.project_dir(video)
    assert folder.parent == tmp_path / "projects" and folder.name.isascii()
    assert gui.calibration_path(video, 0, 60).name == "calibracion_000000-000100.json"
    assert gui.clip_folder(video, 3600, 3660).name == "clip_010000-010100"
    assert gui.project_dir(Path("🔴.mp4")).name == "video"


def test_calibrate_and_extract_args():
    cal = gui.calibrate_args(Path("v.mp4"), 10, 70, Path("c.json"))
    assert cal == ["calibrate", "v.mp4", "-o", "c.json", "--start", "10", "--end", "70"]
    ext = gui.extract_args(Path("v.mp4"), 10, 70, Path("c.json"), Path("out"), "right", "cpu")
    assert ext[:6] == ["extract", "v.mp4", "-o", "out", "--calibration", "c.json"]
    assert ext[-4:] == ["--device", "cpu", "--home-attacks", "right"]
    assert "--home-attacks" not in gui.extract_args(Path("v"), 0, 5, Path("c"), Path("o"), None)
    with pytest.raises(ValueError):
        gui.calibrate_args(Path("v.mp4"), 60, 60, Path("c.json"))
    with pytest.raises(ValueError):
        gui.extract_args(Path("v.mp4"), 9, 3, Path("c.json"), Path("o"))


def test_extractor_command_frozen_needs_installed_exe(tmp_path, monkeypatch):
    monkeypatch.setattr(gui.sys, "frozen", True, raising=False)
    monkeypatch.setattr(gui.sys, "executable", str(tmp_path / "PitchReplay.exe"))
    assert gui.extractor_command("extract") is None and not gui.extractor_available()
    (tmp_path / "extractor").mkdir()
    exe = tmp_path / "extractor" / gui.EXTRACTOR_EXE
    exe.write_bytes(b"x")
    assert gui.extractor_command("extract", "v") == [str(exe), "extract", "v"]
    assert gui.extractor_available()


def test_extractor_command_from_source_uses_this_python(monkeypatch):
    monkeypatch.delattr(gui.sys, "frozen", raising=False)
    assert gui.extractor_command("calibrate")[-3:] == ["-m", "pitch_replay.cli", "calibrate"] or \
        gui.extractor_command("calibrate")[-2:] == ["pitch_replay.cli", "calibrate"]


def test_popen_without_extractor_raises_friendly_oserror(monkeypatch):
    monkeypatch.setattr(gui, "extractor_command", lambda *a: None)
    with pytest.raises(OSError, match="extractor no está instalado"):
        gui._popen(["extract"], extractor=True)
    assert "no está instalado" in gui._friendly_error('Install extraction support: pip install "pitch-replay[extract]"')


def test_run_streaming_reports_extractor_stages(monkeypatch):
    import subprocess
    import sys

    script = (
        "print('segments: 0/100', flush=True)\n"
        "print('detections: 50/100', flush=True)\n"
        "print('detections (3.2s): 100/100', flush=True)\n"
        "print('usable 90/100; people tracks 22')\n"
    )
    monkeypatch.setattr(
        gui, "_popen",
        lambda args, extractor=False, **kw: subprocess.Popen(
            [sys.executable, "-c", script], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        ),
    )
    stages = []
    out, err, code = gui.run_streaming(["extract"], on_stage=lambda s, p: stages.append((s, p)), extractor=True)
    assert stages == [
        ("Buscando cortes de cámara", 0),
        ("Detectando jugadores y balón", 50),
        ("Detectando jugadores y balón", 100),
    ]
    assert code == 0 and out.strip() == "usable 90/100; people tracks 22"
