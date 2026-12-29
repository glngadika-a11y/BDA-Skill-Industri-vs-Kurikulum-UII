# Skill Industri vs Kurikulum S1 Informatika UII

Final project Big Data Analytics. Project ini menganalisis 14.260 lowongan kerja IT dengan PySpark untuk menjawab: **skill apa yang perlu ditambah, dipertahankan, atau dievaluasi dalam kurikulum S1 Informatika UII?**

## Hasil

- **Tambah (11 skill):** AI agents, LLM, RAG, TypeScript, React, Node.js, Next.js, AWS, Kubernetes, CI/CD, Rust.
- **Evaluasi:** Java, turun dari 7,4% (2023) ke 4,7% (2026) lowongan.
- **Pertahankan:** 15 skill, termasuk Python, SQL, JavaScript, dan machine learning.
- Model klasifikasi bidang kerja (Logistic Regression): akurasi 80,4%.

Pemetaan mata kuliah ke skill di `kamus.py` sebagian berasal dari informasi dan saran mahasiswa, jadi perlu dicocokkan dengan RPS.

## Menjalankan dashboard

```bash
python3 -m pip install pyspark==4.3.0 pandas==2.3.3 streamlit plotly wordcloud requests
python3 -m streamlit run 03_dashboard.py
```

Hasil analisis sudah ada di `output/`, jadi dashboard bisa langsung dibuka. Panduan lengkap: [CARA_MENJALANKAN.md](CARA_MENJALANKAN.md).

## Data

Folder `data/` tidak ikut diunggah karena terlalu besar. Untuk menjalankan ulang `02_analisis_pyspark.py`, siapkan:

- **Hacker News "Who is hiring?":** jalankan `01_ambil_data_hn.py`.
- **[LinkedIn Job Postings (Kaggle)](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings):** download, lalu taruh `postings.csv` di `data/linkedin/`.
- **[Kurikulum 2020 Informatika UII](https://informatics.uii.ac.id/sarjana/kurikulum-2020/):** sudah ditulis di `kamus.py`.

## Isi

| File | Fungsi |
| --- | --- |
| `01_ambil_data_hn.py` | Mengambil data lowongan Hacker News |
| `kamus.py` | Daftar skill, bidang kerja, dan mata kuliah |
| `02_analisis_pyspark.py` | Analisis PySpark: regresi linear, Logistic Regression, FP-Growth |
| `03_dashboard.py` | Dashboard Streamlit |
| `output/` | Hasil analisis |
| `Laporan_*`, `Slide_*` | Laporan dan slide presentasi |
