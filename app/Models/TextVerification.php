<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

/**
 * Hasil verifikasi teks (nama produk, barcode, sertifikat, bahan) ke
 * database Kemenag/BPJPH melalui layanan FastAPI.
 *
 * Catatan: `verified` hanya bernilai true bila catatan Kemenag resmi
 * ditemukan dan sertifikatnya masih berlaku. Hasil dari registry lokal
 * atau snapshot contoh tidak pernah dianggap verifikasi resmi.
 */
class TextVerification extends Model
{
    public const STATUS = [
        'HALAL'   => ['label' => 'Halal terverifikasi', 'cls' => 'ok'],
        'HARAM'   => ['label' => 'Haram', 'cls' => 'bad'],
        'SYUBHAT' => ['label' => 'Perlu verifikasi', 'cls' => 'warn'],
    ];

    public const SOURCE_LABELS = [
        'kemenag_api'       => 'API Kemenag',
        'kemenag_snapshot'  => 'Snapshot Kemenag',
        'bpjph_live'        => 'Portal BPJPH',
        'bpom_live'         => 'Portal BPOM',
        'local_registry'    => 'Registry lokal',
        'ingredient_rules'  => 'Aturan bahan',
        'not_found'         => 'Tidak ditemukan',
    ];

    protected $fillable = [
        'product_name', 'barcode', 'certificate_number', 'bpom_number', 'company', 'ingredients',
        'status', 'status_label', 'verified', 'official', 'source', 'source_label',
        'reason', 'matched_keywords', 'sources', 'kemenag', 'warnings', 'payload', 'demo',
    ];

    protected $casts = [
        'verified'         => 'boolean',
        'official'         => 'boolean',
        'demo'             => 'boolean',
        'matched_keywords' => 'array',
        'sources'          => 'array',
        'kemenag'          => 'array',
        'warnings'         => 'array',
        'payload'          => 'array',
    ];

    public function getKodeAttribute(): string
    {
        return 'TX-' . str_pad((string) $this->id, 4, '0', STR_PAD_LEFT);
    }

    public function getStatusClsAttribute(): string
    {
        return self::STATUS[$this->status]['cls'] ?? 'warn';
    }

    public function getQuerySummaryAttribute(): string
    {
        foreach ([$this->product_name, $this->certificate_number, $this->bpom_number, $this->barcode, $this->company] as $value) {
            if (filled($value)) {
                return (string) $value;
            }
        }

        return $this->ingredients ? 'Teks bahan' : 'Tanpa kata kunci';
    }

    public function getSumberAttribute(): string
    {
        return $this->source_label
            ?: (self::SOURCE_LABELS[$this->source] ?? $this->source);
    }

    public function getKemenagRecordAttribute(): ?array
    {
        $record = $this->kemenag['record'] ?? null;

        return is_array($record) ? $record : null;
    }
}
