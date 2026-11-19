@extends('layouts.app')
@section('title', 'Scan & Cek')

@section('content')
<section class="view">
    <div class="head">
        <div>
            <span class="eyebrow">Scan &amp; cek halal</span>
            <h1>Pindai QR, dapatkan nomor sertifikat halalnya</h1>
            <p>Pindai QR BPOM pada kemasan atau ketik nomor sertifikat halal. Sistem mengecek izin edar di <b>cekbpom</b>, mencari sertifikatnya di <b>portal BPJPH</b>, lalu mengisi nomor ID halal secara otomatis.</p>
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

    <ol class="flow-steps" aria-label="Alur verifikasi">
        <li><b>1</b><span>Pindai QR BPOM<small>mis. (90)MD240935000500047</small></span></li>
        <li><b>2</b><span>Cek izin edar<small>cekbpom.pom.go.id</small></span></li>
        <li><b>3</b><span>Cari sertifikat halal<small>bpjph.halal.go.id</small></span></li>
        <li><b>4</b><span>ID halal terisi<small>mis. ID00310000208851120</small></span></li>
    </ol>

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
            <span>QR / Barcode</span>
        </button>
        <button class="scan-mode" type="button" role="tab" id="tab-yolo" aria-selected="false" aria-controls="teks-panel-yolo" data-teks-mode="yolo">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><rect x="8" y="8" width="8" height="8" rx="1.5"/></svg>
            <span>Kenali barang</span>
        </button>
        <button class="scan-mode" type="button" role="tab" id="tab-text" aria-selected="false" aria-controls="teks-panel-text" data-teks-mode="text">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10"/></svg>
            <span>Ketik manual</span>
        </button>
    </div>

    <div class="grid-an">
        <form class="card" id="teks-form" novalidate>
            <div id="teks-panel-text" class="mode-panel" role="tabpanel" aria-labelledby="tab-text" hidden>
                <h2>Masukan teks produk</h2>
                <p class="sub">Isi minimal satu kolom. Nomor sertifikat dicek langsung ke portal BPJPH; nomor BPOM dicek ke cekbpom.</p>

                <div class="form-grid" style="margin-top:14px">
                    <label class="field">Nama produk
                        <input id="product_name" type="text" maxlength="200" placeholder="mis. Sosis Sapi Contoh" autocomplete="off">
                    </label>
                    <div class="field">
                        <label for="barcode">Barcode</label>
                        <div class="field-inline">
                            <input id="barcode" type="text" maxlength="64" placeholder="mis. 8990000000001" inputmode="numeric" autocomplete="off" aria-label="Barcode">
                            <button class="btn cam" type="button" id="teks-cam" aria-label="Pindai barcode dengan kamera" title="Pindai barcode dengan kamera">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2L9 5h6l1.5 2h2A1.5 1.5 0 0 1 20 8.5v9A1.5 1.5 0 0 1 18.5 19h-13A1.5 1.5 0 0 1 4 17.5Z"/><circle cx="12" cy="13" r="3.4"/></svg>
                                <span>Kamera</span>
                            </button>
                        </div>
                    </div>
                    <label class="field">Nomor sertifikat halal
                        <input id="certificate_number" type="text" maxlength="120" placeholder="mis. ID00310000208851120" autocomplete="off">
                    </label>
                    <label class="field">Nomor BPOM / NIE
                        <input id="bpom_number" type="text" maxlength="40" placeholder="mis. MD240935000500047" autocomplete="off">
                    </label>
                    <label class="field">Pelaku usaha
                        <input id="company" type="text" maxlength="200" placeholder="mis. PT Contoh Pangan Nusantara" autocomplete="off">
                    </label>
                </div>

                <label class="field" style="margin-top:10px">Daftar bahan pada kemasan
                    <textarea id="ingredients" rows="4" maxlength="4000" placeholder="mis. gula, lemak babi, garam, perisa"></textarea>
                </label>

                <div class="quick-fill">
                    <small>Contoh cepat</small>
                    <div class="chips">
                        <button class="chip" type="button" data-fill="product_name" data-value="OATSY Oat Bran">OATSY Oat Bran</button>
                        <button class="chip" type="button" data-fill="bpom_number" data-value="MD240935000500047">Nomor BPOM nyata</button>
                        <button class="chip" type="button" data-fill="certificate_number" data-value="ID00310000208851120">Sertifikat nyata</button>
                        <button class="chip" type="button" data-fill="ingredients" data-value="gula, lemak babi, garam, perisa">Bahan haram</button>
                    </div>
                </div>
            </div>

            <div id="teks-panel-qr" class="mode-panel" role="tabpanel" aria-labelledby="tab-qr">
                <h2>Pindai QR atau barcode</h2>
                <p class="sub">Arahkan kamera ke kode pada kemasan. Sistem membaca QR/barcode, mengenali barcode, nomor BPOM (GS1 AI 90), atau nomor sertifikat, lalu otomatis mencari ke database Kemenag.</p>

                <div class="qr-panel">
                    <span class="qr-ic" aria-hidden="true">
                        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 20h1M20 14h1M14 20h1"/></svg>
                    </span>
                    <h3>Siap memindai</h3>
                    <p>Kamera akan membaca QR, EAN-13, Code 128, dan format barcode lain yang didukung browser.</p>
                    <button class="btn" type="button" id="teks-qr-cam">
                        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2L9 5h6l1.5 2h2A1.5 1.5 0 0 1 20 8.5v9A1.5 1.5 0 0 1 18.5 19h-13A1.5 1.5 0 0 1 4 17.5Z"/><circle cx="12" cy="13" r="3.4"/></svg>
                        Buka kamera
                    </button>
                    <span class="scan-note"><i></i><span id="qr-status">Kamera berhenti otomatis setelah kode terbaca.</span></span>
                    <div class="qr-manual">
                        <input id="qr-code" type="text" maxlength="64" placeholder="Atau ketik kode di sini" autocomplete="off" aria-label="Kode QR atau barcode">
                        <button class="btn ghost" type="button" id="qr-go">Cari</button>
                    </div>
                    <span class="scan-note"><i></i><span id="qr-id-status">Dari QR BPOM, sistem mencari nomor sertifikat halal di portal BPJPH lalu mengisinya otomatis.</span></span>
                </div>

                <p class="fine">QR berisi tautan, JSON, atau kode GS1 juga didukung: sistem mengambil barcode, nomor BPOM, atau nomor sertifikat bila tersedia, lalu mencari data yang cocok.</p>
            </div>

            <div id="teks-panel-yolo" class="mode-panel" role="tabpanel" aria-labelledby="tab-yolo" hidden>
                <h2>Kenali barang dari foto</h2>
                <p class="sub">Foto makanan atau kemasan. Model YOLO mengenali jenis barang, menandainya pada foto, dan memberi status halal per objek.</p>

                <div class="qr-panel">
                    <span class="qr-ic" aria-hidden="true">
                        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><rect x="8" y="8" width="8" height="8" rx="1.5"/></svg>
                    </span>
                    <h3>Identifikasi dengan YOLO</h3>
                    <p>Pastikan barang terlihat jelas dan tidak terpotong bingkai.</p>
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

                <p class="fine">Butuh ukuran cm dan kalibrasi? Buka <a href="{{ route('analisis') }}">Analisis foto lengkap</a>.</p>
            </div>

            <div class="actions">
                <button class="btn" id="teks-go" type="submit">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
                    <span id="teks-go-t">Cek ke portal BPJPH &amp; BPOM</span>
                </button>
                <button class="btn ghost" id="teks-reset" type="button">Bersihkan</button>
                <span class="sub" id="teks-hint">Hasil dicatat pada riwayat verifikasi teks.</span>
            </div>

            <p class="fine teks-foot">
                Contoh nyata: QR <code>(90)MD240935000500047</code> → sertifikat halal <code>ID00310000208851120</code> (OATSY, PT Global Delarya Pratama).
                Nomor BPOM hanya menandai izin edar; status halal selalu diambil dari sertifikat BPJPH.
                Gunakan tombol <b>Kamera</b> untuk memindai barcode/QR kemasan. Verifikasi ini informatif; keputusan resmi tetap mengacu pada sertifikat halal BPJPH.
            </p>
        </form>

        <div class="card" id="teks-res" aria-live="polite">
            <div class="result-top"><h2>Hasil pencarian</h2><span class="pill warn">Menunggu masukan</span></div>
            <div class="res-empty">
                <span class="res-empty-ic" aria-hidden="true">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><path d="M14 14h3v3h-3zM20 20h1M20 14h1M14 20h1"/></svg>
                </span>
                <b class="empty-h">Belum ada data yang dicari</b>
                <p class="sub">Hasil akan menampilkan status halal, nomor sertifikat BPJPH, izin edar BPOM, dan tautan ke portal resminya.</p>
                <div class="res-hints">
                    <span>Scan QR</span>
                    <span>Nomor BPOM</span>
                    <span>ID sertifikat</span>
                </div>
            </div>
            <div class="source-strip">
                @if ($portal)
                    <span class="on">Portal BPJPH</span>
                    <span class="on">Portal BPOM</span>
                    <span>Data resmi, dicari langsung</span>
                @else
                    <span class="{{ $mode === 'none' ? 'warn' : 'on' }}">{{ $mode === 'none' ? 'Database belum terhubung' : ($mode === 'api' ? 'API Kemenag' : 'Snapshot Kemenag') }}</span>
                    <span>{{ $resmi ? 'Data resmi' : 'Contoh / bukan resmi' }}</span>
                @endif
            </div>
            <div class="meta">
                @if ($portal)
                    <div><small>Sertifikat halal</small><b>bpjph.halal.go.id</b></div>
                    <div><small>Izin edar</small><b>cekbpom.pom.go.id</b></div>
                    <div><small>Status data</small><b>Resmi</b></div>
                    <div><small>Cadangan</small><b>Snapshot ({{ (int) ($snapshot['records'] ?? 0) }} contoh)</b></div>
                @else
                    <div><small>Sumber data</small><b>{{ $mode === 'none' ? 'Belum dikonfigurasi' : ($mode === 'api' ? 'API Kemenag' : 'Snapshot Kemenag') }}</b></div>
                    <div><small>Catatan snapshot</small><b>{{ (int) ($snapshot['records'] ?? 0) }}</b></div>
                    <div><small>Status data</small><b>{{ $resmi ? 'Resmi' : 'Contoh / bukan resmi' }}</b></div>
                    <div><small>Diperbarui</small><b>{{ $snapshot['updated_at'] ?? '–' }}</b></div>
                @endif
            </div>
        </div>
    </div>

    <div class="card">
        <div class="card-head">
            <div>
                <h2>Riwayat pencarian</h2>
                <p class="sub">Sepuluh verifikasi terakhir, termasuk hasil yang berasal dari snapshot contoh.</p>
            </div>
            <span class="sub">{{ $riwayat->count() }} catatan terbaru</span>
        </div>
        <div class="tbl tbl-stack">
            <table class="mob-stack mob-teks">
                <thead>
                    <tr>
                        <th>Kode</th>
                        <th>Kata kunci</th>
                        <th>Status</th>
                        <th>Sumber</th>
                        <th>Waktu</th>
                    </tr>
                </thead>
                <tbody id="teks-riwayat">
                    @forelse ($riwayat as $baris)
                        <tr>
                            <td data-label="Kode"><b>{{ $baris->kode }}</b></td>
                            <td data-label="Kata kunci">{{ $baris->query_summary }}</td>
                            <td data-label="Status"><span class="pill {{ $baris->status_cls }}">{{ $baris->status_label }}</span></td>
                            <td data-label="Sumber">
                                {{ $baris->sumber }}
                                @if ($baris->demo)<span class="ex">bukan resmi</span>@endif
                            </td>
                            <td data-label="Waktu">{{ $baris->created_at?->format('d M Y H:i') }}</td>
                        </tr>
                    @empty
                        <tr data-empty>
                            <td colspan="5" class="sub">Belum ada verifikasi teks.</td>
                        </tr>
                    @endforelse
                </tbody>
            </table>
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
