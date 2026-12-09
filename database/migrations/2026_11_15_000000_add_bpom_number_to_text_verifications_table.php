<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('text_verifications', function (Blueprint $table) {
            $table->string('bpom_number', 40)->nullable()->after('certificate_number');
            $table->index('bpom_number');
        });
    }

    public function down(): void
    {
        Schema::table('text_verifications', function (Blueprint $table) {
            $table->dropIndex(['bpom_number']);
            $table->dropColumn('bpom_number');
        });
    }
};
