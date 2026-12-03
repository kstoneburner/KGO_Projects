/**
 * Shared stage layout and overlay rendering (normalized 0–1 video coordinates).
 */
(function (global) {
  const MAX_DPR = 2;

  function createOverlay(options) {
    const {
      stage,
      video,
      canvas,
      readOnly = false,
      chromeSelectors = [".toolbar", ".hint"],
      horizontalPad = 32,
      verticalGap = 12,
    } = options;

    const ctx = canvas.getContext("2d");
    const committed = new Map();
    const active = new Map();

    let syncedWidth = 0;
    let syncedHeight = 0;
    let lastStageLayoutKey = "";
    let cssW = 0;
    let cssH = 0;

    function chromeHeight() {
      let h = horizontalPad + verticalGap;
      for (const sel of chromeSelectors) {
        const el = document.querySelector(sel);
        h += el?.offsetHeight ?? 0;
      }
      return h;
    }

    function syncStageLayout() {
      const nativeW = video.naturalWidth;
      const nativeH = video.naturalHeight;
      if (!nativeW || !nativeH) return;

      const availableW = window.innerWidth - horizontalPad;
      const availableH = window.innerHeight - chromeHeight();
      const scale = Math.min(availableW / nativeW, availableH / nativeH);
      const displayW = Math.max(1, Math.floor(nativeW * scale));
      const displayH = Math.max(1, Math.floor(nativeH * scale));

      const layoutKey =
        nativeW +
        "x" +
        nativeH +
        "@" +
        window.innerWidth +
        "x" +
        window.innerHeight;
      if (layoutKey === lastStageLayoutKey) return;
      lastStageLayoutKey = layoutKey;
      stage.style.width = displayW + "px";
      stage.style.height = displayH + "px";
    }

    function syncCanvasSize() {
      syncStageLayout();
      const rect = video.getBoundingClientRect();
      cssW = Math.round(rect.width);
      cssH = Math.round(rect.height);
      if (cssW < 1 || cssH < 1) return;

      const dpr = Math.min(global.devicePixelRatio || 1, MAX_DPR);
      const pixelW = Math.round(cssW * dpr);
      const pixelH = Math.round(cssH * dpr);

      if (pixelW === syncedWidth && pixelH === syncedHeight) return;

      syncedWidth = pixelW;
      syncedHeight = pixelH;
      canvas.width = pixelW;
      canvas.height = pixelH;
      canvas.style.width = cssW + "px";
      canvas.style.height = cssH + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      redraw();
    }

    function normFromEvent(event) {
      const rect = canvas.getBoundingClientRect();
      if (rect.width < 1 || rect.height < 1) return null;
      const x = (event.clientX - rect.left) / rect.width;
      const y = (event.clientY - rect.top) / rect.height;
      if (x < 0 || x > 1 || y < 0 || y > 1) return null;
      return { x, y };
    }

    function cssFromNorm(x, y) {
      return { x: x * cssW, y: y * cssH };
    }

    function lineWidthCss(widthNorm) {
      return widthNorm * cssH;
    }

    function drawStrokePath(stroke) {
      const pts = stroke.points;
      if (!pts || pts.length < 1) return;
      ctx.strokeStyle = stroke.color;
      ctx.lineWidth = lineWidthCss(stroke.width);
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      const first = cssFromNorm(pts[0][0], pts[0][1]);
      ctx.moveTo(first.x, first.y);
      for (let i = 1; i < pts.length; i++) {
        const p = cssFromNorm(pts[i][0], pts[i][1]);
        ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
    }

    function redraw() {
      ctx.clearRect(0, 0, cssW, cssH);
      for (const stroke of committed.values()) {
        drawStrokePath(stroke);
      }
      for (const stroke of active.values()) {
        drawStrokePath(stroke);
      }
    }

    function ensureActiveStroke(strokeId, meta) {
      let stroke = active.get(strokeId);
      if (!stroke) {
        stroke = {
          stroke_id: strokeId,
          color: meta.color,
          width: meta.width,
          points: [],
        };
        active.set(strokeId, stroke);
      }
      return stroke;
    }

    const api = {
      readOnly,
      get cssSize() {
        return { w: cssW, h: cssH };
      },
      normFromEvent,
      redraw,
      syncCanvasSize,
      resetLayoutKey() {
        lastStageLayoutKey = "";
      },

      applySnapshot(data) {
        committed.clear();
        active.clear();
        for (const s of data.committed || []) {
          committed.set(s.stroke_id, {
            stroke_id: s.stroke_id,
            color: s.color,
            width: s.width,
            points: s.points.slice(),
          });
        }
        for (const s of data.active || []) {
          active.set(s.stroke_id, {
            stroke_id: s.stroke_id,
            color: s.color,
            width: s.width,
            points: s.points.slice(),
          });
        }
        redraw();
      },

      onStrokeStart(msg) {
        const stroke = ensureActiveStroke(msg.stroke_id, msg);
        stroke.color = msg.color;
        stroke.width = msg.width;
        if (stroke.points.length === 0) {
          stroke.points.push([msg.x, msg.y]);
        }
        redraw();
      },

      onStrokePoints(msg) {
        const stroke = active.get(msg.stroke_id);
        if (!stroke) return;
        for (const pair of msg.points) {
          stroke.points.push(pair);
        }
        redraw();
      },

      onStrokeEnd(msg) {
        const stroke = active.get(msg.stroke_id);
        if (!stroke) return;
        active.delete(msg.stroke_id);
        committed.set(msg.stroke_id, stroke);
        redraw();
      },

      onClear() {
        committed.clear();
        active.clear();
        redraw();
      },

      onStrokeRemoved(strokeId) {
        if (strokeId == null || strokeId === "") return;
        committed.delete(strokeId);
        active.delete(strokeId);
        redraw();
      },

      localStrokeStart(strokeId, color, width, x, y) {
        active.set(strokeId, {
          stroke_id: strokeId,
          color,
          width,
          points: [[x, y]],
        });
        redraw();
      },

      localStrokePoints(strokeId, points) {
        const stroke = active.get(strokeId);
        if (!stroke) return;
        for (const pair of points) {
          stroke.points.push(pair);
        }
        redraw();
      },

      localStrokeEnd(strokeId) {
        const stroke = active.get(strokeId);
        if (!stroke) return;
        active.delete(strokeId);
        committed.set(strokeId, stroke);
        redraw();
      },
    };

    if (readOnly) {
      canvas.classList.add("overlay-readonly");
    }

    window.addEventListener("resize", syncCanvasSize);
    if (typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(syncCanvasSize);
      ro.observe(video);
    }

    return api;
  }

  global.TelestrateOverlay = { createOverlay };
})(window);
