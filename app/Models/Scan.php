<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Scan extends Model
{
    /** Kelas yang dikenali model. Kunci harus sama dengan nama kelas pada dataset YOLOv8-seg. */
    public const KELAS = [
        'daging_sapi'      => ['nama' => 'Daging sapi', 'status' => 'HALAL', 'cls' => 'ok'],
        'daging_babi'      => ['nama' => 'Daging babi', 'status' => 'HARAM', 'cls' => 'bad'],
        'daging_ayam'      => ['nama' => 'Daging ayam', 'status' => 'HALAL', 'cls' => 'ok'],
        'sosis_babi'       => ['nama' => 'Sosis babi', 'status' => 'HARAM', 'cls' => 'bad'],
        'sosis_sapi'       => ['nama' => 'Sosis sapi', 'status' => 'HALAL', 'cls' => 'ok'],
        'alkohol_botol'    => ['nama' => 'Botol minuman beralkohol', 'status' => 'HARAM', 'cls' => 'bad'],
        'makanan_kemasan'  => ['nama' => 'Makanan kemasan', 'status' => 'SYUBHAT', 'cls' => 'warn'],
    ];

    /** Ringkasan status kehalalan yang ditampilkan di antarmuka. */
    public const STATUS = [
        'halal'   => ['label' => 'Halal', 'cls' => 'ok'],
        'haram'   => ['label' => 'Haram', 'cls' => 'bad'],
        'syubhat' => ['label' => 'Syubhat', 'cls' => 'warn'],
    ];

    protected $fillable = [
        'berkas', 'frame_id', 'kelas', 'conf', 'ms', 'box', 'total_objects',
        'items', 'summary', 'calibration', 'engine', 'simulasi', 'contoh',
    ];

    protected $casts = [
        'conf'          => 'float',
        'ms'            => 'integer',
        'box'           => 'array',
        'items'         => 'array',
        'summary'       => 'array',
        'calibration'   => 'array',
        'engine'        => 'array',
        'total_objects' => 'integer',
        'simulasi'      => 'boolean',
        'contoh'        => 'boolean',
    ];

    public function getKodeAttribute(): string
    {
        return 'FA-' . str_pad((string) $this->id, 4, '0', STR_PAD_LEFT);
    }

    public function getNamaKelasAttribute(): string
    {
        return self::KELAS[$this->kelas]['nama'] ?? $this->kelas;
    }

    public function getRingkasanKelasAttribute(): string
    {
        $total = $this->total_objects;
        if ($total > 1) {
            return $this->nama_kelas . ' +' . ($total - 1) . ' objek lain';
        }

        return $this->nama_kelas;
    }

    public function getStatusAttribute(): string
    {
        $flag = $this->summary['overall_safety_flag'] ?? null;
        if ($flag === 'HARAM_DETECTED') {
            return 'haram';
        }
        if ($flag === 'NEEDS_VERIFICATION') {
            return 'syubhat';
        }
        if ($flag === 'HALAL_ONLY') {
            return 'halal';
        }

        $items = $this->items ?? [];
        if ($items !== []) {
            $statuses = array_map(
                fn ($item) => strtoupper((string) ($item['halal_status'] ?? 'SYUBHAT')),
                $items
            );
            if (in_array('HARAM', $statuses, true)) {
                return 'haram';
            }
            if (in_array('SYUBHAT', $statuses, true)) {
                return 'syubhat';
            }

            return 'halal';
        }

        $status = self::KELAS[$this->kelas]['status'] ?? 'SYUBHAT';

        return match ($status) {
            'HALAL' => 'halal',
            'HARAM' => 'haram',
            default => 'syubhat',
        };
    }

    public function getStatusLabelAttribute(): string
    {
        return self::STATUS[$this->status]['label'];
    }

    public function getStatusClsAttribute(): string
    {
        return self::STATUS[$this->status]['cls'];
    }

    public function getTotalObjectsAttribute(): int
    {
        $stored = $this->attributes['total_objects'] ?? null;
        if ($stored !== null) {
            return (int) $stored;
        }

        return max(1, count($this->items ?? []));
    }

    public function getLewatTargetAttribute(): bool
    {
        return $this->ms > config('foodai.target_ms');
    }
}
