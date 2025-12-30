// Init packery
window.addEventListener("DOMContentLoaded", () => {
  const grid = document.querySelector(".grid");
  if (!grid) return;

  const pckry = new Packery(grid, {
    itemSelector: ".grid-item",
    columnWidth: ".grid-sizer",
    gutter: 10,           // MUST match --gap
    percentPosition: true
  });

  // Re-layout on resize (debounced)
  let t;
  window.addEventListener("resize", () => {
    clearTimeout(t);
    t = setTimeout(() => pckry.layout(), 60);
  });

  // store it globally so you can remove widgets later
  window.pckry = pckry;
});

// Set version label
async function setVersionLabel() {
  try {
    const v = await window.appAPI.getVersion();
    const el = document.getElementById('version-label');
    if (el) el.textContent = `v${v}`;
  } catch (e) {
    console.error('Failed to get version:', e);
  }
}
setVersionLabel();

// Declare function to remove widgets
function removeWidget(selector) {
  const el = document.querySelector(selector);
  if (!el) return;
  window.pckry.remove(el);
  window.pckry.shiftLayout();
}

// 
document.addEventListener("click", (e) => {
  const btn = e.target.closest(".widget-close");
  if (!btn) return;

  const grid = document.querySelector(".grid");
  e.stopPropagation();
  const item = btn.closest(".grid-item");
  if (!grid || !item || !window.pckry) return;

  // Fade-out
  item.style.transition = "opacity 150ms ease, transform 150ms ease";
  item.style.opacity = "0";
  item.style.transform = "scale(0.96)";

  setTimeout(() => {
    window.pckry.remove(item);
    window.pckry.shiftLayout();

  }, 150);

  const widget = e.target.closest(".grid-item");
  if (!widget) return;
  // Redirect user to more comprehensive view of the widget

});
