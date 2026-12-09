<p align="center"><img src="logo.svg" width="320" alt="food.ai"></p>

# Panduan food.ai

Dokumen ini menjelaskan cara memakai, menjalankan, dan mengembangkan food.ai.
Ringkasan proyek ada di [README](../README.md).

## Daftar isi

1. [Untuk pengguna](#1-untuk-pengguna)
2. [Alur data](#2-alur-data)
3. [Menjalankan di laptop](#3-menjalankan-di-laptop)
4. [Akses dari HP lewat HTTPS](#4-akses-dari-hp-lewat-https)
5. [Endpoint Laravel](#5-endpoint-laravel)
6. [Melatih model YOLO](#6-melatih-model-yolo)
7. [Prinsip data jujur](#7-prinsip-data-jujur)
8. [Checklist sebelum demo](#8-checklist-sebelum-demo)

---

## 1. Untuk pengguna

### Halaman Scan

| Tab | Kapan dipakai | Langkah |
| --- | --- | --- |
| **QR / Barcode** | Produk kemasan dengan QR BPOM atau barcode | Tekan **Pindai** → arahkan kamera ke QR → hasil muncul otomatis |
| **Kenali barang** | Makanan tanpa kemasan / ingin tahu jenis barang | **Foto barang** atau **Pilih dari galeri** → YOLO menandai objek |
| **Ketik manual** | QR rusak atau kamera tidak tersedia | Ketik nomor `MD…`, `ID…`, barcode, nama produk, atau bahan |

### Membaca hasil

| Label | Arti |
| --- | --- |
| **Halal terverifikasi** | Sertifikat ditemukan di portal BPJPH |
| **Perlu verifikasi** | Produk terdaftar di BPOM, tetapi sertifikat halal tidak ditemukan / belum pasti |
| **Haram** | Ditemukan bahan haram pada nama/komposisi |
| **Umumnya halal** (tab YOLO) | Jenis barang biasanya halal, **bukan** bukti sertifikat |

Di atas hasil ditampilkan:

- **Foto dari kamera saat scan**, yaitu bingkai saat kode terbaca;
- **Gambar produk · Open Food Facts**, hanya untuk barcode EAN/UPC yang ada
  di basis data terbuka tersebut.

> Nomor BPOM adalah **izin edar**, bukan bukti halal. Selalu cek tautan BPJPH
> pada hasil bila ragu.

### Logo halal di kemasan

Logo Halal Indonesia (BPJPH Kemenag) biasanya berada di dekat QR BPOM dan
disertai nomor sertifikat `ID…`. Nomor itu dapat diketik di tab **Ketik
manual** untuk memastikan. food.ai **tidak** memakai logo resmi tersebut
sebagai merek aplikasi.

## 2. Alur data

```mermaid
flowchart TD
    A[QR / barcode terbaca] --> B{Jenis kode}
    B -->|"(90)MD…"| C[Nomor BPOM]
    B -->|"ID…"| D[Nomor sertifikat]
    B -->|EAN 8–14 digit| E[Barcode]
    E --> G["/produk/gambar → Open Food Facts"]
    C --> H[cekbpom.pom.go.id]
    H --> I[bpjph.halal.go.id]
    D --> I
    I --> J{Sertifikat cocok?}
    J -->|ya| K[HALAL terverifikasi]
    J -->|tidak| L[Perlu verifikasi]
    K & L --> M[(Riwayat)]
```

## 3. Menjalankan di laptop

| Layanan | Perintah | Port |
| --- | --- | --- |
| FastAPI | `uvicorn main:app --host 127.0.0.1 --port 8011` (di `fastapi_service/`) | 8011 |
| Laravel | `php artisan serve --port 8000` | 8000 |
| Caddy (opsional, untuk HP) | `deploy\caddy.exe run --config deploy\Caddyfile` | 8443 / 8080 |

Setelah mengubah `.env`, route, atau view:

```bash
php artisan optimize:clear
php artisan view:cache
```

### Windows: `cURL error 60`

PHP bawaan Windows sering belum punya daftar sertifikat CA, sehingga
permintaan HTTPS (Open Food Facts) gagal.

```env
FOODAI_CA_BUNDLE=C:/path/ke/storage/cacert.pem
```

Unduh berkas dari <https://curl.se/ca/cacert.pem>. Gunakan `/`, karena `\` di
dalam tanda kutip membuat `.env` gagal dibaca.

## 4. Akses dari HP lewat HTTPS

Langkah lengkap ada di README bagian
[Akses dari HP](../README.md#akses-dari-hp-satu-wi-fi-https). Ringkasnya:

1. `deploy/caddy.exe` + IP laptop di `deploy/Caddyfile`;
2. `trustProxies(at: ['127.0.0.1', '::1'])` di `bootstrap/app.php`;
3. `deploy/open-lan.ps1` sebagai Administrator (profil *Private* + firewall);
4. Buka `https://<IP>:8443` di HP → *Lanjutkan ke situs*.

Uji dari laptop sendiri:

```powershell
curl.exe -sk -o NUL -w "%{http_code}`n" https://<IP>:8443/scan-teks     # 200
curl.exe -s  -o NUL -w "%{redirect_url}`n" http://<IP>:8080/            # https://…
```

## 5. Endpoint Laravel

| Metode | Path | Fungsi | Batas |
| --- | --- | --- | --- |
| GET | `/` | Beranda | – |
| GET | `/scan-teks?mode=qr\|yolo\|text` | Halaman Scan | – |
| POST | `/scan-teks` | Cek halal teks/QR → FastAPI `/verify-text` | 30/menit |
| POST | `/analisis` | Foto → FastAPI `/predict` (YOLO) | 20/menit |
| GET | `/produk/gambar?barcode=` | Gambar produk dari Open Food Facts | 60/menit |
| GET | `/riwayat`, `/sistem`, `/proyek` | Riwayat, arsitektur, proposal | – |

Contoh respons `/produk/gambar?barcode=3017620422003`:

```json
{
  "found": true,
  "name": "Nutella",
  "brand": "Ferrero, Nutella",
  "image": "https://images.openfoodfacts.org/images/products/301/762/042/2003/front_en.879.400.jpg",
  "source": "Open Food Facts",
  "url": "https://world.openfoodfacts.org/product/3017620422003"
}
```

## 6. Melatih model YOLO

Tanpa `fastapi_service/weights/best.pt`, tab **Kenali barang** berjalan
dalam mode demo dan hasilnya diberi cap **SIMULASI**.

1. Siapkan dataset di `training/` (format YOLO segmentasi).
2. Latih model, misalnya `yolo segment train model=yolov8n-seg.pt data=data.yaml`.
3. Salin `runs/segment/train/weights/best.pt` ke `fastapi_service/weights/`.
4. Restart FastAPI; cap SIMULASI akan hilang.

Kelas yang dikenali beserta status bawaannya diatur di registry
`fastapi_service/data/` dan `app/Models/Scan.php`.

## 7. Prinsip data jujur

- Status **HALAL** hanya muncul bila sertifikat ditemukan di BPJPH.
- Snapshot, data contoh, dan server tiruan selalu diberi label **bukan resmi**
  atau **SIMULASI**.
- Deteksi YOLO dan gambar produk hanya alat bantu visual, bukan sertifikasi.

## 8. Checklist sebelum demo

- [ ] FastAPI aktif (`http://127.0.0.1:8011/docs` terbuka)
- [ ] Laravel aktif dan pill "Layanan AI belum aktif" **tidak** muncul
- [ ] IP di `deploy/Caddyfile` sesuai `ipconfig`
- [ ] `https://<IP>:8443` terbuka dari HP
- [ ] Foto uji QR di `docs/test-qr/` siap di layar lain
- [ ] Coba barcode `3017620422003` untuk menampilkan gambar produk
