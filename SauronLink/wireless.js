// File handling all the API for wireless connection (websockets, http, etc.)

const http = require('http');
const WebSocket = require('ws');
const dns = require('dns');
const net = require('net');
const pfb = require('./protob');
const { json } = require('stream/consumers');
const path = require('path');
const { start } = require('repl');
const os = require('os');
const fsp = require('fs/promises');
const { send } = require('process');
const {app} = require('electron/main');

let ws_fin = null;
let ws_url = null;
let server;
let relayserver = null;
const latest_state = {
    telemetrics: [],
    logging: [] 
};

// HTTP GET function
function httpGet(url) {
    let data = '';
    http.get(url, (res) => {
        res.on('data', (chunk) => {
            data += chunk;
        });

        res.on('end', ()=>{
            try{
                const jsonData = JSON.parse(data);
                console.log("HTTP GET Data:", jsonData);
            }catch(e){
                console.error("Error processing HTTP response data:", e.message);
            }
        });
    }).on('error', (err) => {
        console.error("HTTP GET Error:", err.message);
    });
    return JSON.parse(data);
}

function httpPost(url, data, port){
    const post_data = JSON.stringify(data);
    const post_url = new URL(url);
    const http_post_option = {
        hostname: post_url.hostname,
        port: port,
        path: '',
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Content-Length': Buffer.byteLength(post_data)
        }
    };
    const req = http.request(options, (res) =>{
        console.log(`Status code: ${res.statusCode}`);
        res.setEncoding('utf-8');
        let rawData = '';
        res.on('data', (chunk) =>{
            rawData += chunk;
        });
        res.on('end', ()=>{
            try{
                const parsedData = JSON.parse(rawData);
            }catch(e){
                console.error(`Error at HTTP POST: ${e.message}`);
            }
        });
    });

    req.on('error', (e)=>{
        console.error(`HTTP POST request error: ${e.message}`);
    });
    req.write(post_data);
    req.end();
}

// Verify host function
function verifyHost(url) {
  return new Promise((resolve) => {
    try {
      const u = new URL(url);

      if (!["http:", "https:", "ws:", "wss:"].includes(u.protocol)) {
        console.log("Entered URL is not HTTP or WS");
        resolve(false);
        return;
      }

      dns.lookup(u.hostname, (err) => {
        if (err) {
          console.log(`URL ${url} is invalid`);
          resolve(false);
        } else {
          console.log(`URL ${url} is valid`);
          resolve(true);
        }
      });
    } catch (e) {
      console.log(`Error regarding URL creation: ${e}. Input: ${url}`);
      resolve(false);
    }
  });
}

function findHosts(){
    
}

function setRelayServer(ws){
  relayserver = ws;
}

// WS
function initialiseWebSocket(url, onPacket = null) {
  return new Promise(async (resolve, reject) => {
    const ok = await verifyHost(url);
    if (!ok) {
      reject(new Error("Invalid or unreachable host"));
      return;
    }
    const ws = new WebSocket(url);
    ws_fin = ws;
    ws_url = url;

    function forwardPacket(packet){
      if(typeof onPacket === "function"){
        onPacket(packet);
      }
      if(relayserver && typeof relayserver.broadcast === "function"){
        relayserver.broadcast(packet);
      }
    }

    ws.on("open", () => {
      console.log(`WebSocket connection established to ${url}`);
      if(typeof onPacket === "function"){
        onPacket({type: "status", event: "open"});
      }
      forwardPacket({ type: "status", event: "open" });
      resolve(ws);
    });

    ws.on("close", () => {
      console.log(`WebSocket connection to ${url} closed`);

      ws_fin = null;

      if (typeof onPacket === "function") {
        onPacket({ type: "status", event: "close"});
      }
      forwardPacket({ type: "status", event: "close" });
    });

    ws.on("error", (error) => {
      console.error(`WebSocket error: ${error.message}`);
      if (typeof onPacket === "function") {
        onPacket({ type: "error", event: "error", error: error.message });
      }
      forwardPacket({ type: "status", event: "error", error: error.message });
    });

    ws.on("message", (data) => {
      try {
        const buf = Buffer.isBuffer(data) ? data : Buffer.from(data);

        if (buf.length < 2) {
          console.warn("Received packet too short to decode");
          return;
        }

        const msgType = buf[0];
        const payload = buf.subarray(1);

        let decoded = null;
        let kind = null;

        switch (msgType) {
          case 1:
            decoded = pfb.decodeData(payload, "telemetrics");
            latest_state.telemetrics.push(decoded);
            kind = "telemetrics";
            console.log("Received telemetrics data via WebSocket:", decoded);
            break;

          case 2:
            decoded = pfb.decodeData(payload, "logging");
            latest_state.logging.push(decoded);
            kind = "logging";
            console.log("Received logging data via WebSocket:", decoded);
            break;

          default:
            console.error(`Unknown message type received via WebSocket: ${msgType}`);
            return;
        }

        const packet = {
          type: kind,
          data: decoded
        }

        if(relayserver) forwardPacket(packet);

        if (typeof onPacket === "function") {
          onPacket({
            type: kind,
            data: decoded
          });
        }

      } catch (e) {
        console.error(`Error processing WebSocket message. E: ${e.message}`);
      }
    });
  });
}

function getHostUrl(){
    if(!ws_fin || ws_fin.readyState !== WebSocket.OPEN) return null;
    const u = new URL(ws_url);
    return u.hostname;
}

function sendDataWS(data){
    if(!ws_fin || ws_fin.readyState !== WebSocket.OPEN){
        console.error("WebSocket is not connected");
        return;
    }
    const message = {};
    ws.send(JSON.stringify(message));
}

function resolveRoot(p){
    if(p.startsWith("/assets/")) return path.join(__dirname, "app", "assets");
    if(p.startsWith("/style/")) return path.join(__dirname, "app", "style");
    return path.join(__dirname, "app", "pages");
}

function startServer({port = 3002, webRoot} = {}){
    webRoot = webRoot || path.join(__dirname, 'app',);

    console.log("webRoot:", webRoot);


    server = http.createServer(async (req, res) => {
        console.log("Web req: ", req.method, req.url, " from: ", req.socket.remoteAddress);
        try{
            const u = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
            let p = u.pathname || "/";
            const root = resolveRoot(p);
            await serveStatic(res, root, p);
            return;
        }catch(e){
            return jsony(res, 500, {ok: false, error: String(e.message) || e});
        }
    });

    // Debugging only, log connections
    server.on("error", (err) => {
        console.error("Server error:", err && err.code && err.message, err);;
    });
    server.on("listening", () => {
        console.log(`Server is listening on ${JSON.stringify(server.address(), null, 2)}`);
    });

    // Start server
    server.listen(port, "0.0.0.0", () => {
        console.log("Web UI:");
        console.log(`http://localhost:${port}`);
        console.log(`http://${getLocalIP()}:${port}`);
    });
    
    // Create forwarder
    relayserver = attachWebSocketServer(server);
    
    return server;
}

function jsony(res, code, obj){
    const data = Buffer.from(JSON.stringify(obj));
    res.writeHead(code, {
        'Content-Type': 'application/json; charset=utf-8',
        'Content-Length': data.length,
        'Cache-Control': 'no-store',
    });
    res.end(data);
}

function readJson(req){
    return new Promise((resolve, reject) => {
        let raw = "";
        req.on('data', (chunk) => {
            raw += chunk;
        });
        req.on('end', () => {
            try{
                resolve(raw ? JSON.parse(raw) : {});
            }catch(e){
                reject(e);
            }
        });
        req.on('error', (err) => reject(err));
    });
}

function attachWebSocketServer(server){

  const wss = new WebSocket.Server({noServer: true});
  const clients = new Set();

  server.on("upgrade", (req, socket, head) =>{
    let parsedUrl;
    try{
      const reqUrl = typeof req.url === "string" ? req.url : "/";
      const host = typeof req.headers.host === "string" ? req.headers.host : "localhost";
      parsedUrl = new URL(reqUrl, `http://${host}`);
    }catch(e){
      console.error("WS upgrade URL parse failed: ", e.message, "URL:", req.url);
      socket.destroy();
      return;
    }
    
    if(url.pathname !== "/ws"){
      socket.destroy();
      return;
    }

    wss.handleUpgrade(req, socket, head, (ws)=>{
      wss.emit("connection", ws, req);
    });
  });

  wss.on("connection", (ws, req) => {
    console.log("WebSocket connection from", req.socket.remoteAddress);
    clients.add(ws);

    ws.on("close", () =>{
      clients.delete(ws);
    });
    ws.on("error", () =>{
      clients.delete(ws);
    });
    ws.send(JSON.stringify({type: "status", event: "connected"}));
  });

  return {
    broadcast(packet){
      const msg = JSON.stringify(packet);
      for(const ws of clients){
        if(ws.readyState === WebSocket.OPEN) {
          try{
            ws.send(msg);
          }catch(_){}
        }
      }
    }
  };
}

async function serveStatic(res, root, reqPath){
    let p = String(reqPath || "/");
    if(p.startsWith("/assets/")) p = p.slice("/assets/".length);
    else if(p.startsWith("/style/")) p = p.slice("/style/".length);
    else if(p.startsWith("/api/")){
      if(p === "/api/ws-url"){
        console.log("WebSocket URL requested via API");
        return jsony(res, 200, {ok: true, url: getHostUrl()});
      }

      if(p === "/api/app-get-version"){
        console.log("Version requested via API");
        return jsony(res, 200, {ok: true, version: app.getVersion()});
      }
    }
    else if(p.startsWith("/")) p = p.slice(1);

    const safePath = sanitizePath(p);

    if(safePath === "" || safePath === "/" || safePath === "."){
        return sendFile(res, path.join(root, "index.html"));
    }
    const fullPath = path.join(root, safePath);
    console.log(`Serving static file. Root: ${root}, ReqPath: ${p}, SafePath: ${safePath}, FullPath: ${fullPath}`);

    let stat;
    try{
        stat = await fsp.stat(fullPath);
        if(stat.isDirectory()){
            const indexPath = path.join(fullPath, "index.html");
            try{
                await fsp.access(indexPath);
            }catch(e){
                const hasExt = path.posix.basename(fullPath).includes(".");
                if(hasExt){
                    console.warn(`Directory requested but has an extension. Path: ${fullPath}\n`);
                    return jsony(res, 404, {ok: false, error: "Not found", path: reqPath});
                }
                await sendFile(res, path.join(root,"index.html"));
                return;
            }
        }

        await sendFile(res, fullPath);
        return;
    }catch(e){
        await sendFile(res, path.join(root, "pages","index.html"));
        return;
    }
    
    

    return sendFile(res, fullPath);
}

function sanitizePath(p){
    p = String(p || "");
    p = p.split("?")[0].split("#")[0];
    p = p.replace(/\/+/g, "/");
    while(p.startsWith("/")) p = p.slice(1);
    const parts = p.split("/").filter(part => part && part !== "." && part !== "..");
    return parts.join("/");
}

async function sendFile(res, filePath){
    try{
        const data = await fsp.readFile(filePath);
        res.writeHead(200, {
            'Content-Type': mime(filePath),
            'Content-Length': data.length,
            'Cache-Control': 'no-store',
        });
        res.end(data);
    }catch(e){
        res.writeHead(404, {'Content-Type': 'text/plain; charset=utf-8'});
        res.end("404 Not Found");
        console.log(`Error: ${e.message}`);
    }
}

function mime(fp){
    const ext = path.extname(fp).toLowerCase();
    if(ext === ".html") return "text/html; charset=utf-8";
    if(ext === ".js") return "text/javascript; charset=utf-8";
    if(ext === ".css") return "text/css; charset=utf-8";
    if(ext === ".json") return "application/json; charset=utf-8";
    if(ext === ".png") return "image/png";
    if(ext === ".jpg" || ext === ".jpeg") return "image/jpeg";
    if(ext === ".gif") return "image/gif";
    if(ext === ".ico") return "image/x-icon";
    if(ext === ".svg") return "image/svg+xml";  
    return "application/octet-stream";
}

function getLocalIP(){
    const nets = os.networkInterfaces();
    for(const name of Object.keys(nets)){
        for(const n of nets[name] || []){
            if(n.family === 'IPv4' && !n.internal) return n.address;
        }
    }
    return "127.0.0.1";
}

function stopServer(){
    if(!server) return;
    server.close();
    server = null;
}

function ipToInt(ip) {
  const p = ip.split(".").map(Number);
  if (p.length !== 4) return null;
  return ((p[0] << 24) >>> 0) + (p[1] << 16) + (p[2] << 8) + p[3];
}

function intToIp(n) {
  return [
    (n >>> 24) & 255,
    (n >>> 16) & 255,
    (n >>> 8) & 255,
    n & 255,
  ].join(".");
}

function getLocalIPv4() {
  const ifs = os.networkInterfaces();
  for (const name of Object.keys(ifs)) {
    for (const a of ifs[name] || []) {
      if (a && a.family === "IPv4" && !a.internal) {
        return { address: a.address, netmask: a.netmask };
      }
    }
  }
  return null;
}

function subnetRange(address, netmask) {
  const ip = ipToInt(address);
  const mask = ipToInt(netmask);
  if (ip == null || mask == null) return null;

  const network = (ip & mask) >>> 0;
  const broadcast = (network | (~mask >>> 0)) >>> 0;

  // skip network and broadcast
  const start = network + 1;
  const end = broadcast - 1;

  // refuse very large scans by default
  const hostCount = end >= start ? (end - start + 1) : 0;
  return { start, end, hostCount };
}

function tcpProbe(host, port, timeoutMs) {
  return new Promise((resolve) => {
    const s = new net.Socket();
    let done = false;

    function finish(ok) {
      if (done) return;
      done = true;
      try { s.destroy(); } catch {}
      resolve(ok);
    }

    s.setTimeout(timeoutMs);
    s.once("connect", () => finish(true));
    s.once("timeout", () => finish(false));
    s.once("error", () => finish(false));

    s.connect(port, host);
  });
}

function httpProbe(host, port, path, timeoutMs) {
  return new Promise((resolve) => {
    const req = http.request(
      {
        host,
        port,
        path,
        method: "GET",
        timeout: timeoutMs,
      },
      (res) => {
        // any response means something is there
        res.resume();
        resolve({ ok: true, status: res.statusCode || 0 });
      }
    );

    req.on("timeout", () => {
      req.destroy();
      resolve({ ok: false, status: 0 });
    });

    req.on("error", () => resolve({ ok: false, status: 0 }));
    req.end();
  });
}

// Main scan function
async function scanLanForHosts({
  port = 8000,
  httpPath = "/",
  timeoutMs = 250,
  concurrency = 64,
  maxHosts = 1024,       // hard cap
  requireHttp = false,   // if true, only return hosts that answer HTTP
} = {}) {
  const local = getLocalIPv4();
  if (!local) return [];

  const r = subnetRange(local.address, local.netmask);
  if (!r) return [];

  if (r.hostCount > maxHosts) {
    // If you are on a /16 etc, this prevents scanning 65k hosts by accident.
    // You can raise maxHosts if you need it.
    return [];
  }

  const results = [];
  let cursor = r.start;

  async function worker() {
    while (true) {
      const n = cursor;
      cursor += 1;
      if (n > r.end) return;

      const host = intToIp(n);

      // skip own IP
      if (host === local.address) continue;

      const tcpOk = await tcpProbe(host, port, timeoutMs);
      if (!tcpOk) continue;

      if (!requireHttp) {
        results.push(host);
        continue;
      }

      const h = await httpProbe(host, port, httpPath, timeoutMs);
      if (h.ok) results.push(host);
    }
  }

  const workers = [];
  const c = Math.max(1, Math.min(concurrency, 512));
  for (let i = 0; i < c; i++) workers.push(worker());

  await Promise.all(workers);

  // stable order
  results.sort((a, b) => (ipToInt(a) || 0) - (ipToInt(b) || 0));
  return results;
}


module.exports = {
    httpGet,
    initialiseWebSocket,
    verifyHost,
    sendDataWS,
    ws_fin,
    startServer,
    stopServer,
    scanLanForHosts,
    getHostUrl,
};

