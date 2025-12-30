const { contextBridge, ipcRenderer } = require('electron');

// App info APIs

const appAPIS = {
  getVersion: () => ipcRenderer.invoke('app:get-version'), // Used for version watermark
  getDateTime: () => ipcRenderer.invoke('app:get-system-time'),  // Used for timers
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
  }
}
contextBridge.exposeInMainWorld('appAPI', appAPIS);
