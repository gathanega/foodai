<!doctype html>
<html lang="id">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <meta name="theme-color" content="#ffffff">
    <title>@yield('title') · food.ai</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap">
    <link rel="stylesheet" href="{{ asset('css/foodai.css') }}">
    <link rel="stylesheet" href="{{ asset('css/foodai-app.css') }}">
    <link rel="stylesheet" href="{{ asset('css/foodai-motion.css') }}">
    <script src="{{ asset('js/foodai-motion.js') }}" defer></script>
</head>
<body>
@include('partials.splash')

<div class="app">
    <header class="topbar">
        <div class="topbar-in">
            <a class="brand" href="{{ route('ringkasan') }}" aria-label="food.ai — beranda">
                <span class="brand-mark" aria-hidden="true">
                    <svg width="24" height="24" viewBox="0 0 40 40" fill="none">
                        <path d="M4 13V8a4 4 0 0 1 4-4h5M27 4h5a4 4 0 0 1 4 4v5M36 27v5a4 4 0 0 1-4 4h-5M13 36H8a4 4 0 0 1-4-4v-5" stroke="currentColor" stroke-width="3.4" stroke-linecap="round"/>
                        <path d="M11 22h18a9 9 0 0 1-18 0Z" fill="currentColor"/>
                    </svg>
                </span>
                <span class="brand-txt"><b>food<span>.ai</span></b><small>Cek halal dari QR kemasan</small></span>
            </a>

            <span class="topbar-chip" title="Sumber data resmi"><i></i> BPJPH &amp; BPOM</span>

            <nav class="nav" aria-label="Menu utama">
                @php
                    $menu = [
                        'ringkasan' => ['Ringkasan', '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>', 'Beranda'],
                        'riwayat'   => ['Riwayat', '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', 'Riwayat'],
                        'scan-teks' => ['Scan &amp; Cek', '<path d="M4 8V6a2 2 0 0 1 2-2h2M16 4h2a2 2 0 0 1 2 2v2M20 16v2a2 2 0 0 1-2 2h-2M8 20H6a2 2 0 0 1-2-2v-2"/><path d="M4 12h16"/>', 'Scan'],
                        'sistem'    => ['Arsitektur', '<rect x="3" y="3" width="7" height="6" rx="1.5"/><rect x="14" y="3" width="7" height="6" rx="1.5"/><rect x="8.5" y="15" width="7" height="6" rx="1.5"/><path d="M6.5 9v3h11V9M12 12v3"/>', 'Sistem'],
                        'proyek'    => ['Proposal &amp; Jadwal', '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>', 'Jadwal'],
                    ];
                @endphp
                @foreach ($menu as $rute => [$label, $ikon, $pendek])
                    <a href="{{ $rute === 'scan-teks' ? route($rute, ['mode' => 'qr', 'cam' => 1]) : route($rute) }}"
                       class="nav-item {{ $rute === 'scan-teks' ? 'nav-scan' : '' }}"
                       @if (request()->routeIs($rute)) aria-current="page" @endif>
                        <span class="nav-ico" aria-hidden="true">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{!! $ikon !!}</svg>
                        </span>
                        <span class="nav-full">{!! $label !!}</span>
                        <span class="nav-short">{{ $pendek }}</span>
                    </a>
                @endforeach
            </nav>
        </div>
        <span class="topbar-progress" id="topbar-progress" aria-hidden="true"></span>
    </header>

    <main class="main">
        @yield('content')
    </main>

    <footer class="site-footer">
        <div class="footer-in">
            <span><b>food.ai</b> · Cek kehalalan dari QR kemasan dan nomor produk.</span>
            <span>Sumber data: portal BPJPH &amp; BPOM · <a href="{{ route('scan-teks') }}">Mulai scan</a></span>
        </div>
    </footer>
</div>

<script>
(function () {
    var el = document.getElementById('splash');
    if (!el) { return; }
    document.documentElement.classList.add('splash-lock');
    var fill = document.getElementById('splash-fill');
    var step = document.getElementById('splash-step');
    var pct = document.getElementById('splash-pct');
    var finished = false;
    var progress = 0;
    var labels = [
        [26, 'Menyiapkan pemindai'],
        [58, 'Memuat sumber data'],
        [82, 'Menyiapkan food.ai'],
        [100, 'Siap digunakan']
    ];

    function paint(value, text) {
        progress = Math.max(progress, value);
        if (fill) { fill.style.width = progress + '%'; }
        if (pct) { pct.textContent = progress + '%'; }
        if (step && text) { step.textContent = text; }
    }

    function advance(index) {
        if (!labels[index] || finished) { return; }
        paint(labels[index][0], labels[index][1]);
        if (index < labels.length - 1) { setTimeout(function () { advance(index + 1); }, 260); }
    }

    function done() {
        if (finished) { return; }
        finished = true;
        paint(100, 'Siap digunakan');
        setTimeout(function () {
            el.classList.add('is-done');
            document.documentElement.classList.remove('splash-lock');
            setTimeout(function () { el.remove(); }, 460);
        }, 220);
    }

    advance(0);
    if (document.readyState === 'complete') { done(); }
    else { window.addEventListener('load', done, { once: true }); }
    setTimeout(done, 3500);
})();
</script>
@stack('scripts')
</body>
</html>
