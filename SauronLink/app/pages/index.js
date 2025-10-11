// app/pages/index.js
console.log('[renderer] boot');
(async () => {
  console.log('[renderer] window.sauron exists?', !!window.sauron);
  try {
    if (!window.sauron) throw new Error('preload not loaded / window.sauron undefined');
    const version = await window.sauron.getVersion();
    console.log('[renderer] got version:', version);
    const el = document.getElementById('version-label');
    if (el) el.textContent = `v${version}`;
  } catch (e) {
    console.warn('[renderer] failed to get version:', e);
    const el = document.getElementById('version-label');
    if (el) el.textContent = 'vDEV';
  }
})();
