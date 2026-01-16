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

const host_options = ["a", "b", "c"];

const dataList = document.getElementById("host-suggestions");

// Function to add all hosts to the suggestions list
function updateHostSuggestions(found_hosts){
  dataList.innerHTML = "";

  const frag = document.createDocumentFragment();
  found_hosts.forEach((host) => {
    const option = document.createElement("option");
    option.value = host;
    frag.appendChild(option);
  });

  dataList.appendChild(frag);
}

// Test
updateHostSuggestions(host_options);