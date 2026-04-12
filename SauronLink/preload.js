const { contextBridge, ipcRenderer } = require('electron');

// App info APIs

const appAPIS = {
  getVersion: () => ipcRenderer.invoke('app:get-version'), // Used for version watermark
  getDateTime: () => ipcRenderer.invoke('app:get-system-time'),  // Used for timers
  startTimer: ({hostname, intervalMS}) => ipcRenderer.invoke('sys:timeout-start', {hostname, intervalMS}), // Start a one-shot timer to check system status
  stopTimer: () => ipcRenderer.invoke('sys:timeout-stop'), // Stop the timer
  createNotif: ({title, body}) => ipcRenderer.invoke('sys:notif', {title, body}), // Create a system notification
  // sending and receiving messages from main and renderer
  send: (channel, data) => {
    let validChannels = ["tx"]; // List of valid channels
    if (validChannels.includes(channel)) {
      ipcRenderer.send(channel, data);
    }
  },
  recv : (channel, func) => {
    let validChannels = ["rx"]; // List of valid channels
    if (validChannels.includes(channel)) {
      // Deliberately strip event as it includes `sender`
      ipcRenderer.on(channel, (event, ...args) => func(...args));
    }
  },
  request: (channel, action, payload) => {
    const actions = {
      fs: ["readFile", "writeFile", "deleteFile"],
      web: ["fetchData", "postData", "ping"],
    };

    if(!actions[channel]?.includes(action)){
      throw new Error("Invalid action requested");
    }
    return ipcRenderer.invoke(channel, action, payload);
  },
  verifyHost: (host) => ipcRenderer.invoke('', {channel: 'ws', action: 'verify', payload: host}), // Verify if a host is alive
  scanLanForHosts: (options) => ipcRenderer.invoke('', {channel: 'ws', action: 'scan', payload: options}), // Scan LAN for hosts
  initWebsocket: (url) => ipcRenderer.invoke('', {channel: 'ws', action: 'connect', payload: url}), // Initialize WebSocket connection
  onWSData: (cb) => ipcRenderer.on('ws:event', (event, packet) => cb(packet)), // Listen for WebSocket events
  getHostUrl: () => ipcRenderer.invoke('', {channel: 'ws', action: 'getHostUrl'}), // Get the URL of the connected WebSocket host
  readUserData: () => ipcRenderer.invoke('', {channel: 'fs', action: 'readUserData'}), // Read user data JSON file
}
contextBridge.exposeInMainWorld('appAPI', appAPIS);
