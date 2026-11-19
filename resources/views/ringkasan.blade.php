@extends('layouts.app')
@section('title', 'Ringkasan')

@section('content')
<section class="view view-home">
    <div class="home-head">
        <div class="home-head-txt">
            <span class="home-hi">Assalamu'alaikum <span aria-hidden="true">👋</span></span>
            <h1 class="home-title">Cek halal, <em>sebelum beli</em>.</h1>
            <p class="home-sub">Pindai QR BPOM pada kemasan — nomor sertifikat halalnya muncul otomatis.</p>
        </div>
        <a class="home-act" href="{{ route('riwayat') }}" aria-label="Buka riwayat">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>
            <span>Riwayat</span>
        </a>
    </div>

    <a class="scan-hero" href="{{ route('scan-teks', ['mode' => 'qr', 'cam' => 1]) }}">
        <div class="sh-copy">
            <span class="sh-kicker"><i></i> Scan &amp; Cek halal</span>
            <b>Pindai QR kemasan</b>
            <p>Izin edar dicek di cekbpom, sertifikat halal dicari di portal BPJPH.</p>
            <span class="sh-cta">
                Mulai scan
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6"/></svg>
            </span>
            <small>Tanpa daftar · hasil langsung</small>
        </div>
        <div class="sh-art" aria-hidden="true">
            <span class="sh-frame"></span>
            <span class="sh-scanline"></span>
            <svg class="sh-qr" width="72" height="72" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/>
                <path d="M14 14h3v3h-3zM20 20h1M20 14h1M14 20h1"/>
            </svg>
        </div>
    </a>

    <div class="home-sec">
        <div class="sec-head">
            <h2>Layanan</h2>
            <a href="{{ route('sistem') }}">Cara kerja</a>
        </div>
        <div class="svc-grid">
            <a class="svc" href="{{ route('scan-teks', ['mode' => 'qr', 'cam' => 1]) }}">
                <span class="svc-ic ic-teal" aria-hidden="true">
                    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><path d="M14 14h3v3h-3zM20 20h1M20 14h1M14 20h1"/></svg>
                </span>
                <span>Scan QR</span>
            </a>
            <a class="svc" href="{{ route('scan-teks') }}">
                <span class="svc-ic ic-blue" aria-hidden="true">
                    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
                </span>
                <span>Cek ID halal</span>
            </a>
            <a class="svc" href="{{ route('analisis') }}">
                <span class="svc-ic ic-amber" aria-hidden="true">
                    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h2L9 5h6l1.5 2h2A1.5 1.5 0 0 1 20 8.5v9A1.5 1.5 0 0 1 18.5 19h-13A1.5 1.5 0 0 1 4 17.5Z"/><circle cx="12" cy="13" r="3.4"/></svg>
                </span>
                <span>Analisis foto</span>
            </a>
            <a class="svc" href="{{ route('riwayat') }}">
                <span class="svc-ic ic-violet" aria-hidden="true">
                    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>
                </span>
                <span>Riwayat</span>
            </a>
            <a class="svc" href="{{ route('sistem') }}">
                <span class="svc-ic ic-rose" aria-hidden="true">
                    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="6" rx="1.5"/><rect x="14" y="3" width="7" height="6" rx="1.5"/><rect x="8.5" y="15" width="7" height="6" rx="1.5"/><path d="M6.5 9v3h11V9M12 12v3"/></svg>
                </span>
                <span>Arsitektur</span>
            </a>
            <a class="svc" href="{{ route('proyek') }}">
                <span class="svc-ic ic-slate" aria-hidden="true">
                    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>
                </span>
                <span>Jadwal</span>
            </a>
        </div>
    </div>

    <div class="promo">
        <span class="promo-ic" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v2M12 19v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M3 12h2M19 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4"/><circle cx="12" cy="12" r="4"/></svg>
        </span>
        <div>
            <b>QR dengan data tambahan tetap terbaca</b>
            <p>Kode seperti <code>(90)MD219331003145(91)221211</code> kini dikenali: nomor BPOM diambil, data lain diabaikan.</p>
        </div>
    </div>

    <div class="feed-wrap">
        <div class="sec-head">
            <h2>Aktivitas terakhir</h2>
            <a href="{{ route('riwayat') }}">Lihat semua</a>
        </div>
        @if ($verifikasi->isNotEmpty())
            <div class="feed">
                @foreach ($verifikasi as $v)
                    <div class="feed-item">
                        <span class="feed-ic {{ $v->status_cls }}" aria-hidden="true">
                            @if ($v->status_cls === 'ok')
                                <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m5 13 4 4L19 7"/></svg>
                            @elseif ($v->status_cls === 'bad')
                                <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M6 6l12 12M18 6 6 18"/></svg>
                            @else
                                <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 8v4M12 16h.01"/><circle cx="12" cy="12" r="9"/></svg>
                            @endif
                        </span>
                        <div class="feed-txt">
                            <b>{{ $v->query_summary }}</b>
                            <small>{{ $v->sumber }} · {{ $v->created_at?->diffForHumans() }}</small>
                        </div>
                        <span class="pill {{ $v->status_cls }}">{{ $v->status_label }}</span>
                    </div>
                @endforeach
            </div>
        @else
            <div class="feed-empty">
                <span class="feed-empty-ic" aria-hidden="true">
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><path d="M14 14h3v3h-3z"/></svg>
                </span>
                <div>
                    <b>Belum ada pemeriksaan</b>
                    <p>Tekan <b>Scan</b>, arahkan kamera ke QR BPOM, dan ID halalnya akan muncul di sini.</p>
                </div>
            </div>
        @endif
    </div>

    <div class="home-sec">
        <div class="sec-head">
            <h2>Statistik pemindaian</h2>
            @if ($stat['simulasi'] > 0)
                <span class="tag">{{ $stat['simulasi'] }} simulasi</span>
            @elseif ($stat['total'] > 0 && $stat['contoh'] === $stat['total'])
                <span class="tag">Data contoh</span>
            @endif
        </div>

        <div class="strip">
            <div>
                <span class="stat-ic" aria-hidden="true">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
                </span>
                <div class="k">Total pemindaian</div>
                <div class="v">{{ $stat['total'] }}</div>
                <div class="n">{{ $stat['objects'] }} objek terdeteksi</div>
            </div>
            <div>
                <span class="stat-ic bad" aria-hidden="true">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg>
                </span>
                <div class="k">Objek haram</div>
                <div class="v bad">{{ $stat['objek_haram'] }}<small>{{ $stat['haram'] }} foto</small></div>
                <div class="n">{{ $stat['haram_pct'] }}% pemindaian memuat objek haram</div>
            </div>
            <div>
                <span class="stat-ic warn" aria-hidden="true">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 8v4M12 16h.01"/></svg>
                </span>
                <div class="k">Perlu verifikasi</div>
                <div class="v warn">{{ $stat['objek_syubhat'] }}<small>{{ $stat['syubhat'] }} foto</small></div>
                <div class="n">{{ $stat['syubhat_pct'] }}% pemindaian berstatus syubhat</div>
            </div>
            <div>
                <span class="stat-ic" aria-hidden="true">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>
                </span>
                <div class="k">Rata-rata inferensi</div>
                <div class="v {{ $stat['avg_ms'] < config('foodai.target_ms') ? 'ok' : 'warn' }}">{{ number_format($stat['avg_ms'] / 1000, 2, ',', '.') }}<small>detik</small></div>
                <div class="n">{{ $stat['lewat'] }} pemindaian melewati target 2 detik</div>
            </div>
        </div>
    </div>

    <div class="grid2">
        <div class="card">
            <div class="card-head">
                <div><h2>Pemindaian terakhir</h2><p class="sub">5 unggahan foto terbaru</p></div>
                <a class="card-more" href="{{ route('riwayat') }}">Lihat semua →</a>
            </div>
            <div class="rows">
                @forelse ($terbaru as $s)
                    <div class="row">
                        <div class="t">{{ $s->ringkasan_kelas }}@if ($s->simulasi)<span class="ex sim">simulasi</span>@elseif ($s->contoh)<span class="ex">contoh</span>@endif</div>
                        <span class="pill {{ $s->status_cls }}">{{ $s->status_label }}</span>
                        <div class="m"><span class="mono">{{ $s->kode }}</span> · {{ $s->berkas }} · {{ $s->total_objects }} objek · {{ (int) round($s->conf * 100) }}%</div>
                    </div>
                @empty
                    <p class="sub">Belum ada pemindaian foto. Mulai dari menu Scan &amp; Cek untuk mencari teks produk atau kode QR/barcode.</p>
                @endforelse
            </div>
        </div>

        <div class="card">
            <div class="card-head"><div><h2>Objek yang terdeteksi</h2><p class="sub">Jumlah instance per kelas</p></div></div>
            <div class="bars">
                @foreach (\App\Models\Scan::KELAS as $kode => $info)
                    <div class="bar">
                        <div class="l">{{ $info['nama'] }}<i>{{ $info['status'] === 'HALAL' ? 'kelas halal' : ($info['status'] === 'HARAM' ? 'kelas haram' : 'perlu verifikasi') }}</i></div>
                        <div class="tr"><div class="fl {{ strtolower($info['status']) }}" style="width: {{ $sebaran[$kode] / $maks * 100 }}%"></div></div>
                        <div class="c">{{ $sebaran[$kode] }}</div>
                    </div>
                @endforeach
            </div>
        </div>
    </div>

    <div class="card">
        <div class="card-head"><div><h2>Waktu inferensi per pemindaian</h2><p class="sub">Target pengujian performa: di bawah 2 detik per gambar</p></div></div>
        <div id="chart-infer"></div>
        <div class="legend"><span><i></i>Waktu inferensi</span><span><i class="t"></i>Batas target 2 detik</span></div>
    </div>

    <div class="note">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 2.5 20h19L12 3Z"/><path d="M12 10v4M12 17.5v.01"/></svg>
        <div>
            <h3>Alat saring visual tingkat pertama</h3>
            <p>AI hanya membaca apa yang terlihat di foto. Bahan yang sudah menyatu dalam makanan, seperti rhum cair atau lemak babi (lard) di dalam adonan kue, tidak bisa dikenali. Hasil di sini bukan pengganti uji laboratorium maupun sertifikasi resmi BPJPH/LPPOM MUI.</p>
        </div>
    </div>
</section>
@endsection

@push('scripts')
<script>
    window.FOODAI = {
        series: @json($seri),
        targetMs: {{ (int) config('foodai.target_ms') }}
    };
</script>
<script src="{{ asset('js/foodai.js') }}"></script>
@endpush
