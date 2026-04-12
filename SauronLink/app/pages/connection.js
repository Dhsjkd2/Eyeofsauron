let hosturl;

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

async function connect(){
  await window.appAPI.createNotif({title: "Connection Attempt", body: `Trying to connect to ${hosturl}`});
  //window.location.replace("index.html"); // placeholder
  //window.currentStreamHost = "192.168.1.42";
  if(document.getElementById("http-address").value == undefined || document.getElementById("http-address").value == ""){
    return; // Skip if the input is empty
  }
  let url = document.getElementById("http-address").value.trim();
  let res = window.appAPI.verifyHost(url);
  if(res === false){
    console.error("Invalid or unreachable host");
    return;
  }else{
    console.log("Host is valid and reachable");
    try{
      const ok = await window.appAPI.initWebsocket(url);
      if(!ok){
        return;
      }
      window.location.replace("index.html");
    }catch(e){
      console.error("Error during connection:", e);
    }
  }
}


const host_options = [];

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

async function hostSuggestionCallback(){
  let host_suggestions = [];
  host_suggestions = await window.appAPI.scanLanForHosts({timeout: 500});
  for(const h of host_suggestions){
    host_options.push(h);
  }
  updateHostSuggestions(host_options);
  console.log("Updated host suggestions:", host_options);
}

function initHostSuggestions(){
  // Read user data JSON file and all the past hosts to the list
  const prev_hosts = window.appAPI.readUserData()?.past_hosts ?? [];
  console.log("Previous hosts from user data:", prev_hosts);
  host_options.push(...prev_hosts);
  updateHostSuggestions(host_options);
}

// Test
//updateHostSuggestions(host_options);

// Actual code
initHostSuggestions();
setInterval(hostSuggestionCallback, 2000); // Update every second