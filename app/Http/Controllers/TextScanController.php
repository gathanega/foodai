<?php

namespace App\Http\Controllers;

use App\Models\TextVerification;
use App\Services\KemenagVerifier;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;
use Illuminate\View\View;

class TextScanController extends Controller
{
    public function __construct(private readonly KemenagVerifier $verifier)
    {
    }

    public function index(): View
    {
        $status = $this->verifier->status();
        $mode = $status['mode'] ?? 'none';

        return view('scan-teks', [
            'kemenag' => $status,
            'riwayat' => TextVerification::orderByDesc('id')->take(10)->get(),
            'demo'    => $mode === 'snapshot' && ! ($status['snapshot']['official'] ?? false),
        ]);
    }

    public function store(Request $request): JsonResponse
    {
        $data = $request->validate([
            'product_name'       => ['nullable', 'string', 'max:200'],
            'barcode'            => ['nullable', 'string', 'max:64'],
            'certificate_number' => ['nullable', 'string', 'max:120'],
            'bpom_number'        => ['nullable', 'string', 'max:40'],
            'company'            => ['nullable', 'string', 'max:200'],
            'ingredients'        => ['nullable', 'string', 'max:4000'],
        ], [
            'product_name.max'       => 'Nama produk terlalu panjang.',
            'barcode.max'            => 'Barcode terlalu panjang.',
            'certificate_number.max' => 'Nomor sertifikat terlalu panjang.',
            'bpom_number.max'        => 'Nomor BPOM terlalu panjang.',
            'company.max'            => 'Nama pelaku usaha terlalu panjang.',
            'ingredients.max'        => 'Teks bahan terlalu panjang (maksimal 4000 karakter).',
        ]);

        if (filled($data['bpom_number'] ?? null)) {
            $bpom = trim((string) $data['bpom_number']);
            if (preg_match('/\(90\)\s*((?:MD|ML)\d{12,15})(?!\d)/i', $bpom, $gs1)) {
                $bpom = $gs1[1];
            }
            $bpom = preg_replace('/^\s*\(?90\)?\s*(?=(?:MD|ML)\d)/i', '', $bpom);
            $bpom = preg_replace('/^bpom/i', '', (string) $bpom);
            $data['bpom_number'] = strtoupper(preg_replace('/[^0-9A-Za-z]/', '', (string) $bpom));
        }

        $terisi = collect($data)->contains(fn ($value) => is_string($value) && trim($value) !== '');
        if (! $terisi) {
            throw ValidationException::withMessages([
                'query' => 'Isi minimal satu: nama produk, barcode, nomor sertifikat, nomor BPOM, pelaku usaha, atau daftar bahan.',
            ]);
        }

        $hasil = $this->verifier->verify(array_filter(
            $data,
            fn ($value) => is_string($value) && trim($value) !== ''
        ));

        if (! $hasil['ok']) {
            return response()->json(['message' => $hasil['message']], $hasil['status']);
        }

        $payload = $hasil['data'];
        $kemenag = is_array($payload['kemenag'] ?? null) ? $payload['kemenag'] : [];
        $status = strtoupper((string) ($payload['status'] ?? 'SYUBHAT'));
        if (! isset(TextVerification::STATUS[$status])) {
            $status = 'SYUBHAT';
        }

        $sumber = (string) ($payload['source'] ?? 'not_found');
        $demo = ! (bool) ($payload['official'] ?? false)
            || in_array($sumber, ['local_registry', 'not_found', 'ingredient_rules'], true);

        $catatan = TextVerification::create([
            'product_name'       => $payload['query']['product_name'] ?? ($data['product_name'] ?? null),
            'barcode'            => $payload['query']['barcode'] ?? ($data['barcode'] ?? null),
            'certificate_number' => $payload['query']['certificate_number'] ?? ($data['certificate_number'] ?? null),
            'bpom_number'        => $payload['query']['bpom_number'] ?? ($data['bpom_number'] ?? null),
            'company'            => $payload['query']['company'] ?? ($data['company'] ?? null),
            'ingredients'        => $payload['query']['ingredients'] ?? ($data['ingredients'] ?? null),
            'status'             => $status,
            'status_label'       => (string) ($payload['status_label'] ?? TextVerification::STATUS[$status]['label']),
            'verified'           => (bool) ($payload['verified'] ?? false),
            'official'           => (bool) ($payload['official'] ?? false),
            'source'             => $sumber,
            'source_label'       => (string) ($payload['source_label'] ?? (TextVerification::SOURCE_LABELS[$sumber] ?? $sumber)),
            'reason'             => (string) ($payload['reason'] ?? ''),
            'matched_keywords'   => is_array($payload['matched_keywords'] ?? null) ? $payload['matched_keywords'] : [],
            'sources'            => is_array($payload['sources'] ?? null) ? $payload['sources'] : [],
            'kemenag'            => $kemenag,
            'warnings'           => is_array($payload['warnings'] ?? null) ? $payload['warnings'] : [],
            'payload'            => $payload,
            'demo'               => $demo,
        ]);

        return response()->json(array_merge($payload, [
            'kode'         => $catatan->kode,
            'status_cls'   => $catatan->status_cls,
            'sumber'       => $catatan->sumber,
            'dicatat_pada' => $catatan->created_at?->toIso8601String(),
            'waktu'        => $catatan->created_at?->format('d M Y H:i'),
            'demo'         => $catatan->demo,
        ]));
    }
}
