(function () {
  "use strict";

  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (s, root) { return (root || document).querySelector(s); };
  var $$ = function (s, root) { return Array.prototype.slice.call((root || document).querySelectorAll(s)); };

  /* ---------- Tab scan: posisi garis bawah aktif ---------- */
  var modes = $(".scan-modes");
  function placeTabMark() {
    if (!modes) { return; }
    var active = $('[role="tab"][aria-selected="true"]', modes);
    if (!active) { return; }
    var box = modes.getBoundingClientRect();
    var tab = active.getBoundingClientRect();
    modes.style.setProperty("--tab-x", (tab.left - box.left) + "px");
    modes.style.setProperty("--tab-w", tab.width + "px");
  }
  if (modes) {
    placeTabMark();
    modes.addEventListener("click", function () { setTimeout(placeTabMark, 0); });
    if (window.ResizeObserver) { new ResizeObserver(placeTabMark).observe(modes); }
    // setMode() mengubah aria-selected, jadi ikuti perubahannya.
    if (window.MutationObserver) {
      new MutationObserver(placeTabMark).observe(modes, {
        subtree: true, attributes: true, attributeFilter: ["aria-selected"]
      });
    }
  }

  /* ---------- Hasil pencarian dianimasikan oleh foodai-teks.js ---------- */

  /* ---------- Muncul saat masuk viewport ---------- */
  if (reduce || !window.IntersectionObserver) { return; }

  var targets = $$(".view .card, .view > .flow-steps, .svc-grid > .svc, .feed > .feed-item, .promo, .home-sec, .view > .note");
  if (!targets.length) { return; }

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) { return; }
      entry.target.classList.add("is-revealed");
      observer.unobserve(entry.target);
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });

  targets.forEach(function (el, index) {
    if (el.closest("#teks-res") || el.classList.contains("scan-modes")) { return; }
    el.setAttribute("data-reveal", String((index % 4) + 1));
    observer.observe(el);
  });
})();
