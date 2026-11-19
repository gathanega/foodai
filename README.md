<p align="center">
  <img src="docs/logo.svg" width="420" alt="food.ai — Cek halal dari QR kemasan">
</p>

<h1 align="center">food.ai · Cek Halal dari QR Kemasan</h1>

<p align="center">
  Pindai QR BPOM atau barcode → izin edar dicek di BPOM → nomor sertifikat halal BPJPH terisi otomatis.
</p>

<p align="center">
  <img alt="Laravel" src="https://img.shields.io/badge/Laravel-11%2B-FF2D20?logo=laravel&logoColor=white">
  <img alt="PHP" src="https://img.shields.io/badge/PHP-8.2%2B-777BB4?logo=php&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Python%203.10%2B-009688?logo=fastapi&logoColor=white">
  <img alt="YOLOv8" src="https://img.shields.io/badge/YOLOv8-seg-0f766e">
  <img alt="Tests" src="https://img.shields.io/badge/tests-51%20pytest%20%2B%2020%20Laravel-0f766e">
</p>

**food.ai** adalah aplikasi web untuk memeriksa status halal produk makanan.
Pengguna cukup **memindai QR BPOM pada kemasan**. Sistem lalu:

1. membaca nomor izin edar dari QR (mis. `(90)MD219331003145(91)221211`);
2. mengecek produk di **cekbpom.pom.go.id** (nama produk, pendaftar, status izin);
3. mencari sertifikat halal yang cocok di **bpjph.halal.go.id**;
4. **mengisi nomor ID halal secara otomatis** dan menampilkan status
   **HALAL / HARAM / SYUBHAT** beserta tautan ke portal resminya.

Selain itu tersedia **analisis foto makanan** (deteksi, penghitungan objek, dan
estimasi ukuran dengan YOLOv8-seg) serta **riwayat** semua pemeriksaan.

Proyek mata kuliah **Agama Islam** — Program Studi Teknologi Rekayasa Perangkat
Lunak, Fakultas Vokasi, Universitas Brawijaya.

> [!IMPORTANT]
> food.ai **tidak pernah mengarang status halal**. Nomor BPOM hanya izin edar,
> bukan bukti halal; status halal selalu diambil dari sertifikat BPJPH. Data
> contoh/snapshot selalu ditandai **bukan data resmi**. Keputusan resmi tetap
> mengacu pada portal BPJPH.

---

## Daftar isi

- [Tangkapan layar](#tangkapan-layar)
- [Foto uji QR](#foto-uji-qr)
- [Fitur](#fitur)
- [Cara kerja Scan & Cek](#cara-kerja-scan--cek)
- [Arsitektur](#arsitektur)
- [Instalasi](#instalasi)
- [Konfigurasi](#konfigurasi)
- [Akses dari HP (satu Wi-Fi, HTTPS)](#akses-dari-hp-satu-wi-fi-https)
- [Pemecahan masalah](#pemecahan-masalah)
- [Dokumentasi lengkap](docs/PANDUAN.md)
- [Kontrak API](#kontrak-api)
- [Pengujian](#pengujian)
- [Struktur proyek](#struktur-proyek)
- [Batas sistem](#batas-sistem)
- [Tim](#tim)

## Tangkapan layar

| Ringkasan | Scan & Cek |
| --- | --- |
| ![Ringkasan](docs/screenshots/ringkasan.png) | ![Scan & Cek](docs/screenshots/scan-teks.png) |

| Riwayat | Arsitektur |
| --- | --- |
| ![Riwayat](docs/screenshots/riwayat.png) | ![Arsitektur](docs/screenshots/arsitektur.png) |

Tampilan ponsel (390 × 844) dengan navigasi bawah dan tombol **Scan** di tengah:

| Ringkasan | Scan & Cek | Riwayat |
| --- | --- | --- |
| ![](docs/screenshots/mobile/ringkasan.png) | ![](docs/screenshots/mobile/scan-teks.png) | ![](docs/screenshots/mobile/riwayat.png) |

Halaman pembuka singkat saat aplikasi pertama kali dibuka:

<img src="docs/screenshots/mobile/splash.png" width="270" alt="Halaman pembuka food.ai">

## Foto uji QR

Foto kemasan asli untuk menguji fitur **Scan**. Buka foto di layar lain
(laptop/HP), lalu arahkan kamera food.ai ke QR-nya.

| QR BPOM + logo halal (OATSY) | QR 2D (GS1) di kemasan |
| --- | --- |
| <img src="docs/test-qr/qr-bpom-oatsy.jpg" width="320" alt="QR BPOM OATSY"> | <img src="docs/test-qr/qr-2d-kemasan.jpg" width="320" alt="QR 2D kemasan"> |
| `(90)MD240935000500047` → BPOM `MD240935000500047` → ID halal `ID00310000208851120` | Contoh QR 2D GS1 di belakang kemasan; hasil tergantung nomor BPOM yang terbaca |

> Hasil yang diharapkan untuk foto OATSY: **HALAL terverifikasi**, produk
> *OATSY Oatmeal Instan – PT Global Delarya Pratama*, ID halal terisi otomatis.
> Bila QR sulit terbaca dari foto, ketik `MD240935000500047` secara manual.

## Fitur

- **Scan QR BPOM → ID halal otomatis.** Tombol **Scan** langsung membuka
  kamera. Nomor BPOM dibaca, dicek ke cekbpom, lalu sertifikat halalnya dicari
  di BPJPH dan diisi otomatis.
- **Tiga tab pada halaman Scan.**
  | Tab | Fungsi |
  | --- | --- |
  | **QR / Barcode** (bawaan) | Kamera membaca QR BPOM/barcode → BPOM → BPJPH |
  | **Kenali barang** | Foto barang → YOLO mengenali objek, kotak deteksi & status per objek |
  | **Ketik manual** | Masukkan nomor/nama secara manual (tab kecil, opsi cadangan) |

  Tab bisa dibuka langsung lewat `?mode=yolo` atau `?mode=text`.
- **Gambar produk saat scan.** Foto dari kamera ditampilkan bersama hasil.
  Untuk barcode EAN/UPC (8–14 digit), gambar kemasan resmi diambil dari
  [Open Food Facts](https://world.openfoodfacts.org) (`GET /produk/gambar`,
  cache 1 hari). Gambar hanya ilustrasi; status halal tetap dari BPJPH.
- **Cek manual.** Ketik nomor sertifikat (`ID…`), nomor BPOM (`MD…`/`ML…`),
  barcode, nama produk, pelaku usaha, atau daftar bahan.
- **Pemindai kamera** memakai `BarcodeDetector` bawaan browser, dengan
  cadangan ZXing yang disajikan lokal (`public/js/vendor/zxing.min.js`).
  Mendukung QR, EAN-13/8, UPC, Code 128/39/93, ITF.
- **Cek bahan.** Kata kunci haram/syubhat pada nama atau komposisi
  (mis. *lemak babi*, *rhum*, *gelatin*) memengaruhi status.
- **Analisis foto makanan.** YOLOv8n-seg mendeteksi beberapa objek, menghitung
  jumlahnya, dan mengukur lebar/tinggi/luas dengan kalibrasi ArUco, kartu
  kredit, koin, atau skala manual.
- **Riwayat & ringkasan.** Semua hasil tersimpan di database dan diringkas di
  dashboard.
- **Responsif.** Tema putih–tosca, header lengket, navigasi bawah di ponsel.
- **Tampilan gaya aplikasi.** Halaman pembuka (splash) singkat, beranda dengan
  kartu scan besar, grid layanan, umpan aktivitas terakhir, skeleton saat
  memeriksa, serta tombol **Scan** melayang di tengah navigasi bawah.

## Cara kerja Scan & Cek

```mermaid
sequenceDiagram
    actor U as Pengguna
    participant W as Browser (kamera)
    participant L as Laravel
    participant F as FastAPI
    participant B as cekbpom.pom.go.id
    participant H as bpjph.halal.go.id

    U->>W: Tekan Scan, arahkan ke QR
    W->>W: Baca "(90)MD219331003145(91)221211"
    W->>L: POST /scan-teks {bpom_number: MD219331003145}
    L->>F: POST /verify-text
    F->>B: Cari nomor BPOM
    B-->>F: REBO Kuaci ..., PT. Gumindo Bogamanis, Berlaku
    F->>H: Cari sertifikat (nama produk / pelaku usaha)
    H-->>F: ID36410000001970120 — HALAL
    F-->>L: status HALAL, verified, bpom, bpjph
    L-->>W: Simpan riwayat + tampilkan hasil
    W->>U: ID halal terisi otomatis
```

**Format QR yang dikenali**

| Isi QR | Hasil |
| --- | --- |
| `(90)MD240935000500047` | nomor BPOM `MD240935000500047` |
| `(90)MD219331003145(91)221211` | nomor BPOM `MD219331003145` (AI lain diabaikan) |
| `ID00310000208851120` | nomor sertifikat halal |
| `8991234567890` | barcode |
| URL / JSON berisi `barcode`, `bpom`, `sertifikat`, … | nilai field yang cocok |

**Aturan pencocokan BPOM → BPJPH**

- Sertifikat diterima bila **pelaku usaha sama** (dinormalisasi, tanpa PT/CV)
  dan kemiripan nama produk **≥ 60%**, atau **≥ 85%** bila pelaku usaha tidak
  diketahui.
- Hasil yang dipilih lewat kemiripan nama selalu diberi peringatan agar
  pengguna mencocokkan nama produk di tautan BPJPH.
- Bila BPOM terdaftar tetapi sertifikat tidak ditemukan, hasilnya
  **SYUBHAT / Perlu verifikasi**.

**Urutan keputusan**

1. Kata kunci haram pada nama/bahan → **HARAM**.
2. Sertifikat ditemukan di portal BPJPH → **HALAL** (`verified: true`).
3. Sertifikat dicabut/kedaluwarsa, atau hanya ada nomor BPOM/barcode → **SYUBHAT**.
4. Tanpa bukti apa pun → **SYUBHAT**.

**Contoh nyata yang sudah diuji**

| QR / masukan | Produk | ID halal |
| --- | --- | --- |
| `(90)MD240935000500047` | OATSY Oatmeal Instan — PT Global Delarya Pratama | `ID00310000208851120` |
| `(90)MD219331003145(91)221211` | REBO Kuaci Rasa Susu — PT. Gumindo Bogamanis | `ID36410000001970120` |

## Arsitektur

```mermaid
flowchart LR
    U[Pengguna] --> FE["Frontend<br/>Blade + JS"]
    FE -->|"/scan-teks, /analisis"| BE["Laravel<br/>gateway + riwayat"]
    BE -->|"/verify-text, /predict"| AI["FastAPI<br/>verifikasi + YOLOv8-seg"]
    AI --> P1["cekbpom.pom.go.id"]
    AI --> P2["bpjph.halal.go.id"]
    AI --> S["Snapshot lokal<br/>(cadangan, bukan resmi)"]
    BE --> DB[("SQLite / MySQL")]
```

| Komponen | Teknologi | Fungsi |
| --- | --- | --- |
| Frontend | Blade, JavaScript, CSS | Kamera, pemindai QR, hasil, dashboard |
| Gateway | Laravel 11+ (PHP 8.2+) | Validasi, normalisasi BPOM, panggil FastAPI, simpan riwayat |
| Layanan AI | FastAPI, OpenCV, YOLOv8-seg | Lookup portal resmi, keputusan halal, analisis foto |
| Database | SQLite / MySQL | Tabel `scans` dan `text_verifications` |

## Instalasi

Prasyarat: **PHP 8.2+**, **Composer**, **Python 3.10+**, koneksi internet
(untuk portal BPOM/BPJPH).

### 1. Laravel

Repositori ini berisi file aplikasi; kerangka Laravel dibuat oleh Composer.

```bash
composer create-project laravel/laravel foodai
cd foodai
git clone https://github.com/<username>/food-ai.git ../food-ai
cp -r ../food-ai/{app,config,database,deploy,docs,fastapi_service,public,resources,routes,training} .

cp .env.example .env   # bila belum ada
php artisan key:generate
php artisan migrate
php artisan db:seed --class=ScanSeeder   # opsional, data contoh
```

Tambahkan ke `.env`:

```env
APP_LOCALE=id
FASTAPI_URL=http://127.0.0.1:8011
FOODAI_VERIFY_TIMEOUT=45
```

### 2. Layanan FastAPI

```bash
cd fastapi_service
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8011
```

Dokumentasi interaktif: <http://127.0.0.1:8011/docs>.

### 3. Jalankan

```bash
php artisan config:clear
php artisan serve            # http://127.0.0.1:8000
```

Buka <http://127.0.0.1:8000>, tekan **Scan**, lalu izinkan kamera.

> Tanpa `weights/best.pt`, analisis foto berjalan dalam **mode demo** dan selalu
> ditandai "bukan hasil AI". Fitur Scan & Cek tidak membutuhkan model.

## Konfigurasi

**FastAPI** (`fastapi_service`, variabel lingkungan):

| Variabel | Bawaan | Fungsi |
| --- | --- | --- |
| `OFFICIAL_PORTALS` | `true` | Aktifkan lookup langsung ke cekbpom dan BPJPH |
| `PORTAL_TIMEOUT` | `20` | Batas waktu permintaan portal (detik) |
| `KEMENAG_SNAPSHOT` | `data/kemenag_snapshot.json` | Snapshot cadangan (contoh, bukan resmi) |
| `KEMENAG_API_URL` / `KEMENAG_API_KEY` | – | Endpoint resmi berizin, bila ada |
| `HALAL_API_URL` | – | Lookup barcode eksternal opsional |

**Laravel** (`.env`):

| Variabel | Fungsi |
| --- | --- |
| `FASTAPI_URL` | Alamat layanan FastAPI (kosong = mode simulasi) |
| `FOODAI_VERIFY_TIMEOUT` | Batas waktu `/verify-text` (bawaan 45 detik) |
| `FOODAI_CA_BUNDLE` | Path `cacert.pem` bila PHP Windows gagal HTTPS (`cURL error 60`). Pakai garis miring `/` |

Hasil portal di-cache 15 menit. Bila portal tidak bisa dihubungi, halaman
Scan & Cek menampilkan pesan galat dan hasil menjadi **Perlu verifikasi**.

## Akses dari HP (satu Wi-Fi, HTTPS)

Browser hanya mengizinkan kamera di **HTTPS** atau `localhost`. Repositori
menyertakan konfigurasi siap pakai di folder [`deploy/`](deploy).

```mermaid
flowchart LR
    HP["HP / laptop lain<br/>(Wi-Fi sama)"] -->|"https://IP:8443"| C["Caddy<br/>tls internal"]
    HP -.->|"http://IP:8080 → redirect"| C
    C -->|"127.0.0.1:8000"| L["Laravel"]
    L --> F["FastAPI :8011"]
```

1. **Unduh Caddy** (satu file): <https://caddyserver.com/download> → simpan
   sebagai `deploy/caddy.exe`.
2. **Cek IP laptop**: `ipconfig` → bagian *Wi-Fi* → *IPv4 Address*, lalu ganti
   `10.200.23.81` di [`deploy/Caddyfile`](deploy/Caddyfile).
3. **Percayai proxy** di `bootstrap/app.php` Laravel, supaya tautan CSS/JS
   ikut `https://` (tanpa ini halaman tampil polos tanpa gaya):

   ```php
   ->withMiddleware(function (Middleware $middleware): void {
       $middleware->trustProxies(at: ['127.0.0.1', '::1']);
   })
   ```

4. **Buka firewall** (sekali, PowerShell *Run as Administrator*). Skrip ini
   mengubah profil Wi-Fi menjadi *Private* dan membuka port 8443/8080:

   ```powershell
   powershell -ExecutionPolicy Bypass -File deploy\open-lan.ps1
   ```

5. **Jalankan** (tiga terminal):

   ```bash
   uvicorn main:app --host 127.0.0.1 --port 8011     # di fastapi_service/
   php artisan serve --port 8000
   deploy\caddy.exe run --config deploy\Caddyfile
   ```

6. Di HP buka **`https://<IP-LAPTOP>:8443`**. Sertifikat dibuat lokal oleh
   Caddy, jadi pilih **Lanjutan → Lanjutkan ke situs**. Label *Not secure* di
   address bar normal; koneksi tetap terenkripsi dan kamera bisa dipakai.
## Kontrak API

**`POST /verify-text`** (JSON, minimal satu field):

```json
{ "bpom_number": "(90)MD219331003145(91)221211" }
```

Field lain: `product_name`, `barcode`, `certificate_number`, `company`,
`ingredients`. Respons ringkas:

```json
{
  "status": "HALAL",
  "verified": true,
  "official": true,
  "source": "bpjph_live",
  "reason": "BPOM MD 219331003145 terdaftar untuk REBO Kuaci ... Sertifikat ID36410000001970120 ... ditemukan dan berlaku.",
  "kemenag": { "record": { "certificate_number": "ID36410000001970120", "company": "PT. Gumindo Bogamanis" } },
  "bpom":  { "live": true, "found": true },
  "bpjph": { "live": true, "found": true, "match": { "score": 0.98 } },
  "warnings": ["Sertifikat dipilih berdasarkan kecocokan nama produk 98% dan pelaku usaha; ..."]
}
```

**`GET /kemenag/status`** — mode sumber data dan status portal
(`portals.enabled`, `portals.last_error`).

**`POST /predict`** (multipart) — analisis foto: `file`, `reference_type`,
`reference_width_cm`, `reference_box`, `pixel_per_metric`, `barcode`,
`ingredients`. Mengembalikan `detected_items` (kelas, keyakinan, status halal,
ukuran cm, bounding box), `summary`, `calibration`, dan overlay PNG.

## Pengujian

```bash
# FastAPI (portal dimatikan otomatis lewat conftest; tidak butuh internet)
cd fastapi_service
pip install -r requirements-dev.txt
pytest -q

# Laravel
php artisan test
```

Status terakhir:

- **51** test FastAPI lulus — kalibrasi, registry halal, normalisasi BPOM/GS1,
  pencocokan BPOM → BPJPH dengan portal tiruan, verifikasi teks, endpoint.
- **20** feature test Laravel lulus (141 asersi) — render halaman, kamera,
  migrasi, verifikasi teks, normalisasi BPOM, penanganan galat layanan.
- Uji manual di browser: kedua contoh QR di atas menghasilkan **Halal
  terverifikasi** dengan ID halal terisi otomatis.

## Pemecahan masalah

| Gejala | Penyebab | Solusi |
| --- | --- | --- |
| Halaman tampil polos tanpa CSS lewat HTTPS | Laravel membuat tautan `http://` (mixed content) | Tambahkan `trustProxies` (lihat langkah 3), lalu `php artisan optimize:clear` |
| HP tidak bisa membuka `https://IP:8443` | Firewall / profil Wi-Fi *Public* | Jalankan `deploy/open-lan.ps1` sebagai Administrator |
| Tetap tidak tersambung setelah firewall dibuka | Wi-Fi kampus/kantor memblokir antar-perangkat (*client isolation*) | Pakai hotspot HP, perbarui IP di Caddyfile, `caddy reload` |
| Kamera tidak muncul | Dibuka lewat `http://IP` | Gunakan `https://IP:8443` atau `localhost` |
| Gambar produk tidak muncul | QR BPOM bukan barcode EAN, atau produk tidak ada di Open Food Facts | Normal; yang tampil hanya foto kamera |
| `cURL error 60` di log | PHP Windows tanpa sertifikat CA | Unduh <https://curl.se/ca/cacert.pem>, isi `FOODAI_CA_BUNDLE` |
| Pill "Layanan AI belum aktif" | FastAPI belum jalan / `FASTAPI_URL` salah | Jalankan uvicorn di port 8011 |
| Hasil YOLO bercap **SIMULASI** | `weights/best.pt` belum ada | Latih model di `training/`, salin ke `fastapi_service/weights/` |
## Struktur proyek

```
.
├── app/
│   ├── Http/Controllers/
│   │   ├── DashboardController.php
│   │   ├── ProductImageController.php  # gambar produk (Open Food Facts)
│   │   ├── ScanController.php          # analisis foto
│   │   └── TextScanController.php      # Scan & Cek, normalisasi BPOM
│   ├── Models/{Scan,TextVerification}.php
│   └── Services/KemenagVerifier.php    # klien /verify-text
├── config/foodai.php
├── database/{migrations,seeders}/
├── deploy/                             # Caddyfile + skrip firewall LAN
├── docs/                               # logo, panduan, screenshot, foto uji QR
├── fastapi_service/
│   ├── main.py                         # endpoint
│   ├── official_portals.py             # lookup cekbpom + BPJPH
│   ├── verification.py                 # mesin keputusan halal
│   ├── kemenag.py                      # snapshot/API + normalisasi BPOM
│   ├── pipeline.py, detector.py, calibration.py, render.py
│   ├── data/                           # registry & snapshot contoh
│   └── tests/
├── public/
│   ├── css/foodai.css
│   └── js/{foodai,foodai-camera,foodai-teks}.js, vendor/zxing.min.js
├── resources/views/                    # layout + halaman Blade
├── routes/web.php
└── training/                           # dataset & pelatihan YOLOv8
```

## Batas sistem

- Lookup bergantung pada portal **cekbpom** dan **BPJPH** tetap online dengan
  format halaman yang sama. Bila berubah, hasil menjadi *Perlu verifikasi*.
- Portal BPJPH tidak menampilkan tanggal kedaluwarsa; sertifikat yang
  ditemukan dianggap berlaku.
- Pencocokan BPOM → sertifikat memakai kemiripan nama; selalu cek tautan BPJPH.
- Analisis foto hanya membaca yang terlihat. Bahan yang menyatu (mis. *lard*
  dalam adonan) tidak dapat dibuktikan dari foto. Hasil AI **bukan**
  sertifikasi BPJPH/LPPOM MUI dan bukan pengganti uji laboratorium.
- Model makanan (`weights/best.pt`) belum disertakan; tanpa model, analisis
  foto berjalan dalam mode demo.

## Tim

- Gathan Ega Fyandhika
- Layana Balin Santoso
- Aura Maysa Islami
- Eqtada Bilhadi Muhammad
- 'Abdul 'Aziz

Dosen pembina: **Dr. Sugeng Santoso, S.Pd., M.Pd.**
Universitas Brawijaya · Fakultas Vokasi · Teknologi Rekayasa Perangkat Lunak · Malang, 2026.
