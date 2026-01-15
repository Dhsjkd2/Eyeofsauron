async function setVersionLabel() {
  try {
    const v = await window.appAPI.getVersion();
    console.log(v);
    const el = document.getElementById('version-label');
    if (el) el.textContent = `v${v}`;
  } catch (e) {
    console.error('Failed to get version:', e);
  }
}
setVersionLabel();

function connect(){
  window.location.replace("index.html"); // placeholder
}