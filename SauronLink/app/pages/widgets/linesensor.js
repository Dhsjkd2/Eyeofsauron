export function initLineSensor({
  canvas,
  directionEl = null,
  count = 36,
  dotRadius = 9,
  ringPadding = 16,
  onColor = "#e8e8e8",
  offColor = "rgba(232,232,232,0.18)",
} = {}) {
  if (!canvas) return null;

  const ctx = canvas.getContext("2d");
  let active = new Array(count).fill(false);
  let directionText = "N/A";

  function syncCanvasToCSS() {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();

    // hidden / not laid out yet
    if (rect.width < 2 || rect.height < 2) return null;

    const w = Math.round(rect.width * dpr);
    const h = Math.round(rect.height * dpr);

    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.scale(dpr, dpr);

    return { w: rect.width, h: rect.height };
  }

  function draw() {
    const size = syncCanvasToCSS();
    if (!size) return;

    const { w, h } = size;
    ctx.clearRect(0, 0, w, h);

    const cx = w / 2;
    const cy = h / 2;
    const ringR = Math.min(w, h) / 2 - ringPadding - dotRadius;

    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2 - Math.PI / 2; // start at top
      const x = cx + Math.cos(a) * ringR;
      const y = cy + Math.sin(a) * ringR;

      ctx.beginPath();
      ctx.arc(x, y, dotRadius, 0, Math.PI * 2);
      ctx.fillStyle = active[i] ? onColor : offColor;
      ctx.fill();
    }

    if (directionEl) directionEl.textContent = directionText;
  }

  function setDots(maskOrArray) {
    if (Array.isArray(maskOrArray)) {
      if (typeof maskOrArray[0] === "boolean") {
        active = maskOrArray.slice(0, count).map(Boolean);
      } else {
        active = new Array(count).fill(false);
        for (const idx of maskOrArray) {
          if (Number.isInteger(idx) && idx >= 0 && idx < count) active[idx] = true;
        }
      }
    } else if (typeof maskOrArray === "number") {
      active = new Array(count).fill(false);
      for (let i = 0; i < Math.min(count, 32); i++) {
        active[i] = ((maskOrArray >>> i) & 1) === 1;
      }
    }
    draw();
  }

  function setDirection(text) {
    directionText = text ?? "N/A";
    if (directionEl) directionEl.textContent = directionText;
  }

  // Auto redraw when the element changes size (preview vs detail)
  const ro = new ResizeObserver(() => draw());
  ro.observe(canvas);

  // Initial draw
  requestAnimationFrame(draw);

  return {
    draw,
    setDots,
    setDirection,
    destroy() {
      ro.disconnect();
    },
  };
}
