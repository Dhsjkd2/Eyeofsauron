// app/pages/index.js
(async () => {
  try {
    console.log('[renderer] window.sauron exists?', !!window.sauron);
    const version = await window.sauron.getVersion();
    console.log('[renderer] got version:', version);
    const el = document.getElementById('version-label');
    if (el) el.textContent = `v${version}`;
  } catch (err) {
    console.warn('[renderer] failed to get version', err);
    const el = document.getElementById('version-label');
    if (el) el.textContent = 'vDEV';
  }
})();
