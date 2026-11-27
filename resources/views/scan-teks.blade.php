@extends('layouts.app')
@section('title', 'Scan & Cek')

@section('content')
<section class="view">
    <div class="head">
        <div>
            <span class="eyebrow">Scan &amp; cek halal</span>
            <h1>Scan untuk cek halal</h1>
            <p>Pindai QR atau barcode kemasan. Jika BPOM dan sertifikat BPJPH cocok, status <b>Halal</b> tampil otomatis.</p>
        </div>
        @php
            $mode = $kemenag['mode'] ?? 'none';
            $snapshot = $kemenag['snapshot'] ?? [];
            $portal = (bool) ($kemenag['portals']['enabled'] ?? false);
            $resmi = $portal || ($mode === 'api'
                ? (bool) ($kemenag['api']['official'] ?? false)
                : (bool) ($snapshot['official'] ?? false));
        @endphp
        @if ($portal)
            <span class="pill ok">Terhubung BPJPH &amp; BPOM</span>
        @elseif ($resmi)
            <span class="pill ok">Sumber resmi</span>
        @elseif ($mode !== 'none')
            <span class="tag">Bukan data resmi</span>
        @else
            <span class="tag">Layanan AI belum aktif</span>
        @endif
    </div>

    @if ($kemenag === null)
        <div class="alert soft" role="status">
            <b>Layanan AI belum aktif.</b>
            Halaman tetap bisa dibuka, tetapi pencarian belum dapat dijalankan. Jalankan layanan FastAPI
            di folder <code>fastapi_service</code> (<code>uvicorn main:app --port 8011</code>), lalu
            <a href="{{ route('scan-teks') }}">muat ulang halaman ini</a>.
            Verifikasi tidak akan diklaim sebagai data resmi.
        </div>
    @elseif ($portal)
        @if (! empty($kemenag['portals']['last_error']))
            <div class="alert soft" role="status">{{ $kemenag['portals']['last_error'] }}</div>
        @endif
    @elseif ($mode === 'none')
        <div class="alert soft" role="status">
            Database Kemenag belum dikonfigurasi pada layanan AI. Impor ekspor resmi melalui
            <code>scripts/import_kemenag.py</code> atau isi <code>KEMENAG_API_URL</code> bila Anda memiliki akses resmi.
        </div>
    @elseif ($demo)
        <div class="alert soft" role="status">
            <b>Snapshot yang aktif adalah data contoh, bukan data resmi Kemenag/BPJPH.</b>
            Hasil hanya untuk menguji alur verifikasi. Ganti snapshot dengan hasil impor resmi sebelum dipakai sebagai bukti sertifikasi.
        </div>
    @endif

    <div class="scan-modes three" role="tablist" aria-label="Metode pencarian">
        <button class="scan-mode" type="button" role="tab" id="tab-qr" aria-selected="true" aria-controls="teks-panel-qr" data-teks-mode="qr">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 20h1M20 14h1M14 20h1"/></svg>
            <span>Scan kode</span>
        </button>
        <button class="scan-mode" type="button" role="tab" id="tab-yolo" aria-selected="false" aria-controls="teks-panel-yolo" data-teks-mode="yolo">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><rect x="8" y="8" width="8" height="8" rx="1.5"/></svg>
            <span>Foto barang</span>
        </button>
        <button class="scan-mode" type="button" role="tab" id="tab-text" aria-selected="false" aria-controls="teks-panel-text" data-teks-mode="text">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10"/></svg>
            <span>Ketik manual</span>
        </button>
    </div>

    <div class="grid-an">
        <form class="card" id="teks-form" novalidate>
            <div id="teks-panel-text" class="mode-panel" role="tabpanel" aria-labelledby="tab-text" hidden>
                <h2>Ketik kode atau nama produk</h2>
                <p class="sub">Isi satu data yang Anda punya. food.ai akan mencocokkan BPOM dan sertifikat BPJPH.</p>

                <div class="form-grid" style="margin-top:14px">
                    <label class="field">Nama produk
                        <input id="product_name" type="text" maxlength="200" placeholder="mis. OATSY Oat Bran" autocomplete="off">
                    </label>
                    <label class="field">Nomor BPOM / NIE
                        <input id="bpom_number" type="text" maxlength="40" placeholder="mis. MD240935000500047" autocomplete="off">
                    </label>
                    <label class="field">Nomor sertifikat halal
                        <input id="certificate_number" type="text" maxlength="120" placeholder="mis. ID00310000208851120" autocomplete="off">
                    </label>
                    <label class="field">Barcode
                        <input id="barcode" type="text" maxlength="64" placeholder="mis. 8990000000001" inputmode="numeric" autocomplete="off" aria-label="Barcode">
                    </label>
                </div>

                <details class="advanced">
                    <summary>Data tambahan (opsional)</summary>
                    <div class="form-grid">
                        <label class="field">Pelaku usaha
                            <input id="company" type="text" maxlength="200" placeholder="mis. PT Contoh Pangan Nusantara" autocomplete="off">
                        </label>
                        <label class="field">Daftar bahan pada kemasan
                            <textarea id="ingredients" rows="3" maxlength="4000" placeholder="mis. gula, lemak babi, garam, perisa"></textarea>
                        </label>
                    </div>
                </details>

                <div class="quick-fill">
                    <small>Isi cepat</small>
                    <div class="chips">
                        <button class="chip" type="button" data-fill="bpom_number" data-value="MD240935000500047">Contoh BPOM</button>
                        <button class="chip" type="button" data-fill="certificate_number" data-value="ID00310000208851120">Contoh sertifikat</button>
                    </div>
                </div>
            </div>

            <div id="teks-panel-qr" class="mode-panel" role="tabpanel" aria-labelledby="tab-qr">
                <h2>Scan QR atau barcode</h2>
                <p class="sub">Arahkan kamera ke kode kemasan. Data BPOM dan sertifikat BPJPH akan dicocokkan otomatis.</p>

                <div class="qr-panel">
                    <span class="qr-ic" aria-hidden="true">
                        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 20h1M20 14h1M14 20h1"/></svg>
                    </span>
                    <h3>Siap scan</h3>
                    <p>Gunakan kamera atau masukkan kode di bawah.</p>
                    <button class="btn" type="button" id="teks-qr-cam">
                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2L9 5h6l1.5 2h2A1.5 1.5 0 0 1 20 8.5v9A1.5 1.5 0 0 1 18.5 19h-13A1.5 1.5 0 0 1 4 17.5Z"/><circle cx="12" cy="13" r="3.4"/></svg>
                        Buka kamera
                    </button>
                    <span class="scan-note"><i></i><span id="qr-status">Kamera berhenti otomatis setelah kode terbaca.</span></span>
                    <div class="qr-manual" role="search">
                        <svg class="qs-ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
                        <input id="qr-code" type="search" inputmode="text" enterkeyhint="search" maxlength="512" placeholder="Ketik nomor BPOM, ID halal, atau barcode" autocomplete="off" spellcheck="false" aria-label="Kode QR atau barcode">
                        <button class="qs-clear" type="button" id="qr-clear" aria-label="Hapus teks" hidden>
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>
                        </button>
                        <button class="btn qs-go" type="button" id="qr-go">Cari</button>
                    </div>
                    <span class="scan-note" hidden><i></i><span id="qr-id-status">Nomor sertifikat halal ditemukan.</span></span>
                </div>
            </div>

            <div id="teks-panel-yolo" class="mode-panel" role="tabpanel" aria-labelledby="tab-yolo" hidden>
                <h2>Kenali barang dari foto</h2>
                <p class="sub">Foto barang atau kemasan. food.ai menandai objek dan memberi status halal per barang.</p>

                <div class="qr-panel">
                    <span class="qr-ic" aria-hidden="true">
                        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><rect x="8" y="8" width="8" height="8" rx="1.5"/></svg>
                    </span>
                    <h3>Foto barang</h3>
                    <p>Pastikan barang terlihat jelas dan tidak terpotong.</p>
                    <button class="btn" type="button" id="yolo-cam">
                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2L9 5h6l1.5 2h2A1.5 1.5 0 0 1 20 8.5v9A1.5 1.5 0 0 1 18.5 19h-13A1.5 1.5 0 0 1 4 17.5Z"/><circle cx="12" cy="13" r="3.4"/></svg>
                        Foto barang
                    </button>
                    <label class="btn ghost sm yolo-file">
                        Pilih dari galeri
                        <input type="file" id="yolo-file" accept="image/jpeg,image/png,image/webp" hidden>
                    </label>
                    <span class="scan-note"><i></i><span id="yolo-status">Foto tidak disimpan; hanya hasil deteksi yang dicatat pada riwayat.</span></span>
                </div>


            </div>

            <div class="actions">
                <button class="btn" id="teks-go" type="submit">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
                    <span id="teks-go-t">Cek status halal</span>
                </button>
                <button class="btn ghost" id="teks-reset" type="button">Reset</button>
                <span class="sub" id="teks-hint">BPOM + sertifikat BPJPH = Halal.</span>
            </div>


        </form>

        <div class="card" id="teks-res" aria-live="polite">
            <div class="result-top"><h2>Status food.ai</h2><span class="pill warn">Menunggu scan</span></div>
            <div class="res-empty">
                <span class="res-empty-ic" aria-hidden="true">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><path d="M14 14h3v3h-3zM20 20h1M20 14h1M14 20h1"/></svg>
                </span>
                <b class="empty-h">Belum ada hasil</b>
                <p class="sub">Scan kode atau masukkan nomor BPOM dan sertifikat untuk melihat status barang.</p>
                <div class="res-hints">
                    <span>BPOM</span>
                    <span>BPJPH</span>
                    <span>Status halal</span>
                </div>
            </div>
        </div>
    </div>

    @include('partials.camera')
</section>
@endsection

@push('scripts')
<script>
    window.FOODAI_TEKS = {
        storeUrl: @json(route('scan-teks.store')),
        analisisUrl: @json(route('analisis.store')),
        produkUrl: @json(route('produk.gambar'))
    };
</script>
<script src="{{ asset('js/vendor/zxing.min.js') }}"></script>
<script src="{{ asset('js/foodai-camera.js') }}"></script>
<script src="{{ asset('js/foodai-teks.js') }}"></script>
@endpush
