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


def test_import_args_validation():
    with pytest.raises(ValueError):
        gui.import_args("metrica", " ", 0, 10, Path("x"))
    with pytest.raises(ValueError):
        gui.import_args("metrica", "1", 10, 10, Path("x"))
    assert gui.import_args("skillcorner", "7", 0, 5, Path("x"))[:3] == [
        "import",
        "skillcorner",
        "--match-id",
    ]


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
    assert "conexión" in gui._friendly_error("URLError: <urlopen error>")
