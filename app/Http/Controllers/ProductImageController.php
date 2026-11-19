<?php

namespace App\Http\Controllers;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Http;

/**
 * Mencari gambar produk dari barcode EAN/UPC melalui Open Food Facts
 * (basis data terbuka). Gambar hanya ilustrasi; status halal tetap
 * berasal dari sertifikat BPJPH.
 */
class ProductImageController extends Controller
{
    public function show(Request $request): JsonResponse
    {
        $barcode = preg_replace('/\D/', '', (string) $request->query('barcode'));

        if (strlen($barcode) < 8 || strlen($barcode) > 14) {
            return response()->json(['found' => false, 'message' => 'Gambar hanya bisa dicari dari barcode EAN/UPC.']);
        }

        $data = Cache::remember('produk-gambar:' . $barcode, now()->addDay(), function () use ($barcode) {
            try {
                $http = Http::timeout(8);
                if ($bundle = config('foodai.ca_bundle')) {
                    $http = $http->withOptions(['verify' => $bundle]);
                }
                $res = $http
                    ->acceptJson()
                    ->withHeaders(['User-Agent' => 'food.ai/1.0 (cek halal, proyek kampus)'])
                    ->get('https://world.openfoodfacts.org/api/v2/product/' . $barcode . '.json', [
                        'fields' => 'product_name,brands,image_front_url,image_front_small_url,image_url',
                    ]);
            } catch (ConnectionException) {
                return null;
            }

            if ($res->failed() || (int) $res->json('status') !== 1) {
                return ['found' => false];
            }

            $p = (array) $res->json('product');
            $image = $p['image_front_url'] ?? $p['image_url'] ?? $p['image_front_small_url'] ?? null;

            return [
                'found'   => (bool) $image,
                'barcode' => $barcode,
                'name'    => $p['product_name'] ?? null,
                'brand'   => $p['brands'] ?? null,
                'image'   => $image,
                'source'  => 'Open Food Facts',
                'url'     => 'https://world.openfoodfacts.org/product/' . $barcode,
            ];
        });

        if ($data === null) {
            Cache::forget('produk-gambar:' . $barcode);

            return response()->json(['found' => false, 'message' => 'Basis data gambar produk tidak dapat dihubungi.']);
        }

        return response()->json($data);
    }
}
