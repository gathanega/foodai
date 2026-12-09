<?php

return [
    // Alamat layanan AI (FastAPI + YOLOv8-seg). Vercel memakai service
    // binding bila tersedia dan URL publik satu domain sebagai fallback.
    'fastapi_url' => env('FOODAI_PUBLIC_URL') ?: env('FASTAPI_URL'),

    // Keyakinan minimum agar hasil dianggap meyakinkan (di bawahnya: SYUBHAT).
    'ambang' => 0.5,

    // Target pengujian performa dari proposal: inferensi di bawah 2 detik.
    'target_ms' => 2000,

    // Konfigurasi model sesuai proposal.
    'model_variant' => 'yolov8n-seg.pt',
    'confidence_threshold' => 0.5,
    'iou_threshold' => 0.45,

    // Ukuran acuan bawaan: kartu kredit (cm).
    'reference' => [
        'width_cm' => 8.56,
        'height_cm' => 5.398,
        'aruco_marker_cm' => 5.0,
        'frame_width_cm' => 40.0,
    ],

    // Batas unggah foto (KB).
    'max_upload_kb' => 10240,

    // Berkas CA (cacert.pem) bila PHP di Windows belum punya curl.cainfo,
    // dipakai untuk mengambil gambar produk dari Open Food Facts.
    'ca_bundle' => env('FOODAI_CA_BUNDLE'),

    // Verifikasi teks ke database Kemenag/BPJPH melalui FastAPI.
    // Sumber data (snapshot resmi atau API berizin) diatur pada layanan Python.
    'verification' => [
        'timeout'        => (int) env('FOODAI_VERIFY_TIMEOUT', 45),
        'status_timeout' => (int) env('FOODAI_VERIFY_STATUS_TIMEOUT', 4),
    ],
];
