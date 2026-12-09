<?php

namespace App\Http\Controllers;

use App\Models\Scan;
use App\Models\TextVerification;
use Illuminate\Http\Request;
use Illuminate\View\View;

class DashboardController extends Controller
{
    public function ringkasan(): View
    {
        $semua = Scan::orderBy('id')->get();
        $n = $semua->count();
        $persen = fn (int $a) => $n > 0 ? (int) round($a / $n * 100) : 0;

        $halal = $semua->filter(fn ($s) => $s->status === 'halal')->count();
        $haram = $semua->filter(fn ($s) => $s->status === 'haram')->count();
        $syubhat = $semua->filter(fn ($s) => $s->status === 'syubhat')->count();

        $objekHaram = $semua->sum(fn ($s) => (int) ($s->summary['haram_count'] ?? ($s->status === 'haram' ? 1 : 0)));
        $objekSyubhat = $semua->sum(fn ($s) => (int) ($s->summary['syubhat_count'] ?? ($s->status === 'syubhat' ? 1 : 0)));
        $objekHalal = $semua->sum(fn ($s) => (int) ($s->summary['halal_count'] ?? ($s->status === 'halal' ? 1 : 0)));

        $stat = [
            'total'          => $n,
            'objects'        => $semua->sum(fn ($s) => $s->total_objects),
            'halal'          => $halal,
            'halal_pct'      => $persen($halal),
            'haram'          => $haram,
            'haram_pct'      => $persen($haram),
            'syubhat'        => $syubhat,
            'syubhat_pct'    => $persen($syubhat),
            'objek_halal'    => $objekHalal,
            'objek_haram'    => $objekHaram,
            'objek_syubhat'  => $objekSyubhat,
            'avg_ms'         => $n > 0 ? (float) $semua->avg('ms') : 0.0,
            'lewat'          => $semua->filter(fn ($s) => $s->lewat_target)->count(),
            'simulasi'       => $semua->filter(fn ($s) => $s->simulasi)->count(),
            'contoh'         => $semua->filter(fn ($s) => $s->contoh)->count(),
        ];

        $sebaran = array_fill_keys(array_keys(Scan::KELAS), 0);
        foreach ($semua as $scan) {
            $items = $scan->items ?? [];
            if ($items !== []) {
                foreach ($items as $item) {
                    $kelas = $item['class_name'] ?? null;
                    if ($kelas !== null && isset($sebaran[$kelas])) {
                        $sebaran[$kelas]++;
                    }
                }
            } elseif (isset($sebaran[$scan->kelas])) {
                $sebaran[$scan->kelas]++;
            }
        }

        return view('ringkasan', [
            'stat'       => $stat,
            'terbaru'    => $semua->sortByDesc('id')->take(5)->values(),
            'verifikasi' => TextVerification::orderByDesc('id')->take(4)->get(),
            'sebaran'    => $sebaran,
            'maks'       => max(1, max($sebaran)),
            'seri'       => $semua->take(-14)->values()->map(fn ($s) => ['kode' => $s->kode, 'ms' => $s->ms]),
        ]);
    }

    public function analisis(): View
    {
        return view('analisis');
    }

    public function riwayat(Request $request): View
    {
        $status = $request->query('status', 'semua');
        if (! in_array($status, ['semua', 'halal', 'haram', 'syubhat'], true)) {
            $status = 'semua';
        }

        $semua = Scan::orderByDesc('id')->get();
        $baris = $status === 'semua'
            ? $semua
            : $semua->filter(fn ($s) => $s->status === $status)->values();

        return view('riwayat', [
            'status' => $status,
            'baris'  => $baris,
            'total'  => $semua->count(),
        ]);
    }

    public function sistem(): View
    {
        return view('sistem');
    }

    public function proyek(): View
    {
        return view('proyek');
    }
}
