@extends('layouts.app')
@section('title', 'Analisis Foto')

@section('content')
<section class="view">
    <div class="head">
        <div>
            <span class="eyebrow">Analisis foto</span>
            <h1>Identifikasi &amp; ukur objek makanan</h1>
            <p>Unggah foto, kalibrasi skala, lalu sistem menghitung objek, mengukur dimensi, dan memeriksa status kehalalan.</p>
        </div>
        @unless (config('foodai.fastapi_url'))
            <span class="tag">Mode simulasi, FASTAPI_URL belum diisi</span>
        @endunless
    </div>

    <div class="grid-an">
        <div class="card">
            <h2>1. Foto makanan</h2>
            <p class="sub">Format JPG, PNG, atau WebP. Maksimal {{ (int) (config('foodai.max_upload_kb') / 1024) }} MB.</p>
            <label class="drop" id="drop" style="margin-top:14px">
                <svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 18a4.5 4.5 0 0 1-.6-8.96A6 6 0 0 1 18 8.5a4 4 0 0 1-.5 8"/><path d="M12 21v-9M8.5 15.5 12 12l3.5 3.5"/></svg>
                <strong>Tarik foto ke sini atau pilih berkas</strong>
                <span id="drop-msg">Belum ada foto dipilih</span>
                <input type="file" id="file" accept="image/jpeg,image/png,image/webp">
            </label>
            <div class="cam-launch">
                <button class="btn ghost" type="button" id="cam-foto">
                    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2L9 5h6l1.5 2h2A1.5 1.5 0 0 1 20 8.5v9A1.5 1.5 0 0 1 18.5 19h-13A1.5 1.5 0 0 1 4 17.5Z"/><circle cx="12" cy="13" r="3.4"/></svg>
                    <span>Ambil dengan kamera</span>
                </button>
                <span class="sub">Butuh izin kamera. Foto langsung dipakai untuk analisis.</span>
            </div>
            <div class="preview" id="preview" hidden>
                <img id="pimg" alt="Pratinjau foto yang akan dianalisis">
                <div id="overlay"></div>
                <span class="demo-stamp" id="demo-stamp" hidden>SIMULASI</span>
            </div>
            <p class="sub" id="box-help" hidden>Seret kotak pada objek acuan di foto untuk kalibrasi manual.</p>

            <div class="calib">
                <div class="card-head" style="margin-bottom:10px">
                    <div><h2>2. Kalibrasi skala</h2><p class="sub">Wajib untuk ukuran cm yang akurat.</p></div>
                </div>
                <div class="form-grid">
                    <label class="field">Metode acuan
                        <select id="ref-type">
                            <option value="aruco">ArUco — deteksi otomatis</option>
                            <option value="credit_card">Kartu kredit — kotak manual</option>
                            <option value="coin">Koin — kotak manual</option>
                            <option value="custom">Objek lain — kotak manual</option>
                            <option value="none">Tanpa acuan — perkiraan</option>
                        </select>
                    </label>
                    <label class="field" id="ref-width-wrap">Lebar / diameter acuan (cm)
                        <input id="ref-width" type="number" min="0.1" max="500" step="0.01" value="{{ (float) config('foodai.reference.width_cm') }}">
                    </label>
                </div>
                <p class="fine" id="ref-hint">Letakkan penanda ArUco 5 cm di samping makanan. Penanda akan dideteksi otomatis.</p>

                <label class="drop small" id="refdrop" style="margin-top:12px">
                    <strong>Foto acuan ArUco (opsional)</strong>
                    <span id="ref-msg">Jika penanda difoto terpisah</span>
                    <input type="file" id="reffile" accept="image/jpeg,image/png,image/webp">
                </label>

                <label class="field" style="margin-top:12px">Skala manual (piksel/cm, opsional)
                    <input id="ppcm" type="number" min="0.1" max="10000" step="0.01" placeholder="Kosongkan untuk kalibrasi otomatis">
                </label>
            </div>

            <details class="advanced">
                <summary>Barcode &amp; label bahan (opsional)</summary>
                <div class="form-grid">
                    <label class="field">Barcode produk
                        <input id="barcode" type="text" maxlength="64" placeholder="mis. 8990000000001">
                    </label>
                </div>
                <label class="field" style="margin-top:10px">Daftar bahan pada kemasan
                    <textarea id="ingredients" rows="3" maxlength="2000" placeholder="mis. gula, gelatin, pewarna, perisa"></textarea>
                </label>
                <p class="fine" style="margin-top:10px">Barcode contoh: 8990000000001 (halal), 8990000000002 (haram), 8990000000003 (syubhat).</p>
            </details>

            <div class="actions">
                <button class="btn" id="go" type="button" disabled>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15l12-7.5-12-7.5Z"/></svg>
                    <span id="go-t">Mulai analisis</span>
                </button>
                <button class="btn ghost" id="reset" type="button" hidden>Ganti foto</button>
            </div>
        </div>

        <div class="card" id="res"></div>
    </div>

    @include('partials.camera')
</section>
@endsection

@push('scripts')
<script>
    window.FOODAI = {
        storeUrl: @json(route('analisis.store')),
        classes: @json(collect(\App\Models\Scan::KELAS)->map(fn ($k, $kode) => ['kode' => $kode] + $k)->values()),
        ambang: {{ (float) config('foodai.ambang') }},
        reference: {
            widthCm: {{ (float) config('foodai.reference.width_cm') }},
            heightCm: {{ (float) config('foodai.reference.height_cm') }}
        }
    };
</script>
<script src="{{ asset('js/foodai-camera.js') }}"></script>
<script src="{{ asset('js/foodai.js') }}"></script>
@endpush
