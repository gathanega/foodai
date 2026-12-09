<div class="cam-modal" id="cam-modal" hidden aria-hidden="true">
    <div class="cam-backdrop" data-cam-close></div>
    <div class="cam-panel" role="dialog" aria-modal="true" aria-labelledby="cam-title" aria-describedby="cam-desc">
        <div class="cam-head">
            <div>
                <h2 id="cam-title">Kamera</h2>
                <p class="sub" id="cam-desc">Pratinjau kamera akan tampil di sini.</p>
            </div>
            <button class="cam-x" type="button" data-cam-close aria-label="Tutup kamera">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>
            </button>
        </div>

        <div class="cam-stage" id="cam-stage">
            <video id="cam-video" playsinline muted autoplay aria-label="Pratinjau kamera"></video>
            <div class="cam-reticle" aria-hidden="true"><i class="cam-line"></i></div>
            <div class="cam-status" id="cam-status" role="status" aria-live="polite">Menyiapkan kamera…</div>
        </div>

        <div class="cam-actions">
            <button class="btn" type="button" id="cam-shoot">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2L9 5h6l1.5 2h2A1.5 1.5 0 0 1 20 8.5v9A1.5 1.5 0 0 1 18.5 19h-13A1.5 1.5 0 0 1 4 17.5Z"/><circle cx="12" cy="13" r="3.4"/></svg>
                <span id="cam-shoot-t">Ambil foto</span>
            </button>
            <button class="btn ghost" type="button" data-cam-close>Tutup</button>
            <span class="sub cam-hint">Kamera berhenti otomatis saat jendela ditutup.</span>
        </div>
    </div>
</div>
