from pathlib import Path

import pytest

from pitch_replay import gui


def test_view_args_only_enabled_flags():
    args = gui.view_args(Path("c"), control=True, heatmap="home", labels="speed")
    assert args == ["view", "c", "--labels", "speed", "--control", "--heatmap", "home"]


def test_render_args_swaps_command_and_sets_size():
    args = gui.render_args(Path("c"), Path("o.mp4"), "1280x720", trails=True)
    assert args[0] == "render" and "--trails" in args
    assert args[-4:] == ["-o", "o.mp4", "--size", "1280x720"]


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


def test_cli_command_uses_module_when_not_frozen():
    assert gui.cli_command("stats", "x")[-3:] == ["pitch_replay.cli", "stats", "x"]


def test_friendly_error_for_network_failure():
    assert "demo sin conexión" in gui._friendly_error("URLError: <urlopen error>")
