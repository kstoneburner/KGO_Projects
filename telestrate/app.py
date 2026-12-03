import os
import sys
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path



from typing import Annotated, Literal



import cv2

from fastapi import FastAPI, File, Query, UploadFile, WebSocket, WebSocketDisconnect

from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse

from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel



from rosstalk import send_rosstalk

from telestrate_session import hub

from video_program import program, ring_buffer



def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
STATIC_DIR = BASE_DIR / "static"



RTSP_URL = os.environ.get("RTSP_URL", "rtsp://4.4.32.252/kgo")

ROSSTALK_HOST = os.environ.get("ROSSTALK_HOST", "10.218.116.30")

ROSSTALK_PORT = int(os.environ.get("ROSSTALK_PORT", "7788"))

ROSSTALK_PLAY_COMMAND = os.environ.get("ROSSTALK_PLAY_COMMAND", "CC 3701")

ROSSTALK_PAUSE_COMMAND = os.environ.get("ROSSTALK_PAUSE_COMMAND", "CC 3702")

CAPTURE_MAX_WIDTH = int(os.environ.get("CAPTURE_MAX_WIDTH", "1280"))
CAPTURE_MAX_HEIGHT = int(os.environ.get("CAPTURE_MAX_HEIGHT", "720"))
CAPTURE_JPEG_QUALITY = int(os.environ.get("CAPTURE_JPEG_QUALITY", "85"))
LIVE_MJPEG_INTERVAL_SEC = float(os.environ.get("LIVE_MJPEG_INTERVAL_SEC", "0.016"))
RTSP_BUFFER_SIZE = int(os.environ.get("RTSP_BUFFER_SIZE", "1"))





class RossTalkTransport(BaseModel):

    action: Literal["play", "pause"]





@asynccontextmanager

async def lifespan(_app: FastAPI):

    async def rosstalk_sender(action: Literal["play", "pause"]) -> bool:

        command = (

            ROSSTALK_PLAY_COMMAND if action == "play" else ROSSTALK_PAUSE_COMMAND

        )

        try:

            await asyncio_to_thread(

                send_rosstalk, command, ROSSTALK_HOST, ROSSTALK_PORT

            )

        except (OSError, UnicodeEncodeError):

            return False

        return True



    hub.set_rosstalk_sender(rosstalk_sender)

    yield

    _stop_capture.set()

    hub.cancel_replay_clock()





async def asyncio_to_thread(func, *args, **kwargs):

    import asyncio



    return await asyncio.to_thread(func, *args, **kwargs)





app = FastAPI(title="Telestrate", lifespan=lifespan)



_frame_lock = threading.Lock()

_latest_jpeg: bytes | None = None

_capture_thread: threading.Thread | None = None

_stop_capture = threading.Event()


def _prepare_frame(frame):
    height, width = frame.shape[:2]
    if width <= CAPTURE_MAX_WIDTH and height <= CAPTURE_MAX_HEIGHT:
        return frame
    scale = min(CAPTURE_MAX_WIDTH / width, CAPTURE_MAX_HEIGHT / height)
    new_w = max(1, int(width * scale))
    new_h = max(1, int(height * scale))
    return cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)


def _encode_frame_jpeg(frame) -> bytes | None:
    prepared = _prepare_frame(frame)
    ok, buffer = cv2.imencode(
        ".jpg",
        prepared,
        [int(cv2.IMWRITE_JPEG_QUALITY), CAPTURE_JPEG_QUALITY],
    )
    if ok:
        return buffer.tobytes()
    return None


def _capture_loop() -> None:

    global _latest_jpeg

    cap: cv2.VideoCapture | None = None

    while not _stop_capture.is_set():

        if cap is None or not cap.isOpened():

            if cap is not None:

                cap.release()

            cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

            cap.set(cv2.CAP_PROP_BUFFERSIZE, RTSP_BUFFER_SIZE)

            if not cap.isOpened():

                time.sleep(2)

                continue



        ok, frame = cap.read()

        if not ok or frame is None:

            cap.release()

            cap = None

            time.sleep(0.5)

            continue



        jpeg = _encode_frame_jpeg(frame)
        if jpeg is not None:
            with _frame_lock:
                _latest_jpeg = jpeg
            ring_buffer.append(jpeg)



    if cap is not None:

        cap.release()





def _ensure_capture() -> None:

    global _capture_thread

    if _capture_thread is not None and _capture_thread.is_alive():

        return

    _stop_capture.clear()

    _capture_thread = threading.Thread(target=_capture_loop, daemon=True)

    _capture_thread.start()





def _mjpeg_stream():

    boundary = b"frame"

    _ensure_capture()

    while True:

        with _frame_lock:

            jpeg = _latest_jpeg

        if jpeg is None:

            time.sleep(0.05)

            continue

        yield (

            b"--" + boundary + b"\r\n"

            b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"

        )

        time.sleep(LIVE_MJPEG_INTERVAL_SEC)





def _replay_mjpeg_stream(anchor_ms: float):

    boundary = b"frame"

    for frame, sleep_s in ring_buffer.iter_replay(anchor_ms):

        yield (

            b"--" + boundary + b"\r\n"

            b"Content-Type: image/jpeg\r\n\r\n" + frame.jpeg + b"\r\n"

        )

        time.sleep(sleep_s)





@app.get("/")

def index() -> FileResponse:

    return FileResponse(STATIC_DIR / "index.html")





@app.get("/display")

def display() -> FileResponse:

    return FileResponse(STATIC_DIR / "display.html")





@app.websocket("/ws")

async def telestrate_ws(

    websocket: WebSocket,

    role: Annotated[

        Literal["client", "display"],

        Query(description="client draws; display is read-only"),

    ] = "client",

) -> None:

    await websocket.accept()

    client_id = await hub.register(websocket, role)

    try:

        while True:

            raw = await websocket.receive_json()

            if not isinstance(raw, dict):

                continue

            await hub.handle_client_message(raw, client_id, role, websocket)

    except WebSocketDisconnect:

        pass

    finally:

        await hub.unregister(websocket)





async def _apply_program_freeze(data: bytes, source: str) -> JSONResponse:
    if not data:
        return JSONResponse({"ok": False, "error": "Empty frame."}, status_code=400)
    try:
        anchor_ms = ring_buffer.anchor_time_for_now()
        program.set_frozen(data, anchor_ms)
    except ValueError:
        return JSONResponse({"ok": False, "error": "Invalid frame."}, status_code=413)
    await hub.set_program_frozen_from_http()
    return JSONResponse(
        {"ok": True, "source": source, "anchor_ms": anchor_ms, **program.public_dict()}
    )


@app.post("/api/program/freeze")
async def program_freeze(
    frame: Annotated[UploadFile, File(description="JPEG freeze frame")],
) -> JSONResponse:
    data = await frame.read()
    return await _apply_program_freeze(data, "client")


@app.post("/api/program/freeze/server")
async def program_freeze_server() -> JSONResponse:
    with _frame_lock:
        jpeg = _latest_jpeg
    if jpeg is None:
        return JSONResponse(
            {"ok": False, "error": "No live frame available."},
            status_code=503,
        )
    return await _apply_program_freeze(jpeg, "server")





@app.get("/api/program/frame")

def program_frame(

    rev: Annotated[int | None, Query()] = None,

) -> Response:

    jpeg, revision = program.get_frame()

    if jpeg is None:

        return Response(status_code=404)

    if rev is not None and rev != revision:

        pass

    return Response(

        content=jpeg,

        media_type="image/jpeg",

        headers={"Cache-Control": "no-store"},

    )





@app.get("/api/program/replay")
def program_replay(
    from_ms: Annotated[
        float | None, Query(description="Start time in buffer (ms)")
    ] = None,
    anchor: Annotated[
        float | None, Query(description="Deprecated alias for from_ms")
    ] = None,
) -> StreamingResponse:
    start = from_ms if from_ms is not None else anchor
    if start is None:
        start = ring_buffer.anchor_time_for_now()
    return StreamingResponse(
        _replay_mjpeg_stream(start),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )





# RossTalk transport: client Play/Pause UI is hidden — confirm with stakeholders before removal.
@app.post("/api/rosstalk/transport")

async def rosstalk_transport(body: RossTalkTransport) -> JSONResponse:

    command = (

        ROSSTALK_PLAY_COMMAND

        if body.action == "play"

        else ROSSTALK_PAUSE_COMMAND

    )

    try:

        await asyncio_to_thread(send_rosstalk, command, ROSSTALK_HOST, ROSSTALK_PORT)

    except (OSError, UnicodeEncodeError):

        return JSONResponse(

            {"ok": False, "error": "Failed to send RossTalk command."},

            status_code=502,

        )

    program.set_transport_playing(body.action == "play")

    await hub.broadcast_program_state()

    return JSONResponse({"ok": True, "command": command})





@app.get("/video_feed")

def video_feed() -> StreamingResponse:

    return StreamingResponse(

        _mjpeg_stream(),

        media_type="multipart/x-mixed-replace; boundary=frame",

    )





app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

