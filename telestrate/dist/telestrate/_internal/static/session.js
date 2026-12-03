/**
 * WebSocket session client for shared telestration.
 */
(function (global) {
  const WS_PATH = "/ws";
  const RECONNECT_BASE_MS = 1000;
  const RECONNECT_MAX_MS = 30000;
  const POINT_BATCH_MS = 20;

  function connectSession(role, handlers) {
    const protocol = global.location.protocol === "https:" ? "wss:" : "ws:";
    let ws = null;
    let reconnectTimer = null;
    let reconnectAttempt = 0;
    let clientId = null;
    let closedByUser = false;
    let connected = false;
    let sawWelcome = false;

    const pendingPoints = [];
    let batchTimer = null;
    let currentStrokeId = null;

    function setStatus(isConnected) {
      connected = isConnected;
      handlers.onConnectionChange?.(isConnected, clientId, reconnectAttempt);
    }

    function send(obj) {
      if (!ws || ws.readyState !== WebSocket.OPEN) return false;
      ws.send(JSON.stringify(obj));
      return true;
    }

    function flushPoints() {
      batchTimer = null;
      if (!currentStrokeId || pendingPoints.length === 0) return;
      const points = pendingPoints.splice(0, pendingPoints.length);
      send({
        type: "stroke_points",
        stroke_id: currentStrokeId,
        points,
      });
    }

    function queuePoint(x, y) {
      pendingPoints.push([x, y]);
      if (!batchTimer) {
        batchTimer = global.setTimeout(flushPoints, POINT_BATCH_MS);
      }
    }

    function cancelInFlightStroke() {
      if (batchTimer) {
        global.clearTimeout(batchTimer);
        batchTimer = null;
      }
      pendingPoints.length = 0;
      currentStrokeId = null;
      handlers.onStrokeAborted?.();
    }

    function scheduleReconnect() {
      if (closedByUser || reconnectTimer) return;
      const delay = Math.min(
        RECONNECT_BASE_MS * Math.pow(2, reconnectAttempt),
        RECONNECT_MAX_MS
      );
      reconnectAttempt += 1;
      reconnectTimer = global.setTimeout(() => {
        reconnectTimer = null;
        connect();
      }, delay);
    }

    function connect() {
      if (closedByUser) return;
      ws = new WebSocket(
        protocol + "//" + global.location.host + WS_PATH + "?role=" + role
      );

      ws.addEventListener("open", () => {
        setStatus(false);
      });

      ws.addEventListener("message", (ev) => {
        let data;
        try {
          data = JSON.parse(ev.data);
        } catch {
          return;
        }
        if (data.type === "welcome") {
          const reconnected = sawWelcome;
          clientId = data.client_id;
          sawWelcome = true;
          reconnectAttempt = 0;
          setStatus(true);
          if (reconnected) {
            handlers.onReconnected?.(clientId);
          }
          return;
        }
        if (data.type === "state_snapshot") {
          reconnectAttempt = 0;
          setStatus(true);
        }
        handlers.onMessage?.(data);
      });

      ws.addEventListener("close", () => {
        cancelInFlightStroke();
        setStatus(false);
        ws = null;
        if (!closedByUser) {
          scheduleReconnect();
        }
      });

      ws.addEventListener("error", () => {
        ws?.close();
      });
    }

    function strokeWidthNorm(pixelWidth, cssHeight) {
      if (cssHeight < 1) return 0.01;
      return pixelWidth / cssHeight;
    }

    const api = {
      connect,
      isConnected() {
        return connected && ws && ws.readyState === WebSocket.OPEN;
      },
      close() {
        closedByUser = true;
        if (reconnectTimer) global.clearTimeout(reconnectTimer);
        reconnectTimer = null;
        flushPoints();
        ws?.close();
      },
      sendClear() {
        return send({ type: "clear_overlay" });
      },
      sendUndo() {
        return send({ type: "undo_stroke" });
      },
      sendProgramGoLive() {
        return send({ type: "program_go_live" });
      },
      sendProgramStartReplay() {
        return send({ type: "program_start_replay" });
      },
      sendProgramPauseReplay() {
        return send({ type: "program_pause_replay" });
      },
      sendRossTalkTransport(action) {
        return send({ type: "rosstalk_transport", action });
      },
      beginStroke(strokeId, color, widthNorm, x, y) {
        if (!api.isConnected()) return false;
        currentStrokeId = strokeId;
        pendingPoints.length = 0;
        if (batchTimer) {
          global.clearTimeout(batchTimer);
          batchTimer = null;
        }
        return send({
          type: "stroke_start",
          stroke_id: strokeId,
          color,
          width: widthNorm,
          x,
          y,
        });
      },
      addStrokePoint(x, y) {
        if (!currentStrokeId) return;
        queuePoint(x, y);
      },
      endStroke(strokeId) {
        if (!api.isConnected()) {
          cancelInFlightStroke();
          return false;
        }
        flushPoints();
        currentStrokeId = null;
        return send({ type: "stroke_end", stroke_id: strokeId });
      },
      strokeWidthNorm,
      newStrokeId() {
        if (global.crypto?.randomUUID) {
          return global.crypto.randomUUID();
        }
        return (
          "s-" +
          Date.now().toString(36) +
          "-" +
          Math.random().toString(36).slice(2, 9)
        );
      },
    };

    connect();
    return api;
  }

  global.TelestrateSession = { connectSession };
})(window);
