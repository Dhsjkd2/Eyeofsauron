const { contextBridge, ipcRenderer } = require('electron');

// App info APIs

const appAPIS = {
  getVersion: () => ipcRenderer.invoke('app:get-version'), // Used for version watermark
  getDateTime: () => ipcRenderer.invoke('app:get-system-time'),  // Used for timers
}
contextBridge.exposeInMainWorld('appAPI', appAPIS);
