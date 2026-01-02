const path = require('path');
const fs = require('fs');
const { app, BrowserWindow, ipcMain, nativeImage } = require('electron/main');
const { get } = require('http');

// Check if config file exists, if not create it
const default_conf_fp = path.join(__dirname, 'app/assets', 'default-schema.json'); // file of the default schema, shipped with the app
let user_conf;
try{
  user_conf = JSON.parse(fs.readFileSync());
}catch(err){
  // If file doesn't exist, create default config (using fs)
  console.warn("User config not found, creating default config.");
  fs.copyFile(default_conf_fp, user_conf_fp);
  user_conf = JSON.parse(fs.readFileSync());
}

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
  win.maximize();
}

ipcMain.handle('app:get-version', () => app.getVersion());
ipcMain.handle('app:get-system-time', async (event) => {return new Date().toLocaleString();});
ipcMain.handle('', async (_event, msg) => {
  const { channel, action, payload } = msg || {};
  if(typeof channel !== 'string' || typeof action !== 'string'){
    throw new Error("Invalid request format");
  }
  switch(channel){
    case 'fs':
      if(action === 'readFile'){

      }
      if(action === 'writeFile'){

      }
      if(action === 'deleteFile'){

      }
      break;
    case 'web':
      if(action === 'fetchData'){

      }
      if(action === 'postData'){

      }
      if(action === 'ping'){

      }
      break;
    default:
      throw new Error("Unknown channel");
  }
});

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
