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
  <a href="https://github.com/gathanega/foodai/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/gathanega/foodai/actions/workflows/ci.yml/badge.svg"></a>
</p>

## Tentang aplikasi

**food.ai** terdiri dari dua layanan:

- **Laravel** — antarmuka Blade, kamera/QR, validasi, riwayat, dan gateway ke layanan AI.
- **FastAPI** — verifikasi BPOM/BPJPH dan analisis foto dengan YOLOv8-seg.

Bila nomor BPOM dan sertifikat halal BPJPH sama-sama cocok, hasil diberi status **HALAL**. Hasil snapshot/demo selalu diberi penanda bahwa hasil tersebut bukan verifikasi resmi langsung.

## Tampilan

<p align="center">
  <img src="docs/screenshots/mobile/scan-qr.png" width="220" alt="Pindai QR kemasan">
  <img src="docs/screenshots/mobile/scan-yolo-hasil.png" width="220" alt="Hasil deteksi YOLO">
  <img src="docs/screenshots/mobile/ringkasan.png" width="220" alt="Dashboard ringkasan">
</p>

<p align="center"><sub>Pindai QR · Kenali barang (YOLOv8-seg) · Ringkasan</sub></p>

Tampilan lain (desktop dan tablet) ada di [`docs/screenshots`](docs/screenshots). Alur data, endpoint, dan checklist demo dijelaskan di [`docs/PANDUAN.md`](docs/PANDUAN.md).

## Jalankan dengan Docker Compose

Prasyarat: Docker Desktop atau Docker Engine dengan Compose v2.

```bash
git clone https://github.com/gathanega/foodai.git
cd foodai
Copy-Item .env.example .env         # PowerShell
# cp .env.example .env              # Linux/macOS
docker compose up --build
```

Buka <http://localhost:8080>. Untuk deployment Vercel, buka URL deployment yang ditampilkan CLI/dashboard. Alias `foodai.vercel.app` belum dapat dipindahkan karena sedang digunakan project Vercel lain.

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

## Deploy ke Vercel

Aplikasi ini sudah disiapkan sebagai dua Vercel Services: Laravel untuk antarmuka dan FastAPI untuk verifikasi/analisis AI. Keduanya berbagi satu domain melalui routing service, sehingga semua fitur tetap memakai URL yang sama.

1. Import repository `gathanega/foodai` ke Vercel atau jalankan `npx vercel link` pada folder proyek.
2. Pastikan **Framework Preset** adalah **Other/Container** dan Root Directory adalah root repository.
3. Deploy dengan `npx vercel deploy --prod --yes`.
4. Jika alias `foodai.vercel.app` tersedia pada akun Anda, pasangkan dari dashboard/CLI. Saat ini alias tersebut terdaftar pada project Vercel lain sehingga pemindahan membutuhkan akses pemilik project lama atau pelepasan alias terlebih dahulu.
5. Jika memakai data resmi, isi `KEMENAG_API_URL`, `KEMENAG_API_KEY`, dan variabel FastAPI lain di Environment Variables. Tanpa kredensial resmi, aplikasi memakai snapshot/registry demo dan selalu menampilkan penanda demo.

`vercel.json` menggunakan service binding `FASTAPI_URL`, jadi Laravel tidak memanggil URL publik atau localhost untuk mengakses FastAPI. Container Vercel memiliki filesystem sementara; riwayat dan SQLite dapat hilang saat instance dihentikan. Folder cache Blade diarahkan ke `/tmp` saat runtime agar halaman Laravel dapat dirender pada container Vercel yang read-only di luar direktori sementara. Untuk data persisten, arahkan `DB_CONNECTION` ke database eksternal yang kompatibel Laravel dan gunakan object storage untuk berkas unggahan.

> Catatan: model YOLO `best.pt` tidak dikomit dan tidak dikirim saat deploy. Tanpa bobot tersebut, analisis foto tetap terhubung tetapi berjalan dalam mode demo terkontrol (`ALLOW_DEMO=true`). Service FastAPI Vercel memakai `requirements.vercel.txt` yang ringan agar build tidak terhenti saat memasang Torch/Ultralytics; image Docker/Compose biasa tetap memakai `requirements.txt` untuk model YOLO produksi. Masukkan bobot melalui artefact/image terpisah hanya jika ukuran container dan batas Vercel memungkinkan.

## Deploy melalui GitHub

Repository ini sudah memiliki workflow:

- `.github/workflows/ci.yml` menjalankan tes Laravel, tes FastAPI, dan build kedua image Docker pada setiap push/pull request.
- `.github/workflows/docker-publish.yml` membangun dan menerbitkan image `app` dan `ai` ke GitHub Container Registry pada branch `main` atau tag `v*`.

Langkah publikasi:

1. Push source code ke repository `gathanega/foodai`.
2. Pastikan Actions aktif dan workflow `CI` lulus.
3. Setelah push ke `main`, image tersedia di `ghcr.io/gathanega/foodai/app:latest` dan `ghcr.io/gathanega/foodai/ai:latest`.
4. Di server deployment, login ke GHCR lalu jalankan Compose:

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

## Status proyek

> **Eksperimental / demo.** food.ai membantu membaca informasi produk dan memberi indikasi awal; aplikasi ini bukan lembaga sertifikasi dan tidak menggantikan pemeriksaan resmi BPOM/BPJPH.

| Komponen | Status |
| --- | --- |
| Laravel UI + dashboard | Siap dijalankan |
| Scan QR/barcode dan input manual | Siap diuji |
| FastAPI + pipeline YOLOv8-seg | Siap dijalankan |
| Model produksi `best.pt` | Opsional; tidak disertakan di repository |
| Lookup portal resmi | Bergantung ketersediaan portal/API |

## Batasan dan kejujuran data

- Portal BPOM/BPJPH dapat berubah atau tidak tersedia; bila gagal, hasil menjadi **Perlu verifikasi**.
- Snapshot lokal dan mode demo bukan pengganti sertifikat resmi.
- Model foto tanpa `best.pt` tidak boleh dianggap sebagai hasil model produksi.
- Kamera browser membutuhkan `localhost` atau HTTPS.

## Kontribusi

Issue dan pull request dipersilakan. Sebelum mengirim perubahan:

1. Jalankan tes Laravel dan FastAPI sesuai bagian [Pengujian](#pengujian).
2. Jangan commit `.env`, kredensial, dataset privat, atau bobot model berukuran besar.
3. Jelaskan perubahan UI/API dan dampaknya pada mode demo.

## Lisensi

Dirilis di bawah [MIT License](LICENSE).
