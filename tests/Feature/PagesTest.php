<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class PagesTest extends TestCase
{
    use RefreshDatabase;

    public function test_ringkasan_page_renders(): void
    {
        $this->get('/')
            ->assertOk()
            ->assertSee('food.ai');
    }

    public function test_scan_page_renders_all_three_tabs(): void
    {
        $this->get('/scan-teks')
            ->assertOk()
            ->assertSee('Scan kode')
            ->assertSee('Foto barang')
            ->assertSee('Ketik manual');
    }

    public function test_history_page_renders(): void
    {
        $this->get('/riwayat')->assertOk();
    }

    public function test_system_and_project_pages_render(): void
    {
        $this->get('/sistem')->assertOk();
        $this->get('/proyek')->assertOk();
    }
}
