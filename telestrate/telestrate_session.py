"""Single-room telestration session and WebSocket fan-out."""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any, Literal

from fastapi import WebSocket
from pydantic import BaseModel, Field, ValidationError

from video_program import program, ring_buffer

MAX_POINTS_PER_MESSAGE = 32
MAX_COMMITTED_STROKES = 5000
MAX_POINTS_PER_STROKE = 50_000


class StrokeStartIn(BaseModel):
    type: Literal["stroke_start"] = "stroke_start"
    stroke_id: str = Field(min_length=1, max_length=64)
    color: str = Field(min_length=1, max_length=32)
    width: float = Field(gt=0, le=0.25)
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)


class StrokePointsIn(BaseModel):
    type: Literal["stroke_points"] = "stroke_points"
    stroke_id: str = Field(min_length=1, max_length=64)
    points: list[list[float]] = Field(min_length=1, max_length=MAX_POINTS_PER_MESSAGE)


class StrokeEndIn(BaseModel):
    type: Literal["stroke_end"] = "stroke_end"
    stroke_id: str = Field(min_length=1, max_length=64)


class ClearOverlayIn(BaseModel):
    type: Literal["clear_overlay"] = "clear_overlay"


class UndoStrokeIn(BaseModel):
    type: Literal["undo_stroke"] = "undo_stroke"


class ProgramGoLiveIn(BaseModel):
    type: Literal["program_go_live"] = "program_go_live"


class ProgramStartReplayIn(BaseModel):
    type: Literal["program_start_replay"] = "program_start_replay"


class ProgramPauseReplayIn(BaseModel):
    type: Literal["program_pause_replay"] = "program_pause_replay"


class RossTalkTransportIn(BaseModel):
    type: Literal["rosstalk_transport"] = "rosstalk_transport"
    action: Literal["play", "pause"]


@dataclass
class Peer:
    websocket: WebSocket
    client_id: str
    role: Literal["client", "display"]


@dataclass
class ActiveStroke:
    stroke_id: str
    client_id: str
    color: str
    width: float
    points: list[list[float]] = field(default_factory=list)


@dataclass
class CommittedStroke:
    stroke_id: str
    color: str
    width: float
    points: list[list[float]]


def _validate_point_pair(pair: list[float]) -> list[float] | None:
    if len(pair) != 2:
        return None
    x, y = pair[0], pair[1]
    if not (0 <= x <= 1 and 0 <= y <= 1):
        return None
    return [x, y]


class SessionHub:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._peers: list[Peer] = []
        self._active: dict[str, ActiveStroke] = {}
        self._committed: list[CommittedStroke] = []
        self._replay_clock_task: asyncio.Task[None] | None = None
        self._rosstalk_send: Any = None

    def set_rosstalk_sender(self, sender: Any) -> None:
        self._rosstalk_send = sender

    def _program_payload(self) -> dict[str, Any]:
        return {"type": "program_state", **program.public_dict()}

    async def broadcast_program_state(
        self, *, exclude: WebSocket | None = None
    ) -> None:
        await self._broadcast(self._program_payload(), exclude=exclude)

    async def overlay_state_message(self) -> dict[str, Any]:
        async with self._lock:
            committed = [self._stroke_to_dict(s) for s in self._committed]
            active = [self._stroke_to_dict(s) for s in self._active.values()]
            can_undo = len(self._committed) > 0
        return {
            "type": "overlay_state",
            "committed": committed,
            "active": active,
            "can_undo": can_undo,
        }

    async def broadcast_overlay_state(self) -> None:
        await self._broadcast(await self.overlay_state_message())

    def cancel_replay_clock(self) -> None:
        if self._replay_clock_task is not None and not self._replay_clock_task.done():
            self._replay_clock_task.cancel()
        self._replay_clock_task = None

    async def _replay_clock(self, from_ms: float) -> None:
        try:
            frames = ring_buffer.frames_from(from_ms)
            for i, frame in enumerate(frames):
                if not program.is_mode_replay():
                    return
                program.update_replay_cursor(frame.t_ms)
                if i + 1 < len(frames):
                    delta = (frames[i + 1].t_ms - frame.t_ms) / 1000.0
                    await asyncio.sleep(min(max(delta, 0.001), 0.5))
                else:
                    await asyncio.sleep(1.0 / 30.0)
            await self.set_program_pause_replay()
        except asyncio.CancelledError:
            pass

    async def set_program_live(self) -> None:
        self.cancel_replay_clock()
        program.set_live()
        await self.broadcast_program_state()

    async def set_program_frozen_from_http(self) -> None:
        self.cancel_replay_clock()
        await self.broadcast_program_state()

    async def set_program_replay(self) -> None:
        program.set_replay()
        from_ms = program.get_replay_from_ms()
        self.cancel_replay_clock()
        await self.broadcast_program_state()
        if from_ms is not None:
            self._replay_clock_task = asyncio.create_task(self._replay_clock(from_ms))

    async def set_program_pause_replay(self) -> None:
        self.cancel_replay_clock()
        if not program.is_mode_replay():
            await self.broadcast_program_state()
            return
        cursor = program.get_replay_from_ms()
        frame = ring_buffer.nearest_frame_at(cursor) if cursor is not None else None
        if frame is not None:
            program.pause_replay_to_frozen(frame.jpeg, frame.t_ms)
        else:
            jpeg, _ = program.get_frame()
            if jpeg is not None and cursor is not None:
                program.pause_replay_to_frozen(jpeg, cursor)
        await self.broadcast_program_state()

    def _stroke_to_dict(self, stroke: CommittedStroke | ActiveStroke) -> dict[str, Any]:
        return {
            "stroke_id": stroke.stroke_id,
            "color": stroke.color,
            "width": stroke.width,
            "points": stroke.points,
        }

    async def _broadcast_presence(self) -> None:
        async with self._lock:
            clients = sum(1 for p in self._peers if p.role == "client")
            displays = sum(1 for p in self._peers if p.role == "display")
        await self._broadcast(
            {
                "type": "session_presence",
                "clients": clients,
                "displays": displays,
            }
        )

    async def snapshot(self) -> dict[str, Any]:
        async with self._lock:
            committed = [self._stroke_to_dict(s) for s in self._committed]
            active = [self._stroke_to_dict(s) for s in self._active.values()]
            can_undo = len(self._committed) > 0
        payload = {
            "type": "state_snapshot",
            "committed": committed,
            "active": active,
            "can_undo": can_undo,
        }
        payload.update(program.public_dict())
        return payload

    async def register(
        self, websocket: WebSocket, role: Literal["client", "display"]
    ) -> str:
        client_id = uuid.uuid4().hex[:12]
        peer = Peer(websocket=websocket, client_id=client_id, role=role)
        async with self._lock:
            self._peers.append(peer)
        await websocket.send_json(
            {"type": "welcome", "client_id": client_id, "role": role}
        )
        await websocket.send_json(await self.snapshot())
        await self._broadcast_presence()
        return client_id

    async def unregister(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._peers = [p for p in self._peers if p.websocket is not websocket]
        await self._broadcast_presence()

    async def _broadcast(
        self, message: dict[str, Any], *, exclude: WebSocket | None = None
    ) -> None:
        async with self._lock:
            peers = list(self._peers)
        dead: list[WebSocket] = []
        for peer in peers:
            if exclude is not None and peer.websocket is exclude:
                continue
            try:
                await peer.websocket.send_json(message)
            except Exception:
                dead.append(peer.websocket)
        for ws in dead:
            await self.unregister(ws)

    async def handle_client_message(
        self,
        raw: dict[str, Any],
        client_id: str,
        role: Literal["client", "display"],
        websocket: WebSocket,
    ) -> None:
        if role == "display":
            return

        msg_type = raw.get("type")
        try:
            if msg_type == "stroke_start":
                msg = StrokeStartIn.model_validate(raw)
            elif msg_type == "stroke_points":
                msg = StrokePointsIn.model_validate(raw)
            elif msg_type == "stroke_end":
                msg = StrokeEndIn.model_validate(raw)
            elif msg_type == "clear_overlay":
                msg = ClearOverlayIn.model_validate(raw)
            elif msg_type == "undo_stroke":
                msg = UndoStrokeIn.model_validate(raw)
            elif msg_type == "program_go_live":
                msg = ProgramGoLiveIn.model_validate(raw)
            elif msg_type == "program_start_replay":
                msg = ProgramStartReplayIn.model_validate(raw)
            elif msg_type == "program_pause_replay":
                msg = ProgramPauseReplayIn.model_validate(raw)
            elif msg_type == "rosstalk_transport":
                msg = RossTalkTransportIn.model_validate(raw)
            else:
                return
        except ValidationError:
            return

        if isinstance(msg, ProgramGoLiveIn):
            await self.set_program_live()
            return

        if isinstance(msg, ProgramStartReplayIn):
            await self.set_program_replay()
            return

        if isinstance(msg, ProgramPauseReplayIn):
            await self.set_program_pause_replay()
            return

        if isinstance(msg, RossTalkTransportIn):
            if self._rosstalk_send is None:
                return
            ok = await self._rosstalk_send(msg.action)
            if ok:
                program.set_transport_playing(msg.action == "play")
                await self.broadcast_program_state()
            else:
                await websocket.send_json(
                    {"type": "rosstalk_result", "ok": False, "action": msg.action}
                )
            return

        if isinstance(msg, UndoStrokeIn):
            async with self._lock:
                if not self._committed:
                    await websocket.send_json(
                        {"type": "undo_result", "ok": False, "reason": "empty"}
                    )
                    return
                removed = self._committed.pop()
                stroke_id = removed.stroke_id
                can_undo = len(self._committed) > 0
            await self._broadcast(
                {
                    "type": "stroke_removed",
                    "stroke_id": stroke_id,
                    "can_undo": can_undo,
                }
            )
            await self.broadcast_overlay_state()
            return

        if isinstance(msg, ClearOverlayIn):
            async with self._lock:
                self._committed.clear()
                self._active.clear()
            await self._broadcast({"type": "clear_overlay"}, exclude=websocket)
            await self.broadcast_overlay_state()
            return

        if isinstance(msg, StrokeStartIn):
            point = _validate_point_pair([msg.x, msg.y])
            if point is None:
                return
            async with self._lock:
                self._active[msg.stroke_id] = ActiveStroke(
                    stroke_id=msg.stroke_id,
                    client_id=client_id,
                    color=msg.color,
                    width=msg.width,
                    points=[point],
                )
            await self._broadcast(
                {
                    "type": "stroke_start",
                    "stroke_id": msg.stroke_id,
                    "client_id": client_id,
                    "color": msg.color,
                    "width": msg.width,
                    "x": msg.x,
                    "y": msg.y,
                },
                exclude=websocket,
            )
            return

        if isinstance(msg, StrokePointsIn):
            validated: list[list[float]] = []
            for pair in msg.points:
                p = _validate_point_pair(pair)
                if p is not None:
                    validated.append(p)
            if not validated:
                return
            async with self._lock:
                active = self._active.get(msg.stroke_id)
                if active is None or active.client_id != client_id:
                    return
                if len(active.points) + len(validated) > MAX_POINTS_PER_STROKE:
                    return
                active.points.extend(validated)
            await self._broadcast(
                {
                    "type": "stroke_points",
                    "stroke_id": msg.stroke_id,
                    "points": validated,
                },
                exclude=websocket,
            )
            return

        if isinstance(msg, StrokeEndIn):
            async with self._lock:
                active = self._active.pop(msg.stroke_id, None)
                if active is None or active.client_id != client_id:
                    return
                if len(self._committed) >= MAX_COMMITTED_STROKES:
                    self._committed.pop(0)
                self._committed.append(
                    CommittedStroke(
                        stroke_id=active.stroke_id,
                        color=active.color,
                        width=active.width,
                        points=list(active.points),
                    )
                )
            await self._broadcast(
                {"type": "stroke_end", "stroke_id": msg.stroke_id},
                exclude=websocket,
            )
            return


hub = SessionHub()
