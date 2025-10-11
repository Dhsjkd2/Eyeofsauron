const { contextBridge, ipcRenderer } = require('electron');

console.log('[preload] loaded. Electron:', process.versions.electron);

contextBridge.exposeInMainWorld('sauron', {
  getVersion: async () => {
    const v = await ipcRenderer.invoke('get-app-version');
    console.log('[preload] version from main:', v);
    return v;
  },
});
