// RossTalk Play/Pause toolbar control is hidden in index.html — confirm with stakeholders
// before removing backend (/api/rosstalk/transport, WebSocket rosstalk_transport).
(function () {
  const stage = document.getElementById("stage");
  const video = document.getElementById("video");
  const canvas = document.getElementById("overlay");
  const strokeColor = document.getElementById("strokeColor");
  const strokeSize = document.getElementById("strokeSize");
  const clearBtn = document.getElementById("clearBtn");
  const undoBtn = document.getElementById("undoBtn");
  const livePauseBtn = document.getElementById("livePauseBtn");
  const replayBtn = document.getElementById("replayBtn");
  const playPauseBtn = document.getElementById("playPauseBtn");
  const rosstalkStatus = document.getElementById("rosstalkStatus");
  const wsStatus = document.getElementById("wsStatus");

  let programMode = "live";
  let isPlaying = false;
  let drawing = false;
  let ownStrokeId = null;
  let canUndo = false;
  let statusTimer = null;
  let pendingTransport = null;

  const overlay = TelestrateOverlay.createOverlay({
    stage,
    video,
    canvas,
    readOnly: false,
  });

  const programCtrl = TelestrateProgram.createProgramController(video, overlay, {
    onTransportChange(playing) {
      isPlaying = playing;
      updatePlayPauseButton();
      if (pendingTransport) {
        const ok =
          (pendingTransport === "play" && playing) ||
          (pendingTransport === "pause" && !playing);
        if (ok) {
          setRossTalkStatus("Sent " + pendingTransport);
          pendingTransport = null;
        }
      }
    },
    onModeChange(mode) {
      programMode = mode;
      updateProgramButtons();
    },
  });

  function updateUndoButton() {
    if (!undoBtn) return;
    undoBtn.disabled = !canUndo || !session.isConnected();
  }

  function updateProgramButtons() {
    const inBuffer = programMode === "frozen" || programMode === "replay";
    replayBtn.hidden = !inBuffer;
    replayBtn.textContent = programMode === "replay" ? "Pause" : "Play";
    livePauseBtn.textContent = inBuffer ? "Reset Video" : "Pause Live";
  }

  function setCanUndo(value) {
    canUndo = Boolean(value);
    updateUndoButton();
  }

  function handleSyncMessage(data) {
    switch (data.type) {
      case "state_snapshot":
        overlay.applySnapshot(data);
        programCtrl.applySnapshot(data);
        setCanUndo(data.can_undo);
        break;
      case "program_state":
        programCtrl.applyProgramState(data);
        break;
      case "stroke_start":
        overlay.onStrokeStart(data);
        break;
      case "stroke_points":
        overlay.onStrokePoints(data);
        break;
      case "stroke_end":
        overlay.onStrokeEnd(data);
        setCanUndo(true);
        break;
      case "stroke_removed":
        overlay.onStrokeRemoved(data.stroke_id);
        if (data.can_undo !== undefined) setCanUndo(data.can_undo);
        else setCanUndo(true);
        break;
      case "overlay_state":
        overlay.applySnapshot(data);
        if (data.can_undo !== undefined) setCanUndo(data.can_undo);
        break;
      case "clear_overlay":
        overlay.onClear();
        setCanUndo(false);
        break;
      case "session_presence":
        if (wsStatus && session.isConnected()) {
          wsStatus.textContent =
            "Synced · " + data.clients + " op" + (data.clients === 1 ? "" : "s");
        }
        break;
      case "undo_result":
        if (data.ok === false) setCanUndo(false);
        break;
      case "rosstalk_result":
        if (data.ok === false) {
          setRossTalkStatus("Send failed", true);
          pendingTransport = null;
        }
        break;
      default:
        break;
    }
  }

  const session = TelestrateSession.connectSession("client", {
    onMessage: handleSyncMessage,
    onConnectionChange(connected, _clientId, attempt) {
      if (!wsStatus) return;
      if (connected) {
        wsStatus.textContent = "Synced";
        wsStatus.classList.remove("is-error");
      } else {
        wsStatus.textContent =
          attempt > 0 ? "Reconnecting… (" + attempt + ")" : "Connecting…";
        wsStatus.classList.add("is-error");
      }
      updateUndoButton();
    },
    onStrokeAborted() {
      if (ownStrokeId) {
        overlay.onStrokeRemoved(ownStrokeId);
        ownStrokeId = null;
        drawing = false;
      }
    },
    onReconnected() {
      setRossTalkStatus("Reconnected", false);
    },
  });

  function widthNorm() {
    const h = overlay.cssSize.h;
    return session.strokeWidthNorm(Number(strokeSize.value), h);
  }

  function startDraw(event) {
    if (!session.isConnected()) return;
    if (event.button !== undefined && event.button !== 0) return;
    const norm = overlay.normFromEvent(event);
    if (!norm) return;

    drawing = true;
    ownStrokeId = session.newStrokeId();
    overlay.localStrokeStart(
      ownStrokeId,
      strokeColor.value,
      widthNorm(),
      norm.x,
      norm.y
    );
    session.beginStroke(
      ownStrokeId,
      strokeColor.value,
      widthNorm(),
      norm.x,
      norm.y
    );
    event.preventDefault();
  }

  function draw(event) {
    if (!drawing || !ownStrokeId || !session.isConnected()) return;
    const norm = overlay.normFromEvent(event);
    if (!norm) return;
    overlay.localStrokePoints(ownStrokeId, [[norm.x, norm.y]]);
    session.addStrokePoint(norm.x, norm.y);
    event.preventDefault();
  }

  function endDraw() {
    if (!drawing || !ownStrokeId) return;
    drawing = false;
    const strokeId = ownStrokeId;
    const sent = session.endStroke(strokeId);
    overlay.localStrokeEnd(strokeId);
    ownStrokeId = null;
    if (sent) {
      setCanUndo(true);
    }
  }

  canvas.addEventListener("mousedown", startDraw);
  canvas.addEventListener("mousemove", draw);
  window.addEventListener("mouseup", endDraw);
  canvas.addEventListener("mouseleave", endDraw);
  canvas.addEventListener("touchstart", (e) => {
    if (e.touches.length !== 1) return;
    startDraw(e.touches[0]);
  });
  canvas.addEventListener("touchmove", (e) => {
    if (e.touches.length !== 1) return;
    draw(e.touches[0]);
  });
  canvas.addEventListener("touchend", endDraw);

  clearBtn.addEventListener("click", () => {
    overlay.onClear();
    session.sendClear();
    setCanUndo(false);
  });

  undoBtn.addEventListener("click", () => {
    session.sendUndo();
  });

  function setRossTalkStatus(message, isError) {
    if (!rosstalkStatus) return;
    rosstalkStatus.textContent = message;
    rosstalkStatus.classList.toggle("is-error", Boolean(isError));
    if (statusTimer) clearTimeout(statusTimer);
    if (message) {
      statusTimer = setTimeout(() => {
        rosstalkStatus.textContent = "";
        rosstalkStatus.classList.remove("is-error");
      }, 4000);
    }
  }

  async function tryServerFreezeFallback() {
    try {
      const res = await fetch("/api/program/freeze/server", { method: "POST" });
      if (res.ok) {
        setRossTalkStatus("Freeze (server frame)", false);
        return true;
      }
    } catch {
      /* fall through */
    }
    return false;
  }

  function pauseLiveVideoGlobal() {
    const w = video.naturalWidth;
    const h = video.naturalHeight;
    if (!w || !h) return;

    livePauseBtn.disabled = true;
    livePauseBtn.classList.add("is-busy");
    const cap = document.createElement("canvas");
    cap.width = w;
    cap.height = h;
    cap.getContext("2d").drawImage(video, 0, 0);

    cap.toBlob(async (blob) => {
      livePauseBtn.disabled = false;
      livePauseBtn.classList.remove("is-busy");
      if (!blob) {
        const ok = await tryServerFreezeFallback();
        if (!ok) setRossTalkStatus("Freeze failed", true);
        return;
      }
      const form = new FormData();
      form.append("frame", blob, "frame.jpg");
      try {
        const res = await fetch("/api/program/freeze", {
          method: "POST",
          body: form,
        });
        if (!res.ok) {
          const ok = await tryServerFreezeFallback();
          if (!ok) setRossTalkStatus("Freeze failed", true);
        }
      } catch {
        const ok = await tryServerFreezeFallback();
        if (!ok) setRossTalkStatus("Freeze failed", true);
      }
    }, "image/jpeg");
  }

  function goLive() {
    session.sendProgramGoLive();
  }

  livePauseBtn.addEventListener("click", () => {
    if (programMode === "live") pauseLiveVideoGlobal();
    else goLive();
  });

  replayBtn.addEventListener("click", () => {
    if (programMode === "replay") {
      session.sendProgramPauseReplay();
    } else {
      session.sendProgramStartReplay();
    }
  });

  function updatePlayPauseButton() {
    if (!playPauseBtn) return;
    playPauseBtn.textContent = isPlaying ? "Pause" : "Play";
    playPauseBtn.setAttribute("aria-pressed", isPlaying ? "true" : "false");
  }

  if (playPauseBtn) {
    playPauseBtn.addEventListener("click", () => {
      const action = isPlaying ? "pause" : "play";
      pendingTransport = action;
      setRossTalkStatus("Sending…");
      session.sendRossTalkTransport(action);
    });
  }

  updatePlayPauseButton();
  updateProgramButtons();
  updateUndoButton();

  const dimPoll = setInterval(() => {
    if (video.naturalWidth > 0) {
      overlay.syncCanvasSize();
      clearInterval(dimPoll);
    }
  }, 200);
})();
