function pad2(n){ return String(n).padStart(2, "0"); }

function toMS(ts){
  if(typeof ts === "number") return ts;
  if(ts && typeof ts.toNumber === "function") return ts.toNumber();
  return Number(ts);
}

function fmtTime(ts) {
  const d = new Date(Number(ts));
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}.${String(d.getMilliseconds()).padStart(3,"0")}`;
}

// map your int32 level to CSS class
function levelClass(level) {
  switch (level) {
    case 0: return "term-trace";
    case 1: return "term-debug";
    case 2: return "term-info";
    case 3: return "term-warn";
    case 4: return "term-error";
    case 5: return "term-fatal";
    default: return "term-info";
  }
}

function levelLabel(level) {
  switch (level) {
    case 0: return "T";
    case 1: return "D";
    case 2: return "I";
    case 3: return "W";
    case 4: return "E";
    case 5: return "F";
    default: return "?";
  }
}

function createTerminal({
  el,
  maxLines = 600,
  maxChars = 200_000,
  autoScroll = true,
} = {}) {
  if (!el) return null;

  const lines = [];
  let totalChars = 0;

  function trim() {
    while (lines.length > maxLines || totalChars > maxChars) {
      const n = lines.shift();
      if (n) totalChars -= (n.textContent?.length || 0);
    }
  }

  function redraw() {
    el.textContent = "";
    const frag = document.createDocumentFragment();
    for (const n of lines) frag.appendChild(n);
    el.appendChild(frag);
    if (autoScroll) el.scrollTop = el.scrollHeight;
  }

  function appendLog({ message, timestamp, level }) {
    const cls = levelClass(level);
    const t = fmtTime(timestamp);
    const l = levelLabel(level);

    const line = document.createElement("span");
    line.className = `terminal-line ${cls}`;
    line.textContent = `${t} ${l} ${message}\n`;

    lines.push(line);
    totalChars += line.textContent.length;

    trim();

    // Incremental update without full redraw
    if (el.childNodes.length === lines.length) {
      el.appendChild(line);
    } else {
      redraw();
      return;
    }

    // If we trimmed, we must redraw because we removed from the front
    if (el.childNodes.length !== lines.length) redraw();
    else if (autoScroll) el.scrollTop = el.scrollHeight;
  }

  function clear() {
    lines.length = 0;
    totalChars = 0;
    el.textContent = "";
  }

  return { appendLog, clear, redraw };
}
