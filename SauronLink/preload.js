const { contextBridge, ipcRenderer } = require('electron');
const fs = require('fs');
const path = require('path');

// App info APIs
contextBridge.exposeInMainWorld('appAPI', {
  getVersion: () => ipcRenderer.invoke('app:get-version'),
});

// File APIs
contextBridge.exposeInMainWorld('fileAPI', {
  readFileFromPath: (filepath) =>fs.readFileSync(filepath, 'utf-8'),
  checkFileExists: (filepath) => fs.existsSync(filepath),
});

// Web APIs
contextBridge.exposeInMainWorld('webAPI', {
  connectWS: async (url) => {
  /*
  Web-socket code
  */
  },
  send: (msg) => {

  },
  close: () => {

  },
  scan: () =>{
    
  }

});
