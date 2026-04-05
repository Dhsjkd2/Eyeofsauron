// camera.js
// Single-frame polling, only runs when dashboard preview or camera detail is visible.

let currentHost = null;
let timer = null;
let fps = 8;

let wantPreview = false;
let wantDetail = false;

function lockWidgetSizeForImg(imgId) {
  const img = document.getElementById(imgId);
  if (!img) return;

  const item = img.closest(".grid-item");
  if (!item) return;

  // Only lock once
  if (item.dataset.locked === "1") return;
  item.dataset.locked = "1";

  // Measure current Packery-calculated size
  const r = item.getBoundingClientRect();

  // Lock it so image loads cannot resize it
  item.style.width = `${Math.round(r.width)}px`;
  item.style.height = `${Math.round(r.height)}px`;
}

function relayoutOnFirstImgLoad(imgId) {
  const img = document.getElementById(imgId);
  if (!img) return;

  if (img.dataset.bound === "1") return;
  img.dataset.bound = "1";

  img.addEventListener("load", () => {
    if (window.pckry) window.pckry.layout();
  }, { once: true });

  img.addEventListener("error", () => {
    if (window.pckry) window.pckry.layout();
  }, { once: true });
}


function urlFor(host) {
  return `http://${host}:3000/stream.mjpg`;
  //return `http://picsum.photos/640/360?ts=${Date.now()}`; // placeholder for testing
}

function setImg(id, enabled, url) {
  const el = document.getElementById(id);
  if (!el) {
    //console.log("[camera] setImg: missing element", id);
    return;
  }

  if (!enabled) {
    el.removeAttribute("src");
    el.style.display = "none";
    return;
  }

  el.style.display = "block";
  el.src = url;
}

function tick() {
  if (!currentHost) {
    console.log("[camera] tick: no host");
    return;
  }

  const u = urlFor(currentHost);
  //console.log("[camera] tick", { host: currentHost, wantPreview, wantDetail, url: u });

  setImg("camera-preview", wantPreview, u);

  // Your full img id must match your HTML.
  // Use "camera-full-img" for the <img> in the detail template.
  setImg("camera-full-img", wantDetail, u);

}

function stop() {
  if (timer) {
    console.log("[camera] stop: clearing timer", timer);
    clearInterval(timer);
  }
  timer = null;
}

function start() {
    
  stop();
  if(timer) clearInterval(timer);
  timer = null;

  if (!currentHost) {
    console.log("[camera] start: no host");
    return;
  }
  lockWidgetSizeForImg("camera-preview");
  relayoutOnFirstImgLoad("camera-preview");


  const interval = Math.max(1000 / fps, 80);
  //console.log("[camera] start", { fps, interval });

  timer = setInterval(tick, interval);
  //console.log("[camera] timer started", timer);

  tick();
}

function setCameraHost(host) {
  currentHost = host || null;
  console.log("[camera] setCameraHost", currentHost);

  // If we already want a view, restart immediately.
  if (wantPreview || wantDetail) start();
}

function setCameraFps(newFps) {
  const n = Number(newFps);
  if (!Number.isFinite(n) || n <= 0) return;

  fps = Math.max(1, Math.min(30, Math.floor(n)));
  console.log("[camera] setCameraFps", fps);

  if (wantPreview || wantDetail) start();
}

// Telemetrics hook.
// Call this whenever you decode Telemetrics.
// telem is expected to have either:
// - telem.cameraHost (string), or
// - telem.host (string), or
// - telem.streamHost (string), or
// - telem.ip (string)
function applyTelemetrics(telem) {
  if (!telem || typeof telem !== "object") return;

  const host =
    telem.cameraHost ||
    telem.host ||
    telem.streamHost ||
    telem.ip ||
    null;

  if (typeof host === "string" && host.length > 0 && host !== currentHost) {
    console.log("[camera] applyTelemetrics: host update", { from: currentHost, to: host });
    setCameraHost(host);
  }

  // Optional: allow telemetrics to control fps if you add this later
  // if (telem.cameraFps != null) setCameraFps(telem.cameraFps);
}

function setCameraMode({ preview, detail } = {}) {
  if (typeof preview === "boolean") wantPreview = preview;
  if (typeof detail === "boolean") wantDetail = detail;

  console.log("[camera] setCameraMode", { wantPreview, wantDetail });

  if (!wantPreview && !wantDetail) {
    stop();
    tick(); // hides imgs if disabled
    return;
  }

  start();
}

function restartCameraPolling() {
  console.log("[camera] restartCameraPolling");
  if (!wantPreview && !wantDetail) return;
  start();
}

function pauseCameraPolling() {
  console.log("[camera] pauseCameraPolling");
  stop();
}
