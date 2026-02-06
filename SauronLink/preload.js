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

    if(!actions[action]?.includes(action)){
      throw new Error("Invalid action requested");
    }
    return ipcRenderer.invoke(channel, action, payload);
  }
}
contextBridge.exposeInMainWorld('appAPI', appAPIS);
