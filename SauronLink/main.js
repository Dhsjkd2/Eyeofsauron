const path = require('path');
const { app, BrowserWindow, nativeImage } = require('electron/main')

const createWindow = () => {
  const iconPath = path.join(__dirname, 'assets', 'favico.ico'); // absolute
  const icon = nativeImage.createFromPath(iconPath);

  const win = new BrowserWindow({
    width: 800,
    height: 600,
    icon,
    show: false,
  });

  win.loadFile(path.join(__dirname, 'test.html'));
  win.once('ready-to-show', () => win.show());
}

app.whenReady().then(() => {
  createWindow()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow()
    }
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})