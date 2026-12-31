# LAPORAN EVALUASI DAN REKOMENDASI UAS

**Delta Rahayu — 2431006**  
**Universitas Lembah Dempo**

## 1. Ringkasan eksekutif

Evaluasi dilakukan pada dataset simulasi sebanyak 80 kandidat. Engine FDSS repositori menghitung empat dimensi C1–C4, menjalankan inferensi fuzzy, dan menghasilkan nilai centroid pada rentang 0–1. Sebanyak 16 kandidat berstatus GUGUR ADMINISTRATIF karena desil DTSEN 5–10; 64 kandidat lainnya memperoleh peringkat. Data ini bersifat simulasi dan tidak mewakili pendaftar atau penerima KIP Kuliah sebenarnya.

Distribusi kategori pada kandidat yang lolos administrasi adalah: LAYAK: 42, DIPERTIMBANGKAN: 13, SANGAT LAYAK: 7, KURANG LAYAK: 2. Kelompok SANGAT LAYAK dan LAYAK menjadi prioritas pemeringkatan awal, sedangkan 13 kandidat DIPERTIMBANGKAN perlu diverifikasi secara faktual sebelum keputusan. Karena dokumen dataset tidak memuat alokasi kuota resmi universitas, laporan ini tidak menetapkan angka kuota final; pimpinan perlu menerapkan kuota resmi pada daftar peringkat yang sah setelah verifikasi.

Analisis sensitivitas menunjukkan bahwa perubahan bobot ekonomi dan jarak memengaruhi urutan kandidat dengan tingkat stabilitas berbeda. Korelasi Spearman baseline terhadap skenario ekonomi adalah 0.8425, sedangkan terhadap skenario jarak adalah 0.9738. Hasil ini menunjukkan bahwa peningkatan faktor ekonomi berdampak lebih besar terhadap perubahan urutan dibandingkan penggandaan bobot jarak pada dataset ini.

Perbandingan FDSS dan SAW menghasilkan korelasi Spearman 0.9223, namun kesamaan metode tidak berarti seluruh posisi identik. Contohnya, kandidat KIP2026-0015 berada pada peringkat FDSS 1 dan peringkat SAW 13; kandidat KIP2026-0044 berada pada peringkat FDSS 16 dan SAW 2. Perbedaan ini perlu ditinjau dengan memeriksa kontribusi tiap dimensi dan aturan fuzzy, bukan dianggap bukti otomatis bahwa salah satu metode selalu lebih adil.

## 2. Audit arsitektur dan logika

Pada versi engine GitHub yang diselaraskan ini, fungsi C1 menghitung skor maksimum secara dinamis dari `bobot_khusus`: jumlah bobot aktif DTSEN, KIP, KKS, dan bobot desil maksimum. Bentuk umumnya adalah `SKOR_MIN = Σ min(S_i)` dan `SKOR_MAX = Σ max(S_i)`, dengan `S_i` merupakan rentang skor setiap kriteria yang benar-benar dibaca dari konfigurasi. Normalisasi dilakukan dengan `(skor - SKOR_MIN) / (SKOR_MAX - SKOR_MIN)` dan perlu menangani penyebut nol. Nilai konstan seperti 115 dan 810 berbahaya karena perubahan bobot atau penambahan kriteria tidak ikut mengubah batas normalisasi. Untuk seluruh dimensi, tabel skor C2–C4 yang saat ini masih berupa konstanta Python perlu dipindahkan ke JSON bila dosen mengharuskan seluruh batas dibaca dinamis dari konfigurasi.

FDSS lebih sesuai untuk data yang memiliki batas kategori tidak tegas, misalnya rentang penghasilan dan kondisi fisik hunian. Membership function memungkinkan nilai transisi dan aturan inferensi menggabungkan empat dimensi, sedangkan SAW merata-ratakan skor crisp sehingga perbedaan dekat batas kategori dapat tersembunyi. TOPSIS membandingkan jarak terhadap solusi ideal; hasilnya sensitif pada normalisasi dan titik ideal. FDSS tetap bergantung pada kualitas aturan pakar sehingga perlu validasi lapangan.

## 3. Top-10 setiap skenario

### Baseline

| No_Pendaftaran   |   Indeks_Fuzzy |   Skor_Pakar | Kategori_Fuzzy   |   Peringkat |
|:-----------------|---------------:|-------------:|:-----------------|------------:|
| KIP2026-0015     |       0.805011 |        64.24 | SANGAT LAYAK     |           1 |
| KIP2026-0077     |       0.791452 |        70.97 | SANGAT LAYAK     |           2 |
| KIP2026-0079     |       0.784181 |        69.31 | SANGAT LAYAK     |           3 |
| KIP2026-0074     |       0.773549 |        67.85 | SANGAT LAYAK     |           4 |
| KIP2026-0001     |       0.758725 |        67.33 | SANGAT LAYAK     |           5 |
| KIP2026-0028     |       0.757545 |        65.42 | SANGAT LAYAK     |           6 |
| KIP2026-0068     |       0.75214  |        68.26 | SANGAT LAYAK     |           7 |
| KIP2026-0016     |       0.725287 |        64.2  | LAYAK            |           8 |
| KIP2026-0053     |       0.72487  |        63.44 | LAYAK            |           9 |
| KIP2026-0047     |       0.721754 |        67.57 | LAYAK            |          10 |
### Ekonomi

| No_Pendaftaran   |   Indeks_Fuzzy |   Skor_Pakar | Kategori_Fuzzy   |   Peringkat |
|:-----------------|---------------:|-------------:|:-----------------|------------:|
| KIP2026-0015     |       0.805011 |        70.93 | SANGAT LAYAK     |           1 |
| KIP2026-0068     |       0.801757 |        74.77 | SANGAT LAYAK     |           2 |
| KIP2026-0047     |       0.794971 |        76.76 | SANGAT LAYAK     |           3 |
| KIP2026-0006     |       0.794971 |        69.11 | SANGAT LAYAK     |           4 |
| KIP2026-0077     |       0.791452 |        75.29 | SANGAT LAYAK     |           5 |
| KIP2026-0026     |       0.791452 |        72.32 | SANGAT LAYAK     |           6 |
| KIP2026-0079     |       0.784181 |        75.13 | SANGAT LAYAK     |           7 |
| KIP2026-0074     |       0.773549 |        73.04 | SANGAT LAYAK     |           8 |
| KIP2026-0017     |       0.745134 |        68.46 | LAYAK            |           9 |
| KIP2026-0001     |       0.738712 |        74.78 | LAYAK            |          10 |
### Jarak

| No_Pendaftaran   |   Indeks_Fuzzy |   Skor_Pakar | Kategori_Fuzzy   |   Peringkat |
|:-----------------|---------------:|-------------:|:-----------------|------------:|
| KIP2026-0015     |       0.803398 |        64.44 | SANGAT LAYAK     |           1 |
| KIP2026-0077     |       0.798395 |        70.14 | SANGAT LAYAK     |           2 |
| KIP2026-0079     |       0.787829 |        68.89 | SANGAT LAYAK     |           3 |
| KIP2026-0074     |       0.784499 |        66.81 | SANGAT LAYAK     |           4 |
| KIP2026-0075     |       0.738497 |        60.49 | LAYAK            |           5 |
| KIP2026-0016     |       0.725287 |        64.62 | LAYAK            |           6 |
| KIP2026-0047     |       0.721754 |        65.9  | LAYAK            |           7 |
| KIP2026-0028     |       0.71648  |        64.17 | LAYAK            |           8 |
| KIP2026-0001     |       0.715496 |        66.28 | LAYAK            |           9 |
| KIP2026-0011     |       0.705774 |        63.47 | LAYAK            |          10 |

## 4. Sensitivitas dan Spearman

| Perbandingan                           |   Spearman_Rho |
|:---------------------------------------|---------------:|
| Baseline vs Afirmasi Ekonomi           |       0.84251  |
| Baseline vs Afirmasi Wilayah Terpencil |       0.973844 |

Skenario yang diuji sesuai ketentuan: (1) baseline; (2) faktor bobot ekonomi 1,5 dan faktor bobot kartu KIP/KKS 0,7; (3) faktor bobot jarak 2,0. Seluruh skenario dijalankan pada dataset yang sama dan melalui fungsi `analisis_sensitivitas` di `fdss_engine.py`.

## 5. Perbandingan FDSS dan SAW

Spearman FDSS terhadap SAW: **0.9223**. Contoh rank reversal yang jelas:

| No_Pendaftaran   |   Peringkat_FDSS |   Peringkat_SAW |   Indeks_Fuzzy |   Skor_SAW |   Selisih_Peringkat_SAW_minus_FDSS |
|:-----------------|-----------------:|----------------:|---------------:|-----------:|-----------------------------------:|
| KIP2026-0015     |                1 |              13 |       0.805011 |   0.642361 |                                 12 |
| KIP2026-0016     |                8 |              14 |       0.725287 |   0.642014 |                                  6 |
| KIP2026-0053     |                9 |              16 |       0.72487  |   0.634375 |                                  7 |
| KIP2026-0009     |               11 |               4 |       0.718033 |   0.684722 |                                 -7 |
| KIP2026-0075     |               12 |              18 |       0.710979 |   0.625694 |                                  6 |
| KIP2026-0020     |               15 |              29 |       0.705774 |   0.601736 |                                 14 |
| KIP2026-0044     |               16 |               2 |       0.700808 |   0.701389 |                                -14 |
| KIP2026-0062     |               17 |              30 |       0.69015  |   0.598958 |                                 13 |

SAW menggunakan rata-rata aritmetika empat indeks C1–C4, sedangkan FDSS menggunakan agregasi fuzzy dan defuzzifikasi centroid. Karena mekanisme agregasinya berbeda, kandidat dengan profil kriteria yang tidak seimbang dapat berpindah posisi. Analisis kasus harus tetap mengacu pada data tiap kandidat dan validasi pakar.

## 6. Rekomendasi kebijakan

1. Terapkan kuota final sesuai alokasi resmi universitas; urutkan kandidat yang lolos administrasi berdasarkan peringkat FDSS dan gunakan skor pakar sebagai pemecah seri.
2. Lakukan visitasi rumah dan verifikasi dokumen untuk seluruh kandidat kategori DIPERTIMBANGKAN, serta kandidat yang memiliki data tidak diketahui atau nilai kriteria yang tidak terpetakan.
3. Pertahankan status GUGUR ADMINISTRATIF untuk desil 5–10 tanpa menghapus baris data atau mencampurkannya dalam peringkat kandidat valid.
4. Validasi bobot dan aturan fuzzy bersama tim seleksi sebelum keputusan resmi. Dataset yang digunakan di sini adalah simulasi, sehingga angka dan nama kandidat hanya untuk demonstrasi akademik.

## 7. Batasan implementasi

Aplikasi Streamlit menyediakan empat portal, SQLite WAL, audit trail, backup, What-If kategori, dan evaluasi ulang batch. Namun pemilihan portal saat ini belum merupakan autentikasi akun peran. Jangan gunakan data nyata sebelum mekanisme login/otorisasi, perlindungan dokumen, dan kontrol akses ditambahkan.
