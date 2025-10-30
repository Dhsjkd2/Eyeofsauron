const { contextBridge, ipcRenderer } = require('electron');
const fs = require('fs');
const path = require('path');

import WebSocket from 'ws';

// App info APIs
contextBridge.exposeInMainWorld('appAPI', {
  getVersion: () => ipcRenderer.invoke('app:get-version'),
  getDateTime: () => ipcRenderer.invoke('app:get-system-time'),
});

// File APIs
contextBridge.exposeInMainWorld('fileAPI', {
  readFileFromPath: (filepath) => fs.readFileSync(filepath, 'utf-8'),
  checkFileExists: (filepath) => fs.existsSync(filepath),
});

// Web APIs
let ws = null;

contextBridge.exposeInMainWorld('webAPI', {
  // Web socket functions
  connectWS: async (url) => {
  /*
  Instructions:
  
  */
    if(ws && ws.readyState !== WebSocket.CLOSED){
      ws.close()
    }
    
    ws = new WebSocket(url);
    ws.addEventListener("open", () => emit("open"));
    ws.addEventListener("message", (ev) => emit("message", ev.data));
    ws.addEventListener("close", () => emit("close"));
    ws.addEventListener("error", (err) => emit("error", err));
  },
  send: (msg) => {
    if(!ws || ws.readyState != WebSocket.OPEN){
      throw new Error("Websocket is not connected!");
    }
    ws.send(msg);
  },
  close: () => {
    if(ws) ws.close();
  },
  isConnected:() => {
    return ws?.readState === WebSocket.OPEN;
  },
  scan: () =>{

  },

  // HTTP functions

});
