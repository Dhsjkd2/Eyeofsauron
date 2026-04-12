const path = require('path');
const fs = require('fs');
const { app, BrowserWindow, ipcMain, nativeImage, Notification } = require('electron/main');
const { get } = require('http');
const wireless = require('./wireless');
const fileAPI = require('./file');
const pfb = require('./protob');


// Check if config file exists, if not create it
const default_conf_fp = path.join(__dirname, 'app', 'assets', 'default-schema.json'); // file of the default schema, shipped with the app
const user_config_dir = path.join(app.getPath('userData'),'user-config');
const user_conf_fp = path.join(app.getPath('userData'),'user-config', 'user-config.json'); // file of the user schema, stored in app data
let user_conf;
let mainWindow;

// Disconnect timer setup
let lastAlive;
let timer;

// Streaming host

// Web app
let webapp = null;

// Ws
let wsAlive = false;

function ensureWebAppStart(){
  if(webapp) return;

  webapp = wireless.startServer({
    port: 3002,
    webRoot: path.join(__dirname, 'app')
  });
}

function ensureWebAppStop(){
  if(!webapp) return;

  wireless.stopServer();
  webapp = null;

  console.log("Web app stopped");
}

function syncWebApp(){
  if (wsAlive) ensureWebAppStart();
  else ensureWebAppStop();
}

function setWsAlive(v){
  // Used for the webapp hosting
  const next = !!v;
  if(wsAlive === next) return;
  wsAlive = next;
  syncWebApp();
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
  mainWindow = win;
}

function createNotif(title, body){
  new Notification({ title: title, body: body }).show();
}

function createTimerOneShot({timeout_ms = 100, hostname}){
  // Once the timer is stopped, it will be deleted. Intended for one time use
  if(!hostname){
    console.warn("Timer unable to start. Hostname not provided");
    return;
  }
  let running = false;

  timer = setInterval(async () =>{
    if(running) return; // Prevent overlapping pings
    running = true;
    
    try{
      const isAlive = await wireless.verifyHost(hostname);
      if(isAlive){
        lastAlive = isAlive;
        return;
      }

      if(isAlive !== lastAlive){
        lastAlive = isAlive;
        console.log(`Host ${hostname} is not responding. Last alive: ${lastAlive}`);
      }
    }catch(e){
      console.warn(`Error during timer ping: ${e.message}`);
    }finally{
      running = false;
    }
  }, timeout_ms);
}
function stopTimer(){
  // Stop and delete the timer
  if(timer) clearInterval(timer);
  timer = null;
  lastAlive = null;
}


ipcMain.handle('app:get-version', () => app.getVersion());
ipcMain.handle('app:get-system-time', async (event) => {return new Date().toLocaleString();});
ipcMain.handle('sys:timeout-start', (_e, {hostname, intervalMS}) => {startTimerOneShot({timeout_ms: intervalMS ?? 1000, hostname: hostname}); return true;});
ipcMain.handle('sys:timeout-stop', () => {stopTimer(); return true;});
ipcMain.handle('sys:notif', (_e, {title, body}) => {createNotif(title, body); return true;});
ipcMain.handle('', async (_event, msg) => {
  const { channel, action, payload } = msg || {};
  if(typeof channel !== 'string' || typeof action !== 'string'){
    throw new Error("Invalid request format");
  }
  switch(channel){
    case 'fs':
      if(action === 'readUserData'){
        return fileAPI.readFile(payload, default_conf_fp);
      }
      if(action === 'updateUserData'){
        return fileAPI.writeFile(user_conf_fp, payload);
      }
      if(action === 'deleteFile'){
        return fileAPI.deleteFile(payload);
      }
      if(action === 'cleanupBackups'){
        return fileAPI.cleanupBackups(payload);
      }
      break;
    case 'web':
      if(action === 'fetchData'){

      }
      if(action === 'postData'){
        // Placeholder for POST
      }
      if(action === 'ping'){

      }
      break;
    case 'ws':
      if(action === 'verify'){
        return await wireless.verifyHost(payload);
      }
      if(action === 'connect'){
        await wireless.initialiseWebSocket(payload, (packet) => {
          if(!mainWindow) return;
          if(packet.type === "status"){
            if(packet.event === "open"){
              console.log("WebSocket connection established, starting web app");
              wsAlive = true;
              syncWebApp();
            }
            if(packet.event === "close" || packet.event === "error"){
              console.log("WebSocket connection lost, stopping web app");
              wsAlive = false;
              syncWebApp();
            }
          }
          mainWindow.webContents.send('ws:event', packet);
        });
        return true;
      }
      if(action === 'disconnect'){
        wsAlive = false;
        syncWebApp();
        return wireless.ws_fin.close();
      }
      if(action === 'sendMessage'){
        return wireless.sendDataWS();
      }
      if(action === 'receiveMessage'){

      }
      if(action === 'scan'){
        return await wireless.scanLanForHosts(payload || {});
      }
      if(action === 'getHostUrl'){
        return wireless.getHostUrl();
      }
    break;
    default:
      throw new Error("Unknown channel");
  }
});

app.whenReady().then(() => {
  
  createWindow();
  try{
    if(!fs.existsSync(user_config_dir)) fs.mkdirSync(user_config_dir, { recursive: true });
    if(!fs.existsSync(user_conf_fp)){
      // Create a new file with the same values as the default schema
      console.warn("User config doesn't exist. Creating a default one");
      fs.copyFileSync(default_conf_fp, user_conf_fp);
    }
    fileAPI.cleanupBackups(user_config_dir);
    console.log("Backup cleanup complete");
  }catch(e){
    console.warn("Unable to cleanup backups:", e);
  }

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });

});



app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  stopTimer(); // Clean up timer on app exit
  ensureWebAppStop();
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
