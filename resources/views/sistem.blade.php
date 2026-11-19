@extends('layouts.app')
@section('title', 'Arsitektur Sistem')

@section('content')
<section class="view">
    <div class="head">
        <div>
            <span class="eyebrow">Arsitektur</span>
            <h1>Arsitektur sistem</h1>
            <p>Pipeline computer vision dipisah dari server web: deteksi, segmentasi, kalibrasi, pengukuran, dan verifikasi halal berjalan di layanan Python.</p>
        </div>
    </div>

    <div class="card">
        <div class="card-head"><div><h2>Empat komponen utama</h2><p class="sub">Dari antarmuka pengguna sampai penyimpanan riwayat</p></div></div>
        <div class="flow">
            <div class="node"><span class="lab">Frontend</span><h3>Antarmuka web</h3><span class="tech">Blade + JavaScript</span><p>Unggah foto, pilih acuan kalibrasi, gambar kotak acuan, dan baca hasil multi-objek.</p></div>
            <div class="node"><span class="lab">Backend dan API Gateway</span><h3>Server utama</h3><span class="tech">Laravel (PHP)</span><p>Validasi unggahan, meneruskan parameter kalibrasi, menyimpan riwayat dan pengukuran.</p></div>
            <div class="node ai"><span class="lab">AI Microservice</span><h3>Layanan inferensi</h3><span class="tech">FastAPI + YOLOv8n-seg</span><p>Segmentasi instance, hitung objek, kalibrasi piksel-metrik, dan keputusan halal.</p></div>
            <div class="node"><span class="lab">Data</span><h3>Portal resmi &amp; riwayat</h3><span class="tech">BPJPH + cekbpom (langsung) · SQLite/MySQL</span><p>QR BPOM dicek ke cekbpom, sertifikat halal dicari ke portal BPJPH, lalu setiap hasil disimpan di riwayat.</p></div>
        </div>
    </div>

    <div class="grid2">
        <div class="card">
            <div class="card-head"><div><h2>Alur satu permintaan</h2><p class="sub">Enam tahap pipeline</p></div></div>
            <ol class="steps">
                <li><div><b>Input frame / gambar</b><span>Pengguna mengirim JPG, PNG, atau WebP ke <span class="mono">POST /analisis</span>.</span></div></li>
                <li><div><b>Deteksi &amp; segmentasi instance</b><span>YOLOv8n-seg menghasilkan kotak batas, skor, dan mask per objek.</span></div></li>
                <li><div><b>Kalibrasi piksel ke metrik</b><span>ArUco, kotak kartu/koin, atau skala manual menentukan <span class="mono">pixel_per_metric</span>.</span></div></li>
                <li><div><b>Penghitungan &amp; dimensi</b><span>Jumlah objek, lebar, tinggi, luas mask, dan volume perkiraan dihitung per instance.</span></div></li>
                <li><div><b>Verifikasi halal</b><span>Kelas, barcode, dan label bahan dicocokkan dengan registry dan API eksternal.</span></div></li>
                <li><div><b>JSON &amp; overlay</b><span>Respons JSON disimpan Laravel; overlay PNG menandai setiap objek dan kotak acuan.</span></div></li>
            </ol>
        </div>
        <div class="card">
            <div class="card-head"><div><h2>Kalibrasi dan pengukuran</h2><p class="sub">Dasar angka sentimeter</p></div></div>
            <ul class="bul">
                <li><b>Acuan utama:</b> penanda ArUco 5 cm yang dideteksi otomatis.</li>
                <li><b>Alternatif:</b> kartu kredit 8,56 × 5,398 cm, koin, atau objek dengan lebar diketahui.</li>
                <li><b>Rumus:</b> <span class="mono">pixel_per_metric = piksel_acuan / cm_acuan</span>.</li>
                <li><b>Luas:</b> piksel mask segmentasi dibagi kuadrat skala.</li>
                <li><b>Tanpa acuan:</b> sistem memakai asumsi lebar bingkai dan menandai hasil sebagai perkiraan.</li>
                <li><b>Satuan:</b> lebar/tinggi cm, luas cm², volume perkiraan cm³.</li>
            </ul>
        </div>
    </div>

    <div class="card">
        <div class="card-head"><div><h2>Tujuh kelas target</h2><p class="sub">Nama kelas harus sama dengan dataset YOLOv8-seg</p></div></div>
        <div class="tbl tbl-stack">
            <table class="mob-stack" style="min-width:620px">
                <thead><tr><th>Nama kelas</th><th>Label</th><th>Status dasar</th><th>Catatan</th></tr></thead>
                <tbody>
                    @foreach (\App\Models\Scan::KELAS as $kode => $info)
                        <tr>
                            <td class="mono" data-label="Nama kelas">{{ $kode }}</td>
                            <td data-label="Label">{{ $info['nama'] }}</td>
                            <td data-label="Status dasar"><span class="pill {{ $info['cls'] }}">{{ $info['status'] }}</span></td>
                            <td class="sub span-2" data-label="Catatan">{{ $info['status'] === 'HALAL' ? 'Halal selama bahan dan prosesnya tidak tercemar.' : ($info['status'] === 'HARAM' ? 'Langsung ditandai haram.' : 'Perlu barcode atau label bahan terverifikasi.') }}</td>
                        </tr>
                    @endforeach
                </tbody>
            </table>
        </div>
    </div>

    <div class="note">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 2.5 20h19L12 3Z"/><path d="M12 10v4M12 17.5v.01"/></svg>
        <div>
            <h3>Batas kemampuan computer vision</h3>
            <p>Sistem bekerja dari piksel yang terlihat kamera dan tidak melakukan analisis biokimia. Bahan yang menyatu dalam makanan tidak dapat dibuktikan dari foto. Hasil AI bukan sertifikasi BPJPH/LPPOM MUI dan bukan pengganti uji laboratorium.</p>
        </div>
    </div>
</section>
@endsection
