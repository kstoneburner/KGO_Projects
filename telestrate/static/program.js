/**
 * Shared program video mode (live / frozen / replay).
 */
(function (global) {
  const LIVE_FEED = "/video_feed";

  function createProgramController(video, overlay, options) {
    const { onTransportChange, onModeChange } = options || {};
    let localFrozenUrl = null;
    let lastReplayFromMs = null;

    function revokeLocalFrozen() {
      if (localFrozenUrl) {
        URL.revokeObjectURL(localFrozenUrl);
        localFrozenUrl = null;
      }
    }

    function replayUrl(state) {
      const fromMs = state.replay_cursor_ms ?? state.freeze_anchor_ms;
      if (fromMs == null) return null;
      return (
        "/api/program/replay?from_ms=" +
        encodeURIComponent(String(fromMs)) +
        "&t=" +
        Date.now()
      );
    }

    function applyProgramState(state) {
      if (!state || !state.mode) return;

      const mode = state.mode;
      onModeChange?.(mode, state);

      if (state.transport_playing !== undefined) {
        onTransportChange?.(Boolean(state.transport_playing));
      }

      revokeLocalFrozen();
      overlay.resetLayoutKey();

      if (mode === "live") {
        lastReplayFromMs = null;
        video.src = LIVE_FEED + "?t=" + Date.now();
      } else if (mode === "frozen") {
        lastReplayFromMs = null;
        const rev = state.frame_revision ?? 0;
        video.src = "/api/program/frame?rev=" + rev;
      } else if (mode === "replay") {
        const url = replayUrl(state);
        const fromMs = state.replay_cursor_ms ?? state.freeze_anchor_ms;
        if (url) {
          const needsNewStream =
            fromMs !== lastReplayFromMs ||
            !String(video.src).includes("/api/program/replay");
          if (needsNewStream) {
            lastReplayFromMs = fromMs;
            video.src = url;
          }
        }
      }

      const syncLater = () => overlay.syncCanvasSize();
      if (video.complete) syncLater();
      else video.addEventListener("load", syncLater, { once: true });
    }

    function applySnapshot(snapshot) {
      applyProgramState(snapshot);
    }

    return {
      applyProgramState,
      applySnapshot,
      setLocalFrozenPreview(blobUrl) {
        revokeLocalFrozen();
        localFrozenUrl = blobUrl;
        video.src = blobUrl;
        overlay.resetLayoutKey();
        overlay.syncCanvasSize();
      },
    };
  }

  global.TelestrateProgram = { createProgramController, LIVE_FEED };
})(window);
