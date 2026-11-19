<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('text_verifications', function (Blueprint $table) {
            $table->id();
            $table->string('product_name')->nullable();
            $table->string('barcode', 64)->nullable();
            $table->string('certificate_number', 120)->nullable();
            $table->string('company')->nullable();
            $table->text('ingredients')->nullable();
            $table->string('status', 16);
            $table->string('status_label');
            $table->boolean('verified')->default(false);
            $table->boolean('official')->default(false);
            $table->string('source', 40);
            $table->string('source_label')->nullable();
            $table->text('reason')->nullable();
            $table->json('matched_keywords')->nullable();
            $table->json('sources')->nullable();
            $table->json('kemenag')->nullable();
            $table->json('warnings')->nullable();
            $table->json('payload')->nullable();
            $table->boolean('demo')->default(true);
            $table->timestamps();

            $table->index('barcode');
            $table->index('certificate_number');
            $table->index('status');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('text_verifications');
    }
};
