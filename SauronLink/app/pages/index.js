//import { createLineSensorRenderer } from "./widgets/linesensor.js";
//import { createTerminal } from "./widgets/terminal.js";
//import * as camera from "./widgets/camera.js";

let pckry = null;

// line sensor instances
let linesensorPreview = null;
let linesensorFull = null;

// terminal instances
let terminalFull = null;

// camera stream host URL
let streamHost = null;
if(window.appAPI) streamHost = window.appAPI.getHostUrl().then(host => streamHost = host).catch(() => null);
else streamHost = fetch("/api/ws-url").then(res => res.json()).then(data => data.url).catch(() => null);


window.addEventListener("DOMContentLoaded", () => {

  console.log("init: DOMContentLoaded");
  console.log("Packery:", window.Packery);
  console.log("Draggabilly:", window.Draggabilly);
  // Add event listener for WS data
  if(window.appAPI) window.appAPI.onWSData((packet) => {
    if(packet.type === "telemetrics") {}
    if(packet.type === "logging"){}
  });
  else ;

  const views = {
    dashboard: document.getElementById("view-dashboard"),
    detail: document.getElementById("view-detail"),
  };

  let currentView = "dashboard";

  const detailContent = document.getElementById("detail-content");
  const detailTitle = document.getElementById("detail-title");
  const backBtn = document.getElementById("btn-back");

  // Init PREVIEW line sensor once
  try{
    const previewLineCanvas = document.getElementById("linesensor-preview");
    if (previewLineCanvas) {
      linesensorPreview = createLineSensorRenderer({
        canvas: previewLineCanvas,
        radiusRatio: 0.35,
        textSizePx: 14,
        redrawMinMs: 33,
      });
    }
  }catch(e){
    console.error(`Line sensor renderer init failed for preview. Error: ${e.message}`);
  }
  // states array + direction angle


  const c = document.getElementById("linesensor-preview");
  if (c) {
    c.style.width = "360px";
    c.style.height = "360px";
  }

  function showView(viewName) {
    if (viewName === currentView) return;

    const from = views[currentView];
    const to = views[viewName];
    if (!from || !to) return;

    // cleanup when leaving detail
    if (currentView === "detail") {
      if (linesensorFull) {
        linesensorFull.destroy();
        linesensorFull = null;
      }
    }

    // hide old, show new
    from.hidden = true;
    to.hidden = false;

    to.classList.add("enter");

    // IMPORTANT: start camera polling only AFTER the view is visible
    requestAnimationFrame(() => {
      if (viewName === "dashboard") {
        setCameraMode({ preview: true, detail: false });
        restartCameraPolling();
        return;
      }

      // detail view
      const isCameraDetail = detailTitle?.textContent === "camera";

      if (isCameraDetail) {
        setCameraMode({ preview: false, detail: true });
        restartCameraPolling();
      } else {
        setCameraMode({ preview: false, detail: false });
        pauseCameraPolling();
      }
    });

    setTimeout(() => {
      to.classList.remove("enter");
      currentView = viewName;

      if (viewName === "dashboard") {
        requestAnimationFrame(() => {
          if (pckry) pckry.layout();
          requestAnimationFrame(() => {
            if (linesensorPreview) linesensorPreview.draw();
          });
        });
      }
    }, 180);
  }


  function openDetail(route) {
    const tpl = document.getElementById(`tpl-${route}`);
    if (!tpl) {
      console.warn(`No template found for route: ${route}`);
      return;
    }

    if (detailTitle) detailTitle.textContent = route;

    if (detailContent) {
      detailContent.innerHTML = "";
      detailContent.appendChild(tpl.content.cloneNode(true));
    }

    // Init DETAIL renderer only after template is in DOM
    if (route === "linesensor") {
      const fullCanvas = document.getElementById("linesensor-full");
      const directionEl = document.getElementById("linesensor-data-value");
      try{
        if (fullCanvas) {
          linesensorFull = createLineSensorRenderer({
          canvas: fullCanvas,
          directionEl,
          count: 32,

          // Make it visually match preview
          dotRadius: 16,
          ringPadding: 26,

          onColor: "#ff2a2a",
          offColor: "#4b4b4b",
          warnColor: "#ffd400",

          ringStroke: "rgba(232,232,232,0.55)",
          ringStrokeWidth: 4,
          });
          requestAnimationFrame(() => linesensorFull && linesensorFull.draw());
        }
      }catch(e){
        console.log(`Line sensor renderer init failed for detailed. Error: ${e.message}`);
      }
      fullCanvas.style.width = "720px";
      fullCanvas.style.height = "720px";
    }

    showView("detail");
  }
  // Init terminal
  const terminal_el = document.getElementById("terminal-full");
  if(terminal_el) terminalFull = createTerminal({el: terminal_el});
  // button
  if (backBtn) {
    backBtn.addEventListener("click", () => {showView("dashboard"); setCameraMode({ preview: true, detail: false }); restartCameraPolling();});
  }
  // Packery
  const grid = document.querySelector(".grid");
  if (grid) {
    pckry = new window.Packery(grid, {
      itemSelector: ".grid-item",
      columnWidth: ".grid-sizer",
      gutter: 10,
      percentPosition: true,
      onColor: "#e8e8e8",
      offColor: "rgba(232,232,232,0.18)",
    });

    grid.querySelectorAll(".grid-item").forEach((item) => {
      const draggie = new Draggabilly(item);
      pckry.bindDraggabillyEvents(draggie);
    });

    let isDragging = false;
    let pendingRelayout = false;
    let relayoutTimer = null;

    function safeRelayout() {
      if (!pckry) return;

      if (isDragging) {
        pendingRelayout = true;
        return;
      }

      clearTimeout(relayoutTimer);
      relayoutTimer = setTimeout(() => {
        if (!pckry || isDragging) return;
        pckry.layout();
      }, 30);
    }

    // Track drag state
    grid.querySelectorAll(".grid-item").forEach((item) => {
      const draggie = new Draggabilly(item);

      draggie.on("dragStart", () => {
        isDragging = true;
      });

      draggie.on("dragEnd", () => {
        isDragging = false;
        if (pendingRelayout) {
          pendingRelayout = false;
          requestAnimationFrame(() => safeRelayout());
        }
      });

      pckry.bindDraggabillyEvents(draggie);
    });

    // Only schedule a layout, do NOT reloadItems on every image load
    grid.addEventListener(
      "load",
      (e) => {
        const el = e.target;
        if (el instanceof HTMLImageElement) safeRelayout();
      },
      true
    );

    grid.addEventListener(
      "error",
      (e) => {
        const el = e.target;
        if (el instanceof HTMLImageElement) safeRelayout();
      },
      true
    );


    let t;
    window.addEventListener("resize", () => {
      clearTimeout(t);
      t = setTimeout(() => pckry && pckry.layout(), 60);
    });
  }

  setCameraHost(streamHost);
  setCameraMode({ preview: true, detail: false });

  // Click handling
  document.addEventListener("click", (e) => {
    const closeBtn = e.target.closest(".widget-close");
    if (closeBtn) {
      e.stopPropagation();

      const item = closeBtn.closest(".grid-item");
      if (!item || !pckry) return;
      if (item.dataset.closeable === "false") return;

      item.style.transition = "opacity 150ms ease, transform 150ms ease";
      item.style.opacity = "0";
      item.style.transform = "scale(0.96)";

      setTimeout(() => {
        pckry.remove(item);
        pckry.layout();

        requestAnimationFrame(() => {
          const remaining = pckry.getItemElements();
          const nonTerminal = remaining.filter((el) => el.dataset.closeable !== "false");
          if (nonTerminal.length === 0) location.reload();
        });
      }, 150);

      return;
    }

    const widget = e.target.closest(".grid-item");
    if (!widget) return;
    if (widget.dataset.clickable === "false") return;

    const route = widget.dataset.route;
    if (!route) return;

    openDetail(route);
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pauseCameraPolling();
    else restartCameraPolling();
  });
});

(async function setVersionLabel() {
  try {
    let v = null;
    if(window.appAPI) v = await window.appAPI.getVersion();
    else v = await fetch("/api/app-get-version").then(res => res.json()).then(data => data.version).catch(() => null);
    const el = document.getElementById("version-label");
    if (el && v != null) el.textContent = `v${v}`;
  } catch (e) {
    console.error("Failed to get version:", e);
  }
})();
