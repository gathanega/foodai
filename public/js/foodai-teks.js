(function () {
  "use strict";

  var $ = function (selector) { return document.querySelector(selector); };
  var esc = function (value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  };

  var VERDICT = {
    HALAL:   { label: "Halal terverifikasi", cls: "ok" },
    HARAM:   { label: "Haram", cls: "bad" },
    SYUBHAT: { label: "Perlu verifikasi", cls: "warn" }
  };

  var FIELDS = ["product_name", "barcode", "certificate_number", "bpom_number", "company", "ingredients"];

  var form = $("#teks-form");
  if (!form) { return; }

  var res = $("#teks-res");
  var btn = $("#teks-go");
  var btnText = $("#teks-go-t");
  var qrCode = $("#qr-code");
  var qrGo = $("#qr-go");
  var qrStatus = $("#qr-status");
  var hint = $("#teks-hint");
  var initialResult = res ? res.innerHTML : "";
  var idleText = btnText ? btnText.textContent : "";
  if (res) {
    res.addEventListener("click", function (event) {
      var button = event.target.closest("[data-copy]");
      if (!button) { return; }
      var value = button.getAttribute("data-copy") || "";
      var original = button.innerHTML;
      var ok = function () {
        button.textContent = "Tersalin ✓";
        setTimeout(function () { button.innerHTML = original; }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(value).then(ok, ok);
      } else {
        ok();
      }
    });
  }
  var csrfMeta = document.querySelector('meta[name="csrf-token"]');
  var csrf = csrfMeta ? csrfMeta.getAttribute("content") : "";

  function fieldEl(id) {
    return document.getElementById(id);
  }

  function fieldValue(id) {
    var el = fieldEl(id);
    return el ? String(el.value || "").trim() : "";
  }

  function payload() {
    var out = {};
    FIELDS.forEach(function (field) {
      var value = fieldValue(field);
      if (value !== "") { out[field] = value; }
    });
    return out;
  }

  function metaItem(label, value) {
    return '<div><small>' + esc(label) + '</small><b>' + esc(value) + '</b></div>';
  }

  function recordItem(label, value) {
    return '<div><small>' + esc(label) + '</small><b>' + esc(value) + '</b></div>';
  }

  function summary(data) {
    if (!data) { return "Tanpa kata kunci"; }
    return data.product_name || data.certificate_number || data.bpom_number || data.barcode
      || data.company || (data.ingredients ? "Teks bahan" : "Tanpa kata kunci");
  }

  function waktu() {
    try {
      return new Intl.DateTimeFormat("id-ID", {
        day: "2-digit", month: "short", year: "numeric",
        hour: "2-digit", minute: "2-digit"
      }).format(new Date());
    } catch (error) {
      return new Date().toLocaleString();
    }
  }

  function setHint(text) {
    if (hint) { hint.textContent = text; }
  }

  function setQrStatus(text) {
    if (qrStatus) { qrStatus.textContent = text; }
  }

  /* ---------- Tab mode: teks / QR ---------- */
  var modeButtons = Array.prototype.slice.call(document.querySelectorAll("[data-teks-mode]"));
  var panels = {
    qr: document.getElementById("teks-panel-qr"),
    yolo: document.getElementById("teks-panel-yolo"),
    text: document.getElementById("teks-panel-text")
  };
  var currentMode = "qr";

  function setMode(mode, options) {
    options = options || {};
    if (!panels[mode]) { mode = "qr"; }
    currentMode = mode;
    form.setAttribute("data-mode", mode);

    modeButtons.forEach(function (button) {
      var active = button.getAttribute("data-teks-mode") === mode;
      button.setAttribute("aria-selected", active ? "true" : "false");
      button.tabIndex = active ? 0 : -1;
    });

    Object.keys(panels).forEach(function (key) {
      if (panels[key]) { panels[key].hidden = key !== mode; }
    });

    if (options.updateUrl !== false) {
      try {
        var url = new URL(window.location.href);
        if (mode !== "qr") { url.searchParams.set("mode", mode); }
        else { url.searchParams.delete("mode"); }
        window.history.replaceState({}, "", url.pathname + url.search + url.hash);
      } catch (error) { /* URL API tidak tersedia; abaikan. */ }
    }

    if (options.focusTab) {
      var activeButton = modeButtons.filter(function (button) {
        return button.getAttribute("data-teks-mode") === mode;
      })[0];
      if (activeButton) { activeButton.focus(); }
    }
  }

  modeButtons.forEach(function (button, index) {
    button.addEventListener("click", function () {
      setMode(button.getAttribute("data-teks-mode"));
    });
    button.addEventListener("keydown", function (event) {
      var step = event.key === "ArrowRight" ? 1 : (event.key === "ArrowLeft" ? -1 : 0);
      if (!step) { return; }
      event.preventDefault();
      var next = (index + step + modeButtons.length) % modeButtons.length;
      setMode(modeButtons[next].getAttribute("data-teks-mode"), { focusTab: true });
    });
  });

  var params;
  try { params = new URLSearchParams(window.location.search); } catch (error) { params = null; }
  setMode(params && panels[params.get("mode")] ? params.get("mode") : "qr", { updateUrl: false });

  /* ---------- Isi cepat ---------- */
  Array.prototype.forEach.call(document.querySelectorAll("[data-fill]"), function (chip) {
    chip.addEventListener("click", function () {
      var field = chip.getAttribute("data-fill");
      var value = chip.getAttribute("data-value") || "";
      var el = fieldEl(field);
      if (!el) { return; }
      setMode("text");
      el.value = value;
      el.dispatchEvent(new Event("input", { bubbles: true }));
      el.focus();
      setHint("Contoh terisi. Tekan “Cek status halal”.");
    });
  });

  /* ---------- Parsing isi QR / barcode ---------- */
  function codeField(key) {
    key = String(key || "").toLowerCase();
    if (key.indexOf("bpom") !== -1 || key === "nie" || key.indexOf("izin_edar") !== -1 || key.indexOf("registration") === 0) {
      return "bpom_number";
    }
    if (key.indexOf("cert") !== -1 || key.indexOf("sertifikat") !== -1 || key.indexOf("sert") === 0) {
      return "certificate_number";
    }
    return "barcode";
  }

  function normalizeCode(value) {
    return String(value == null ? "" : value).replace(/\s+/g, "").trim().slice(0, 120);
  }

  /* GS1 AI (90) sering dipakai QR kemasan untuk nomor izin edar BPOM,
     kadang diikuti AI lain, mis. (90)MD219331003145(91)221211. */
  function normalizeBpom(value) {
    var text = String(value == null ? "" : value).trim();
    var gs1 = /\(90\)\s*((?:MD|ML)\d{12,15})(?!\d)/i.exec(text) ||
      /^(?:\]Q3|\]d2)?\x1d?90((?:MD|ML)\d{12,15})(?=$|\x1d|\(|\s)/i.exec(text);
    if (gs1) { return gs1[1].toUpperCase(); }
    var plain = text.replace(/^bpom/i, "").replace(/\s+/g, "");
    return /^(?:MD|ML)\d{12,15}$/i.test(plain) ? plain.toUpperCase() : "";
  }

  function looksLikeCode(value) {
    var code = normalizeCode(value);
    return /^\d{5,}$/.test(code) || /^[A-Za-z]{2,4}[\d.\-\/]{5,}$/.test(code);
  }

  function classify(value) {
    var code = normalizeCode(value);
    if (!code) { return null; }
    var bpom = normalizeBpom(code);
    if (bpom) {
      return { field: "bpom_number", value: bpom };
    }
    if (/^[A-Za-z]{2,4}[\d.\-\/]{5,}$/.test(code)) {
      return { field: "certificate_number", value: code.slice(0, 120) };
    }
    return { field: "barcode", value: code.slice(0, 64) };
  }

  var CODE_KEYS = [
    "barcode", "ean", "ean13", "code", "gtin", "sku",
    "certificate", "certificate_number", "cert", "cert_no", "certno",
    "sertifikat", "sertifikat_halal", "no_sertifikat", "nomor_sertifikat",
    "bpom", "bpom_number", "nomor_bpom", "no_bpom", "nie",
    "nomor_izin_edar", "registration_no", "registration_number"
  ];

  /* Satu QR bisa memuat BPOM dan nomor sertifikat sekaligus. Ambil keduanya
     agar food.ai bisa langsung mencocokkan tanpa input ulang. */
  function parseAll(raw) {
    var text = String(raw == null ? "" : raw).trim();
    if (!text) { return null; }
    var found = {};
    var add = function (key, value) {
      if (!value) { return; }
      var code = classify(value);
      if (!code) { return; }
      /* Jangan ubah hasil klasifikasi GS1 menjadi barcode hanya karena
         QR memakai kunci generik seperti `code` atau `barcode`. */
      if (key && !(key === "barcode" && code.field === "bpom_number")) {
        code.field = key;
      }
      if (!found[code.field]) { found[code.field] = code.value; }
    };

    var gs1Bpom = normalizeBpom(text);
    if (gs1Bpom) {
      found.bpom_number = gs1Bpom;
      /* AI 91 adalah data tambahan GS1, bukan nomor sertifikat BPJPH.
         Sertifikat hanya diambil bila QR menuliskannya sebagai field jelas. */
      return found;
    }

    if (text.charAt(0) === "{" || text.charAt(0) === "[") {
      try {
        var parsed = JSON.parse(text);
        var objects = Array.isArray(parsed) ? parsed : [parsed];
        objects.forEach(function (obj) {
          if (!obj || typeof obj !== "object") { return; }
          CODE_KEYS.forEach(function (key) {
            if (obj[key]) { add(codeField(key), obj[key]); }
          });
        });
        if (Object.keys(found).length) { return found; }
      } catch (error) { /* bukan JSON, lanjut sebagai teks biasa. */ }
    }

    if (/^https?:\/\//i.test(text)) {
      try {
        var url = new URL(text);
        CODE_KEYS.forEach(function (key) {
          var param = url.searchParams.get(key);
          if (param) { add(codeField(key), param); }
        });
        if (Object.keys(found).length) { return found; }
        var segments = url.pathname.split("/").filter(Boolean);
        var last = segments.length ? decodeURIComponent(segments[segments.length - 1]) : "";
        last = last.replace(/\.(html?|php|aspx?)$/i, "");
        if (last && looksLikeCode(last)) { add(null, last); }
      } catch (error) { /* URL tidak valid; lanjut sebagai kode biasa. */ }
      return Object.keys(found).length ? found : null;
    }

    add(null, text);
    return Object.keys(found).length ? found : null;
  }

  /* Isi semua data yang ditemukan, bukan hanya kode pertama. */
  function fillAll(all) {
    if (!all) { return false; }
    var fields = Object.keys(all).filter(function (key) { return !!fieldEl(key); });
    if (!fields.length) { return false; }
    clearFields(null);
    fields.forEach(function (key) {
      var el = fieldEl(key);
      el.value = all[key];
      el.dispatchEvent(new Event("input", { bubbles: true }));
    });
    return true;
  }

  function clearFields(exceptId) {
    FIELDS.forEach(function (id) {
      if (id === exceptId) { return; }
      var el = fieldEl(id);
      if (el) {
        el.value = "";
        el.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });
  }

  /* ---------- Hasil ---------- */
  function clearFieldErrors() {
    FIELDS.forEach(function (id) {
      var input = fieldEl(id);
      var label = input ? input.closest(".field") : null;
      if (input) {
        input.removeAttribute("aria-invalid");
        input.removeAttribute("aria-describedby");
      }
      if (label) {
        label.classList.remove("has-error");
        var error = label.querySelector(".field-error");
        if (error) { error.remove(); }
      }
    });
  }

  function showFieldError(id, message) {
    var input = fieldEl(id);
    var label = input ? input.closest(".field") : null;
    if (!input || !label) { return; }
    if (input.closest("[hidden]")) { setMode("text"); }
    input.setAttribute("aria-invalid", "true");
    label.classList.remove("has-error");
    void label.offsetWidth;
    label.classList.add("has-error");
    var error = label.querySelector(".field-error");
    if (!error) {
      error = document.createElement("small");
      error.className = "field-error";
      error.id = "err-" + id;
      label.appendChild(error);
    }
    error.textContent = message;
    input.setAttribute("aria-describedby", error.id);
  }

  FIELDS.forEach(function (id) {
    var input = fieldEl(id);
    if (!input) { return; }
    input.addEventListener("input", function () {
      if (!input.getAttribute("aria-invalid")) { return; }
      input.removeAttribute("aria-invalid");
      input.removeAttribute("aria-describedby");
      var label = input.closest(".field");
      if (label) {
        label.classList.remove("has-error");
        var error = label.querySelector(".field-error");
        if (error) { error.remove(); }
      }
    });
  });

  function announceResult() {
    if (!res) { return; }
    res.removeAttribute("aria-busy");
    res.classList.remove("result-enter");
    void res.offsetWidth;
    res.classList.add("result-enter");
  }

  function showError(message, field) {
    if (!res) { return; }
    res.innerHTML =
      '<div class="result-top"><h2>Status food.ai</h2><span class="pill bad">Tidak cocok</span></div>' +
      '<div class="alert" role="alert">' + esc(message) + '</div>' +
      '<p class="fine">Periksa kode atau coba scan ulang.</p>';
    announceResult();
    if (field) {
      showFieldError(field, message);
      var input = fieldEl(field);
      if (input) { input.focus(); }
    }
  }

  function loading() {
    if (!res) { return; }
    res.setAttribute("aria-busy", "true");
    res.innerHTML =
      '<div class="result-top"><h2>Status food.ai</h2><span class="pill warn">Memeriksa</span></div>' +
      '<div class="skeleton" aria-hidden="true">' +
        '<div class="sk-line w40"></div>' +
        '<div class="sk-pill"></div>' +
        '<div class="sk-block"></div>' +
        '<div class="sk-block"></div>' +
        '<div class="sk-line w75"></div>' +
        '<div class="sk-line w60"></div>' +
      '</div>' +
      '<p class="sub" role="status" style="margin-top:14px">Mencocokkan data BPOM dan BPJPH…</p>';
  }

  function resetResult() {
    clearFieldErrors();
    if (!res) { return; }
    res.innerHTML = initialResult;
    res.removeAttribute("aria-busy");
    res.classList.remove("result-enter");
  }

  function bpomHtml(b) {
    if (!b) { return ""; }
    return '<div class="result-card"><h3>Izin edar BPOM</h3>' +
      '<div class="record-list">' +
        recordItem("Nomor BPOM", b.registration || b.bpom_number || "–") +
        recordItem("Produk", ((b.brand || "") + " " + (b.product_name || "")).trim() || "–") +
        recordItem("Pendaftar", b.company || "–") +
        recordItem("Status izin", b.status || "–") +
        recordItem("Berlaku sampai", b.valid_until || "–") +
      '</div>' +
      (b.url ? '<p class="fine"><a href="' + esc(b.url) + '" target="_blank" rel="noopener">Buka di cekbpom ↗</a></p>' : "") +
      '</div>';
  }

  function localHtml(local, query) {
    if (!local) { return ""; }
    return '<div class="result-card"><h3>Registry lokal</h3>' +
      '<div class="record-list">' +
        recordItem("Barcode", local.barcode || (query && query.barcode) || "–") +
        recordItem("Produk", local.product || "–") +
        recordItem("Status", local.status || "–") +
        recordItem("Catatan", local.note || local.source || "–") +
      '</div></div>';
  }

  function showResult(r, options) {
    if (!res) { return; }
    options = options || {};
    var verdict = VERDICT[r.status] || VERDICT.SYUBHAT;
    var cls = r.status_cls || verdict.cls;
    var kemenag = r.kemenag || {};
    var record = kemenag.record;
    var recordHtml;
    if (record) {
      var certificateStatus = record.revoked
        ? "Dicabut"
        : (record.expired ? "Kedaluwarsa" : (record.status || "–"));
      recordHtml = '<div class="result-card"><h3>Sertifikat halal BPJPH</h3>' +
        '<div class="record-list">' +
          recordItem("Sertifikat", record.certificate_number || "–") +
          recordItem("Produk", record.product_name || "–") +
          recordItem("Pelaku usaha", record.company || "–") +
          (record.bpom_number ? recordItem("Nomor BPOM", record.bpom_number) : "") +
          recordItem("Berlaku sampai", record.valid_until || "Tidak tercantum") +
          recordItem("Status sertifikat", certificateStatus) +
          recordItem("Jenis produk", record.product_type || "–") +
          (record.issued_at ? recordItem("Tanggal terbit", record.issued_at) : "") +
        '</div>' +
        (record.url ? '<p class="fine"><a href="' + esc(record.url) + '" target="_blank" rel="noopener">Buka di portal BPJPH ↗</a></p>' : "") +
        '</div>';
    } else {
      recordHtml = '<p class="fine">Tidak ada catatan sertifikat BPJPH yang cocok dengan masukan ini.</p>';
    }

    var warnings = (r.warnings || []).length
      ? '<ul class="warn-list">' + r.warnings.map(function (warning) {
          return "<li>" + esc(warning) + "</li>";
        }).join("") + '</ul>'
      : "";

    var certHit = record && record.certificate_number
      ? '<div class="cert-hit">' +
          '<div class="ch-l"><small>ID halal BPJPH ditemukan</small><b>' + esc(record.certificate_number) + '</b></div>' +
          '<button type="button" class="btn ghost sm" data-copy="' + esc(record.certificate_number) + '">' +
            '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>' +
            'Salin' +
          '</button>' +
        '</div>'
      : "";

    var bpomHalalMatch = r.halal_match === true ||
      (r.status === "HALAL" && !!r.bpom && !!record &&
        !!record.certificate_number && !record.revoked && !record.expired);
    var detectedStatus = bpomHalalMatch ? "Halal" : (r.status_label || verdict.label);
    var detectedReason = bpomHalalMatch
      ? "BPOM dan sertifikat halal BPJPH cocok. Barang ini masuk kategori Halal."
      : (r.reason || "");

    res.innerHTML =
      '<div class="result-top"><h2>Status food.ai</h2><span class="pill ' + (r.demo ? "warn" : cls) + '">' + esc(r.demo ? "Contoh" : (r.official ? "Resmi" : "Hasil")) + '</span></div>' +
      '<div class="verdict ' + cls + '">' + esc(detectedStatus) + '</div>' +
      '<p class="sub" style="margin-top:6px;font-size:13px">' + esc(detectedReason) + '</p>' +
      certHit +
      '<div class="proof-strip"><span class="' + (r.bpom ? 'on' : '') + '">BPOM ' + (r.bpom ? 'cocok' : 'belum ditemukan') + '</span>' +
        '<span class="' + (record && record.certificate_number ? 'on' : '') + '">BPJPH ' + (record && record.certificate_number ? 'cocok' : 'belum ditemukan') + '</span>' +
      '</div>' +
      recordHtml +
      bpomHtml(r.bpom) +
      warnings +
      (r.demo ? '<p class="fine">Data contoh — bukan bukti sertifikasi resmi.</p>' : '');

    announceResult();

    var certInput = $("#certificate_number");
    if (record && record.certificate_number && certInput && !certInput.value) {
      certInput.value = record.certificate_number;
    }
    var idStatus = $("#qr-id-status");
    if (idStatus && r.bpom) {
      idStatus.textContent = record && record.official && record.certificate_number
        ? "Nomor sertifikat halal ditemukan: " + record.certificate_number + " (portal BPJPH)."
        : "Nomor BPOM terdaftar, tetapi sertifikat halal yang cocok belum ditemukan di BPJPH.";
    }

    if (options.scroll) {
      var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      res.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    }
  }

  function addHistory(r) {
    var tbody = document.getElementById("teks-riwayat");
    if (!tbody) { return; }

    var empty = tbody.querySelector("tr[data-empty]");
    if (empty) { tbody.removeChild(empty); }

    var verdict = VERDICT[r.status] || VERDICT.SYUBHAT;
    var cls = r.status_cls || verdict.cls;
    var row = document.createElement("tr");
    row.innerHTML =
      '<td data-label="Kode"><b>' + esc(r.kode || "–") + '</b></td>' +
      '<td data-label="Kata kunci">' + esc(summary(r.query)) + '</td>' +
      '<td data-label="Status"><span class="pill ' + cls + '">' + esc(r.status_label || verdict.label) + '</span></td>' +
      '<td data-label="Sumber">' + esc(r.source_label || r.sumber || r.source || "–") +
        (r.demo ? ' <span class="ex">bukan resmi</span>' : '') + '</td>' +
      '<td data-label="Waktu">' + esc(r.waktu || waktu()) + '</td>';
    tbody.insertBefore(row, tbody.firstChild);

    while (tbody.querySelectorAll("tr:not([data-empty])").length > 10) {
      var rows = tbody.querySelectorAll("tr:not([data-empty])");
      tbody.removeChild(rows[rows.length - 1]);
    }
  }

  /* ---------- Gambar produk ---------- */
  var lastShot = null;

  function fetchProduct(barcode) {
    var code = String(barcode || "").replace(/\D/g, "");
    if (!window.FOODAI_TEKS.produkUrl || code.length < 8 || code.length > 14) {
      return Promise.resolve(null);
    }
    return fetch(window.FOODAI_TEKS.produkUrl + "?barcode=" + encodeURIComponent(code), {
      headers: { "Accept": "application/json" },
      credentials: "same-origin"
    })
      .then(function (response) { return response.ok ? response.json() : null; })
      .then(function (json) { return json && json.found && json.image ? json : null; })
      .catch(function () { return null; });
  }

  function figureHtml(src, label, title, sub, link) {
    return '<figure class="pm-fig">' +
      '<div class="pm-img"><img src="' + esc(src) + '" alt="' + esc(title || label) + '"></div>' +
      '<figcaption><small>' + esc(label) + '</small>' +
        (title ? '<b>' + esc(title) + '</b>' : '') +
        (sub ? '<span>' + esc(sub) + '</span>' : '') +
        (link ? '<a href="' + esc(link) + '" target="_blank" rel="noopener">Sumber gambar ↗</a>' : '') +
      '</figcaption></figure>';
  }

  function renderMedia(shot, product) {
    if (!res || (!shot && !product)) { return; }
    var box = res.querySelector(".prod-media");
    if (!box) {
      box = document.createElement("div");
      box.className = "prod-media";
      var top = res.querySelector(".result-top");
      if (top && top.nextSibling) { res.insertBefore(box, top.nextSibling); }
      else { res.appendChild(box); }
    }
    var html = "";
    if (product) {
      html += figureHtml(product.image, "Gambar produk · " + (product.source || "basis data terbuka"),
        product.name, product.brand, product.url);
    }
    if (shot) {
      html += figureHtml(shot, "Foto dari kamera saat scan", product ? "" : "Barang yang dipindai", "", "");
    }
    box.classList.toggle("two", !!(product && shot));
    box.innerHTML = html;
  }

  function attachMedia(shot, productRequest) {
    renderMedia(shot, null);
    productRequest.then(function (product) {
      if (product) { renderMedia(shot, product); }
    });
  }

  /* ---------- Pencarian ---------- */
  function setBusy(on) {
    if (btn) {
      btn.disabled = on;
      btn.classList.toggle("loading", on);
    }
    if (qrGo) { qrGo.disabled = on; }
    if (btnText) { btnText.textContent = on ? "Memeriksa…" : (idleText || "Cek status halal"); }
    document.body.classList.toggle("is-busy", !!on);
    if (res && !on) { res.removeAttribute("aria-busy"); }
  }

  function runSearch(options) {
    options = options || {};
    clearFieldErrors();
    var data = payload();
    if (!Object.keys(data).length) {
      showError("Isi minimal satu data untuk memulai pengecekan.", "product_name");
      return;
    }

    setBusy(true);
    loading();
    var shot = lastShot;
    lastShot = null;
    var productRequest = fetchProduct(data.barcode);

    fetch(window.FOODAI_TEKS.storeUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-CSRF-TOKEN": csrf
      },
      credentials: "same-origin",
      body: JSON.stringify(data)
    })
      .then(function (response) {
        return response.json().catch(function () { return {}; }).then(function (json) {
          return { ok: response.ok, status: response.status, json: json };
        });
      })
      .then(function (out) {
        if (!out.ok) {
          var message = out.json && out.json.message
            ? out.json.message
            : "Verifikasi gagal (status " + out.status + ").";
          if (out.status === 419) {
            message = "Sesi kedaluwarsa. Muat ulang halaman lalu coba lagi.";
          }
          showError(message);
          attachMedia(shot, productRequest);
          return;
        }
        showResult(out.json, { scroll: options.scroll !== false });
        attachMedia(shot, productRequest);
        addHistory(out.json);
        setHint("Hasil dicatat di riwayat.");
        setQrStatus("Selesai. Lihat panel status.");
      })
      .catch(function () {
        showError("Koneksi terputus. Periksa jaringan lalu coba lagi.");
      })
      .then(function () {
        setBusy(false);
      });
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    runSearch();
  });

  /* ---------- Kode dari QR manual ---------- */
  function searchManualCode() {
    var raw = qrCode ? String(qrCode.value || "").trim() : "";
    if (!raw) {
      setQrStatus("Ketik kode QR/barcode terlebih dahulu.");
      if (qrCode) { qrCode.focus(); }
      return;
    }

    var all = parseAll(raw);
    if (!all) {
      setQrStatus("Kode tidak memuat data yang dikenali.");
      showError("Kode tidak dikenali. Coba scan ulang atau ketik barcode, nomor BPOM, atau sertifikat.");
      return;
    }

    fillAll(all);
    setQrStatus("Mencocokkan data…");
    runSearch({ scroll: true });
  }

  if (qrGo) { qrGo.addEventListener("click", searchManualCode); }
  var qrClear = $("#qr-clear");
  function syncClear() { if (qrClear && qrCode) { qrClear.hidden = !qrCode.value; } }
  if (qrClear && qrCode) {
    qrCode.addEventListener("input", syncClear);
    qrClear.addEventListener("click", function () { qrCode.value = ""; syncClear(); qrCode.focus(); });
    syncClear();
  }
  if (qrCode) {
    qrCode.addEventListener("keydown", function (event) {
      if (event.key === "Enter") {
        event.preventDefault();
        searchManualCode();
      }
    });
  }

  /* ---------- Kamera: pindai QR / barcode ---------- */
  var cam = window.FoodAICamera || null;
  var zxingReader = null;

  function hasZxing() {
    return !!(window.ZXing && window.ZXing.MultiFormatReader &&
      window.ZXing.BinaryBitmap && window.ZXing.HybridBinarizer &&
      window.ZXing.RGBLuminanceSource);
  }

  function makeDetector() {
    if (typeof window.BarcodeDetector !== "function") { return null; }
    try {
      return new window.BarcodeDetector({
        formats: ["ean_13", "ean_8", "upc_a", "upc_e", "code_128", "code_39", "code_93", "itf", "qr_code"]
      });
    } catch (error) {
      try { return new window.BarcodeDetector(); } catch (fallbackError) { return null; }
    }
  }

  function decodeWithZxing(surface) {
    var context = surface.getContext("2d", { willReadFrequently: true });
    var width = surface.width;
    var height = surface.height;
    var rgba = context.getImageData(0, 0, width, height).data;
    var grey = new Uint8ClampedArray(width * height);

    for (var i = 0, j = 0; j < grey.length; i += 4, j++) {
      grey[j] = (rgba[i] * 77 + rgba[i + 1] * 150 + rgba[i + 2] * 29) >> 8;
    }

    if (!zxingReader) { zxingReader = new window.ZXing.MultiFormatReader(); }
    var source = new window.ZXing.RGBLuminanceSource(grey, width, height);
    var bitmap = new window.ZXing.BinaryBitmap(new window.ZXing.HybridBinarizer(source));
    var result = zxingReader.decode(bitmap);
    if (!result) { return ""; }
    return typeof result.getText === "function" ? result.getText() : String(result.text || "");
  }

  function startCodeScan(source) {
    if (!cam) {
      showError("Modul kamera tidak termuat. Muat ulang halaman lalu coba lagi.");
      return;
    }
    if (typeof cam.supported === "function" && !cam.supported()) {
      setQrStatus("Kamera memerlukan HTTPS atau localhost. Ketik kode secara manual.");
      if (qrCode) { qrCode.focus(); }
      return;
    }

    var detector = makeDetector();
    var active = false;
    var timer = null;
    var label = source === "qr" ? "QR / barcode" : "barcode";

    function stopLoop() {
      active = false;
      if (timer) { clearTimeout(timer); timer = null; }
    }

    function accept(raw) {
      var all = parseAll(raw);
      if (!all) { return false; }
      var firstValue = all[Object.keys(all)[0]] || "";
      if (firstValue.length < 4) { return false; }

      stopLoop();
      try {
        var frame = cam.captureFrame(720);
        lastShot = frame ? frame.toDataURL("image/jpeg", 0.82) : null;
      } catch (error) { lastShot = null; }
      cam.close();
      fillAll(all);
      setQrStatus("Kode terbaca. Mencocokkan data…");
      setHint("Kode terbaca dari kamera. Mencocokkan data…");
      runSearch({ scroll: true });
      return true;
    }

    function scanWithDetector() {
      if (!active || !cam.isOpen()) { return; }
      detector.detect(cam.videoEl()).then(function (codes) {
        if (!active) { return; }
        if (codes && codes.length && codes[0].rawValue && accept(codes[0].rawValue)) { return; }
        timer = setTimeout(scanWithDetector, 260);
      }).catch(function () {
        if (!active) { return; }
        detector = null;
        if (hasZxing()) {
          cam.setStatus("Beralih ke pemindai cadangan…", "ok");
          timer = setTimeout(scanWithZxing, 200);
        } else {
          stopLoop();
          cam.setStatus("Pemindai " + label + " tidak tersedia di browser ini. Ketik kode secara manual.", "bad");
        }
      });
    }

    function scanWithZxing() {
      if (!active || !cam.isOpen()) { return; }
      var surface = cam.captureFrame(960);
      if (surface) {
        try {
          var text = decodeWithZxing(surface);
          if (text && accept(text)) { return; }
        } catch (error) {
          /* NotFoundException diabaikan; kamera memindai bingkai berikutnya. */
        }
      }
      timer = setTimeout(scanWithZxing, 320);
    }

    cam.open({
      mode: "scan",
      title: source === "qr" ? "Pindai QR / barcode kemasan" : "Pindai barcode kemasan",
      hint: "Arahkan kamera ke QR atau barcode pada kemasan. Kode yang terbaca langsung dicek.",
      onReady: function () {
        active = true;
        if (detector) {
          scanWithDetector();
        } else if (hasZxing()) {
          cam.setStatus("Arahkan kamera ke QR atau barcode pada kemasan", "ok");
          scanWithZxing();
        } else {
          cam.setStatus("Browser ini tidak mendukung pemindaian " + label + ". Ketik kode secara manual.", "bad");
        }
      },
      onClose: stopLoop
    });
  }

  var barcodeCam = $("#teks-cam");
  if (barcodeCam) {
    barcodeCam.addEventListener("click", function () { startCodeScan("barcode"); });
  }

  var qrCam = $("#teks-qr-cam");
  if (qrCam) {
    qrCam.addEventListener("click", function () { startCodeScan("qr"); });
  }

  if (params && params.get("cam") === "1") {
    setMode("qr", { updateUrl: false });
    startCodeScan("qr");
  }

  /* ---------- Kenali barang dengan YOLO ---------- */
  var yoloStatus = $("#yolo-status");
  var yoloCam = $("#yolo-cam");
  var yoloFile = $("#yolo-file");
  var yoloBusy = false;

  function setYoloStatus(text) {
    if (yoloStatus) { yoloStatus.textContent = text; }
  }

  function pct(value, total) {
    return Math.max(0, Math.min(100, (Number(value) || 0) / Math.max(1, Number(total) || 1) * 100));
  }

  function showYolo(r, previewUrl) {
    var items = r.detected_items || [];
    var image = r.image || { width: 1, height: 1 };
    var summary = r.summary || {};
    var flag = summary.overall_safety_flag;
    var cls = flag === "HARAM_DETECTED" ? "bad" : (flag === "HALAL_ONLY" ? "ok" : "warn");
    var label = flag === "HARAM_DETECTED" ? "Ada barang haram"
      : (flag === "HALAL_ONLY" ? "Semua barang halal" : "Perlu verifikasi");
    var annotated = r.overlay_png_base64 ? "data:image/png;base64," + r.overlay_png_base64 : "";

    var boxes = annotated ? "" : items.map(function (item) {
      var b = item.bounding_box || {};
      var v = VERDICT[item.halal_status] || VERDICT.SYUBHAT;
      return '<span class="yb ' + v.cls + '" style="left:' + pct(b.x_min, image.width) + '%;top:' + pct(b.y_min, image.height) +
        '%;width:' + pct((b.x_max || 0) - (b.x_min || 0), image.width) + '%;height:' + pct((b.y_max || 0) - (b.y_min || 0), image.height) + '%">' +
        '<i>' + esc(item.display_name || item.class_name) + '</i></span>';
    }).join("");

    var list = items.map(function (item) {
      var v = VERDICT[item.halal_status] || VERDICT.SYUBHAT;
      return '<li><span class="yl-n">' + esc(item.object_id || "") + '</span>' +
        '<div><b>' + esc(item.display_name || item.class_name) + '</b>' +
        '<small>Keyakinan ' + Math.round((Number(item.confidence_score) || 0) * 100) + '% · ' + esc(item.halal_reason || "") + '</small></div>' +
        '<span class="pill ' + v.cls + '">' + esc({ HALAL: "Umumnya halal", HARAM: "Haram", SYUBHAT: "Perlu verifikasi" }[item.halal_status] || v.label) + '</span></li>';
    }).join("");

    res.innerHTML =
      '<div class="result-top"><h2>Barang dikenali</h2><span class="pill ' + cls + '">' + esc(r.kode || "YOLO") + '</span></div>' +
      '<div class="verdict ' + cls + '">' + esc(label) + '</div>' +
      '<p class="sub" style="margin-top:6px;font-size:13px">' + items.length + ' objek terdeteksi dalam ' + esc(r.ms || r.processing_ms || 0) + ' ms.</p>' +
      '<div class="yolo-shot"><img src="' + esc(annotated || previewUrl) + '" alt="Foto barang dengan kotak deteksi">' + boxes +
        (r.simulasi ? '<span class="demo-stamp">SIMULASI</span>' : '') + '</div>' +
      '<ul class="yolo-list">' + list + '</ul>' +
      (r.simulasi || r.warning
        ? '<div class="alert soft" role="status">' + esc(r.warning || "Mode simulasi: hasil bukan keluaran model nyata.") + '</div>'
        : '') +
      '<p class="fine">Deteksi visual tidak menggantikan sertifikat. Untuk produk kemasan, pindai QR/barcode agar status diambil dari BPJPH.</p>';
    res.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function runYolo(file) {
    if (!file || yoloBusy) { return; }
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) {
      setYoloStatus("Format harus JPG, PNG, atau WebP.");
      return;
    }
    yoloBusy = true;
    var previewUrl = URL.createObjectURL(file);
    setBusy(true);
    loading();
    var note = res.querySelector('[role="status"]');
    if (note) { note.textContent = "Model YOLO sedang mengenali barang…"; }
    setYoloStatus("Mengirim foto ke model YOLO…");

    var body = new FormData();
    body.append("foto", file, file.name || "kamera.jpg");
    body.append("reference_type", "none");

    fetch(window.FOODAI_TEKS.analisisUrl, {
      method: "POST",
      headers: { "Accept": "application/json", "X-CSRF-TOKEN": csrf },
      credentials: "same-origin",
      body: body
    })
      .then(function (response) {
        return response.json().catch(function () { return {}; }).then(function (json) {
          return { ok: response.ok, status: response.status, json: json };
        });
      })
      .then(function (out) {
        if (!out.ok) {
          showError(out.json && out.json.message ? out.json.message : "Identifikasi gagal (status " + out.status + ").");
          renderMedia(previewUrl, null);
          setYoloStatus("Identifikasi belum berhasil. Coba foto ulang.");
          return;
        }
        showYolo(out.json, previewUrl);
        setYoloStatus("Selesai. Hasil dicatat pada Riwayat.");
      })
      .catch(function () {
        showError("Koneksi terputus. Periksa jaringan lalu coba lagi.");
      })
      .then(function () {
        yoloBusy = false;
        setBusy(false);
      });
  }

  if (yoloCam) {
    yoloCam.addEventListener("click", function () {
      if (!cam || (typeof cam.supported === "function" && !cam.supported())) {
        setYoloStatus("Kamera memerlukan HTTPS atau localhost. Pilih foto dari galeri.");
        return;
      }
      cam.open({
        mode: "photo",
        title: "Foto barang",
        hint: "Posisikan barang di tengah bingkai, lalu ambil foto.",
        buttonLabel: "Ambil & kenali",
        onCapture: runYolo
      });
    });
  }
  if (yoloFile) {
    yoloFile.addEventListener("change", function () {
      if (yoloFile.files && yoloFile.files[0]) { runYolo(yoloFile.files[0]); }
      yoloFile.value = "";
    });
  }

  /* ---------- Bersihkan ---------- */
  var reset = $("#teks-reset");
  if (reset) {
    reset.addEventListener("click", function () {
      form.reset();
      if (qrCode) { qrCode.value = ""; syncClear(); }
      setMode(currentMode === "text" ? "text" : "qr");
      lastShot = null;
      resetResult();
      setHint("Hasil dicatat di riwayat.");
      setQrStatus("Kamera berhenti otomatis setelah kode terbaca.");
      var first = fieldEl("product_name");
      if (first && window.matchMedia && window.matchMedia("(hover: hover)").matches) {
        first.focus();
      }
    });
  }
})();
