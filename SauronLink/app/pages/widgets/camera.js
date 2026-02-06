let currentHost = null;
let frameTimer = null;

function set_frame(host_url) {
  const url = `http://${host_url}:8000/stream.mjpg`;

  const imgPrev = document.querySelector('#camera-preview');
  if (imgPrev && imgPrev.src !== url) {
    imgPrev.src = url;
    imgPrev.style.display = 'block';
  }

  const imgFull = document.querySelector('#camera-full');
  if (imgFull && imgFull.src !== url) {
    imgFull.src = url;
    imgFull.style.display = 'block';
  }

  currentHost = host_url;
}

function stop_frames() {
  const imgPrev = document.querySelector('#camera-preview');
  if (imgPrev) imgPrev.src = "";

  const imgFull = document.querySelector('#camera-full');
  if (imgFull) imgFull.src = "";
}

function set_polling(host_url, fps = 10){
    currentHost = host_url;

    stop_frames();

    const interval = Math.max(1000 / fps, 50); // limit FPS

    frameTimer = setInterval(() => {
        const ts = Date.now();
        const url = `http://${host_url}:8000/frame.jpg?t=${ts}`;

        // Preview
        const imgPrev = document.querySelector("#camera-preview");
        if (imgPrev) {
            imgPrev.src = url;
            imgPrev.style.display = "block";
        }

        const imgFull = document.querySelector("#camera-full");
        if (imgFull) {
        imgFull.src = url;
        imgFull.style.display = "block";
        }
    }, interval);
}

function setup(host_url) {
  if (!host_url) {
    console.warn("setup(): no host provided");
    return;
  }

  if (currentHost === host_url && frameTimer) {
    return;
  }

  currentHost = host_url;

  stop_frames();


  set_polling(host_url, 8); // default preview FPS


  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      stop_frames();
    } else if (currentHost) {
      set_polling(currentHost, 8);
    }
  });


  window.addEventListener("beforeunload", () => {
    stop_frames();
  });
}

document.getElementById("DOMContentLoaded", () => {
    const host = window.currentStreamHost;
    if(!host) return;

    setup(host);
});