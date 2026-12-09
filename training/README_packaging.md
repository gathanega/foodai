# Model deteksi elemen kemasan halal

Model ini **bukan** penentu halal/haram. Tugasnya hanya menemukan elemen
penting pada foto kemasan, lalu hasilnya diteruskan ke verifikasi
Kemenag/BPJPH yang sudah ada di layanan FastAPI:

```
foto kemasan
  → deteksi elemen (logo halal, QR, barcode, label komposisi, label gizi)
  → QR/barcode dibaca (BarcodeDetector di browser atau OpenCV di server)
  → nomor sertifikat / barcode / nama produk dicek ke snapshot atau API resmi
  → status HALAL / HARAM / SYUBHAT + sumber data
```

Karena itu model cukup memakai **deteksi kotak (YOLOv8 detect)**, bukan
klasifikasi halal/haram dan bukan OCR.

## Lima kelas target

| ID | Kelas | Yang dilingkari | Catatan |
| --- | --- | --- | --- |
| 0 | `logo_halal` | Seluruh logo halal Indonesia (BPJPH/MUI) | Logo lama MUI dan logo baru BPJPH dianggap satu kelas. |
| 1 | `qr_code` | Kotak QR utuh | Bisa dibantu auto-label OpenCV. |
| 2 | `barcode` | Garis barcode + angka di bawahnya | Bisa dibantu auto-label OpenCV. |
| 3 | `label_komposisi` | Blok teks "Komposisi/Ingredients" | Harus manual; bentuknya bebas. |
| 4 | `label_gizi` | Tabel Informasi Nilai Gizi | Harus manual; sering berupa tabel putih. |

Kelas sengaja sedikit supaya anotasi cepat dan evaluasi mudah. Jangan
menambah kelas "halal" atau "haram" di model ini: keputusan akhir tetap
diambil dari data resmi dan aturan bahan, bukan dari tebakan gambar.

## Aturan anotasi

1. Satu kotak untuk satu elemen. Jangan menggabungkan logo dan QR dalam
   satu kotak.
2. Kotak harus mengikuti tepi elemen, bukan seluruh kemasan. Beri margin
   sekitar 2–4 piksel.
3. Jika elemen terpotong di tepi foto, tetap anotasi bagian yang terlihat
   selama masih dikenali.
4. Jika logo halal buram atau tertutup stiker harga, **jangan** dianotasi.
   Lebih baik gambar negatif daripada label salah.
5. Satu gambar boleh punya banyak objek dan banyak kelas, termasuk dua
   logo halal pada sisi kemasan yang berbeda.
6. Simpan satu berkas `.txt` per gambar. Nama berkas label harus sama
   dengan nama gambar. Berkas kosong berarti gambar negatif (tidak ada
   elemen yang dianotasi) dan tetap berguna untuk mengurangi false positive.
7. Jangan menyalin gambar yang sama ke train dan val. Satu produk cukup
   masuk salah satu split saja.

Format label YOLO (koordinat ternormalisasi 0..1):

```
<class_id> <x_center> <y_center> <width> <height>
```

Contoh:

```
0 0.512000 0.221000 0.118000 0.196000
1 0.322641 0.192448 0.173925 0.130741
3 0.500000 0.731000 0.720000 0.148000
```

Alat anotasi yang nyaman: Label Studio, CVAT, Roboflow, atau
[labelImg](https://github.com/heartexlabs/labelImg) dengan mode YOLO.

## Struktur folder

```
training/
├── packaging_data.yaml                 # daftar kelas + path dataset
├── prepare_packaging_dataset.py        # validasi, hitung kelas, split
├── autolabel_packaging.py              # prelabel QR/barcode (OpenCV)
├── train_packaging.py                  # pembungkus training Ultralytics
├── weights/yolov8n.pt                  # bobot awal untuk transfer learning
├── requirements-training.txt
└── packaging_dataset/
    ├── inbox/                          # foto mentah, belum dianotasi
    ├── images/all/                     # gambar siap anotasi
    ├── labels/all/                     # label YOLO hasil anotasi
    ├── images/{train,val}/             # hasil split
    ├── labels/{train,val}/
    └── prelabels/                      # usulan label QR/barcode
        └── preview/                    # gambar dengan kotak deteksi
```

Alur kerja:

1. Kumpulkan foto ke `inbox/`.
2. Salin ke `images/all/`, lalu anotasi dan simpan label ke `labels/all/`.
3. Untuk QR/barcode, jalankan auto-label sebagai titik awal.
4. Validasi, lalu split ke `train`/`val`.
5. Latih, evaluasi, dan salin bobot ke `fastapi_service/weights/packaging.pt`.

## Menjalankan auto-label QR/barcode

Dari root proyek:

```bash
python training/autolabel_packaging.py --preview
```

Hasil:

- `packaging_dataset/prelabels/<nama>.txt` berisi kelas 1 dan 2.
- `packaging_dataset/prelabels/preview/<nama>.jpg` memperlihatkan kotak
  yang terdeteksi.

Periksa selalu hasilnya. Detector OpenCV bisa gagal pada barcode yang
miring, buram, atau tertutup pantulan. Setelah diperiksa, gabungkan baris
dari prelabel ke label manual di `labels/all/`.

## Validasi dan split dataset

```bash
python training/prepare_packaging_dataset.py --check
python training/prepare_packaging_dataset.py --check --strict
python training/prepare_packaging_dataset.py --split --val-fraction 0.2
```

`--check` menampilkan jumlah gambar, label, gambar negatif, serta jumlah
instance per kelas. `--strict` keluar dengan kode 1 jika ada label hilang
atau tidak valid, cocok untuk CI.

`--split` memindahkan (menyalin) `images/all` + `labels/all` ke
`images/train`, `images/val`, dan folder label pasangannya. Gunakan
`--force` untuk menimpa hasil split sebelumnya.

## Pelatihan

Pasang dependensi training (butuh Ultralytics, PyTorch, dan PyYAML):

```bash
# Tanpa GPU: pasang PyTorch CPU lebih dulu (lebih kecil dari paket CUDA)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r training/requirements-training.txt
```

Dengan GPU NVIDIA, lewati baris pertama dan gunakan indeks CUDA yang
sesuai, misalnya `--index-url https://download.pytorch.org/whl/cu124`.

Latih model:

```bash
python training/train_packaging.py --epochs 100 --imgsz 640 --batch 16
```

Opsi penting:

| Opsi | Arti |
| --- | --- |
| `--model training/weights/yolov8n.pt` | Bobot awal (bawaan; n = paling ringan). |
| `--epochs 100` | Jumlah epoch maksimum. |
| `--patience 30` | Berhenti lebih awal bila mAP tidak naik. |
| `--imgsz 640` | Ukuran input. Naikkan bila logo halal sangat kecil. |
| `--device 0` | GPU pertama; kosongkan untuk otomatis. |
| `--no-copy` | Jangan salin `best.pt` ke `fastapi_service/weights/`. |

Skrip menulis salinan `packaging_data.yaml` dengan path absolut agar
training tidak bergantung pada direktori kerja. Bobot terbaik otomatis
disalin ke `fastapi_service/weights/packaging.pt`.

## Target data dan metrik

Jumlah minimum yang realistis:

| Tahap | Gambar | Instance per kelas |
| --- | --- | --- |
| Uji pipeline | 20–40 | 5–10 |
| Prototipe | 150 | 60–100 |
| Layak demo | 300–500 | 150–300 |
| Layak produksi | 1.000+ | 500+ |

Angka ini bukan jaminan. Yang lebih penting adalah variasi: merek berbeda,
sudut foto, pencahayaan, kemasan mengkilap, logo kecil, dan kamera ponsel
yang berbeda.

Metrik yang dipantau setelah training:

- **mAP50** dan **mAP50-95** per kelas.
- **Precision** dan **Recall** untuk `logo_halal`, karena elemen inilah
  yang paling menentukan alur verifikasi.
- **Recall kelas minoritas** seperti `label_gizi`; jangan hanya melihat
  rata-rata.
- Confusion matrix dan contoh false positive pada gambar negatif.

Target awal yang wajar untuk prototipe: mAP50 ≥ 0,70 dan recall
`logo_halal` ≥ 0,85 pada set validasi. Jika recall logo halal rendah,
turunkan ambang keyakinan saat inferensi, tetapi tetap tampilkan status
SYUBHAT ketika bukti tidak cukup.

## Hasil uji pipeline (12 November 2026)

Training pernah dijalankan untuk memastikan seluruh pipeline bekerja. Ini
**bukan model yang layak dipakai**:

| Item | Nilai |
| --- | --- |
| Gambar | 2 (satu train, satu val) |
| Anotasi | 3 `logo_halal`, 1 `qr_code` |
| Kelas kosong | `barcode`, `label_komposisi`, `label_gizi` |
| Model awal | `yolov8n.pt` |
| Epoch / ukuran | 5 / 320 px |
| Perangkat | CPU (Intel Core i5-10310U), tanpa GPU |
| Ultralytics / Torch | 8.4.211 / 2.9.1+cpu |

Perintah yang dipakai:

```bash
python training/train_packaging.py \
  --epochs 5 --imgsz 320 --batch 1 --workers 0 \
  --device cpu --patience 50 --name smoke-2img --no-copy
```

Hasil tersimpan di `runs/packaging/smoke-2img/` (bobot `best.pt` dan
`last.pt`, `results.csv`, kurva, confusion matrix). Metrik validasi:

```
precision  0.000
recall     0.000
mAP50      0.000
mAP50-95   0.000
```

Semua metrik nol karena model hanya melihat satu gambar dan satu instance
per kelas pada validasi. Prediksi dengan ambang rendah memang
menghasilkan kotak, tetapi itu false positive dan tidak boleh dipakai.
Bobot ini sengaja **tidak** disalin ke `fastapi_service/weights/packaging.pt`.

Kesimpulan: pipeline instalasi, anotasi, split, training, validasi, dan
penyimpanan bobot sudah berjalan. Kualitas model belum ada; lanjutkan
dengan mengumpulkan dan menganotasi dataset sesuai target di atas.

## Keterbatasan penting

- **Dua gambar contoh belum cukup untuk training.** Keduanya hanya
  contoh format dan uji skrip. Melatih model dengan data sebesar itu akan
  menghasilkan model yang menghafal dua foto tersebut.
- Model ini tidak membaca teks. Nomor sertifikat dan daftar bahan harus
  berasal dari barcode/QR atau input pengguna.
- Logo halal pada kemasan bisa palsu atau kedaluwarsa. Keberadaan logo
  tidak sama dengan sertifikat yang masih berlaku.
- Foto kemasan yang sangat miring, gelap, atau memantulkan cahaya akan
  menurunkan akurasi. Arahkan pengguna untuk mengambil foto tegak lurus.
- Dataset harus dikurasi. Jangan mengunduh gambar acak tanpa memeriksa
  hak pakai dan kualitas labelnya.
- Model tidak boleh dipakai untuk mengklaim sertifikasi. Hasil akhir tetap
  merujuk pada data Kemenag/BPJPH atau label resmi produk.
