// File handling APIs for reading and writing to files on the system
const path = require('path');
const fs = require('fs');

function readFile(filePath, defaultPath)
{
    try{
        if(!fs.existsSync(filePath)){
            // Create a new file with the same values as the default schema
            console.warn("File doesn't exist. Creating a default one");
            fs.copyFileSync(defaultPath, filePath);
        }
        return JSON.parse(fs.readFileSync(filePath, "utf-8"));
    }catch(e){
        console.error("File read error:", e);
        return null;
    }
}

function writeFile(filePath, data)
{
    try{
        // Create a dated backup file
        if(fs.existsSync(filePath)){
            const currentTimeStamp = new Date().toLocaleString().replace(/[^\d]/g, "-");
            const oldPath = `${filePath}-${currentTimeStamp}.backup`;
            fs.copyFileSync(filePath, oldPath);
        }
        fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf-8');
        return true;
    }catch(e){
        console.error("File write error:", e);
        return false;
    }
}

function deleteFile(filePath)
{
    try{
        fs.unlinkSync(filePath);
        return true;
    }catch(e){
        console.error("File delete error:", e);
        return false;
    }
}

function cleanupBackups(folderPath) {
  const max_total_size = 50 * 1024 * 1024; // 50 MB

  if (!fs.existsSync(folderPath)) return;

  console.log("[cleanupBackups] Scanning folder:", folderPath);

  const dirEntries = fs.readdirSync(folderPath);
  console.log("[cleanupBackups] All entries:", dirEntries);

  let files = dirEntries.map((name) => {
    const fullPath = path.join(folderPath, name);
    let st;

    try {
      st = fs.statSync(fullPath);
    } catch (e) {
      console.warn("[cleanupBackups] stat failed:", name, e.message);
      return null;
    }

    if (!st.isFile()) {
      console.log("[cleanupBackups] Skipping non-file:", name);
      return null;
    }

    const isBackup = name.endsWith(".backup") || name.includes(".backup-");
    if (!isBackup) {
      console.log("[cleanupBackups] Not a backup:", name);
      return null;
    }

    console.log("[cleanupBackups] Backup found:", name);

    return {
      name,
      fullPath,
      mtimeMs: st.mtimeMs,
      size: st.size,
    };
  }).filter(Boolean);

  console.log("[cleanupBackups] Backup candidates:", files.map(f => f.name));

  if (files.length <= 1) {
    console.log("[cleanupBackups] Nothing to clean (<=1 backup)");
    return;
  }

  files.sort((a, b) => b.mtimeMs - a.mtimeMs);

  const newest = files[0];
  console.log("[cleanupBackups] Newest backup:", newest.name);

  let sum = files.reduce((a, b) => a + b.size, 0);
  console.log("[cleanupBackups] Total backup size:", sum, "bytes");

  if (sum > max_total_size) {
    console.log("[cleanupBackups] Size exceeds limit, cleaning up…");

    for (let i = files.length - 1; i >= 0 && sum > max_total_size; i--) {
      const b = files[i];

      if (b === newest) {
        console.log("[cleanupBackups] Skipping newest backup:", b.name);
        continue;
      }

      console.log("[cleanupBackups] Deleting:", b.name);
      deleteFile(b.fullPath);
      sum -= b.size;
    }
  }

  console.log("[cleanupBackups] Cleanup complete. Final size:", sum, "bytes");
}


module.exports = {
    readFile,
    writeFile,
    deleteFile,
    cleanupBackups
};