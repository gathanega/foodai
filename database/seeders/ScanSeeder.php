<?php

namespace Database\Seeders;

use App\Models\Scan;
use Illuminate\Database\Seeder;

/**
 * Data contoh agar dashboard tidak kosong saat pertama dijalankan.
 * Baris ini bukan keluaran model nyata dan ditandai kolom "contoh".
 */
class ScanSeeder extends Seeder
{
    public function run(): void
    {
        // Idempoten: jangan gandakan data contoh setiap kontainer dijalankan ulang.
        if (Scan::query()->exists()) {
            $this->command?->info('Data contoh dilewati: tabel scans sudah berisi data.');

            return;
        }

        $ambang = (float) config('foodai.ambang');
        $lebarGambar = 1280;
        $tinggiGambar = 720;

        $alasan = [
            'daging_sapi'     => 'Daging sapi halal selama disembelih sesuai syariat dan tidak tercemar bahan haram.',
            'daging_babi'     => 'Daging babi dan turunannya haram dikonsumsi.',
            'daging_ayam'     => 'Daging ayam halal selama disembelih sesuai syariat.',
            'sosis_babi'      => 'Sosis berbahan babi atau lemak babi (lard) termasuk haram.',
            'sosis_sapi'      => 'Sosis sapi halal apabila bahan dan casing tidak mengandung turunan babi.',
            'alkohol_botol'   => 'Minuman beralkohol (khamr) haram dikonsumsi.',
            'makanan_kemasan' => 'Produk kemasan perlu diverifikasi lewat barcode atau daftar bahan.',
        ];

        $buatItems = function (array $spesifikasi, int $ppcm) use ($ambang, $alasan): array {
            $items = [];
            foreach ($spesifikasi as $index => [$kelas, $conf, $x, $y, $w, $h]) {
                $status = Scan::KELAS[$kelas]['status'];
                if ($status === 'HALAL' && $conf < $ambang) {
                    $status = 'SYUBHAT';
                }

                $areaPx = $w * $h * 0.78;
                $lebarCm = $w / $ppcm;
                $tinggiCm = $h / $ppcm;
                $areaCm2 = $areaPx / ($ppcm ** 2);

                $items[] = [
                    'object_id'        => $index + 1,
                    'class_name'       => $kelas,
                    'display_name'     => Scan::KELAS[$kelas]['nama'],
                    'confidence_score' => $conf,
                    'halal_status'     => $status,
                    'halal_reason'     => $alasan[$kelas],
                    'halal_source'     => 'class_registry',
                    'matched_keywords' => [],
                    'barcode'          => null,
                    'certificate'      => null,
                    'measurements'     => [
                        'width_cm'             => round($lebarCm, 2),
                        'height_cm'            => round($tinggiCm, 2),
                        'area_cm2'             => round($areaCm2, 2),
                        'bounding_area_cm2'    => round($w * $h / ($ppcm ** 2), 2),
                        'estimated_volume_cm3' => round($areaCm2 * $tinggiCm, 2),
                        'bbox_width_px'        => $w,
                        'bbox_height_px'       => $h,
                        'mask_area_px'         => (int) round($areaPx),
                    ],
                    'bounding_box'     => [
                        'x_min' => $x,
                        'y_min' => $y,
                        'x_max' => $x + $w,
                        'y_max' => $y + $h,
                    ],
                    'mask_polygon'     => [],
                ];
            }

            return $items;
        };

        $ringkas = function (array $items): array {
            $halal = count(array_filter($items, fn ($i) => $i['halal_status'] === 'HALAL'));
            $haram = count(array_filter($items, fn ($i) => $i['halal_status'] === 'HARAM'));
            $syubhat = count(array_filter($items, fn ($i) => $i['halal_status'] === 'SYUBHAT'));

            $classCounts = [];
            foreach ($items as $item) {
                $classCounts[$item['class_name']] = ($classCounts[$item['class_name']] ?? 0) + 1;
            }

            return [
                'halal_count'         => $halal,
                'haram_count'         => $haram,
                'syubhat_count'       => $syubhat,
                'total_item_count'    => count($items),
                'overall_safety_flag' => $haram > 0 ? 'HARAM_DETECTED' : ($syubhat > 0 ? 'NEEDS_VERIFICATION' : 'HALAL_ONLY'),
                'class_counts'        => $classCounts,
            ];
        };

        // [berkas, menit lalu, ms, ppcm, item: kelas, conf, x, y, w, h]
        $data = [
            ['sate-sapi.jpg', 2880, 1120, 34, [['daging_sapi', .94, 220, 250, 410, 300]]],
            ['ayam-geprek.jpg', 2700, 980, 31, [['daging_ayam', .91, 300, 240, 380, 320]]],
            ['bbq-pork.jpg', 2400, 1430, 33, [['daging_babi', .88, 250, 220, 420, 300]]],
            ['pecel.jpg', 1980, 760, 36, [['daging_ayam', .96, 270, 260, 390, 280]]],
            ['botol-wine.jpg', 1700, 1310, 28, [['alkohol_botol', .83, 520, 140, 140, 410]]],
            ['rawon-gelap.jpg', 1440, 1890, 30, [['daging_sapi', .48, 300, 280, 360, 250]]],
            ['soto-ayam.jpg', 1100, 1040, 32, [['daging_ayam', .93, 250, 250, 420, 300]]],
            ['babi-panggang.jpg', 900, 2140, 29, [['daging_babi', .79, 280, 240, 400, 300]]],
            ['gado-gado.jpg', 700, 820, 35, [['daging_ayam', .89, 300, 270, 360, 260]]],
            ['bakso.jpg', 480, 1250, 30, [['daging_sapi', .92, 210, 250, 360, 280], ['sosis_sapi', .87, 650, 330, 280, 140]]],
            ['mie-ayam.jpg', 300, 1570, 32, [['daging_ayam', .62, 240, 240, 380, 300], ['makanan_kemasan', .58, 700, 210, 300, 340]]],
            ['gelas-minuman.jpg', 140, 1710, 30, [['alkohol_botol', .55, 480, 140, 170, 420]]],
            ['capcay.jpg', 60, 700, 37, [['daging_ayam', .97, 280, 260, 390, 280]]],
            ['char-siu.jpg', 25, 1380, 31, [['daging_babi', .91, 200, 250, 360, 280], ['sosis_babi', .86, 620, 330, 300, 140]]],
            ['snack-kemasan.jpg', 12, 900, 33, [['makanan_kemasan', .86, 360, 110, 420, 480]]],
            ['sosis-sapi.jpg', 5, 880, 34, [['sosis_sapi', .90, 300, 300, 500, 150]]],
        ];

        foreach ($data as $index => [$berkas, $menit, $ms, $ppcm, $spesifikasi]) {
            $items = $buatItems($spesifikasi, $ppcm);
            $summary = $ringkas($items);
            $utama = collect($items)->sortByDesc('confidence_score')->first();
            $box = $utama['bounding_box'];

            $scan = new Scan([
                'berkas'        => $berkas,
                'frame_id'      => 'FRAME_' . str_pad((string) (892 + $index), 5, '0', STR_PAD_LEFT),
                'kelas'         => $utama['class_name'],
                'conf'          => $utama['confidence_score'],
                'ms'            => $ms,
                'box'           => [
                    'x' => round($box['x_min'] / $lebarGambar * 100, 2),
                    'y' => round($box['y_min'] / $tinggiGambar * 100, 2),
                    'w' => round(($box['x_max'] - $box['x_min']) / $lebarGambar * 100, 2),
                    'h' => round(($box['y_max'] - $box['y_min']) / $tinggiGambar * 100, 2),
                ],
                'total_objects' => count($items),
                'items'         => $items,
                'summary'       => $summary,
                'calibration'   => [
                    'calibrated'       => true,
                    'method'           => 'aruco',
                    'pixel_per_metric' => $ppcm,
                    'reference'        => ['type' => 'aruco', 'marker_cm' => 5.0, 'marker_id' => 0],
                    'notes'            => ['Data contoh; skala ilustratif, bukan pengukuran laboratorium.'],
                ],
                'engine'        => [
                    'name'                 => 'simulation',
                    'demo'                 => true,
                    'model_variant'        => config('foodai.model_variant'),
                    'model_path'           => null,
                    'confidence_threshold' => (float) config('foodai.confidence_threshold'),
                    'iou_threshold'        => (float) config('foodai.iou_threshold'),
                    'classes'              => array_keys(Scan::KELAS),
                ],
                'simulasi'      => true,
                'contoh'        => true,
            ]);
            $scan->created_at = now()->subMinutes($menit);
            $scan->updated_at = now()->subMinutes($menit);
            $scan->save();
        }
    }
}
