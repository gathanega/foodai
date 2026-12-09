@extends('layouts.app')
@section('title', 'Riwayat Pemindaian')

@section('content')
<section class="view">
    <div class="head">
        <div>
            <span class="eyebrow">Riwayat</span>
            <h1>Riwayat pemindaian</h1>
            <p>Setiap hasil identifikasi, jumlah objek, dan pengukuran dimensi dicatat agar bisa ditelusuri kembali.</p>
        </div>
        @if ($baris->contains(fn ($s) => $s->simulasi))
            <span class="tag">Baris bertanda "simulasi" bukan hasil AI</span>
        @elseif ($baris->contains(fn ($s) => $s->contoh))
            <span class="tag">Baris bertanda "contoh" adalah data contoh</span>
        @endif
    </div>

    <div class="card">
        <div class="card-head">
            <div class="chips" role="group" aria-label="Filter status">
                @foreach (['semua' => 'Semua', 'haram' => 'Haram', 'halal' => 'Halal', 'syubhat' => 'Syubhat'] as $kode => $label)
                    <a class="chip" href="{{ route('riwayat', $kode === 'semua' ? [] : ['status' => $kode]) }}" aria-pressed="{{ $status === $kode ? 'true' : 'false' }}">{{ $label }}</a>
                @endforeach
            </div>
            <span class="sub">{{ $baris->count() }} dari {{ $total }} catatan</span>
        </div>
        <div class="tbl tbl-stack">
            <table class="mob-stack">
                <thead>
                    <tr><th>ID</th><th>Waktu</th><th>Berkas</th><th>Objek</th><th class="num">Jumlah</th><th>Status</th><th class="num">Keyakinan</th><th>Dimensi</th><th class="num">Inferensi</th></tr>
                </thead>
                <tbody>
                    @forelse ($baris as $s)
                        @php
                            $utama = collect($s->items ?? [])->sortByDesc('confidence_score')->first();
                            $ukuran = $utama['measurements'] ?? null;
                        @endphp
                        <tr>
                            <td class="mono" data-label="ID">{{ $s->kode }}</td>
                            <td data-label="Waktu">{{ $s->created_at->translatedFormat('j M, H:i') }}</td>
                            <td data-label="Berkas">{{ $s->berkas }}@if ($s->simulasi)<span class="ex sim">simulasi</span>@elseif ($s->contoh)<span class="ex">contoh</span>@else<span class="ex" style="color:var(--brand)">baru</span>@endif</td>
                            <td data-label="Objek">{{ $s->ringkasan_kelas }}</td>
                            <td class="num" data-label="Jumlah">{{ $s->total_objects }}</td>
                            <td data-label="Status"><span class="pill {{ $s->status_cls }}">{{ $s->status_label }}</span></td>
                            <td class="num" data-label="Keyakinan">{{ (int) round($s->conf * 100) }}%</td>
                            <td class="mono" data-label="Dimensi">
                                @if ($ukuran && ($ukuran['width_cm'] ?? null) !== null)
                                    {{ number_format($ukuran['width_cm'], 1, ',', '.') }} × {{ number_format($ukuran['height_cm'], 1, ',', '.') }} cm
                                @else
                                    <span class="sub">–</span>
                                @endif
                            </td>
                            <td class="num {{ $s->lewat_target ? 'slow' : '' }}" data-label="Inferensi">{{ number_format($s->ms / 1000, 2, ',', '.') }} dtk</td>
                        </tr>
                    @empty
                        <tr><td colspan="9" class="sub">Tidak ada catatan untuk filter ini.</td></tr>
                    @endforelse
                </tbody>
            </table>
        </div>
    </div>
</section>
@endsection
