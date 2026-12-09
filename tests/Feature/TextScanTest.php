<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class TextScanTest extends TestCase
{
    use RefreshDatabase;

    public function test_scan_requires_at_least_one_field(): void
    {
        $this->postJson('/scan-teks', [])
            ->assertStatus(422)
            ->assertJsonValidationErrors('query');
    }

    public function test_scan_reports_missing_ai_service_without_crashing(): void
    {
        config(['foodai.fastapi_url' => null]);

        $this->postJson('/scan-teks', ['product_name' => 'Produk Uji'])
            ->assertStatus(503)
            ->assertJsonStructure(['message']);
    }
}
