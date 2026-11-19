# Layanan inferensi food.ai

FastAPI + YOLOv8-seg untuk deteksi makanan, klasifikasi halal, penghitungan
objek, dan estimasi dimensi fisik.

## Pipeline

```
foto ──► deteksi & segmentasi instance (YOLOv8n-seg)
      ──► kalibrasi piksel/metrik (ArUco / kotak acuan / manual)
      ──► hitung objek + ukur lebar, tinggi, luas, volume perkiraan
      ──► verifikasi halal (kelas + barcode + label bahan)
      ──► JSON + overlay PNG
```

## Instalasi

```bash
cd fastapi_service
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Letakkan bobot hasil pelatihan:
#   weights/best.pt

uvicorn main:app --host 0.0.0.0 --port 8001
```

Dokumentasi interaktif: <http://127.0.0.1:8001/docs>

Tanpa `weights/best.pt`, layanan masuk **mode demo** (`ALLOW_DEMO=true`).
Deteksi demo deterministik, bukan hasil model, dan selalu ditandai
`engine.demo=true` serta `warning`. Untuk produksi set `ALLOW_DEMO=false`.

## Endpoint

| Metode | Path | Keterangan |
| --- | --- | --- |
| GET | `/health` | Status model, mode demo, kebutuhan kalibrasi |
| GET | `/classes` | Tujuh kelas dan status dasarnya |
| GET | `/kemenag/status` | Mode sumber database Kemenag/BPJPH |
| POST | `/predict` | Inferensi satu gambar (multipart) |
| POST | `/verify-text` | Verifikasi teks produk ke database Kemenag |

### `POST /predict`

Field multipart:

| Field | Default | Keterangan |
| --- | --- | --- |
| `file` | wajib | JPG/PNG/WebP |
| `reference_file` | – | Foto penanda ArUco jika difoto terpisah |
| `reference_type` | `aruco` | `aruco`, `credit_card`, `coin`, `custom`, `none` |
| `reference_width_cm` | `8.56` | Lebar kartu kredit / diameter koin / lebar objek acuan |
| `reference_height_cm` | `5.398` | Tinggi acuan (kartu kredit) |
| `reference_box` | – | JSON `{"x":..,"y":..,"w":..,"h":..}` kotak acuan pada foto utama |
| `reference_box_unit` | `percent` | `percent` atau `pixel` |
| `pixel_per_metric` | – | Isi langsung jika skala sudah diketahui |
| `aruco_marker_cm` | `5.0` | Sisi fisik penanda ArUco |
| `frame_width_cm` | `40.0` | Asumsi lebar bingkai bila tidak ada acuan |
| `barcode` | – | Barcode produk kemasan |
| `ingredients` | – | Teks daftar bahan |
| `frame_id` | otomatis | ID bingkai, mis. `FRAME_00892` |
| `render` | `true` | Sertakan overlay PNG base64 |

Contoh:

```bash
curl -X POST http://127.0.0.1:8001/predict \
  -F "file=@foto.jpg" \
  -F "reference_type=aruco" \
  -F "aruco_marker_cm=5.0" \
  -F "render=false"
```

Respons mengikuti kontrak:

```json
{
  "frame_id": "FRAME_00892",
  "timestamp": "2026-11-11T01:04:00Z",
  "total_objects_detected": 2,
  "detected_items": [
    {
      "object_id": 1,
      "class_name": "daging_sapi",
      "display_name": "Daging sapi",
      "confidence_score": 0.94,
      "halal_status": "HALAL",
      "halal_reason": "...",
      "halal_source": "class_registry",
      "measurements": {
        "width_cm": 12.4,
        "height_cm": 8.1,
        "area_cm2": 95.2,
        "bounding_area_cm2": 100.44,
        "estimated_volume_cm3": 771.12,
        "bbox_width_px": 372,
        "bbox_height_px": 243,
        "mask_area_px": 28560
      },
      "bounding_box": { "x_min": 120, "y_min": 240, "x_max": 340, "y_max": 480 }
    }
  ],
  "summary": {
    "halal_count": 1,
    "haram_count": 1,
    "syubhat_count": 0,
    "total_item_count": 2,
    "overall_safety_flag": "HARAM_DETECTED",
    "class_counts": { "daging_sapi": 1, "sosis_babi": 1 }
  },
  "calibration": { "calibrated": true, "method": "aruco", "pixel_per_metric": 30.0 },
  "image": { "width": 1280, "height": 720 },
  "engine": { "name": "yolov8-seg", "demo": false },
  "processing_ms": 84
}
```

## Video dan stream RTSP

Untuk sumber video, gunakan CLI yang memproses frame demi frame:

```bash
# Berkas MP4
python scripts/process_video.py --source video.mp4 --output hasil.jsonl --stride 5

# Stream RTSP (batasi 100 frame)
python scripts/process_video.py --source "rtsp://user:pass@host/stream" \
  --limit 100 --output stream.jsonl

# Simpan overlay PNG tiap frame yang diproses
python scripts/process_video.py --source video.mp4 --render-dir frames/
```

Setiap baris JSONL mengikuti kontrak `/predict` ditambah `frame_index` dan
`source`. Kalibrasi dapat diatur lewat `--reference-type`, `--pixel-per-metric`,
dan `--frame-width-cm`.

## Kalibrasi

Rumus yang dipakai:

```
pixel_per_metric = pixels_width_ref / known_width_ref
width_cm         = bounding_box_width_pixels / pixel_per_metric
height_cm        = bounding_box_height_pixels / pixel_per_metric
area_cm2         = mask_area_pixels / (pixel_per_metric ** 2)
```

Urutan prioritas:

1. `pixel_per_metric` eksplisit.
2. ArUco terdeteksi otomatis (`DICT_4X4_50`, `DICT_5X5_50`, `DICT_6X6_50`,
   `DICT_ARUCO_ORIGINAL`).
3. Kotak acuan manual (kartu kredit 8,56 × 5,398 cm, koin, atau objek lain).
4. Asumsi lebar bingkai 40 cm — **tidak terkalibrasi**, hanya perkiraan.

Buat penanda ArUco:

```bash
python scripts/generate_aruco.py --size-cm 5 --output data/aruco_5cm.png
```

Cetak dengan sisi fisik 5 cm, letakkan di samping makanan, lalu foto dari
sudut sedekat mungkin dengan tegak lurus bidang meja.

## Verifikasi halal

Basis data ada di `data/halal_registry.json`:

- status dasar per kelas (`HALAL`, `HARAM`, `SYUBHAT`);
- barcode contoh (fiktif, untuk pengujian alur);
- kata kunci bahan haram dan syubhat.

Aturan:

- Deteksi kelas haram tidak pernah diturunkan menjadi halal oleh barcode.
- Barcode dapat menaikkan status menjadi haram, atau memberi halal untuk
  produk kemasan yang nomor sertifikatnya terdaftar.
- Label bahan dengan kata kunci haram menghasilkan `HARAM`.
- Produk kemasan tanpa sertifikat terverifikasi tetap `SYUBHAT`.
- Deteksi dengan keyakinan di bawah ambang tidak diloloskan sebagai `HALAL`.

Untuk menghubungkan API resmi, set `HALAL_API_URL` ke endpoint yang menerima
`GET /lookup?barcode=...` dan membalas:

```json
{ "status": "HALAL", "product": "Nama produk", "certificate": "ID-SERTIFIKAT" }
```

Jika API gagal, sistem memakai basis data lokal.

## Verifikasi teks dan database Kemenag/BPJPH

`POST /verify-text` memeriksa nama produk, barcode, nomor sertifikat, pelaku
usaha, dan daftar bahan. Minimal satu field harus diisi.

```bash
curl -X POST http://127.0.0.1:8001/verify-text \
  -H "Content-Type: application/json" \
  -d '{"barcode":"8990000000001"}'
```

Urutan keputusan:

1. kata kunci haram pada nama/bahan → `HARAM`;
2. catatan Kemenag ditemukan dan sertifikat berlaku → `HALAL`;
3. sertifikat kedaluwarsa/dicabut → `SYUBHAT`;
4. barcode registry lokal (demo) → status lokal, tidak pernah diklaim resmi;
5. tanpa bukti → `SYUBHAT`.

`verified` bernilai `true` hanya bila catatan berasal dari sumber resmi dan
sertifikatnya masih berlaku. Snapshot contoh dan registry lokal tidak pernah
menghasilkan `verified: true`.

### Sumber data

| Variabel | Fungsi |
| --- | --- |
| `KEMENAG_SNAPSHOT` | Berkas JSON hasil impor ekspor resmi (luring) |
| `KEMENAG_API_URL` | Endpoint resmi yang Anda berwenang memakainya |
| `KEMENAG_API_KEY` | Token Bearer untuk endpoint tersebut |
| `KEMENAG_TIMEOUT` | Batas waktu HTTP dalam detik (bawaan 4) |
| `KEMENAG_API_OFFICIAL` | `false` bila endpoint bukan sumber resmi |

Kemenag/BPJPH tidak menyediakan API publik yang stabil untuk pencarian bebas.
Modul ini tidak melakukan scraping dan tidak mengarang data. Tanpa sumber
terkonfigurasi, pencarian kosong dan verifikasi menjadi `SYUBHAT` dengan
peringatan.

Endpoint API diharapkan membalas JSON list atau objek dengan kunci
`data`/`records`/`items`/`results`. Nama kolom boleh memakai alias seperti
`nomor_sertifikat`, `nama_produk`, `nama_pelaku_usaha`, `berlaku_sampai`, dan
`status_halal`.

### Impor ekspor resmi

```bash
python scripts/import_kemenag.py ekspor_halal.csv \
  --output data/kemenag_snapshot.json --official \
  --source "Ekspor SIHALAL BPJPH 2026-11-11"
```

Tanpa `--official`, snapshot ditandai `demo: true` dan antarmuka menampilkan
peringatan bahwa data bukan data resmi. Snapshot bawaan
`data/kemenag_snapshot.json` **adalah data contoh** (`official: false`,
`demo: true`) agar alur dapat diuji tanpa menyamar sebagai data resmi.

## Pelatihan model

Lihat `../training/data.yaml`. Tujuh kelas:

`daging_sapi`, `daging_babi`, `daging_ayam`, `sosis_babi`, `sosis_sapi`,
`alkohol_botol`, `makanan_kemasan`.

```bash
yolo segment train model=yolov8n-seg.pt data=training/data.yaml imgsz=640 epochs=100
cp runs/segment/train/weights/best.pt fastapi_service/weights/best.pt
```

## Pengujian

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Batas sistem

Sistem hanya membaca informasi visual. Bahan yang sudah menyatu dalam makanan
(lemak babi dalam adonan, alkohol dalam saus) tidak dapat dibuktikan dari foto.
Verifikasi teks juga hanya sekuat sumber datanya; snapshot contoh tidak boleh
diklaim sebagai verifikasi resmi. Hasil bukan pengganti uji laboratorium atau
sertifikasi BPJPH/LPPOM MUI.
