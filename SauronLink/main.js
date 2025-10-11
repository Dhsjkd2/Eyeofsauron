const path = require('path');
const fs = require('fs');
const { app, BrowserWindow, ipcMain, nativeImage } = require('electron/main')

function createWindow() {
  const iconPath = path.join(__dirname, 'app/assets', 'favico.ico'); // absolute
  const icon = nativeImage.createFromPath(iconPath);
  const preloadPath = path.join(__dirname, 'app', 'preload.js');
  console.log('[main] preload:', preloadPath, fs.existsSync(preloadPath) ? '(exists)' : '(MISSING)');
  const win = new BrowserWindow({
    width: 800,
    height: 600,
    icon,
    show: false,
    frame: false,
    titleBarStyle: 'hidden',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      preload: preloadPath,
    },
  });

  win.loadFile(path.join(__dirname, 'app/pages/index.html'));
  win.once('ready-to-show', () => win.show());
}

ipcMain.handle('get-app-version', () => app.getVersion());

app.whenReady().then(() => {
  if (process.platform === 'win32') app.setAppUserModelId('com.i4c.SauronLink');
  createWindow();
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});