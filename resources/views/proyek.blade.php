@extends('layouts.app')
@section('title', 'Proposal dan Jadwal')

@section('content')
<section class="view">
    <div class="head">
        <div>
            <span class="eyebrow">Proposal</span>
            <h1>Proposal dan jadwal</h1>
            <p>Ringkasan penelitian, rencana delapan minggu, dan cara pengujian sistem identifikasi serta pengukuran objek makanan.</p>
        </div>
    </div>

    <div class="card">
        <span class="sub" style="text-transform:uppercase;letter-spacing:.08em;font-weight:700;font-size:11px">Judul penelitian</span>
        <h2 class="title-big">Integrasi Teknologi Artificial Intelligence Berbasis Computer Vision untuk Identifikasi Visual Makanan Halal, Penghitungan Objek, dan Estimasi Dimensi pada Aplikasi Web</h2>
        <div class="facts">
            <div><small>Mata kuliah</small><b>Agama Islam</b></div>
            <div><small>Dosen pembina</small><b>Dr. Sugeng Santoso, S.Pd., M.Pd.</b></div>
            <div><small>Program studi</small><b>Teknologi Rekayasa Perangkat Lunak, Fakultas Vokasi</b></div>
            <div><small>Institusi</small><b>Universitas Brawijaya</b></div>
            <div><small>Disusun</small><b>Malang, 9 Oktober 2026</b></div>
        </div>
    </div>

    <div class="grid2">
        <div class="card">
            <div class="card-head"><h2>Tujuan penelitian</h2></div>
            <ul class="bul">
                <li>Merancang aplikasi web yang menghubungkan unggah foto dengan layanan inferensi YOLOv8-seg secara <i>real-time</i>.</li>
                <li>Melatih model segmentasi untuk tujuh kelas makanan dan mengevaluasi Precision serta Recall.</li>
                <li>Mengimplementasikan kalibrasi ArUco/kartu acuan agar sistem dapat menghitung jumlah objek dan mengestimasi dimensi fisik.</li>
                <li>Menghubungkan hasil deteksi dengan basis data kehalalan berbasis kelas, barcode, dan label bahan.</li>
                <li>Membangun riwayat pemindaian digital yang transparan dan dapat ditelusuri.</li>
            </ul>
        </div>
        <div class="card">
            <div class="card-head"><h2>Target luaran</h2></div>
            <ul class="bul">
                <li>Prototipe aplikasi web interaktif dengan arsitektur <i>microservices</i> Laravel + FastAPI.</li>
                <li>Dataset segmentasi tujuh kelas: daging sapi, daging babi, daging ayam, sosis babi, sosis sapi, botol alkohol, dan makanan kemasan.</li>
                <li>Modul pengukuran lebar, tinggi, luas, dan volume perkiraan objek dalam satuan sentimeter.</li>
                <li>Registry kehalalan lokal yang dapat disinkronkan dengan API BPJPH/LPPOM MUI.</li>
            </ul>
            <div class="card-head" style="margin-top:20px"><h2>Tim penyusun</h2></div>
            <div class="team">
                <span>Gathan Ega Fyandhika</span><span>Layana Balin Santoso</span><span>Aura Maysa Islami</span><span>Eqtada Bilhadi Muhammad</span><span>'Abdul 'Aziz</span>
            </div>
        </div>
    </div>

    <div class="card">
        <div class="card-head"><div><h2>Jadwal pelaksanaan</h2><p class="sub">Rencana delapan minggu</p></div></div>
        <div class="gantt">
            <div class="gwk"><span>M1</span><span>M2</span><span>M3</span><span>M4</span><span>M5</span><span>M6</span><span>M7</span><span>M8</span></div>
            @foreach ([
                ['Analisis kebutuhan, UI/UX, dataset awal', 'M1–2', 1],
                ['Training YOLOv8-seg, kalibrasi, REST API FastAPI', 'M3–4', 3],
                ['Backend, antarmuka web, integrasi registry & database', 'M5–6', 5],
                ['Pengujian menyeluruh, Precision/Recall, akurasi ukuran, laporan', 'M7–8', 7],
            ] as [$kegiatan, $minggu, $mulai])
                <div class="gr">
                    <div class="gl2">{{ $kegiatan }}<i>{{ $minggu }}</i></div>
                    <div class="gtr"><b style="grid-column: {{ $mulai }} / span 2"></b></div>
                </div>
            @endforeach
        </div>
    </div>

    <div class="card">
        <div class="card-head"><div><h2>Tahapan pengembangan</h2><p class="sub">Mengikuti System Development Life Cycle</p></div></div>
        <div class="sdlc">
            <div><small>Tahap 1</small><b>Analisis dan Desain</b><span>Kebutuhan pengguna, alur kalibrasi, dan rancangan UI/UX.</span></div>
            <div><small>Tahap 2</small><b>Pengumpulan Data</b><span>Citra terlabel dengan poligon segmentasi untuk tujuh kelas.</span></div>
            <div><small>Tahap 3</small><b>Pelatihan Model AI</b><span>YOLOv8n-seg, augmentasi, evaluasi Precision/Recall.</span></div>
            <div><small>Tahap 4</small><b>Backend dan API</b><span>FastAPI untuk inferensi, Laravel untuk gateway dan riwayat.</span></div>
            <div><small>Tahap 5</small><b>Integrasi Sistem</b><span>Kalibrasi metrik, registry halal, dan antarmuka multi-objek.</span></div>
            <div><small>Tahap 6</small><b>Pengujian dan Evaluasi</b><span>Uji fungsi, akurasi deteksi, dan galat pengukuran dimensi.</span></div>
        </div>
    </div>

    <div class="card">
        <div class="card-head"><div><h2>Rencana pengujian</h2><p class="sub">Aspek dan indikator keberhasilan</p></div></div>
        <div class="tbl tbl-stack">
            <table class="mob-stack" style="min-width:620px">
                <thead><tr><th>Jenis pengujian</th><th>Tujuan dan indikator keberhasilan</th></tr></thead>
                <tbody>
                    <tr><td data-label="Jenis pengujian"><b>Fungsional</b></td><td class="span-2" data-label="Tujuan dan indikator">Interaksi Laravel, FastAPI, dan database berjalan tanpa error; unggah foto, kalibrasi, dan riwayat tersimpan.</td></tr>
                    <tr><td data-label="Jenis pengujian"><b>Model AI</b></td><td class="span-2" data-label="Tujuan dan indikator">Precision dan Recall tiap kelas diukur; deteksi haram tidak boleh lolos sebagai halal.</td></tr>
                    <tr><td data-label="Jenis pengujian"><b>Kalibrasi</b></td><td class="span-2" data-label="Tujuan dan indikator">Galat pengukuran lebar/tinggi dibanding penggaris di bawah 10% pada jarak dan sudut yang terkendali.</td></tr>
                    <tr><td data-label="Jenis pengujian"><b>Performa</b></td><td class="span-2" data-label="Tujuan dan indikator">Waktu respons inferensi di bawah 2 detik per gambar pada perangkat pengujian.</td></tr>
                    <tr><td data-label="Jenis pengujian"><b>Keamanan pangan</b></td><td class="span-2" data-label="Tujuan dan indikator">Uji skenario barcode haram, label bahan mengandung babi/alkohol, dan produk tanpa sertifikat.</td></tr>
                </tbody>
            </table>
        </div>
    </div>
</section>
@endsection
