<?php

namespace App\Services;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Support\Facades\Http;

/**
 * Klien tipis ke layanan verifikasi FastAPI (`/verify-text` dan
 * `/kemenag/status`). Semua keputusan halal tetap dihitung di layanan AI;
 * Laravel hanya meneruskan masukan, menyimpan jejak, dan menampilkan hasil.
 */
class KemenagVerifier
{
    public function configured(): bool
    {
        return filled(config('foodai.fastapi_url'));
    }

    /**
     * @return array{ok: bool, data?: array, message?: string, status?: int}
     */
    public function verify(array $payload): array
    {
        if (! $this->configured()) {
            return $this->gagal(
                503,
                'Layanan verifikasi belum dikonfigurasi. Isi FASTAPI_URL agar teks dapat diperiksa ke database Kemenag.'
            );
        }

        try {
            $res = Http::timeout((int) config('foodai.verification.timeout', 15))
                ->acceptJson()
                ->post($this->baseUrl() . '/verify-text', $payload);
        } catch (ConnectionException) {
            return $this->gagal(
                503,
                'Layanan verifikasi tidak dapat dihubungi. Pastikan layanan AI berjalan, lalu coba lagi.'
            );
        }

        if ($res->status() === 422) {
            return $this->gagal(422, $this->pesanValidasi($res->json('detail')));
        }

        if ($res->failed()) {
            return $this->gagal(
                502,
                'Layanan verifikasi membalas dengan status ' . $res->status() . '.'
            );
        }

        $data = $res->json();
        if (! is_array($data) || ! isset($data['status'], $data['source'])) {
            return $this->gagal(502, 'Layanan verifikasi membalas dengan format yang tidak dikenali.');
        }

        return ['ok' => true, 'data' => $data];
    }

    /**
     * Status sumber database Kemenag. Null bila layanan tidak tersedia;
     * halaman tetap dapat ditampilkan dengan peringatan.
     */
    public function status(): ?array
    {
        if (! $this->configured()) {
            return null;
        }

        try {
            $res = Http::timeout((int) config('foodai.verification.status_timeout', 4))
                ->acceptJson()
                ->get($this->baseUrl() . '/kemenag/status');
        } catch (ConnectionException) {
            return null;
        }

        if ($res->failed()) {
            return null;
        }

        $data = $res->json();

        return is_array($data) ? $data : null;
    }

    private function baseUrl(): string
    {
        return rtrim((string) config('foodai.fastapi_url'), '/');
    }

    /**
     * @return array{ok: false, status: int, message: string}
     */
    private function gagal(int $status, string $message): array
    {
        return ['ok' => false, 'status' => $status, 'message' => $message];
    }

    private function pesanValidasi(mixed $detail): string
    {
        if (is_string($detail) && $detail !== '') {
            return $detail;
        }

        if (is_array($detail)) {
            if (isset($detail['message']) && is_string($detail['message'])) {
                return $detail['message'];
            }

            $first = $detail[0] ?? null;
            if (is_array($first) && isset($first['msg'])) {
                return (string) $first['msg'];
            }
        }

        return 'Permintaan verifikasi tidak dapat diproses oleh layanan AI.';
    }
}
