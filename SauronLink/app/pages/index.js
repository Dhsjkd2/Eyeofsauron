//import {initLineSensor} from "./widgets/linesensor.js";
//import {initCompass} from "./widgets/compass.js";

let pckry = null;

// line sensor variables
let linesensorPreview;
let linesensorFull;

let prevLine = Array(32).fill(false);
let prevDir = "N/A";

window.addEventListener("DOMContentLoaded", () => {
  const views = {
    dashboard: document.getElementById("view-dashboard"),
    detail: document.getElementById("view-detail"),
  };

  let currentView = "dashboard";

  const detailContent = document.getElementById("detail-content");
  const detailTitle = document.getElementById("detail-title");
  const backBtn = document.getElementById("btn-back");

  function showView(viewName) {
    if (viewName === currentView) return;

    const from = views[currentView];
    const to = views[viewName];
    if (!from || !to) return;

    // Hide the current view immediately to prevent any flash
    from.hidden = true;
    from.classList.remove("exit");

    // Show the new view immediately
    to.hidden = false;

    // Optional: if you add CSS animations later, use these hooks
    to.classList.add("enter");
    setTimeout(() => {
      to.classList.remove("enter");
      currentView = viewName;

      if (viewName === "dashboard" && pckry) pckry.layout();
    }, 180);

    // Rendering graphics - Load all the basic templates for the graphics

    // Line sensor

    const previewLineCanvas = document.getElementById("linesensor-preview");
    if(previewLineCanvas){
      /*
      linesensorPreview = initLineSensor({
        canvas: previewLineCanvas,
        direction: null,
        nums_sensors: 32,
        dot_radius: 5,
      });
      linesensorPreview.setDots(prevLine)
      */
    }

    // Compass
    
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

    showView("detail");
  }

  if (backBtn) {
    backBtn.addEventListener("click", () => showView("dashboard"));
  }

  // ---------- Packery ----------
  const grid = document.querySelector(".grid");
  if (grid) {
    pckry = new Packery(grid, {
      itemSelector: ".grid-item",
      columnWidth: ".grid-sizer",
      gutter: 10,
      percentPosition: true,
    });

    // Optional: Draggabilly hookup (only if you want drag)
    grid.querySelectorAll(".grid-item").forEach((item) => {
      const draggie = new Draggabilly(item);
      pckry.bindDraggabillyEvents(draggie);
    });

    let t;
    window.addEventListener("resize", () => {
      clearTimeout(t);
      t = setTimeout(() => pckry && pckry.layout(), 60);
    });
  }

  // ---------- Click handling (close vs open) ----------
  document.addEventListener("click", (e) => {
    // 1) Close button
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

        requestAnimationFrame(()=>{
          const grid = document.querySelector(".grid");
          const remaining = pckry.getItemElements();

          const nonTerminal = remaining.filter(
            (el) => el.dataset.closeable !== "false"
          );
          if (nonTerminal.length === 0) location.reload();
        });
      }, 150);
      
      

      return;
    }

    // 2) Click anywhere on widget => open detail (unless disabled)
    const widget = e.target.closest(".grid-item");
    if (!widget) return;

    if (widget.dataset.clickable === "false") return;

    const route = widget.dataset.route;
    if (!route) return;

    openDetail(route);
  });
  // ---------- Version label ----------
  (async function setVersionLabel() {
    try {
      const v = await window.appAPI?.getVersion?.();
      const el = document.getElementById("version-label");
      if (el && v != null) el.textContent = `v${v}`;
    } catch (e) {
      console.error("Failed to get version:", e);
    }
  })();
});
