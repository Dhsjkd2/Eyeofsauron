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
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true, // Needed for Preload scripts
      sandbox: true,
    },
  });

  win.loadFile(path.join(__dirname, 'app/pages/connection.html'));
  win.once('ready-to-show', () => win.show());
}

ipcMain.handle('app:get-version', () => app.getVersion());
ipcMain.handle('app:get-system-time', async (event) => {return new Date().toLocaleString();});


app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});




app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

// Prevent multiple instances of the app
if (!app.requestSingleInstanceLock()) {
	app.quit();
}

app.on('second-instance', () => {
	if (mainWindow) {
		if (mainWindow.isMinimized()) {
			mainWindow.restore();
		}

		mainWindow.show();
	}
});

// Handle IPC requests

ipcMain.on("tx", (event, args) => {
  // Handle the message from renderer process
  switch(args){
    
  }
  win.webContents.send("rx", 'Response data');
});