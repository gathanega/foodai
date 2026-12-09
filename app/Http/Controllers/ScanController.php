<?php

namespace App\Http\Controllers;

use App\Models\Scan;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;
use Illuminate\Validation\Rule;

class ScanController extends Controller
{
    public function store(Request $request): JsonResponse
    {
        $maxKb = (int) config('foodai.max_upload_kb', 10240);

        $request->validate([
            'foto'               => ['required', 'image', 'mimes:jpg,jpeg,png,webp', 'max:' . $maxKb],
            'referensi'          => ['nullable', 'image', 'mimes:jpg,jpeg,png,webp', 'max:' . $maxKb],
            'reference_type'     => ['nullable', Rule::in(['aruco', 'credit_card', 'coin', 'custom', 'none'])],
            'reference_width_cm' => ['nullable', 'numeric', 'min:0.1', 'max:500'],
            'reference_height_cm'=> ['nullable', 'numeric', 'min:0.1', 'max:500'],
            'reference_box'      => ['nullable', 'string', 'max:255'],
            'pixel_per_metric'   => ['nullable', 'numeric', 'min:0.1', 'max:10000'],
            'aruco_marker_cm'    => ['nullable', 'numeric', 'min:0.1', 'max:100'],
            'frame_width_cm'     => ['nullable', 'numeric', 'min:1', 'max:1000'],
            'barcode'            => ['nullable', 'string', 'max:64'],
            'ingredients'        => ['nullable', 'string', 'max:2000'],
            'frame_id'           => ['nullable', 'string', 'max:32'],
        ], [
            'foto.required' => 'Pilih foto terlebih dahulu.',
            'foto.image'    => 'Berkas harus berupa gambar.',
            'foto.mimes'    => 'Format harus JPG, PNG, atau WebP.',
            'foto.max'      => 'Ukuran foto melebihi batas unggah.',
            'referensi.image' => 'Foto acuan harus berupa gambar.',
        ]);

        $referenceBox = $this->normalizeReferenceBox($request->input('reference_box'));
        if ($request->filled('reference_box') && $referenceBox === null) {
            return response()->json([
                'message' => 'Kotak acuan tidak valid. Kirim JSON {"x":..,"y":..,"w":..,"h":..}.',
            ], 422);
        }

        /** @var UploadedFile $foto */
        $foto = $request->file('foto');
        $url = config('foodai.fastapi_url');

        if ($url) {
            $hasil = $this->panggilFastApi(rtrim($url, '/') . '/predict', $foto, $request, $referenceBox);
            if ($hasil instanceof JsonResponse) {
                return $hasil;
            }
            $data = $hasil;
        } else {
            $data = $this->simulasi($foto, $request);
        }

        $items = $data['detected_items'] ?? [];
        if ($items === []) {
            return response()->json(['message' => 'Tidak ada objek makanan yang dikenali pada foto ini.'], 422);
        }

        $dominant = collect($items)->sortByDesc('confidence_score')->first();
        $image = $data['image'] ?? ['width' => 1, 'height' => 1];

        $scan = Scan::create([
            'berkas'        => $foto->getClientOriginalName(),
            'frame_id'      => $data['frame_id'] ?? null,
            'kelas'         => $dominant['class_name'],
            'conf'          => (float) $dominant['confidence_score'],
            'ms'            => (int) ($data['processing_ms'] ?? 0),
            'box'           => $this->boxPercent($dominant['bounding_box'] ?? null, $image),
            'total_objects' => count($items),
            'items'         => $items,
            'summary'       => $data['summary'] ?? null,
            'calibration'   => $data['calibration'] ?? null,
            'engine'        => $data['engine'] ?? null,
            'simulasi'      => (bool) ($data['engine']['demo'] ?? false),
            'contoh'        => false,
        ]);

        return response()->json(array_merge($data, [
            'kode'         => $scan->kode,
            'kelas'        => $scan->kelas,
            'nama_kelas'   => $scan->nama_kelas,
            'conf'         => $scan->conf,
            'ms'           => $scan->ms,
            'box'          => $scan->box,
            'status'       => $scan->status,
            'status_label' => $scan->status_label,
            'status_cls'   => $scan->status_cls,
            'lewat_target' => $scan->lewat_target,
            'ambang'       => config('foodai.ambang'),
            'simulasi'     => $scan->simulasi,
        ]));
    }

    /**
     * Mengirim foto ke layanan AI Python (FastAPI) dan membaca hasilnya.
     * Kontrak: POST /predict (multipart) membalas JSON multi-objek dengan
     * detected_items, summary, calibration, image, engine, processing_ms.
     */
    private function panggilFastApi(
        string $endpoint,
        UploadedFile $foto,
        Request $request,
        ?array $referenceBox
    ): array|JsonResponse {
        $mulai = microtime(true);

        try {
            $http = Http::timeout(60)
                ->acceptJson()
                ->attach('file', file_get_contents($foto->getRealPath()), $foto->getClientOriginalName());

            if ($request->hasFile('referensi')) {
                /** @var UploadedFile $referensi */
                $referensi = $request->file('referensi');
                $http->attach(
                    'reference_file',
                    file_get_contents($referensi->getRealPath()),
                    $referensi->getClientOriginalName()
                );
            }

            $payload = array_filter([
                'reference_type'      => $request->input('reference_type', 'aruco'),
                'reference_width_cm'  => $request->input('reference_width_cm', config('foodai.reference.width_cm')),
                'reference_height_cm' => $request->input('reference_height_cm', config('foodai.reference.height_cm')),
                'pixel_per_metric'    => $request->input('pixel_per_metric'),
                'aruco_marker_cm'     => $request->input('aruco_marker_cm', config('foodai.reference.aruco_marker_cm')),
                'frame_width_cm'      => $request->input('frame_width_cm', config('foodai.reference.frame_width_cm')),
                'barcode'             => $request->input('barcode'),
                'ingredients'         => $request->input('ingredients'),
                'frame_id'            => $request->input('frame_id'),
            ], fn ($value) => $value !== null && $value !== '');

            $payload['reference_box_unit'] = 'percent';
            $payload['render'] = 'true';
            if ($referenceBox !== null) {
                $payload['reference_box'] = json_encode($referenceBox);
            }

            $res = $http->post($endpoint, $payload);
        } catch (ConnectionException $e) {
            return response()->json([
                'message' => 'Layanan AI tidak dapat dihubungi. Coba lagi sebentar lagi.',
            ], 503);
        }

        if ($res->status() === 413) {
            return response()->json(['message' => 'Berkas terlalu besar untuk layanan AI.'], 413);
        }

        if ($res->status() === 422) {
            $detail = $res->json('detail');
            $message = is_array($detail)
                ? ($detail['message'] ?? 'Permintaan tidak dapat diproses oleh layanan AI.')
                : ($detail ?: 'Permintaan tidak dapat diproses oleh layanan AI.');

            return response()->json(['message' => $message], 422);
        }

        if ($res->failed()) {
            return response()->json([
                'message' => 'Layanan AI membalas dengan status ' . $res->status() . '.',
            ], 502);
        }

        $data = $res->json();
        if (! is_array($data) || ! isset($data['detected_items']) || ! is_array($data['detected_items'])) {
            return response()->json([
                'message' => 'Layanan AI membalas dengan format yang tidak dikenali.',
            ], 502);
        }

        $data['processing_ms'] = $data['processing_ms']
            ?? (int) round((microtime(true) - $mulai) * 1000);

        return $data;
    }

    /**
     * Mode simulasi: hasil deterministik dari nama/ukuran berkas, bukan isi gambar.
     * Dipakai hanya saat FASTAPI_URL kosong agar antarmuka tetap dapat diuji.
     */
    private function simulasi(UploadedFile $foto, Request $request): array
    {
        $size = @getimagesize($foto->getRealPath()) ?: [1280, 720];
        $width = max(64, (int) $size[0]);
        $height = max(64, (int) $size[1]);

        $h = crc32($foto->getClientOriginalName() . ':' . $foto->getSize());
        $calibration = $this->kalibrasiSimulasi($request, $width, $height);
        $ppcm = $calibration['pixel_per_metric'];

        $classes = array_keys(Scan::KELAS);
        $count = 1 + ($h % 2);
        $items = [];

        for ($i = 0; $i < $count; $i++) {
            $class = $classes[($h >> (4 + $i * 3)) % count($classes)];
            $conf = 0.55 + ((($h >> (3 + $i * 4)) % 40) / 100);
            $wPx = (int) round($width * (0.22 + ((($h >> (6 + $i * 2)) % 18) / 100)));
            $hPx = (int) round($height * (0.18 + ((($h >> (9 + $i * 2)) % 20) / 100)));
            $xMin = (int) min($width - $wPx, round($width * (0.06 + $i * 0.45)));
            $yMin = (int) min($height - $hPx, round($height * (0.18 + (($i * 13 + $h) % 20) / 100)));
            $xMax = $xMin + $wPx;
            $yMax = $yMin + $hPx;

            [$status, $reason, $source] = $this->statusSimulasi($class, $conf, $request);

            $areaPx = $wPx * $hPx * 0.78;
            $areaCm2 = $areaPx / ($ppcm ** 2);
            $widthCm = $wPx / $ppcm;
            $heightCm = $hPx / $ppcm;

            $items[] = [
                'object_id'        => $i + 1,
                'class_name'       => $class,
                'display_name'     => Scan::KELAS[$class]['nama'],
                'confidence_score' => round($conf, 4),
                'halal_status'     => $status,
                'halal_reason'     => $reason,
                'halal_source'     => $source,
                'matched_keywords' => [],
                'barcode'          => $request->input('barcode'),
                'certificate'      => null,
                'measurements'     => [
                    'width_cm'             => round($widthCm, 2),
                    'height_cm'            => round($heightCm, 2),
                    'area_cm2'             => round($areaCm2, 2),
                    'bounding_area_cm2'    => round(($wPx * $hPx) / ($ppcm ** 2), 2),
                    'estimated_volume_cm3' => round($areaCm2 * $heightCm, 2),
                    'bbox_width_px'        => $wPx,
                    'bbox_height_px'       => $hPx,
                    'mask_area_px'         => (int) round($areaPx),
                ],
                'bounding_box'     => [
                    'x_min' => $xMin,
                    'y_min' => $yMin,
                    'x_max' => $xMax,
                    'y_max' => $yMax,
                ],
                'mask_polygon'     => [],
            ];
        }

        $halal = count(array_filter($items, fn ($item) => $item['halal_status'] === 'HALAL'));
        $haram = count(array_filter($items, fn ($item) => $item['halal_status'] === 'HARAM'));
        $syubhat = count(array_filter($items, fn ($item) => $item['halal_status'] === 'SYUBHAT'));
        $classCounts = [];
        foreach ($items as $item) {
            $classCounts[$item['class_name']] = ($classCounts[$item['class_name']] ?? 0) + 1;
        }

        $flag = $haram > 0 ? 'HARAM_DETECTED' : ($syubhat > 0 ? 'NEEDS_VERIFICATION' : 'HALAL_ONLY');

        return [
            'frame_id'               => $request->input('frame_id')
                ?: 'FRAME_' . str_pad((string) ($h % 100000), 5, '0', STR_PAD_LEFT),
            'timestamp'              => now()->utc()->format('Y-m-d\TH:i:s\Z'),
            'total_objects_detected' => count($items),
            'detected_items'         => $items,
            'summary'                => [
                'halal_count'          => $halal,
                'haram_count'          => $haram,
                'syubhat_count'        => $syubhat,
                'total_item_count'     => count($items),
                'overall_safety_flag'  => $flag,
                'class_counts'         => $classCounts,
            ],
            'calibration'            => $calibration,
            'image'                  => ['width' => $width, 'height' => $height],
            'engine'                 => [
                'name'                => 'simulation',
                'demo'                => true,
                'model_variant'       => config('foodai.model_variant'),
                'model_path'          => null,
                'confidence_threshold'=> (float) config('foodai.confidence_threshold'),
                'iou_threshold'       => (float) config('foodai.iou_threshold'),
                'classes'             => array_keys(Scan::KELAS),
                'scenario'            => 'simulation',
            ],
            'processing_ms'          => 800 + (($h >> 6) % 900),
            'overlay_png_base64'     => null,
            'warning'                => 'Mode simulasi: kelas dan ukuran dihitung dari nama/ukuran berkas, bukan isi gambar.',
        ];
    }

    /**
     * Hitung kalibrasi pada mode simulasi dari parameter permintaan.
     * Tidak mengklaim mendeteksi ArUco karena tidak ada pemrosesan gambar nyata.
     */
    private function kalibrasiSimulasi(Request $request, int $width, int $height): array
    {
        $frameWidthCm = (float) $request->input('frame_width_cm', config('foodai.reference.frame_width_cm'));
        $ppcm = $width / max(0.1, $frameWidthCm);
        $method = 'assumed_frame';
        $calibrated = false;
        $reference = [
            'type'            => 'frame',
            'frame_width_cm'  => $frameWidthCm,
            'frame_width_px'  => $width,
        ];
        $notes = [
            'Mode simulasi tidak menganalisis penanda ArUco. Ukuran memakai asumsi lebar bingkai.',
        ];

        if ($request->filled('pixel_per_metric')) {
            $ppcm = (float) $request->input('pixel_per_metric');
            $method = 'manual_pixel_per_metric';
            $calibrated = true;
            $reference = ['type' => 'manual', 'pixel_per_metric' => $ppcm, 'source' => 'request'];
            $notes = ['Skala diberikan langsung oleh pengguna.'];
        } elseif ($request->filled('reference_box')) {
            $box = $this->normalizeReferenceBox($request->input('reference_box'));
            if ($box !== null && $box['w'] > 0) {
                $widthRefCm = (float) $request->input('reference_width_cm', config('foodai.reference.width_cm'));
                $heightRefCm = (float) $request->input('reference_height_cm', config('foodai.reference.height_cm'));
                $boxWidthPx = $width * ($box['w'] / 100);
                $boxHeightPx = $height * ($box['h'] / 100);
                $type = (string) $request->input('reference_type', 'custom');

                if ($type === 'coin') {
                    $ppcm = max($boxWidthPx, $boxHeightPx) / max(0.1, $widthRefCm);
                } elseif ($type === 'credit_card' && $boxHeightPx > $boxWidthPx) {
                    $ppcm = $boxHeightPx / max(0.1, $widthRefCm);
                } else {
                    $ppcm = $boxWidthPx / max(0.1, $widthRefCm);
                }

                $method = 'reference_box';
                $calibrated = true;
                $reference = [
                    'type'            => $type === 'credit_card' ? 'credit_card' : ($type === 'coin' ? 'coin' : 'reference_box'),
                    'box_px'          => [
                        round($width * $box['x'] / 100, 2),
                        round($height * $box['y'] / 100, 2),
                        round($boxWidthPx, 2),
                        round($boxHeightPx, 2),
                    ],
                    'known_width_cm'  => $widthRefCm,
                    'known_height_cm' => $heightRefCm,
                ];
                $notes = ['Kotak acuan manual dipakai untuk menghitung skala.'];
            }
        }

        return [
            'calibrated'         => $calibrated,
            'method'             => $method,
            'pixel_per_metric'   => round($ppcm, 4),
            'reference'          => $reference,
            'notes'              => $notes,
        ];
    }

    private function statusSimulasi(string $class, float $conf, Request $request): array
    {
        $base = Scan::KELAS[$class]['status'] ?? 'SYUBHAT';
        $reason = 'Status berasal dari kelas objek pada mode simulasi.';
        $source = 'simulation';

        $kemasan = in_array($class, ['makanan_kemasan', 'sosis_sapi', 'sosis_babi'], true);
        if ($kemasan) {
            $barcode = preg_replace('/[^0-9A-Za-z]/', '', (string) $request->input('barcode'));
            $known = [
                '8990000000001' => 'HALAL',
                '8990000000002' => 'HARAM',
                '8990000000003' => 'SYUBHAT',
            ];
            if ($barcode && isset($known[$barcode])) {
                if ($base === 'HARAM' && $known[$barcode] === 'HALAL') {
                    $reason = 'Barcode halal tidak menimpa hasil deteksi visual kelas haram.';
                } else {
                    $base = $known[$barcode];
                    $reason = 'Barcode ' . $barcode . ' ditemukan pada basis data contoh.';
                    $source = 'barcode_registry';
                }
            } elseif ($class === 'makanan_kemasan') {
                $base = 'SYUBHAT';
                $reason = 'Produk kemasan belum memiliki sertifikat yang terverifikasi.';
                $source = 'class_registry';
            }

            $bahan = strtolower((string) $request->input('ingredients'));
            if ($bahan !== '') {
                if (preg_match('/\b(babi|pork|lard|khamr|alkohol|alcohol|wine|rhum|rum|mirin|sake|bir|beer|vodka|whisky|wiski|brandy|brendi|soju|bacon|ham)\b/', $bahan)) {
                    $base = 'HARAM';
                    $reason = 'Label bahan memuat kata kunci haram.';
                    $source = 'ingredient_label';
                } elseif ($base === 'HALAL' && preg_match('/\b(gelatin|emulsifier|enzim|perisa|lemak hewani)\b/', $bahan)) {
                    $base = 'SYUBHAT';
                    $reason = 'Label bahan memuat istilah yang perlu ditelusuri.';
                    $source = 'ingredient_label';
                }
            }
        }

        if ($base === 'HALAL' && $conf < (float) config('foodai.ambang')) {
            $base = 'SYUBHAT';
            $reason = 'Keyakinan deteksi di bawah ambang; perlu verifikasi manual.';
        }

        return [$base, $reason, $source];
    }

    private function normalizeReferenceBox(mixed $raw): ?array
    {
        if ($raw === null || $raw === '') {
            return null;
        }

        if (is_string($raw)) {
            $decoded = json_decode($raw, true);
            if (! is_array($decoded)) {
                $parts = array_map('trim', explode(',', $raw));
                if (count($parts) !== 4 || ! is_numeric($parts[0])) {
                    return null;
                }
                $decoded = ['x' => $parts[0], 'y' => $parts[1], 'w' => $parts[2], 'h' => $parts[3]];
            }
            $raw = $decoded;
        }

        if (! is_array($raw) || ! isset($raw['x'], $raw['y'], $raw['w'], $raw['h'])) {
            return null;
        }

        $box = [
            'x' => (float) $raw['x'],
            'y' => (float) $raw['y'],
            'w' => (float) $raw['w'],
            'h' => (float) $raw['h'],
        ];

        if ($box['w'] <= 0 || $box['h'] <= 0) {
            return null;
        }

        return $box;
    }

    private function boxPercent(?array $box, array $image): ?array
    {
        if ($box === null) {
            return null;
        }

        $width = max(1, (int) ($image['width'] ?? 1));
        $height = max(1, (int) ($image['height'] ?? 1));

        return [
            'x' => round(($box['x_min'] ?? 0) / $width * 100, 2),
            'y' => round(($box['y_min'] ?? 0) / $height * 100, 2),
            'w' => round((($box['x_max'] ?? 0) - ($box['x_min'] ?? 0)) / $width * 100, 2),
            'h' => round((($box['y_max'] ?? 0) - ($box['y_min'] ?? 0)) / $height * 100, 2),
        ];
    }
}
