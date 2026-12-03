(function () {
  const stage = document.getElementById("stage");
  const video = document.getElementById("video");
  const canvas = document.getElementById("overlay");

  const overlay = TelestrateOverlay.createOverlay({
    stage,
    video,
    canvas,
    readOnly: true,
    chromeSelectors: [],
    horizontalPad: 0,
    verticalGap: 0,
  });

  const programCtrl = TelestrateProgram.createProgramController(video, overlay);

  function handleSyncMessage(data) {
    switch (data.type) {
      case "state_snapshot":
        overlay.applySnapshot(data);
        programCtrl.applySnapshot(data);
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
        break;
      case "clear_overlay":
        overlay.onClear();
        break;
      case "stroke_removed":
        overlay.onStrokeRemoved(data.stroke_id);
        break;
      case "overlay_state":
        overlay.applySnapshot(data);
        break;
      default:
        break;
    }
  }

  TelestrateSession.connectSession("display", {
    onMessage: handleSyncMessage,
  });

  const dimPoll = setInterval(() => {
    if (video.naturalWidth > 0) {
      overlay.syncCanvasSize();
      clearInterval(dimPoll);
    }
  }, 200);
})();
