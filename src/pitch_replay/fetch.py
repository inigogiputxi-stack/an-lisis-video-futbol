"""Descarga de un vídeo desde un enlace (YouTube y otras webs que soporte yt-dlp)."""

from pathlib import Path
import re

VIDEO_SUFFIXES = (".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".ts")


def is_url(text: str) -> bool:
    return re.match(r"https?://\S+$", text.strip(), re.IGNORECASE) is not None


def download_video(
    url: str, folder: Path, max_height: int = 720, on_progress=None
) -> Path:
    """Descarga el vídeo (MP4, hasta max_height) y devuelve la ruta del archivo.

    ``on_progress(pct)`` recibe un entero 0-100 (se repite al pasar del vídeo al audio).

    El derecho a usar esa grabación es responsabilidad de quien la descarga.
    """
    url = url.strip()
    if not is_url(url):
        raise ValueError("el enlace debe empezar por http:// o https://")
    try:
        import yt_dlp
    except ImportError:
        raise RuntimeError("falta el componente yt-dlp (pip install yt-dlp)") from None
    import imageio_ffmpeg

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    last = {"pct": -1}

    def hook(info):
        if on_progress is None or info.get("status") != "downloading":
            return
        total = info.get("total_bytes") or info.get("total_bytes_estimate")
        if not total:
            return
        pct = min(100, int(100 * info.get("downloaded_bytes", 0) / total))
        if pct != last["pct"]:
            last["pct"] = pct
            on_progress(pct)

    options = {
        "progress_hooks": [hook],
        "format": f"bv*[height<={max_height}]+ba/b[height<={max_height}]/b",
        "merge_output_format": "mp4",
        "outtmpl": str(folder / "%(title).80B [%(id)s].%(ext)s"),
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "restrictfilenames": True,  # solo ASCII: sin emojis ni caracteres raros
        "noplaylist": True,
        "quiet": True,
        "noprogress": True,  # la barra propia de yt-dlp ensucia la salida
        "no_warnings": True,
        "no_color": True,
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            downloads = info.get("requested_downloads") or []
            path = Path(downloads[0]["filepath"]) if downloads else Path(
                ydl.prepare_filename(info)
            )
    except yt_dlp.utils.DownloadError as exc:
        raise RuntimeError(f"No se pudo descargar el vídeo: {exc}") from None
    if not path.is_file():
        raise RuntimeError("La descarga terminó pero no encuentro el archivo.")
    return path
