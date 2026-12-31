# SISTEM PENDUKUNG KEPUTUSAN KIP KULIAH — FDSS

## Identitas
- Nama: Delta Rahayu
- NIM: 2431006
- Institusi: Universitas Lembah Dempo

## Isi repositori
- `app.py`: aplikasi Streamlit empat portal (Publik, Pendaftar, Operator, Admin).
- `fdss_engine.py`: engine C1–C4, fuzzy inference 81 aturan, centroid, peringkat, sensitivitas, dan SAW.
- `rules_config.json`: konfigurasi bobot dan ambang kategori yang dibaca engine.
- `Data_Pendaftar_KIP_Bersih.xlsx`: dataset simulasi 80 kandidat.
- `hasil_demo_streamlit.csv`: hasil penilaian yang dihitung ulang dari engine yang sama dan aman untuk tampilan publik (tanpa NIK/nama).
- `UAS_Capstone_FDSS_KIP_Unived_2431006_Delta_Rahayu.ipynb`: notebook UAS yang memakai modul engine repositori ini.
- `Laporan_Evaluasi_Rekomendasi_UAS.md`: ringkasan audit, sensitivitas, komparasi SAW, dan rekomendasi.

## Metode dan proses
1. Pembersihan data tanpa menghapus baris kandidat.
2. Penilaian empat dimensi C1–C4.
3. Fungsi keanggotaan triangular/trapezoidal, inferensi 81 aturan, dan defuzzifikasi centroid.
4. Kandidat desil 5–10 diberi status GUGUR ADMINISTRATIF dan tidak memperoleh peringkat.
5. Kandidat valid diperingkatkan berdasarkan Indeks_Fuzzy dan Skor_Pakar.
6. Tiga skenario sensitivitas: baseline; ekonomi ×1,5 dan bobot kartu ×0,7; jarak ×2.
7. Perbandingan FDSS dan SAW pada dataset yang sama.

## Instalasi lokal
```bash
git clone https://github.com/rahyude3-sys/FDSS-KIP-KULIAH.git
cd FDSS-KIP-KULIAH
pip install -r requirements.txt
streamlit run app.py
```

## Menjalankan notebook di Google Colab
Buka notebook di atas, jalankan sel secara berurutan, dan izinkan akses Google Drive saat diminta. Notebook akan mengambil file engine, konfigurasi, dan dataset dari repositori GitHub ini agar perhitungan tidak menggunakan salinan logika yang berbeda.

## Catatan penting tentang data
Dataset berisi 80 kandidat simulasi untuk keperluan akademik, bukan data pendaftar KIP Kuliah yang sebenarnya. Hasil tidak boleh dipakai sebagai keputusan penerimaan resmi. Kuota final harus mengikuti alokasi resmi universitas dan verifikasi faktual.

## Catatan keamanan
Portal publik tidak menampilkan NIK/nama pada ringkasan hasil. Pemilihan portal pada versi ini masih berupa navigasi antarmuka, bukan autentikasi/otorisasi akun. Sebelum digunakan dengan data nyata, wajib ditambahkan login dan pembatasan akses per peran serta pengamanan penyimpanan dokumen.
