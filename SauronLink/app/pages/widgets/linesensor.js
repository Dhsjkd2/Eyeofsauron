function clamp01(x) {
  if (x < 0) return 0;
  if (x > 1) return 1;
  return x;
}

// Keep this if you want, but it is not used by the renderer below
function toCssPxCanvas(canvas) {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();

  if (!rect.width || !rect.height) return null;
  if (!Number.isFinite(rect.width) || !Number.isFinite(rect.height)) return null;
  if (rect.width > 10000 || rect.height > 10000) return null;

  const w = Math.round(rect.width * dpr);
  const h = Math.round(rect.height * dpr);

  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }

  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  return { ctx, wCss: rect.width, hCss: rect.height };
}

function createLineSensorRenderer({
  canvas,
  directionEl = null,
  count = 32,
  dotRadius = 10,
  ringPadding = 18,
  onColor = "#ff2a2a",
  offColor = "#4b4b4b",
  warnColor = "#ffd400",
  ringStroke = "rgba(232,232,232,0.55)",
  ringStrokeWidth = 4,
  maxBackingSide = 1024,
  maxDpr = 2,
  vectorColor = "#e8e8e8",
  vectorWidth = 4,
  vectorLenRatio = 0.65,
  drawVector = true,
  pointerHeadLen = 14,
  pointerHeadWidth = 8,
} = {}) {
  if (!canvas) return null;

  const ctx = canvas.getContext("2d");

  // 0 off, 1 on, 2 warn
  let active = new Array(count).fill(0);

  let directionText = "N/A";
  let pointingOut = false;

  // 0° = up, 90° = right
  let vecDeg = null;

  function isRenderable() {
    if (canvas.closest("[hidden]")) return false;
    if (canvas.offsetParent === null) return false;
    return true;
  }

  function syncCanvas() {
    if (!isRenderable()) return null;

    const cssW = canvas.clientWidth;
    const cssH = canvas.clientHeight;

    if (!Number.isFinite(cssW) || !Number.isFinite(cssH)) return null;
    if (cssW < 2 || cssH < 2) return null;

    const dpr = Math.min(window.devicePixelRatio || 1, maxDpr);

    const backingW = Math.max(1, Math.min(Math.floor(cssW * dpr), maxBackingSide));
    const backingH = Math.max(1, Math.min(Math.floor(cssH * dpr), maxBackingSide));

    if (canvas.width !== backingW) canvas.width = backingW;
    if (canvas.height !== backingH) canvas.height = backingH;

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.scale(backingW / cssW, backingH / cssH);

    return { w: cssW, h: cssH };
  }

  function drawPointer(cx, cy, ringR) {
    if (!drawVector) return;
    if (vecDeg == null) return;

    const a = (vecDeg * Math.PI) / 180 - Math.PI / 2;
    const len = ringR * vectorLenRatio;

    const tipX = cx + Math.cos(a) * len;
    const tipY = cy + Math.sin(a) * len;

    ctx.lineWidth = vectorWidth;
    ctx.strokeStyle = vectorColor;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(tipX, tipY);
    ctx.stroke();

    const bx = tipX - Math.cos(a) * pointerHeadLen;
    const by = tipY - Math.sin(a) * pointerHeadLen;

    const px = -Math.sin(a);
    const py = Math.cos(a);

    const x1 = bx + px * pointerHeadWidth;
    const y1 = by + py * pointerHeadWidth;
    const x2 = bx - px * pointerHeadWidth;
    const y2 = by - py * pointerHeadWidth;

    ctx.fillStyle = vectorColor;
    ctx.beginPath();
    ctx.moveTo(tipX, tipY);
    ctx.lineTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.closePath();
    ctx.fill();
  }

  function draw() {
    const size = syncCanvas();
    if (!size) return;

    const { w, h } = size;

    ctx.clearRect(0, 0, w, h);

    const cx = w / 2;
    const cy = h / 2;
    const ringR = Math.min(w, h) / 2 - ringPadding - dotRadius;

    if (ringStrokeWidth > 0) {
      ctx.beginPath();
      ctx.arc(cx, cy, ringR, 0, Math.PI * 2);
      ctx.strokeStyle = ringStroke;
      ctx.lineWidth = ringStrokeWidth;
      ctx.stroke();
    }

    for (let i = 0; i < count; i++) {
      const ang = (i / count) * Math.PI * 2 - Math.PI / 2;
      const x = cx + Math.cos(ang) * ringR;
      const y = cy + Math.sin(ang) * ringR;

      const state = active[i] || 0;

      ctx.beginPath();
      ctx.arc(x, y, dotRadius, 0, Math.PI * 2);

      if (state === 2) ctx.fillStyle = warnColor;
      else if (state === 1) ctx.fillStyle = onColor;
      else ctx.fillStyle = offColor;

      ctx.fill();
    }

    drawPointer(cx, cy, ringR);

    if (pointingOut) {
      ctx.fillStyle = "rgba(255,255,255,0.9)";
      ctx.font = "20px system-ui";
      ctx.textBaseline = "top";
      ctx.fillText("Pointing Out", 16, 16);
    }

    if (directionEl) directionEl.textContent = directionText;
  }

  function setDots(states, vectorAngleDeg = undefined) {
    if (typeof vectorAngleDeg === "number" && Number.isFinite(vectorAngleDeg)) {
      vecDeg = ((vectorAngleDeg % 360) + 360) % 360;
    }

    active = new Array(count).fill(0);

    // Uint8Array / Buffer bitset
    if (
      states &&
      typeof states === "object" &&
      typeof states.length === "number" &&
      !Array.isArray(states)
    ) {
      for (let i = 0; i < count; i++) {
        const byte = states[i >> 3];
        if (byte == null) break;
        const on = ((byte >> (i & 7)) & 1) === 1;
        active[i] = on ? 1 : 0;
      }
      draw();
      return;
    }

    // Bitmask number
    if (typeof states === "number" && Number.isFinite(states)) {
      for (let i = 0; i < Math.min(count, 32); i++) {
        active[i] = ((states >>> i) & 1) === 1 ? 1 : 0;
      }
      draw();
      return;
    }

    if (!Array.isArray(states)) return;

    // Exact-length boolean/0-1 array
    if (states.length >= count) {
      for (let i = 0; i < count; i++) active[i] = states[i] ? 1 : 0;
      draw();
      return;
    }

    // Index list only if it is strictly an index list
    if (
      states.length > 0 &&
      states.every((v) => Number.isInteger(v) && v >= 0 && v < count)
    ) {
      for (const idx of states) active[idx] = 1;
      draw();
      return;
    }

    // Short boolean list, map what exists then leave rest off
    for (let i = 0; i < states.length && i < count; i++) {
      active[i] = states[i] ? 1 : 0;
    }

    draw();
  }

  function setVector(angleDeg) {
    vecDeg = Number.isFinite(angleDeg) ? ((angleDeg % 360) + 360) % 360 : null;
    draw();
  }

  function setDirection(text) {
    directionText = text ?? "N/A";
    if (directionEl) directionEl.textContent = directionText;
  }

  function setPointingOut(v) {
    pointingOut = !!v;
    draw();
  }

  const ro = new ResizeObserver(() => draw());
  ro.observe(canvas);

  requestAnimationFrame(draw);

  return {
    draw,
    setDots,
    setVector,
    setDirection,
    setPointingOut,
    destroy() {
      ro.disconnect();
    },
  };
}
