const path = require('path');
const fs = require('fs');
const { app, BrowserWindow, ipcMain, nativeImage } = require('electron/main');
const { get } = require('http');

function createWindow() {
  const iconPath = path.join(__dirname, 'app/assets', 'favico.ico'); // absolute

  const win = new BrowserWindow({
    width: 1040,
    height: 820,
    icon: iconPath,
    show: false,
    frame: false,
    titleBarStyle: 'hidden',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      sandbox: false,
    },
  });

  win.loadFile(path.join(__dirname, 'app/pages/connection.html'));
  win.once('ready-to-show', () => win.show());
}


app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});




app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});



