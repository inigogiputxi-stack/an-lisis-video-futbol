import sys
import types
from pathlib import Path

import pytest

from pitch_replay.cli import main
from pitch_replay.fetch import download_video, is_url
from pitch_replay.timeparse import format_time, parse_time


@pytest.mark.parametrize(
    "text,seconds",
    [("1:02:03", 3723), ("02:03", 123), ("90", 90), ("90,5", 90.5), (" 0:00:10.5 ", 10.5)],
)
def test_parse_time(text, seconds):
    assert parse_time(text) == seconds


@pytest.mark.parametrize("text", ["", "a", "1:75", "1:2:3:4", "-5", "1:-3"])
def test_parse_time_rejects(text):
    with pytest.raises(ValueError):
        parse_time(text)


def test_format_time():
    assert format_time(3723.4) == "01:02:03"
    assert format_time(-3) == "00:00:00"
    assert format_time(parse_time("00:59:59")) == "00:59:59"


def test_cli_accepts_hh_mm_ss(tmp_path):
    from pitch_replay.synthetic import synthetic_clip
    from pitch_replay.tracking import save_clip

    save_clip(synthetic_clip(3.0), tmp_path / "c")
    out = tmp_path / "v.mp4"
    args = ["render", str(tmp_path / "c"), "-o", str(out), "--size", "320x180"]
    assert main([*args, "--start", "0:00:01", "--end", "00:02"]) == 0
    assert main([*args, "--start", "1:99"]) == 2


def test_is_url():
    assert is_url("https://www.youtube.com/watch?v=x") and is_url("HTTP://a.b/c")
    assert not is_url("C:\\videos\\a.mp4") and not is_url("ftp://x") and not is_url("youtube.com")


def test_download_video_with_fake_yt_dlp(tmp_path, monkeypatch):
    seen = {}
    video = tmp_path / "descargas" / "Partido [abc].mp4"

    class DownloadError(Exception):
        pass

    class FakeYDL:
        def __init__(self, options):
            seen.update(options)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def extract_info(self, url, download):
            seen["url"] = url
            video.write_bytes(b"data")
            return {"requested_downloads": [{"filepath": str(video)}]}

    fake = types.SimpleNamespace(YoutubeDL=FakeYDL, utils=types.SimpleNamespace(DownloadError=DownloadError))
    monkeypatch.setitem(sys.modules, "yt_dlp", fake)
    path = download_video("https://youtu.be/abc", tmp_path / "descargas", 720)
    assert path == video and seen["url"] == "https://youtu.be/abc"
    assert "720" in seen["format"] and seen["merge_output_format"] == "mp4"
    assert seen["noplaylist"] is True and Path(seen["ffmpeg_location"]).name
    assert seen["restrictfilenames"] is True and seen["noprogress"] is True


def test_download_video_errors(tmp_path, monkeypatch):
    with pytest.raises(ValueError):
        download_video("no es un enlace", tmp_path)

    class DownloadError(Exception):
        pass

    class FailingYDL:
        def __init__(self, options):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def extract_info(self, url, download):
            raise DownloadError("Video unavailable")

    fake = types.SimpleNamespace(YoutubeDL=FailingYDL, utils=types.SimpleNamespace(DownloadError=DownloadError))
    monkeypatch.setitem(sys.modules, "yt_dlp", fake)
    with pytest.raises(RuntimeError, match="No se pudo descargar"):
        download_video("https://youtu.be/x", tmp_path)
    assert main(["fetch", "ftp://x", "-o", str(tmp_path)]) == 2


def test_cli_streams_survive_emoji_on_cp1252_pipes(monkeypatch):
    import io

    from pitch_replay import cli

    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", stream)
    monkeypatch.setattr(sys, "stderr", stream)
    cli._utf8_streams()
    print("\U0001f534 EN VIVO ñ")
    stream.flush()
    assert raw.getvalue().decode("utf-8").startswith("\U0001f534")


def test_download_video_reports_progress_and_defaults_to_720(tmp_path, monkeypatch):
    seen = {}

    class DownloadError(Exception):
        pass

    class FakeYDL:
        def __init__(self, options):
            seen.update(options)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def extract_info(self, url, download):
            hook = seen["progress_hooks"][0]
            for done in (0, 250, 250, 500, 1000):
                hook({"status": "downloading", "downloaded_bytes": done, "total_bytes": 1000})
            hook({"status": "downloading", "downloaded_bytes": 5})  # sin total: se ignora
            hook({"status": "finished", "downloaded_bytes": 1000, "total_bytes": 1000})
            (tmp_path / "v.mp4").write_bytes(b"x")
            return {"requested_downloads": [{"filepath": str(tmp_path / "v.mp4")}]}

    fake = types.SimpleNamespace(YoutubeDL=FakeYDL, utils=types.SimpleNamespace(DownloadError=DownloadError))
    monkeypatch.setitem(sys.modules, "yt_dlp", fake)
    percents = []
    download_video("https://youtu.be/x", tmp_path, on_progress=percents.append)
    assert percents == [0, 25, 50, 100]
    assert "720" in seen["format"]
