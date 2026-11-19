(function (global) {
  "use strict";

  var modal = document.getElementById("cam-modal");
  var video = document.getElementById("cam-video");
  var statusEl = document.getElementById("cam-status");
  var shoot = document.getElementById("cam-shoot");
  var shootText = document.getElementById("cam-shoot-t");
  var titleEl = document.getElementById("cam-title");
  var descEl = document.getElementById("cam-desc");
  var canvas = document.createElement("canvas");

  function hasMedia() {
    return typeof navigator !== "undefined" &&
      navigator.mediaDevices &&
      typeof navigator.mediaDevices.getUserMedia === "function";
  }

  function isSecure() {
    return global.isSecureContext !== false;
  }

  function supported() {
    return isSecure() && hasMedia();
  }

  function errorMessage(error) {
    var name = error && error.name ? error.name : "";
    if (name === "NotAllowedError" || name === "PermissionDeniedError" || name === "SecurityError") {
      return "Izin kamera ditolak. Aktifkan izin kamera pada browser, lalu coba lagi.";
    }
    if (name === "NotFoundError" || name === "DevicesNotFoundError" || name === "OverconstrainedError") {
      return "Kamera tidak ditemukan. Pastikan perangkat memiliki kamera yang aktif.";
    }
    if (name === "NotReadableError" || name === "TrackStartError" || name === "AbortError") {
      return "Kamera sedang dipakai aplikasi lain atau tidak dapat dibuka. Tutup aplikasi lain lalu coba lagi.";
    }
    if (name === "NotSupportedError" || name === "TypeError") {
      return "Pengaturan kamera tidak didukung browser ini. Coba browser lain atau unggah berkas foto.";
    }
    return "Kamera tidak dapat dibuka. Periksa izin dan perangkat, lalu coba lagi.";
  }

  var opened = false;
  var stream = null;
  var options = {};
  var lastFocus = null;
  var readyNotified = false;
  var session = 0;

  function setStatus(text, tone) {
    if (!statusEl) { return; }
    statusEl.textContent = text;
    statusEl.className = "cam-status" + (tone ? " " + tone : "");
  }

  function stopStream() {
    if (stream) {
      stream.getTracks().forEach(function (track) {
        try { track.stop(); } catch (error) { /* ignore */ }
      });
      stream = null;
    }
    if (video) {
      try { video.pause(); } catch (error) { /* ignore */ }
      video.srcObject = null;
    }
  }

  function fail(message) {
    stopStream();
    setStatus(message, "bad");
    if (shoot) { shoot.disabled = true; }
  }

  function notifyReady() {
    if (!opened || readyNotified) { return; }
    readyNotified = true;
    if (shoot) { shoot.disabled = false; }
    setStatus(
      options.mode === "scan"
        ? "Arahkan kamera ke barcode atau QR pada kemasan"
        : "Posisikan objek di dalam bingkai, lalu ambil foto",
      "ok"
    );
    if (typeof options.onReady === "function") {
      try { options.onReady(); } catch (error) { console.error(error); }
    }
  }

  function start(token) {
    var constraints = {
      audio: false,
      video: {
        facingMode: { ideal: "environment" },
        width: { ideal: 1280 },
        height: { ideal: 720 }
      }
    };

    navigator.mediaDevices.getUserMedia(constraints).then(function (nextStream) {
      if (!opened || token !== session) {
        nextStream.getTracks().forEach(function (track) {
          try { track.stop(); } catch (error) { /* ignore */ }
        });
        return;
      }
      stream = nextStream;
      video.srcObject = nextStream;
      video.setAttribute("playsinline", "true");
      video.muted = true;

      var played;
      try { played = video.play(); } catch (error) { played = null; }
      if (played && typeof played.then === "function") {
        played.then(function () {
          if (token === session) { notifyReady(); }
        }).catch(function () {
          if (token === session) { notifyReady(); }
        });
      } else {
        notifyReady();
      }
    }).catch(function (error) {
      if (!opened || token !== session) { return; }
      fail(errorMessage(error));
    });
  }

  function open(nextOptions) {
    if (opened) { return; }
    options = nextOptions || {};
    opened = true;
    readyNotified = false;
    lastFocus = document.activeElement;

    titleEl.textContent = options.title || "Kamera";
    descEl.textContent = options.hint || "Pratinjau kamera akan tampil di sini.";
    shootText.textContent = options.buttonLabel || "Ambil foto";
    shoot.hidden = options.mode === "scan";
    shoot.disabled = true;
    modal.className = "cam-modal" + (options.mode === "scan" ? " mode-scan" : " mode-photo");
    modal.hidden = false;
    modal.setAttribute("aria-hidden", "false");
    document.body.classList.add("cam-open");
    setStatus("Menyiapkan kamera…");

    var focusTarget = modal.querySelector(".cam-x");
    if (focusTarget) { focusTarget.focus(); }

    if (!isSecure()) {
      fail("Kamera memerlukan HTTPS atau localhost. Buka halaman ini melalui alamat aman, atau unggah berkas secara manual.");
      return;
    }
    if (!hasMedia()) {
      fail("Browser ini tidak mendukung akses kamera. Ketik data secara manual atau unggah berkas.");
      return;
    }
    var token = ++session;
    start(token);
  }

  function close() {
    if (!opened) { return; }
    var onClose = options.onClose;
    opened = false;
    readyNotified = false;
    session += 1;
    stopStream();
    modal.hidden = true;
    modal.setAttribute("aria-hidden", "true");
    modal.className = "cam-modal";
    document.body.classList.remove("cam-open");
    if (shoot) { shoot.disabled = false; }
    options = {};
    if (typeof onClose === "function") {
      try { onClose(); } catch (error) { console.error(error); }
    }
    if (lastFocus && typeof lastFocus.focus === "function") {
      try { lastFocus.focus(); } catch (error) { /* ignore */ }
    }
    lastFocus = null;
  }

  function isOpen() {
    return opened;
  }

  function videoEl() {
    return video;
  }

  function captureFrame(maxWidth) {
    if (!opened || !stream || !video || !video.videoWidth) { return null; }
    var width = video.videoWidth;
    var height = video.videoHeight;
    var scale = maxWidth && width > maxWidth ? maxWidth / width : 1;
    width = Math.max(1, Math.round(width * scale));
    height = Math.max(1, Math.round(height * scale));
    if (canvas.width !== width) { canvas.width = width; }
    if (canvas.height !== height) { canvas.height = height; }
    var context = canvas.getContext("2d", { willReadFrequently: true });
    context.drawImage(video, 0, 0, width, height);
    return canvas;
  }

  function capturePhoto() {
    if (!opened || !stream || !video || !video.videoWidth) {
      setStatus("Kamera belum siap. Tunggu sebentar lalu coba lagi.", "bad");
      return;
    }

    var width = video.videoWidth;
    var height = video.videoHeight;
    if (width > 1600) {
      height = Math.round(height * 1600 / width);
      width = 1600;
    }
    canvas.width = width;
    canvas.height = height;
    var context = canvas.getContext("2d");
    context.drawImage(video, 0, 0, width, height);

    var onCapture = options.onCapture;
    var token = session;
    var done = function (blob) {
      if (!opened || token !== session) { return; }
      if (!blob) {
        setStatus("Gagal mengambil foto. Coba lagi.", "bad");
        return;
      }
      var name = "kamera-" + new Date().toISOString().replace(/[:.]/g, "-") + ".jpg";
      var file = new File([blob], name, { type: "image/jpeg", lastModified: Date.now() });
      close();
      if (typeof onCapture === "function") {
        try { onCapture(file); } catch (error) { console.error(error); }
      }
    };

    try {
      canvas.toBlob(done, "image/jpeg", 0.92);
    } catch (error) {
      setStatus("Gagal mengambil foto. Coba lagi.", "bad");
    }
  }

  if (!modal || !video) {
    global.FoodAICamera = {
      supported: supported,
      isOpen: function () { return false; },
      videoEl: function () { return null; },
      captureFrame: function () { return null; },
      setStatus: function () {},
      open: function () {},
      close: function () {}
    };
    return;
  }

  modal.addEventListener("click", function (event) {
    if (event.target.closest("[data-cam-close]")) {
      event.preventDefault();
      close();
    }
  });

  document.addEventListener("keydown", function (event) {
    if (opened && (event.key === "Escape" || event.key === "Esc")) {
      event.preventDefault();
      close();
    }
  });

  shoot.addEventListener("click", capturePhoto);

  global.addEventListener("pagehide", function () {
    if (opened) { close(); }
  });

  global.FoodAICamera = {
    supported: supported,
    isOpen: isOpen,
    videoEl: videoEl,
    captureFrame: captureFrame,
    setStatus: setStatus,
    open: open,
    close: close
  };
})(window);
