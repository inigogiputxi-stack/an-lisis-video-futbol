

"""Pygame calibration editor with visible editing controls."""

from copy import deepcopy
from pathlib import Path
import os

import cv2
import numpy as np

from .video import VideoInfo, VideoReader
from .pitch_model import LANDMARKS, landmarks
from .calibration import (
    Calibration,
    Keyframe,
    load_calibration,
    save_calibration,
    camera_motion,
)
from .homography import CalibrationError, fit_homography, unproject, project


def canonical_landmarks(table=LANDMARKS):
    unique = {}
    for name, point in table.items():
        unique.setdefault(point, name)
    return list(unique.values())


class ImageViewport:
    """Invertible letterboxed image transform; pan is expressed in screen pixels."""

    def __init__(self, image_size, rect):
        self.image_size = np.array(image_size, dtype=float)
        self.rect = tuple(rect)
        self.centre = self.image_size / 2
        self.zoom = 1.0

    @property
    def scale(self):
        return (
            min(self.rect[2] / self.image_size[0], self.rect[3] / self.image_size[1])
            * self.zoom
        )

    def to_screen(self, point):
        x, y, w, h = self.rect
        return (
            np.array([x + w / 2, y + h / 2])
            + (np.asarray(point) - self.centre) * self.scale
        )

    def to_image(self, point):
        x, y, w, h = self.rect
        if not (x <= point[0] < x + w and y <= point[1] < y + h):
            return None
        p = (
            (np.asarray(point) - [x + w / 2, y + h / 2]) / self.scale
            + self.centre
        )
        return tuple(p) if ((p >= 0) & (p < self.image_size)).all() else None

    def zoom_at(self, point, factor):
        before = self.to_image(point)
        if before is None:
            return
        self.zoom = float(np.clip(self.zoom * factor, 1, 8))
        after = self.to_image(point)
        if after is not None:
            self.centre += np.array(before) - after

    def pan(self, dx, dy):
        self.centre -= np.array([dx, dy]) / self.scale


class CalibrationSession:
    def __init__(
        self,
        info: VideoInfo,
        every_s: float = 4.0,
        existing: Calibration | None = None,
    ):
        if not np.isfinite(every_s) or every_s <= 0:
            raise ValueError("every_s must be positive")

        self.info = info
        self.calibration = (
            deepcopy(existing)
            if existing
            else Calibration(str(info.path.resolve()), info.fps, 105.0, 68.0, [])
        )

        step = max(1, round(every_s * info.fps))
        frames = sorted(
            set(range(0, info.n_frames, step))
            | ({info.n_frames - 1} if info.n_frames else set())
        )

        if not existing:
            self.calibration.keyframes = [Keyframe(f, {}) for f in frames]

        self.calibration.keyframes.sort(key=lambda k: k.frame)
        self.keyframe_frames = sorted(
            k.frame for k in self.calibration.keyframes
        )

        self.current = 0
        self.active_landmark = next(iter(canonical_landmarks()))
        self._history = []
        self._status_cache = {}

    def select_landmark(self, name: str) -> None:
        if name not in LANDMARKS:
            raise ValueError(f"unknown landmark: {name}")

        self.active_landmark = next(
            n
            for n in canonical_landmarks()
            if LANDMARKS[n] == LANDMARKS[name]
        )

    def cycle_landmark(self):
        names = canonical_landmarks()

        if self.active_landmark not in names:
            self.active_landmark = names[0]
            return

        self.active_landmark = names[
            (names.index(self.active_landmark) + 1) % len(names)
        ]

    def _remember(self):
        self._history.append(
            (
                self.current,
                deepcopy(self.calibration.keyframes[self.current]),
                self.active_landmark,
            )
        )

    def undo(self):
        if (
            self._history
            and self._history[-1][1].frame
            == self.keyframe_frames[self.current]
        ):
            _, k, active = self._history.pop()
            self.calibration.keyframes[self.current] = k
            self.active_landmark = active
            self._status_cache.clear()

    def accept_keyframe(self):
        if not self.keyframe_frames:
            return

        k = self.calibration.keyframes[self.current]
        self._remember()
        k.confirmed = list(k.points)
        self._status_cache.clear()

    def nudge(self, dx, dy):
        k = self.calibration.keyframes[self.current]

        if self.active_landmark in k.points:
            active = self.active_landmark
            self.place(
                *(np.array(k.points[active]) + [dx, dy])
            )
            self.active_landmark = active

    def place(self, px: float, py: float) -> None:
        if not self.keyframe_frames or self.active_landmark is None:
            return

        if not np.isfinite([px, py]).all():
            raise ValueError("pixel position must be finite")

        self._remember()

        k = self.calibration.keyframes[self.current]
        points = k.points

        points[self.active_landmark] = (float(px), float(py))

        if (
            k.confirmed is not None
            and self.active_landmark not in k.confirmed
        ):
            k.confirmed.append(self.active_landmark)

        names = canonical_landmarks()
        start = names.index(self.active_landmark) + 1

        self.active_landmark = next(
            (
                n
                for n in names[start:] + names[:start]
                if n not in points
            ),
            None,
        )

        self._status_cache.clear()

    def remove(self, name: str) -> None:
        if not self.keyframe_frames or name is None:
            return

        self._remember()

        k = self.calibration.keyframes[self.current]
        k.points.pop(name, None)

        if k.confirmed is not None and name in k.confirmed:
            k.confirmed.remove(name)

        self.active_landmark = name
        self._status_cache.clear()

    def clear_keyframe(self):
        """Remove every landmark from the current keyframe."""
        if not self.keyframe_frames:
            return

        self._remember()

        k = self.calibration.keyframes[self.current]
        k.points.clear()

        if k.confirmed is not None:
            k.confirmed.clear()

        self.active_landmark = canonical_landmarks()[0]
        self._status_cache.clear()

    def next_keyframe(self) -> None:
        self.current = min(
            self.current + 1,
            max(0, len(self.keyframe_frames) - 1),
        )

    def prev_keyframe(self) -> None:
        self.current = max(0, self.current - 1)

    def add_keyframe(self, frame: int) -> None:
        if not 0 <= frame < self.info.n_frames:
            raise ValueError("keyframe outside video")

        if frame not in self.keyframe_frames:
            self.calibration.keyframes.append(Keyframe(frame, {}))
            self.calibration.keyframes.sort(key=lambda k: k.frame)
            self.keyframe_frames = [
                k.frame for k in self.calibration.keyframes
            ]

        self.current = self.keyframe_frames.index(frame)
        self._status_cache.clear()

    def remove_keyframe(self, frame: int) -> None:
        if (
            frame not in self.keyframe_frames
            or len(self.keyframe_frames) <= 1
        ):
            return

        self.calibration.keyframes = [
            k
            for k in self.calibration.keyframes
            if k.frame != frame
        ]

        self.keyframe_frames = [
            k.frame for k in self.calibration.keyframes
        ]

        self.current = min(
            self.current,
            len(self.keyframe_frames) - 1,
        )
        self._status_cache.clear()

    def place_on_frame(self, frame: int, px: float, py: float) -> None:
        self.add_keyframe(frame)
        self.place(px, py)

    def remove_on_frame(self, frame: int, name: str) -> None:
        if (
            self.keyframe_frames
            and frame == self.keyframe_frames[self.current]
        ):
            self.remove(name)

    def status(self) -> dict:
        result = {}

        table = landmarks(
            self.calibration.pitch_length,
            self.calibration.pitch_width,
        )

        for k in self.calibration.keyframes:
            stamp = (
                tuple(k.points.items()),
                None if k.confirmed is None else tuple(k.confirmed),
            )

            if stamp not in self._status_cache:
                points = k.confirmed_points()

                state = (
                    "empty"
                    if not k.points
                    else "pre-placed"
                    if not points
                    else "rejected"
                )

                try:
                    if len(points) < 4:
                        raise CalibrationError(
                            "at least four confirmed landmarks required"
                        )

                    fit = fit_homography(
                        list(points.values()),
                        [table[n] for n in points],
                    )

                    if (
                        not np.isnan(fit.residual_m)
                        and fit.residual_m > 3
                    ):
                        raise CalibrationError(
                            f"leave-one-out error {fit.residual_m:.2f} m exceeds 3 m"
                        )

                    value = {
                        "n_points": len(points),
                        "residual_m": fit.residual_m,
                        "error": None,
                        "state": "fitted",
                        "H": fit.H,
                    }

                except (CalibrationError, KeyError) as exc:
                    value = {
                        "n_points": len(points),
                        "residual_m": None,
                        "error": str(exc),
                        "state": state,
                        "H": None,
                    }

                self._status_cache[stamp] = value

            result[k.frame] = self._status_cache[stamp]

        return result

    def to_calibration(self) -> Calibration:
        return deepcopy(self.calibration)


def template_lines(length=105.0, width=68.0):
    lines = [
        [
            (-length / 2, -width / 2),
            (length / 2, -width / 2),
            (length / 2, width / 2),
            (-length / 2, width / 2),
            (-length / 2, -width / 2),
        ],
        [(0, -width / 2), (0, width / 2)],
    ]

    angles = np.linspace(0, 2 * np.pi, 100)
    lines.append(
        np.column_stack(
            (9.15 * np.cos(angles), 9.15 * np.sin(angles))
        )
    )

    for s in (-1, 1):
        for d, w in ((16.5, 20.16), (5.5, 9.16)):
            lines.append(
                [
                    (s * length / 2, -w),
                    (s * (length / 2 - d), -w),
                    (s * (length / 2 - d), w),
                    (s * length / 2, w),
                ]
            )

    return lines


def preplace(session, reader, previous):
    """Propagate clicks into an empty next keyframe."""

    old, new = (
        session.calibration.keyframes[previous],
        session.calibration.keyframes[session.current],
    )

    if (
        new.points
        or len(old.points) < 4
        or new.frame <= old.frame
    ):
        return

    points = np.array(
        list(old.points.values()),
        dtype=float,
    )

    image = reader.read(old.frame)

    for frame in range(old.frame + 1, new.frame + 1):
        current = reader.read(frame)
        A = camera_motion(image, current)

        if A is None:
            return

        points = project(A, points)
        image = current

    new.points = dict(
        zip(old.points, map(tuple, points))
    )

    # Automatically propagated points are marked as confirmed.
    new.confirmed = list(new.points)


def run_calibrate(
    video: Path,
    out: Path,
    every_s: float = 4.0,
    max_frames: int | None = None,
) -> None:
    with VideoReader(video) as reader:
        _run_calibrate(reader, out, every_s, max_frames)


def _run_calibrate(reader, out, every_s=4.0, max_frames=None):
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

    import pygame

    existing = (
        load_calibration(out)
        if Path(out).exists()
        else None
    )

    info = reader.info

    if existing:
        existing.keyframes = [
            Keyframe(
                k.frame - reader.first,
                k.points,
                k.confirmed,
            )
            for k in existing.keyframes
            if reader.first <= k.frame < reader.first + info.n_frames
        ]

        if not existing.keyframes:
            existing = None

    session = CalibrationSession(info, every_s, existing)

    if not session.keyframe_frames:
        raise ValueError("nothing to calibrate")

    pygame.display.init()
    pygame.font.init()

    try:
        screen = pygame.display.set_mode(
            (1360, 820),
            pygame.RESIZABLE,
        )

        pygame.display.set_caption(
            "pitch-replay calibration — far/top is negative y"
        )

        font = pygame.font.Font(None, 20)
        clock = pygame.time.Clock()

        table = landmarks(
            session.calibration.pitch_length,
            session.calibration.pitch_width,
        )

        names = canonical_landmarks(table)

        drawn = 0
        running = True

        chosen = session.keyframe_frames[0]
        decoded_frame = None
        decoded = None

        view = ImageViewport(
            (info.width, info.height),
            (12, 70, 978, 550),
        )

        button_actions = [
            "DESHACER",
            "BORRAR PUNTO",
            "LIMPIAR TODO",
            "CONFIRMAR",
            "GUARDAR",
        ]

        notice = ""
        notice_until = 0

        def show_notice(message, duration=7000):
            nonlocal notice, notice_until
            notice = message
            notice_until = pygame.time.get_ticks() + duration

        def confirm_current():
            session.accept_keyframe()
            current_frame = session.keyframe_frames[session.current]
            current_status = session.status()[current_frame]

            if current_status["state"] == "fitted":
                show_notice(
                    f"FOTOGRAMA {reader.first + current_frame} "
                    "CONFIRMADO Y CALIBRADO"
                )
            else:
                show_notice(
                    "FOTOGRAMA CONFIRMADO, PERO NO ES VÁLIDO: "
                    + (
                        current_status["error"]
                        or "faltan puntos válidos"
                    )
                )

        def save_and_close():
            nonlocal running

            problems = []

            for frame, st in session.status().items():
                real_frame = reader.first + frame

                if st["state"] != "fitted":
                    detail = (
                        st["error"]
                        or "calibración incompleta"
                    )
                    problems.append(
                        f"Fotograma {real_frame}: {detail}"
                    )
                    continue

                residual = st["residual_m"]

                if (
                    residual is not None
                    and np.isfinite(residual)
                    and residual > 3
                ):
                    problems.append(
                        f"Fotograma {real_frame}: error "
                        f"{residual:.2f} m (máximo permitido: 3 m)"
                    )

            if problems:
                message = "NO SE PUEDE GUARDAR — " + " | ".join(
                    problems[:2]
                )

                if len(problems) > 2:
                    message += (
                        f" | y {len(problems) - 2} fotogramas más"
                    )

                show_notice(message, 15000)
                return

            try:
                _save_session(session, reader, out)
            except Exception as exc:
                show_notice(
                    f"ERROR AL GUARDAR: {exc}",
                    15000,
                )
                return

            screen.fill((15, 25, 31))

            message = font.render(
                "CALIBRACIÓN GUARDADA CORRECTAMENTE",
                True,
                (120, 230, 150),
            )

            screen.blit(
                message,
                message.get_rect(
                    center=screen.get_rect().center
                ),
            )

            pygame.display.flip()
            pygame.time.wait(900)

            running = False

        while running and (
            max_frames is None or drawn < max_frames
        ):
            sw, sh = screen.get_size()

            view.rect = (
                12,
                70,
                max(160, sw - 370),
                max(120, sh - 270),
            )

            dc = (sw - 178, 290)
            ds = min(3.0, (sh - 270) / 80)

            diagram = {
                n: (
                    round(dc[0] + table[n][0] * ds),
                    round(dc[1] + table[n][1] * ds),
                )
                for n in names
            }

            button_width = max(90, (sw - 40) // 5)
            button_rects = []

            for i, action in enumerate(button_actions):
                rect = pygame.Rect(
                    12 + i * (button_width + 4),
                    sh - 42,
                    button_width,
                    30,
                )
                button_rects.append((action, rect))

            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    save_and_close()

                elif event.type == pygame.VIDEORESIZE:
                    screen = pygame.display.set_mode(
                        (
                            max(800, event.w),
                            max(600, event.h),
                        ),
                        pygame.RESIZABLE,
                    )

                elif event.type == pygame.KEYDOWN:
                    key = event.key

                    if key in (pygame.K_s, pygame.K_ESCAPE):
                        save_and_close()

                    elif key == pygame.K_TAB:
                        session.cycle_landmark()

                    elif key == pygame.K_BACKSPACE:
                        if chosen == session.keyframe_frames[session.current]:
                            session.undo()

                    elif key == pygame.K_RETURN:
                        if chosen == session.keyframe_frames[session.current]:
                            confirm_current()

                    elif (
                        key in (
                            pygame.K_LEFT,
                            pygame.K_RIGHT,
                            pygame.K_UP,
                            pygame.K_DOWN,
                        )
                        and getattr(event, "mod", 0) & pygame.KMOD_SHIFT
                    ):
                        if chosen == session.keyframe_frames[session.current]:
                            session.nudge(
                                -1 if key == pygame.K_LEFT else
                                1 if key == pygame.K_RIGHT else 0,
                                -1 if key == pygame.K_UP else
                                1 if key == pygame.K_DOWN else 0,
                            )

                    elif key == pygame.K_DELETE:
                        session.remove_keyframe(chosen)
                        chosen = session.keyframe_frames[session.current]

                    elif key == pygame.K_LEFT:
                        session.prev_keyframe()
                        chosen = session.keyframe_frames[session.current]

                    elif key == pygame.K_RIGHT:
                        before = session.current
                        session.next_keyframe()
                        preplace(session, reader, before)
                        chosen = session.keyframe_frames[session.current]

                    elif key == pygame.K_LEFTBRACKET:
                        chosen = max(0, chosen - 1)

                    elif key == pygame.K_RIGHTBRACKET:
                        chosen = min(info.n_frames - 1, chosen + 1)

                    elif key == pygame.K_a:
                        session.add_keyframe(chosen)

                elif event.type == pygame.MOUSEWHEEL:
                    view.zoom_at(
                        pygame.mouse.get_pos(),
                        1.25 ** event.y,
                    )

                elif (
                    event.type == pygame.MOUSEMOTION
                    and getattr(event, "buttons", (0, 0, 0))[1]
                ):
                    view.pan(*event.rel)

                elif event.type == pygame.MOUSEBUTTONDOWN:

                    if event.button in (4, 5):
                        view.zoom_at(
                            event.pos,
                            1.25 if event.button == 4 else 0.8,
                        )

                    elif event.button == 1:
                        button_clicked = False

                        for action, rect in button_rects:
                            if rect.collidepoint(event.pos):
                                button_clicked = True

                                if action == "DESHACER":
                                    session.undo()

                                elif action == "BORRAR PUNTO":
                                    session.remove(
                                        session.active_landmark
                                    )

                                elif action == "LIMPIAR TODO":
                                    session.clear_keyframe()

                                elif action == "CONFIRMAR":
                                    confirm_current()

                                elif action == "GUARDAR":
                                    save_and_close()

                                break

                        if button_clicked:
                            continue

                        point = view.to_image(event.pos)

                        if point is not None:
                            session.place_on_frame(
                                chosen,
                                *point,
                            )

                        elif event.pos[0] > sw - 350:
                            name = min(
                                diagram,
                                key=lambda n: np.linalg.norm(
                                    np.array(diagram[n]) - event.pos
                                ),
                            )

                            if np.linalg.norm(
                                np.array(diagram[name]) - event.pos
                            ) < 20:
                                session.select_landmark(name)

            k = session.calibration.keyframes[session.current]

            if decoded_frame != chosen:
                decoded = reader.read(chosen).copy()
                decoded_frame = chosen

            statuses = session.status()
            status = statuses[k.frame]

            screen.fill((15, 25, 31))

            image = decoded.copy()

            if (
                chosen == k.frame
                and status["H"] is not None
            ):
                for line in template_lines(
                    session.calibration.pitch_length,
                    session.calibration.pitch_width,
                ):
                    pts = unproject(status["H"], line)

                    if np.isfinite(pts).all():
                        cv2.polylines(
                            image,
                            [
                                np.clip(
                                    pts,
                                    -100000,
                                    100000,
                                ).astype("int32")
                            ],
                            False,
                            (0, 255, 255),
                            2,
                            cv2.LINE_AA,
                        )

            x, y, w, h = view.rect

            origin = view.to_screen((0, 0)) - [x, y]

            affine = np.array(
                [
                    [view.scale, 0, origin[0]],
                    [0, view.scale, origin[1]],
                ]
            )

            pane = cv2.warpAffine(
                image,
                affine,
                (int(w), int(h)),
            )

            rgb = cv2.cvtColor(
                pane,
                cv2.COLOR_BGR2RGB,
            )

            screen.blit(
                pygame.image.frombuffer(
                    rgb,
                    (int(w), int(h)),
                    "RGB",
                ),
                (x, y),
            )

            if chosen == k.frame:
                screen.set_clip(
                    pygame.Rect(*view.rect)
                )

                for n, point in k.points.items():
                    pos = tuple(
                        map(round, view.to_screen(point))
                    )

                    confirmed = (
                        k.confirmed is None
                        or n in k.confirmed
                    )

                    colour = (
                        (255, 220, 65)
                        if confirmed
                        else (100, 190, 245)
                    )

                    pygame.draw.circle(
                        screen,
                        colour,
                        pos,
                        6,
                        0 if confirmed else 2,
                    )

                screen.set_clip(None)

            for line in template_lines():
                pygame.draw.lines(
                    screen,
                    (170, 200, 185),
                    False,
                    [
                        (
                            dc[0] + xx * ds,
                            dc[1] + yy * ds,
                        )
                        for xx, yy in line
                    ],
                    2,
                )

            for n, xy in diagram.items():
                pygame.draw.circle(
                    screen,
                    (
                        (255, 210, 65)
                        if n == session.active_landmark
                        else (220, 230, 225)
                    ),
                    xy,
                    7 if n == session.active_landmark else 4,
                )

            cursor = view.to_image(
                pygame.mouse.get_pos()
            )

            if cursor is not None:
                xx, yy = map(round, cursor)

                crop = cv2.getRectSubPix(
                    decoded,
                    (50, 50),
                    (float(xx), float(yy)),
                )

                loupe = cv2.cvtColor(
                    cv2.resize(crop, (150, 150)),
                    cv2.COLOR_BGR2RGB,
                )

                lp = (sw - 325, sh - 205)

                screen.blit(
                    pygame.image.frombuffer(
                        loupe,
                        (150, 150),
                        "RGB",
                    ),
                    lp,
                )

                pygame.draw.line(
                    screen,
                    (255, 210, 65),
                    (lp[0] + 75, lp[1]),
                    (lp[0] + 75, lp[1] + 150),
                )

                pygame.draw.line(
                    screen,
                    (255, 210, 65),
                    (lp[0], lp[1] + 75),
                    (lp[0] + 150, lp[1] + 75),
                )

            state = status["state"]

            detail = status["error"] or (
                "error unknown (four points)"
                if status["residual_m"] is None
                or np.isnan(status["residual_m"])
                else f"error {status['residual_m']:.2f} m"
            )

            labels = [
                (
                    f"Frame {reader.first + chosen} | "
                    f"keyframe {session.current + 1} of "
                    f"{len(session.keyframe_frames)} | "
                    f"{state}: {detail}",
                    (12, 15),
                ),
                (
                    f"Active landmark: "
                    f"{session.active_landmark or 'ALL POINTS PLACED'}",
                    (12, 40),
                ),
                (
                    "Tab: next landmark | Shift+arrows: adjust point | "
                    "Enter: confirm",
                    (12, sh - 100),
                ),
                (
                    "Left/Right: keyframe | [ / ]: preview | "
                    "A: add | Delete: skip keyframe",
                    (12, sh - 75),
                ),
                (
                    "Wheel: zoom | Middle mouse: pan | "
                    "Yellow: confirmed | Blue: pending",
                    (12, sh - 50),
                ),
            ]

            cell = max(
                1,
                (sw - 30) / len(session.keyframe_frames),
            )

            palette = {
                "empty": (80, 90, 100),
                "pre-placed": (75, 150, 210),
                "fitted": (70, 190, 120),
                "rejected": (220, 85, 75),
            }

            for i, anchor in enumerate(
                session.calibration.keyframes
            ):
                st = statuses[anchor.frame]

                pygame.draw.rect(
                    screen,
                    palette[st["state"]],
                    pygame.Rect(
                        12 + i * cell,
                        sh - 155,
                        max(1, cell - 3),
                        30,
                    ),
                    0 if i != session.current else 3,
                )

                if cell > 55:
                    screen.blit(
                        font.render(
                            f"{reader.first + anchor.frame} "
                            f"{st['state']}",
                            True,
                            (240, 240, 240),
                        ),
                        (15 + i * cell, sh - 150),
                    )

            for label_text, xy in labels:
                screen.blit(
                    font.render(
                        label_text,
                        True,
                        (230, 238, 240),
                    ),
                    xy,
                )

            if notice and pygame.time.get_ticks() < notice_until:
                is_error = (
                    notice.startswith("NO SE PUEDE")
                    or notice.startswith("ERROR")
                    or "NO ES VÁLIDO" in notice
                )

                notice_colour = (
                    (255, 150, 125)
                    if is_error
                    else (130, 235, 160)
                )

                notice_surface = font.render(
                    notice[:180],
                    True,
                    notice_colour,
                )

                notice_bg = pygame.Rect(
                    12,
                    sh - 190,
                    min(sw - 24, notice_surface.get_width() + 20),
                    28,
                )

                pygame.draw.rect(
                    screen,
                    (65, 35, 35)
                    if is_error
                    else (30, 65, 45),
                    notice_bg,
                    border_radius=5,
                )

                screen.blit(
                    notice_surface,
                    (notice_bg.x + 10, notice_bg.y + 6),
                )

            for action, rect in button_rects:
                pygame.draw.rect(
                    screen,
                    (55, 85, 100),
                    rect,
                    border_radius=5,
                )

                pygame.draw.rect(
                    screen,
                    (160, 185, 195),
                    rect,
                    1,
                    border_radius=5,
                )

                rendered = font.render(
                    action,
                    True,
                    (255, 255, 255),
                )

                screen.blit(
                    rendered,
                    rendered.get_rect(center=rect.center),
                )

            pygame.display.flip()

            drawn += 1
            clock.tick(30)

        # No guardar automáticamente al terminar el bucle.
        # El guardado solo se realiza tras superar la validación.

    finally:
        pygame.display.quit()
        pygame.font.quit()


def _save_session(session, reader, out):
    c = session.to_calibration()

    for k in c.keyframes:
        k.frame += reader.first

    if Path(out).exists():
        old = load_calibration(out)

        c.keyframes.extend(
            k
            for k in old.keyframes
            if not (
                reader.first
                <= k.frame
                < reader.first + reader.info.n_frames
            )
        )

        c.keyframes.sort(key=lambda k: k.frame)

    save_calibration(c, Path(out))
