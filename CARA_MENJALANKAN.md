# Cara Menjalankan Project

Skill Industri vs Kurikulum S1 Informatika UII

## Cara cepat: cuma mau buka dashboard

Ini yang paling sering dipakai, misalnya saat presentasi. Hasil analisis sudah tersimpan, jadi tidak perlu menjalankan script lain.

**1. Buka aplikasi Terminal.**
Tekan `Cmd + Spasi`, ketik `Terminal`, lalu Enter.

**2. Masuk ke folder project.** Wajib setiap kali buka Terminal baru.

```bash
cd ~/Downloads/BDA-Skill-Industri-vs-Kurikulum-UII
```

**3. Jalankan dashboard.**

```bash
python3 -m streamlit run 03_dashboard.py
```

**4. Buka di browser:** http://localhost:8501 (biasanya terbuka sendiri).

**5. Kalau sudah selesai,** kembali ke Terminal dan tekan `Ctrl + C`.

> Jangan tutup Terminal selama dashboard dipakai. Kalau Terminal ditutup, dashboard ikut mati.

## Script mana yang perlu dijalankan?

| Kamu mau apa | Jalankan |
| --- | --- |
| Buka dashboard saja | `03_dashboard.py` |
| Habis mengubah `kamus.py` | `02_analisis_pyspark.py`, lalu buka atau refresh dashboard |
| Ambil data lowongan terbaru | `01_ambil_data_hn.py`, lalu `02_analisis_pyspark.py`, lalu dashboard |

`kamus.py` tidak perlu dijalankan. File itu hanya berisi daftar skill dan mata kuliah yang dibaca oleh script 02.

## Menjalankan semuanya dari awal

Jalankan satu per satu dan tunggu tiap perintah selesai. Pastikan sudah masuk ke folder project (langkah 2 di atas).

### Langkah 1: ambil data Hacker News (tidak wajib)

Datanya sudah ada di `data/hn_jobs.jsonl`, jadi langkah ini boleh dilewati.

> **Hati-hati:** script ini menimpa data lama. Angka hasil analisis bisa berubah dan jadi tidak sama dengan laporan dan slide. Buat cadangan dulu:

```bash
cp data/hn_jobs.jsonl data/hn_jobs_cadangan.jsonl
```

Lalu jalankan (butuh internet):

```bash
python3 01_ambil_data_hn.py
```

Selesai kalau muncul tulisan `TOTAL: ...`.

Untuk mengembalikan data lama:

```bash
cp data/hn_jobs_cadangan.jsonl data/hn_jobs.jsonl
```

### Langkah 2: analisis PySpark

```bash
python3 02_analisis_pyspark.py
```

Tunggu sekitar 1 menit. Peringatan `WARN` di awal itu normal. Selesai kalau muncul tulisan `Selesai`. Hasilnya tersimpan di folder `output/`.

### Langkah 3: buka dashboard

```bash
python3 -m streamlit run 03_dashboard.py
```

Kalau dashboard sudah terbuka dari tadi, cukup refresh browser.

## Kalau ada error

| Pesan error | Sebab | Solusi |
| --- | --- | --- |
| `File does not exist` atau `No such file or directory` | Belum masuk ke folder project | Jalankan perintah `cd` di langkah 2 |
| `No module named ...` | Library belum terpasang | Lihat bagian "Pasang di laptop lain" |
| `Port 8501 is already in use` | Dashboard sudah jalan di Terminal lain | Buka saja http://localhost:8501 |
| `Unable to locate a Java Runtime` atau `JAVA_GATEWAY_EXITED` | Java belum terpasang | Pasang Java 17 |
| Browser tidak bisa membuka `localhost:8501` | Dashboard mati | Ulangi langkah 2 dan 3 di "Cara cepat" |

## Pasang di laptop lain

Di laptop ini semuanya sudah terpasang, jadi bagian ini hanya untuk laptop lain.

1. Pasang Python 3 dan Java 17.
2. Pasang library:

```bash
python3 -m pip install pyspark==4.3.0 pandas==2.3.3 streamlit plotly wordcloud requests
```

3. Salin folder project. Kalau folder `data/` tidak ikut disalin, dashboard tetap bisa dibuka asalkan folder `output/` ada. Untuk menjalankan script 02, siapkan dulu datanya:
   - Hacker News: jalankan `01_ambil_data_hn.py`.
   - LinkedIn: download dari https://www.kaggle.com/datasets/arshkon/linkedin-job-postings, lalu taruh `postings.csv` di `data/linkedin/`.

## Isi folder

| File / folder | Isi |
| --- | --- |
| `01_ambil_data_hn.py` | Mengambil data lowongan Hacker News |
| `kamus.py` | Daftar 48 skill, 7 bidang kerja, dan mata kuliah UII |
| `02_analisis_pyspark.py` | Semua analisis PySpark |
| `03_dashboard.py` | Dashboard Streamlit |
| `data/` | Data mentah (Hacker News dan LinkedIn) |
| `output/` | Hasil analisis yang dibaca dashboard |
| `Laporan_...docx` / `.pdf` | Laporan |
| `Slide_...pptx` | Slide presentasi |
