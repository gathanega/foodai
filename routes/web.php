<?php

use App\Http\Controllers\DashboardController;
use App\Http\Controllers\ProductImageController;
use App\Http\Controllers\ScanController;
use App\Http\Controllers\TextScanController;
use Illuminate\Support\Facades\Route;

Route::get('/', [DashboardController::class, 'ringkasan'])->name('ringkasan');
Route::get('/analisis', [DashboardController::class, 'analisis'])->name('analisis');
Route::post('/analisis', [ScanController::class, 'store'])->middleware('throttle:20,1')->name('analisis.store');
Route::get('/scan-teks', [TextScanController::class, 'index'])->name('scan-teks');
Route::post('/scan-teks', [TextScanController::class, 'store'])->middleware('throttle:30,1')->name('scan-teks.store');
Route::get('/produk/gambar', [ProductImageController::class, 'show'])->middleware('throttle:60,1')->name('produk.gambar');
Route::get('/riwayat', [DashboardController::class, 'riwayat'])->name('riwayat');
Route::get('/sistem', [DashboardController::class, 'sistem'])->name('sistem');
Route::get('/proyek', [DashboardController::class, 'proyek'])->name('proyek');
