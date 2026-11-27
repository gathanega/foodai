<p align="center">
  <img src="docs/logo.svg" width="420" alt="food.ai — Cek halal dari QR kemasan">
</p>

<h1 align="center">food.ai · Cek Halal dari QR Kemasan</h1>

<p align="center">Pindai QR/BPOM atau masukkan data produk untuk memeriksa status halal dengan sumber BPOM dan BPJPH.</p>

<p align="center">
  <img alt="Laravel" src="https://img.shields.io/badge/Laravel-13%2B-FF2D20?logo=laravel&logoColor=white">
  <img alt="PHP" src="https://img.shields.io/badge/PHP-8.4%2B-777BB4?logo=php&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Python%203.12%2B-009688?logo=fastapi&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white">
  <img alt="CI" src="https://github.com/gathanega/foodai/actions/workflows/ci.yml/badge.svg">
</p>

## Tentang aplikasi

**food.ai** terdiri dari dua layanan:

- **Laravel** — antarmuka Blade, kamera/QR, validasi, riwayat, dan gateway ke layanan AI.
- **FastAPI** — verifikasi BPOM/BPJPH dan analisis foto dengan YOLOv8-seg.

Bila nomor BPOM dan sertifikat halal BPJPH sama-sama cocok, hasil diberi status **HALAL**. Hasil snapshot/demo selalu diberi penanda bahwa hasil tersebut bukan verifikasi resmi langsung.

## Jalankan dengan Docker Compose

Prasyarat: Docker Desktop atau Docker Engine dengan Compose v2.

```bash
git clone https://github.com/gathanega/foodai.git
cd foodai
cp .env.example .env                 # PowerShell: Copy-Item .env.example .env
docker compose up --build
```

Buka <http://localhost:8080>.

### Jalankan langsung di GitHub Codespaces

Repository ini sudah menyediakan konfigurasi `.devcontainer`. Di halaman GitHub pilih **Code → Codespaces → Create codespace on main**, tunggu proses selesai, lalu jalankan:

```bash
bash scripts/codespaces-up.sh
```

Codespaces akan mengatur `FOODAI_APP_URL` ke URL port forwarding. Di VS Code buka tab **PORTS**, cari port `8080`, ubah **Port Visibility** menjadi **Public**, lalu pilih **Open in Browser**. URL aplikasi akan berbentuk `https://<codespace>-8080.app.github.dev`.

Untuk menghentikan aplikasi tanpa menghapus volume SQLite:

```bash
bash scripts/codespaces-stop.sh
```

FastAPI tetap berjalan internal melalui jaringan Compose di `http://ai:8011`. Buka hanya port `8080` untuk menggunakan aplikasi.

Compose menjalankan:

- `app` pada port `8080`;
- `ai` secara internal pada port `8011`;
- SQLite dan storage Laravel pada volume Docker;
- migrasi dan cache Laravel otomatis saat kontainer aplikasi mulai;
- data dashboard contoh hanya dibuat bila tabel `scans` masih kosong.

Untuk menghentikan aplikasi:

```bash
docker compose down
```

Untuk menghapus data SQLite dan storage yang tersimpan di volume:

```bash
docker compose down -v
```

### Mode model YOLO

Tanpa `fastapi_service/weights/best.pt`, layanan foto berjalan dalam **mode demo** dan hasilnya ditandai. Untuk memakai model terlatih, letakkan bobot di:

```text
fastapi_service/weights/best.pt
```

Atur `ALLOW_DEMO=false` pada service `ai` bila deployment produksi harus menolak mode demo. Jangan memasukkan bobot model atau kredensial API ke repository publik.

## Jalankan tanpa Docker

Prasyarat: PHP 8.4+, Composer, Python 3.12+, dan koneksi internet untuk portal resmi.

### Laravel

```bash
composer install
Copy-Item .env.example .env       # PowerShell
# cp .env.example .env            # Linux/macOS
php artisan key:generate
php -r "file_exists('database/database.sqlite') || touch('database/database.sqlite');"
php artisan migrate
php artisan serve
```

### FastAPI

```bash
cd fastapi_service
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8011
```

Pada `.env` Laravel, gunakan:

```env
FASTAPI_URL=http://127.0.0.1:8011
FOODAI_VERIFY_TIMEOUT=45
```

Dokumentasi API tersedia di <http://127.0.0.1:8011/docs>.

## Deploy melalui GitHub

Repository ini sudah memiliki workflow:

- `.github/workflows/ci.yml` menjalankan tes Laravel, tes FastAPI, dan build kedua image Docker pada setiap push/pull request.
- `.github/workflows/docker-publish.yml` membangun dan menerbitkan image `app` dan `ai` ke GitHub Container Registry pada branch `main` atau tag `v*`.

Langkah publikasi:

1. Pastikan Actions aktif dan workflow `CI` lulus.
2. Setelah push ke `main`, image tersedia di `ghcr.io/gathanega/foodai/app:latest` dan `ghcr.io/gathanega/foodai/ai:latest`.
3. Di server deployment, login ke GHCR lalu jalankan Compose:

```bash
echo "$CR_PAT" | docker login ghcr.io -u gathanega --password-stdin
export FOODAI_APP_IMAGE=ghcr.io/gathanega/foodai/app:latest
export FOODAI_AI_IMAGE=ghcr.io/gathanega/foodai/ai:latest
export FOODAI_APP_URL=https://domain-anda.example
docker compose pull
docker compose up -d
```

`FOODAI_APP_URL` dipakai Laravel untuk membuat tautan aset dan callback kamera di belakang proxy HTTPS.

Gunakan `.env` production di server. Jangan commit `.env`, `APP_KEY`, token GHCR, atau `KEMENAG_API_KEY`.

> GitHub Pages tidak dapat menjalankan Laravel, SQLite, kamera backend, atau FastAPI. Untuk aplikasi penuh gunakan GitHub Actions + image Docker seperti konfigurasi ini, lalu jalankan image di VPS, Render, Fly.io, Railway, Azure, atau layanan container lain.

## Konfigurasi penting

### Laravel

| Variabel | Fungsi |
| --- | --- |
| `APP_URL` | URL publik aplikasi |
| `APP_KEY` | Kunci enkripsi Laravel |
| `FASTAPI_URL` | Alamat FastAPI; Compose memakai `http://ai:8011` |
| `FOODAI_VERIFY_TIMEOUT` | Batas waktu verifikasi teks, detik |
| `FOODAI_CA_BUNDLE` | CA bundle bila PHP mengalami `cURL error 60` |

### FastAPI

| Variabel | Fungsi |
| --- | --- |
| `OFFICIAL_PORTALS` | Aktifkan lookup BPOM/BPJPH langsung |
| `PORTAL_TIMEOUT` | Batas waktu portal, detik |
| `ALLOW_DEMO` | Izinkan mode demo bila bobot tidak ada |
| `MODEL_PATH` | Lokasi bobot model |
| `KEMENAG_SNAPSHOT` | Snapshot fallback |
| `KEMENAG_API_URL` / `KEMENAG_API_KEY` | API resmi berizin, bila tersedia |
| `MAX_UPLOAD_MB` | Batas unggah gambar |

## API ringkas

- `GET /health` — status layanan FastAPI.
- `GET /classes` — daftar kelas deteksi.
- `GET /kemenag/status` — status sumber data dan portal.
- `POST /verify-text` — verifikasi nama, barcode, BPOM, sertifikat, perusahaan, dan bahan.
- `POST /predict` — analisis foto multipart dengan `file` dan opsi kalibrasi.

Contoh `POST /verify-text`:

```json
{
  "bpom_number": "(90)MD219331003145(91)221211"
}
```

## Pengujian

```bash
# Laravel
composer install
Copy-Item .env.ci .env
php artisan test
Remove-Item .env

# FastAPI
cd fastapi_service
pip install -r requirements-dev.txt
pytest -q
```

Workflow CI menjalankan perintah tersebut di GitHub Actions. Tes FastAPI mematikan portal eksternal agar tidak bergantung pada jaringan.

## Struktur proyek

```text
.
├── app/                    # Controller, model, dan service Laravel
├── config/                 # Konfigurasi Laravel/food.ai
├── database/               # Migrasi dan seeder SQLite
├── docker/entrypoint.sh    # Bootstrap kontainer Laravel
├── fastapi_service/        # FastAPI, verifier, pipeline YOLO, dan tes
├── public/                 # CSS, JavaScript, QR, kamera
├── resources/views/        # Layout dan halaman Blade
├── routes/                 # Route web Laravel
├── training/               # Dataset dan utilitas pelatihan YOLO
├── Dockerfile              # Image Laravel + Apache
├── docker-compose.yml      # app + ai
└── .github/workflows/      # CI dan publish image GHCR
```

## Batasan dan kejujuran data

- Portal BPOM/BPJPH dapat berubah atau tidak tersedia; bila gagal, hasil menjadi **Perlu verifikasi**.
- Snapshot lokal dan mode demo bukan pengganti sertifikat resmi.
- Model foto tanpa `best.pt` tidak boleh dianggap sebagai hasil model produksi.
- Kamera browser membutuhkan `localhost` atau HTTPS.
