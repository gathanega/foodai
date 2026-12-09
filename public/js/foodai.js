(function () {
  var $ = function (s) { return document.querySelector(s); };
  var D = window.FOODAI || {};
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]; }); };
  var pct = function (x) { return Math.round((Number(x) || 0) * 100) + "%"; };
  var dtk = function (ms) { return (Number(ms) / 1000).toLocaleString("id-ID", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  var num = function (x, digits) { return (Number(x) || 0).toLocaleString("id-ID", { minimumFractionDigits: digits == null ? 1 : digits, maximumFractionDigits: digits == null ? 1 : digits }); };
  var clamp = function (v, min, max) { return Math.max(min, Math.min(max, v)); };
  var statusCls = function (status) { return status === "HARAM" ? "bad" : status === "SYUBHAT" ? "warn" : "ok"; };

  /* ---------- Grafik waktu inferensi (halaman Ringkasan) ---------- */
  function drawChart() {
    var el = $("#chart-infer"); if (!el) return;
    var data = D.series || []; var w = el.clientWidth; if (!w) return;
    if (!data.length) { el.innerHTML = '<p class="sub">Belum ada data untuk digambar.</p>'; return; }
    var target = D.targetMs || 2000, h = 210, L = 40, R = 14, T = 16, B = 28, yMax = 2.5;
    var x = function (i) { return L + (data.length === 1 ? 0 : i * (w - L - R) / (data.length - 1)); };
    var y = function (v) { return T + (1 - v / yMax) * (h - T - B); };
    var out = '<svg width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="Grafik waktu inferensi dalam detik untuk ' + data.length + ' pemindaian terakhir">';
    [0, .5, 1, 1.5, 2, 2.5].forEach(function (t) {
      out += '<line class="gl" x1="' + L + '" x2="' + (w - R) + '" y1="' + y(t) + '" y2="' + y(t) + '"/><text class="tx" x="' + (L - 8) + '" y="' + (y(t) + 4) + '" text-anchor="end">' + t.toLocaleString("id-ID", { minimumFractionDigits: 1 }) + '</text>';
    });
    var pts = data.map(function (r, i) { return x(i) + "," + y(r.ms / 1000); }).join(" ");
    out += '<polygon class="ar" points="' + x(0) + "," + y(0) + " " + pts + " " + x(data.length - 1) + "," + y(0) + '"/>';
    out += '<line class="tg" x1="' + L + '" x2="' + (w - R) + '" y1="' + y(target / 1000) + '" y2="' + y(target / 1000) + '"/>';
    out += '<text class="tgx" x="' + (L + 6) + '" y="' + (y(target / 1000) - 6) + '">target 2 detik</text>';
    out += '<polyline class="ln" points="' + pts + '"/>';
    data.forEach(function (r, i) {
      var last = i === data.length - 1;
      out += '<circle class="pt' + (r.ms > target ? " over" : "") + (last ? " last" : "") + '" cx="' + x(i) + '" cy="' + y(r.ms / 1000) + '" r="' + (last ? 5 : 3.6) + '"><title>' + esc(r.kode) + ': ' + dtk(r.ms) + ' detik</title></circle>';
    });
    out += '<text class="tx" x="' + x(0) + '" y="' + (h - 8) + '" text-anchor="start">' + esc(data[0].kode) + '</text>';
    out += '<text class="tx" x="' + x(data.length - 1) + '" y="' + (h - 8) + '" text-anchor="end">' + esc(data[data.length - 1].kode) + '</text></svg>';
    el.innerHTML = out;
  }
  if ($("#chart-infer")) {
    drawChart();
    var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(drawChart, 120); });
  }

  /* ---------- Analisis foto ---------- */
  var drop = $("#drop"); if (!drop) return;
  var file = null, refFile = null, busy = false, refBox = null, dragging = null;
  var originalSrc = null;
  var csrf = (document.querySelector('meta[name="csrf-token"]') || {}).content || "";

  var TYPE_LABELS = {
    aruco: "ArUco",
    credit_card: "Kartu kredit",
    coin: "Koin",
    custom: "Objek acuan",
    none: "Tanpa acuan"
  };

  function placeholder() {
    $("#res").innerHTML =
      '<div class="empty-h">Hasil analisis akan tampil di sini</div>' +
      '<p class="sub" style="margin-top:4px">Sistem mengenali tujuh kelas objek, menghitung jumlah, dan mengukur dimensi bila skala terkalibrasi.</p>' +
      '<div class="classes rows" style="margin-top:14px">' +
      (D.classes || []).map(function (k) {
        var cls = k.status === "HARAM" ? "bad" : k.status === "SYUBHAT" ? "warn" : "ok";
        return '<div class="row"><div class="t">' + esc(k.nama) + '</div><span class="pill ' + cls + '">' + esc(k.status) + '</span></div>';
      }).join("") + '</div>' +
      '<p class="fine">Status kelas adalah titik awal. Barcode dan label bahan dapat mengubah hasil untuk produk kemasan.</p>';
  }

  function setFile(f) {
    if (!f) return;
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) { $("#drop-msg").textContent = "Format tidak didukung. Pilih JPG, PNG, atau WebP."; return; }
    if (f.size > 10 * 1024 * 1024) { $("#drop-msg").textContent = "Ukuran berkas melebihi 10 MB. Pilih foto yang lebih kecil."; return; }
    file = f;
    var rd = new FileReader();
    rd.onload = function () {
      originalSrc = rd.result;
      $("#pimg").src = rd.result;
      $("#preview").hidden = false;
      $("#demo-stamp").hidden = true;
      clearRefBox();
    };
    rd.readAsDataURL(f);
    $("#overlay").innerHTML = "";
    $("#drop-msg").textContent = f.name + " (" + Math.max(1, Math.round(f.size / 1024)) + " KB)";
    $("#go").disabled = false; $("#reset").hidden = false;
    placeholder();
  }

  $("#file").addEventListener("change", function (e) { setFile(e.target.files[0]); });
  ["dragenter", "dragover"].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("over"); }); });
  ["dragleave", "drop"].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("over"); }); });
  drop.addEventListener("drop", function (e) { setFile(e.dataTransfer.files[0]); });

  /* ---------- Kamera ---------- */
  var camBtn = $("#cam-foto");
  if (camBtn && window.FoodAICamera) {
    camBtn.addEventListener("click", function () {
      window.FoodAICamera.open({
        mode: "photo",
        title: "Ambil foto makanan",
        hint: "Posisikan makanan di dalam bingkai. Pastikan cahaya cukup dan penanda skala terlihat.",
        buttonLabel: "Gunakan foto",
        onCapture: function (f) { setFile(f); }
      });
    });
  }

  $("#reffile").addEventListener("change", function (e) {
    refFile = e.target.files[0] || null;
    $("#ref-msg").textContent = refFile ? refFile.name + " (" + Math.max(1, Math.round(refFile.size / 1024)) + " KB)" : "Jika penanda difoto terpisah";
  });

  var refType = function () { return $("#ref-type").value; };
  var manualType = function () { return ["credit_card", "coin", "custom"].indexOf(refType()) !== -1; };

  function syncRefUi() {
    var type = refType();
    var wrap = $("#ref-width-wrap");
    wrap.hidden = (type === "aruco" || type === "none");
    $("#refdrop").hidden = (type !== "aruco");
    $("#box-help").hidden = !manualType();
    clearRefBox();

    if (type === "credit_card") { $("#ref-width").value = D.reference ? D.reference.widthCm : 8.56; $("#ref-hint").textContent = "Seret kotak pada kartu kredit di foto utama. Lebar fisik 8,56 cm dan tinggi 5,398 cm."; }
    else if (type === "coin") { $("#ref-width").value = "2.5"; $("#ref-hint").textContent = "Seret kotak pada koin di foto utama, lalu isi diameter fisik koin."; }
    else if (type === "custom") { $("#ref-hint").textContent = "Seret kotak pada objek acuan di foto utama, lalu isi lebar fisiknya."; }
    else if (type === "none") { $("#ref-hint").textContent = "Tanpa acuan, ukuran hanya perkiraan dari asumsi lebar bingkai 40 cm."; }
    else { $("#ref-hint").textContent = "Letakkan penanda ArUco 5 cm di samping makanan. Penanda dideteksi otomatis."; }
  }
  $("#ref-type").addEventListener("change", syncRefUi);

  /* ---------- Kotak acuan manual ---------- */
  function previewPoint(e) {
    var r = $("#preview").getBoundingClientRect();
    return {
      x: clamp((e.clientX - r.left) / Math.max(1, r.width) * 100, 0, 100),
      y: clamp((e.clientY - r.top) / Math.max(1, r.height) * 100, 0, 100)
    };
  }

  function drawRefBox(box) {
    var el = $("#preview .refbox");
    if (!box) { if (el) el.remove(); return; }
    if (!el) {
      el = document.createElement("div");
      el.className = "refbox";
      el.innerHTML = "<span>acuan</span>";
      $("#preview").appendChild(el);
    }
    el.style.left = box.x + "%";
    el.style.top = box.y + "%";
    el.style.width = box.w + "%";
    el.style.height = box.h + "%";
  }

  function clearRefBox() {
    refBox = null;
    var el = $("#preview .refbox");
    if (el) el.remove();
  }

  $("#preview").addEventListener("pointerdown", function (e) {
    if (!manualType() || $("#preview").hidden) return;
    e.preventDefault();
    var start = previewPoint(e);
    dragging = { start: start, current: start };
    refBox = { x: start.x, y: start.y, w: 0, h: 0 };
    drawRefBox(refBox);
    if ($("#preview").setPointerCapture) { try { $("#preview").setPointerCapture(e.pointerId); } catch (_) {} }
  });

  $("#preview").addEventListener("pointermove", function (e) {
    if (!dragging) return;
    e.preventDefault();
    var point = previewPoint(e);
    dragging.current = point;
    var x = Math.min(dragging.start.x, point.x);
    var y = Math.min(dragging.start.y, point.y);
    refBox = {
      x: round2(x),
      y: round2(y),
      w: round2(Math.abs(point.x - dragging.start.x)),
      h: round2(Math.abs(point.y - dragging.start.y))
    };
    drawRefBox(refBox);
  });

  function endDrag() {
    if (!dragging) return;
    dragging = null;
    if (!refBox || refBox.w < 1 || refBox.h < 1) {
      clearRefBox();
      return;
    }
    refBox = { x: round2(refBox.x), y: round2(refBox.y), w: round2(refBox.w), h: round2(refBox.h) };
    drawRefBox(refBox);
  }
  $("#preview").addEventListener("pointerup", endDrag);
  $("#preview").addEventListener("pointercancel", endDrag);

  function round2(v) { return Math.round(v * 100) / 100; }

  /* ---------- Reset & kirim ---------- */
  $("#reset").addEventListener("click", function () {
    file = null; refFile = null;
    $("#file").value = ""; $("#reffile").value = "";
    $("#preview").hidden = true; $("#pimg").removeAttribute("src");
    $("#demo-stamp").hidden = true;
    $("#overlay").innerHTML = ""; clearRefBox();
    $("#drop-msg").textContent = "Belum ada foto dipilih";
    $("#ref-msg").textContent = "Jika penanda difoto terpisah";
    $("#go").disabled = true; $("#reset").hidden = true;
    $("#go-t").textContent = "Mulai analisis";
    originalSrc = null;
    placeholder();
  });

  function finish() {
    busy = false;
    $("#go").disabled = false;
    $("#go-t").textContent = "Analisis ulang";
    $("#overlay").innerHTML = $("#overlay").innerHTML.replace(/<div class="scan"><\/div>/, "");
  }

  function showError(msg) {
    $("#overlay").innerHTML = "";
    $("#demo-stamp").hidden = true;
    $("#res").innerHTML = '<div class="empty-h">Analisis belum berhasil</div><div class="alert" role="alert">' + esc(msg) + '</div><p class="fine">Foto Anda tidak dicatat di riwayat.</p>';
  }

  $("#go").addEventListener("click", function () {
    if (!file || busy) return;
    busy = true; $("#go").disabled = true; $("#go-t").textContent = "Menganalisis…";
    if (originalSrc) $("#pimg").src = originalSrc;
    $("#overlay").innerHTML = '<div class="scan"></div>';

    var fd = new FormData();
    fd.append("foto", file);
    fd.append("reference_type", refType());
    fd.append("reference_height_cm", (D.reference && D.reference.heightCm) || 5.398);
    if (!$("#ref-width-wrap").hidden && $("#ref-width").value) fd.append("reference_width_cm", $("#ref-width").value);
    if (refFile) fd.append("referensi", refFile);
    if (refBox) fd.append("reference_box", JSON.stringify(refBox));
    if ($("#ppcm").value.trim()) fd.append("pixel_per_metric", $("#ppcm").value.trim());
    if ($("#barcode").value.trim()) fd.append("barcode", $("#barcode").value.trim());
    if ($("#ingredients").value.trim()) fd.append("ingredients", $("#ingredients").value.trim());

    var t0 = Date.now();
    fetch(D.storeUrl, { method: "POST", body: fd, headers: { "X-CSRF-TOKEN": csrf, "Accept": "application/json" } })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        setTimeout(function () {
          if (res.ok) showResult(res.j);
          else showError((res.j.errors && res.j.errors.foto && res.j.errors.foto[0]) || res.j.message || "Terjadi kesalahan pada server.");
          finish();
        }, Math.max(0, 900 - (Date.now() - t0)));
      })
      .catch(function () { showError("Koneksi terputus. Periksa jaringan lalu coba lagi."); finish(); });
  });

  /* ---------- Hasil ---------- */
  var METHOD_LABELS = {
    aruco: "ArUco",
    reference_box: "Kotak acuan",
    manual_pixel_per_metric: "Skala manual",
    assumed_frame: "Perkiraan bingkai",
    simulation: "Simulasi",
    none: "Tidak ada"
  };

  var VERDICT = {
    HARAM_DETECTED: ["Haram terdeteksi", "bad", "Minimal satu objek terindikasi haram. Jangan konsumsi sebelum diverifikasi."],
    NEEDS_VERIFICATION: ["Perlu verifikasi", "warn", "Ada objek yang belum dapat dipastikan. Periksa barcode dan daftar bahan."],
    HALAL_ONLY: ["Tidak ada indikasi haram", "ok", "Semua objek yang terdeteksi termasuk kelas halal. Bahan tersembunyi tidak ikut diperiksa."],
    NO_OBJECTS: ["Tidak ada objek", "warn", "Tidak ada objek yang dikenali pada foto ini."]
  };

  function boxClass(status) { return status === "HARAM" ? "bad" : status === "SYUBHAT" ? "warn" : "ok"; }

  function drawBoxes(items, image, demo) {
    var img = $("#pimg");
    var W = (image && image.width) || img.naturalWidth || 1;
    var H = (image && image.height) || img.naturalHeight || 1;
    var prefix = demo ? 'SIMULASI · ' : '';
    $("#overlay").innerHTML = items.map(function (it) {
      var b = it.bounding_box || {};
      var w = Math.max(0, (b.x_max - b.x_min) / W * 100);
      var h = Math.max(0, (b.y_max - b.y_min) / H * 100);
      var cls = boxClass(it.halal_status);
      return '<div class="box ' + cls + '" style="left:' + ((b.x_min || 0) / W * 100) + '%;top:' + ((b.y_min || 0) / H * 100) + '%;width:' + w + '%;height:' + h + '%"><span>' + prefix + '#' + esc(it.object_id) + ' ' + esc(it.display_name || it.class_name) + ' ' + pct(it.confidence_score) + '</span></div>';
    }).join("");
  }

  function itemHtml(it) {
    var m = it.measurements || {};
    var cls = boxClass(it.halal_status);
    var dims = (m.width_cm != null && m.height_cm != null)
      ? num(m.width_cm) + " × " + num(m.height_cm) + " cm"
      : "Belum terkalibrasi";
    var area = (m.area_cm2 != null) ? num(m.area_cm2) + " cm²" : "–";
    var volume = (m.estimated_volume_cm3 != null) ? num(m.estimated_volume_cm3) + " cm³" : "–";
    var keywords = (it.matched_keywords || []).length ? ' · kata kunci: ' + esc(it.matched_keywords.join(", ")) : "";
    return '<article class="item ' + cls + '">' +
      '<div class="item-head"><div><b>#' + esc(it.object_id) + ' ' + esc(it.display_name || it.class_name) + '</b><small>' + esc(it.class_name) + '</small></div><span class="pill ' + cls + '">' + esc(it.halal_status) + '</span></div>' +
      '<div class="measure-grid">' +
        '<div><small>Dimensi</small><b>' + esc(dims) + '</b></div>' +
        '<div><small>Luas</small><b>' + esc(area) + '</b></div>' +
        '<div><small>Volume perkiraan</small><b>' + esc(volume) + '</b></div>' +
      '</div>' +
      '<p class="reason">' + esc(it.halal_reason || "") + keywords + '</p>' +
      '<div class="item-foot"><span>Keyakinan ' + pct(it.confidence_score) + '</span><span>' + esc(it.halal_source || "") + '</span></div>' +
    '</article>';
  }

  function showResult(r) {
    var items = r.detected_items || [];
    var summary = r.summary || {};
    var cal = r.calibration || {};
    var verdict = VERDICT[summary.overall_safety_flag] || VERDICT.NEEDS_VERIFICATION;
    var maxConf = items.reduce(function (acc, it) { return Math.max(acc, Number(it.confidence_score) || 0); }, 0);
    var engineName = r.engine && r.engine.name;
    var isDemo = engineName === "simulation" || !!(r.engine && r.engine.demo);

    if (r.overlay_png_base64 && !isDemo) {
      $("#pimg").src = "data:image/png;base64," + r.overlay_png_base64;
      $("#overlay").innerHTML = "";
    } else if (originalSrc) {
      $("#pimg").src = originalSrc;
      drawBoxes(items, r.image, isDemo);
    }

    var counts = '<div class="summary-grid">' +
      '<div class="sum ok"><small>Halal</small><b>' + (summary.halal_count || 0) + '</b></div>' +
      '<div class="sum bad"><small>Haram</small><b>' + (summary.haram_count || 0) + '</b></div>' +
      '<div class="sum warn"><small>Syubhat</small><b>' + (summary.syubhat_count || 0) + '</b></div>' +
      '<div class="sum"><small>Total objek</small><b>' + (summary.total_item_count || items.length) + '</b></div>' +
    '</div>';

    var calLabel = METHOD_LABELS[cal.method] || cal.method || "–";
    var calStatus = cal.calibrated ? "Terverifikasi" : "Perkiraan";
    var notes = (cal.notes || []).length ? '<p class="fine">' + esc(cal.notes.join(" ")) + '</p>' : "";
    var warning = r.warning ? '<div class="alert soft" role="status">' + esc(r.warning) + '</div>' : '';
    var demoReason = engineName === "simulation"
      ? "Layanan AI belum terhubung (FASTAPI_URL kosong), jadi kelas, keyakinan, dan dimensi di bawah dibuat oleh simulasi Laravel."
      : "Bobot YOLOv8-seg belum tersedia, jadi kelas, keyakinan, dan dimensi di bawah dibuat oleh detektor demo, bukan dari isi foto.";
    var demoBanner = isDemo
      ? '<div class="demo-banner" role="alert"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg><div><b>Mode simulasi — bukan hasil AI</b><p>' + esc(demoReason) + ' Jangan pakai halaman ini untuk menentukan halal/haram atau mengukur produk.</p></div></div>'
      : "";
    var demoTitle = isDemo ? "Hasil simulasi (bukan AI)" : "Hasil analisis";
    var stamp = $("#demo-stamp");
    if (stamp) stamp.hidden = !isDemo;

    $("#res").innerHTML =
      demoBanner +
      '<div class="result-top"><h2>' + demoTitle + '</h2><span class="pill ' + verdict[1] + '">' + esc(verdict[0]) + '</span></div>' +
      warning +
      '<div class="verdict ' + verdict[1] + '">' + esc(verdict[0]) + '</div>' +
      '<p class="sub" style="margin-top:6px;font-size:13px">' + esc(verdict[2]) + '</p>' +
      counts +
      '<div class="meter"><div class="top"><span>Keyakinan objek tertinggi</span><b>' + pct(maxConf) + '</b></div><div class="tr"><div class="fl" id="mfl" style="width:0"></div></div></div>' +
      '<div class="items">' + (items.length ? items.map(itemHtml).join("") : '<p class="sub">Tidak ada objek terdeteksi.</p>') + '</div>' +
      '<div class="meta">' +
        '<div><small>Kalibrasi</small><b>' + esc(calLabel) + ' · ' + esc(calStatus) + '</b></div>' +
        '<div><small>Skala</small><b>' + (cal.pixel_per_metric ? num(cal.pixel_per_metric, 2) + ' px/cm' : '–') + '</b></div>' +
        '<div><small>Waktu proses</small><b>' + dtk(r.processing_ms || r.ms) + ' detik</b></div>' +
        '<div><small>Frame</small><b class="mono">' + esc(r.frame_id || r.kode) + '</b></div>' +
      '</div>' +
      notes +
      '<p class="fine">' +
        'Hasil ini penilaian visual tingkat pertama dan bukan pengganti sertifikasi BPJPH/LPPOM MUI. <a href="/riwayat" style="color:var(--brand);font-weight:600">Lihat di riwayat</a></p>';

    requestAnimationFrame(function () { var m = $("#mfl"); if (m) m.style.width = (maxConf * 100) + "%"; });
  }

  syncRefUi();
  placeholder();
})();
