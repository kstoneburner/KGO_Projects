"""RTSP ring buffer and shared program (live / frozen / replay) state."""

from __future__ import annotations

import os
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Iterator, Literal

BUFFER_MAX_MS = float(os.environ.get("BUFFER_MAX_MS", "300000"))
BUFFER_MIN_INTERVAL_MS = float(os.environ.get("BUFFER_MIN_INTERVAL_MS", "16"))
MAX_PROGRAM_FRAME_BYTES = int(os.environ.get("MAX_PROGRAM_FRAME_BYTES", "10485760"))

ProgramMode = Literal["live", "frozen", "replay"]


@dataclass(frozen=True)
class BufferedFrame:
    t_ms: float
    jpeg: bytes


class FrameRingBuffer:
    def __init__(self, max_age_ms: float, min_interval_ms: float) -> None:
        self._max_age_ms = max_age_ms
        self._min_interval_ms = min_interval_ms
        self._lock = threading.Lock()
        self._frames: deque[BufferedFrame] = deque()
        self._last_store_ms = 0.0

    def append(self, jpeg: bytes, t_ms: float | None = None) -> None:
        now = t_ms if t_ms is not None else time.monotonic() * 1000.0
        with self._lock:
            if self._frames and now - self._last_store_ms < self._min_interval_ms:
                return
            self._last_store_ms = now
            self._frames.append(BufferedFrame(now, jpeg))
            self._evict(now)

    def _evict(self, now_ms: float) -> None:
        while self._frames and now_ms - self._frames[0].t_ms > self._max_age_ms:
            self._frames.popleft()

    def anchor_time_for_now(self) -> float:
        with self._lock:
            if self._frames:
                return self._frames[-1].t_ms
        return time.monotonic() * 1000.0

    def frames_from(self, anchor_ms: float) -> list[BufferedFrame]:
        with self._lock:
            return [f for f in self._frames if f.t_ms >= anchor_ms]

    def nearest_frame_at(self, t_ms: float) -> BufferedFrame | None:
        with self._lock:
            best: BufferedFrame | None = None
            for frame in self._frames:
                if frame.t_ms <= t_ms:
                    best = frame
                else:
                    break
            return best

    def replay_duration_sec(self, anchor_ms: float) -> float:
        frames = self.frames_from(anchor_ms)
        if len(frames) < 2:
            return 0.0
        return max(0.0, (frames[-1].t_ms - frames[0].t_ms) / 1000.0) + (1.0 / 30.0)

    def iter_replay(self, anchor_ms: float) -> Iterator[tuple[BufferedFrame, float]]:
        """Yield (frame, sleep_seconds_before_next)."""
        frames = self.frames_from(anchor_ms)
        if not frames:
            return
        for i, frame in enumerate(frames):
            if i + 1 < len(frames):
                delta = (frames[i + 1].t_ms - frame.t_ms) / 1000.0
                sleep_s = min(max(delta, 0.001), 0.5)
            else:
                sleep_s = 1.0 / 30.0
            yield frame, sleep_s


class ProgramState:
    def __init__(self, buffer: FrameRingBuffer) -> None:
        self._buffer = buffer
        self._lock = threading.Lock()
        self.mode: ProgramMode = "live"
        self.freeze_anchor_ms: float | None = None
        self.program_frame: bytes | None = None
        self.frame_revision: int = 0
        self.transport_playing: bool = False
        self.replay_cursor_ms: float | None = None

    def public_dict(self) -> dict:
        with self._lock:
            return {
                "mode": self.mode,
                "transport_playing": self.transport_playing,
                "freeze_anchor_ms": self.freeze_anchor_ms,
                "replay_cursor_ms": self.replay_cursor_ms,
                "frame_revision": self.frame_revision,
            }

    def set_live(self) -> dict:
        with self._lock:
            self.mode = "live"
            self.freeze_anchor_ms = None
            self.replay_cursor_ms = None
        return self.public_dict()

    def set_frozen(self, jpeg: bytes, anchor_ms: float) -> dict:
        if len(jpeg) > MAX_PROGRAM_FRAME_BYTES:
            raise ValueError("frame too large")
        with self._lock:
            self.program_frame = jpeg
            self.frame_revision += 1
            self.mode = "frozen"
            self.freeze_anchor_ms = anchor_ms
            self.replay_cursor_ms = anchor_ms
        return self.public_dict()

    def pause_replay_to_frozen(self, jpeg: bytes, cursor_ms: float) -> dict:
        if len(jpeg) > MAX_PROGRAM_FRAME_BYTES:
            raise ValueError("frame too large")
        with self._lock:
            self.program_frame = jpeg
            self.frame_revision += 1
            self.mode = "frozen"
            self.replay_cursor_ms = cursor_ms
        return self.public_dict()

    def set_replay(self) -> dict:
        with self._lock:
            start_ms = self.replay_cursor_ms
            if start_ms is None:
                start_ms = self.freeze_anchor_ms
            if start_ms is None:
                start_ms = self._buffer.anchor_time_for_now()
            self.replay_cursor_ms = start_ms
            self.mode = "replay"
        return self.public_dict()

    def is_mode_replay(self) -> bool:
        with self._lock:
            return self.mode == "replay"

    def update_replay_cursor(self, t_ms: float) -> None:
        with self._lock:
            self.replay_cursor_ms = t_ms

    def get_replay_from_ms(self) -> float | None:
        with self._lock:
            if self.replay_cursor_ms is not None:
                return self.replay_cursor_ms
            return self.freeze_anchor_ms

    def get_frame(self) -> tuple[bytes | None, int]:
        with self._lock:
            return self.program_frame, self.frame_revision

    def get_replay_anchor(self) -> float | None:
        with self._lock:
            return self.freeze_anchor_ms

    def set_transport_playing(self, playing: bool) -> dict:
        with self._lock:
            self.transport_playing = playing
        return self.public_dict()

    def replay_duration_sec(self) -> float:
        with self._lock:
            anchor = self.freeze_anchor_ms
        if anchor is None:
            return 0.0
        return self._buffer.replay_duration_sec(anchor)


ring_buffer = FrameRingBuffer(BUFFER_MAX_MS, BUFFER_MIN_INTERVAL_MS)
program = ProgramState(ring_buffer)
