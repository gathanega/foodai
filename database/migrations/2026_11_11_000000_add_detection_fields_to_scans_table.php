<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('scans', function (Blueprint $table) {
            $table->string('frame_id', 32)->nullable()->after('berkas');
            $table->unsignedInteger('total_objects')->default(1)->after('conf');
            $table->json('items')->nullable()->after('total_objects');
            $table->json('summary')->nullable()->after('items');
            $table->json('calibration')->nullable()->after('summary');
            $table->json('engine')->nullable()->after('calibration');
        });
    }

    public function down(): void
    {
        Schema::table('scans', function (Blueprint $table) {
            $table->dropColumn([
                'frame_id', 'total_objects', 'items', 'summary', 'calibration', 'engine',
            ]);
        });
    }
};
