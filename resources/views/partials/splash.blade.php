{{-- Loading page — tampil saat halaman dimuat, lalu memudar setelah siap. --}}
<div class="splash" id="splash" role="status" aria-live="polite" aria-label="Memuat food.ai">
    <div class="splash-in">
        <div class="splash-logo" aria-hidden="true">
            <svg width="38" height="38" viewBox="0 0 40 40" fill="none">
                <path d="M4 13V8a4 4 0 0 1 4-4h5M27 4h5a4 4 0 0 1 4 4v5M36 27v5a4 4 0 0 1-4 4h-5M13 36H8a4 4 0 0 1-4-4v-5" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
                <path d="M11 22h18a9 9 0 0 1-18 0Z" fill="currentColor"/>
                <path d="M16 18c0-2 2-2 2-4M22 18c0-2 2-2 2-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
        </div>
        <b class="splash-brand">food<span>.ai</span></b>
        <p class="splash-tag">Cek halal dari QR kemasan</p>

        <div class="splash-track" aria-hidden="true">
            <span class="splash-fill" id="splash-fill"></span>
        </div>
        <div class="splash-meta">
            <small id="splash-step">Menyiapkan pemindai</small>
            <small id="splash-pct">0%</small>
        </div>
    </div>
    <small class="splash-foot">Sumber resmi: portal BPJPH &amp; BPOM</small>
</div>
