
"""Seekable, window-relative BGR video reader with decode recovery."""

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Iterator
import time

import cv2
import numpy as np

from ..tracking import frame_range


@dataclass(frozen=True)
class VideoInfo:
    path: Path
    fps: float
    n_frames: int
    width: int
    height: int


class VideoReader:
    def __init__(
        self,
        path: Path,
        start_s: float = 0.0,
        end_s: float | None = None,
    ):
        self.path = Path(path)
        self._cap = cv2.VideoCapture(str(self.path))

        if not self._cap.isOpened():
            self._cap.release()
            raise ValueError(f"Unreadable video: {self.path}")

        fps = self._cap.get(cv2.CAP_PROP_FPS)

        if not np.isfinite(fps) or fps <= 0:
            self.close()
            raise ValueError(f"Unreadable video frame rate: {self.path}")

        n = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT))

        try:
            self.first, stop = frame_range(n, fps, start_s, end_s)
        except Exception:
            self.close()
            raise

        self.info = VideoInfo(
            self.path,
            fps,
            stop - self.first,
            int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        )

        self._next = -1
        self._last_source = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def _open_capture(self):
        """Reopen the video decoder after a read failure."""
        if self._cap is not None:
            self._cap.release()

        self._cap = cv2.VideoCapture(str(self.path))

        if not self._cap.isOpened():
            raise ValueError(
                f"Could not reopen video after decode failure: {self.path}"
            )

    def _seek_and_read(self, source: int):
        """Seek to an absolute frame and attempt to decode it."""
        self._cap.set(cv2.CAP_PROP_POS_FRAMES, source)
        return self._cap.read()

    def read(self, frame: int) -> np.ndarray:
        if not 0 <= frame < self.info.n_frames:
            raise IndexError(f"frame outside video window: {frame}")

        source = self.first + frame

        # Normal sequential read when the decoder is already at the
        # requested frame.
        if self._next == source:
            ok, image = self._cap.read()
        else:
            ok, image = self._seek_and_read(source)

        # If decoding fails, retry from a fresh decoder.
        if not ok or image is None:
            time.sleep(0.05)
            self._open_capture()
            ok, image = self._seek_and_read(source)

        # A second independent attempt helps with occasional seek issues.
        if not ok or image is None:
            time.sleep(0.10)
            ok, image = self._seek_and_read(source)

        if (
            not ok
            or image is None
            or not isinstance(image, np.ndarray)
            or image.size == 0
            or image.ndim != 3
        ):
            self._next = -1
            self._last_source = None

            raise ValueError(
                f"Cannot decode video frame {source} after retries: "
                f"{self.path}"
            )

        self._next = source + 1
        self._last_source = source

        return image

    def __iter__(self) -> Iterator[tuple[int, np.ndarray]]:
        for frame in range(self.info.n_frames):
            yield frame, self.read(frame)

