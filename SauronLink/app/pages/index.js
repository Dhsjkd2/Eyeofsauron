var elem = document.querySelector('.grid');
var pckry = new Packery( elem, {
  // options
  itemSelector: '.grid-item',
  gutter: 5,
  percentPosition: true,
  columnWidth: '.grid-sizer'
});

// element argument can be a selector string
//   for an individual element
var pckry = new Packery( '.grid', {
  // options
});

async function setVersionLabel() {
  try {
    const v = await window.appAPI.getVersion();
    const el = document.getElementById('version-label');
    if (el) el.textContent = `v${v}`;
  } catch (e) {
    console.error('Failed to get version:', e);
  }
}
setVersionLabel();