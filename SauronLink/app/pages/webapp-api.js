(function () {
  if (window.appAPI) return;

  let ws = null;
  let listeners = [];
  let reconnectTimer = null;

  function getBrowserWsUrl() {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return proto + "//" + window.location.host + "/ws";
  }

  function emit(packet) {
    for (const cb of listeners) {
      try {
        cb(packet);
      } catch (e) {
        console.error("onWSData callback failed:", e);
      }
    }
  }

  function connectWS() {
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
      return;
    }

    ws = new WebSocket(getBrowserWsUrl());

    ws.addEventListener("open", () => {
      emit({ type: "status", event: "open" });
    });

    ws.addEventListener("message", (ev) => {
      try {
        const packet = JSON.parse(ev.data);
        emit(packet);
      } catch (e) {
        console.error("Failed to parse ws packet:", e);
      }
    });

    ws.addEventListener("close", () => {
      emit({ type: "status", event: "close" });

      clearTimeout(reconnectTimer);
      reconnectTimer = setTimeout(connectWS, 1000);
    });

    ws.addEventListener("error", () => {
      emit({ type: "status", event: "error" });
      try { ws.close(); } catch (_) {}
    });
  }

  async function fetchJson(path, options) {
    const res = await fetch(path, options);
    return await res.json();
  }

  window.appAPI = {
    async getVersion() {
      const r = await fetchJson("/api/app-get-version");
      return r.version;
    },

    async getHostUrl() {
      const r = await fetchJson("/api/ws-url");
      return r.url;
    },

    onWSData(cb) {
      if (typeof cb !== "function") return () => {};
      listeners.push(cb);
      connectWS();

      return function unsubscribe() {
        listeners = listeners.filter((x) => x !== cb);
      };
    }
  };
})();