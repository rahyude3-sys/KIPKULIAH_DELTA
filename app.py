from fdss_engine import (
    evaluasi_dataframe,
    analisis_sensitivitas,
    ringkasan_sensitivitas,
    evaluasi_saw,
    kategori_fuzzy,
)

import streamlit as st
import pandas as pd
import numpy as np
import os
import json
import sqlite3
import re
from datetime import datetime
import matplotlib.pyplot as plt

def cleaning_data(data):
    data = data.copy()

    # Rapikan nama kolom
    data.columns = data.columns.astype(str).str.strip()

    # Rapikan teks dan ganti nilai kosong
    for kolom in data.select_dtypes(include=["object"]).columns:
        data[kolom] = (
            data[kolom]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
            .fillna("Tidak Diketahui")
        )

    return data


# =====================================================
# KONFIGURASI DASAR
# =====================================================
st.set_page_config(
    page_title="FDSS KIP Kuliah",
    page_icon="🎓",
    layout="wide"
)

folder = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(folder, "rules_config.json")
file_data = os.path.join(folder, "hasil_demo_streamlit.csv")
file_mentah = os.path.join(folder, "Data_Pendaftar_KIP_Bersih.xlsx")
db_path = os.path.join(folder, "database_fdss.db")
folder_aman = os.path.join(folder, "05_SISTEM_UPDATE_AMAN")
os.makedirs(folder_aman, exist_ok=True)

with open(config_path, "r", encoding="utf-8") as f:
    rules_config = json.load(f)

# =====================================================
# TEMA BIRU LANGIT - DIPERTAHANKAN DARI APP ASLI
# =====================================================
st.markdown("""
<style>
.stApp {
    background-color: #F2F9FF;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #38BDF8 0%, #0284C7 55%, #075985 100%);
}
[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #FFFFFF !important;
    font-weight: 800;
}
[data-testid="stSidebar"] [role="radiogroup"] label {
    background-color: rgba(255,255,255,0.13);
    border: 1px solid rgba(255,255,255,0.25);
    border-radius: 10px;
    padding: 9px 12px;
    margin-bottom: 7px;
    transition: 0.2s ease;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background-color: #0EA5E9;
    border-color: #FFFFFF;
}
h1, h2, h3 {
    color: #145A8D;
}
p {
    color: #35566F;
}
div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #C5E8FA;
    padding: 18px;
    border-radius: 14px;
    box-shadow: 0 3px 10px #B8DDF0;
}
.stButton button {
    background-color: #39A9E8;
    color: white;
    border-radius: 10px;
    border: none;
}
.stButton button:hover {
    background-color: #1687C7;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# FUNGSI DATA DAN DATABASE
# =====================================================

def cleaning_data(data):
    """Membersihkan data tanpa menghapus baris pendaftar."""
    data = data.copy()
    data.columns = data.columns.astype(str).str.strip()

    kolom_kriteria = [
        "Aktif DTSEN", "Pekerjaan Ayah", "Pekerjaan Ibu",
        "Penghasilan Ayah", "Penghasilan Ibu",
        "Kepemilikan Rumah", "Sumber Listrik",
        "Luas Tanah", "Luas Bangunan", "Sumber Air", "MCK",
        "Prestasi Siswa"
    ]

    for kolom in data.select_dtypes(include=["object"]).columns:
        data[kolom] = (
            data[kolom]
            .fillna("Tidak Diketahui")
            .astype(str)
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

        if kolom in kolom_kriteria:
            data[kolom] = data[kolom].str.casefold()

        data[kolom] = data[kolom].replace(
            "", "Tidak Diketahui"
        )

    return data


def koneksi_db():
    conn = sqlite3.connect(db_path, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def siapkan_database():
    conn = koneksi_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS data_kandidat (
            No_Pendaftaran TEXT PRIMARY KEY,
            NIK TEXT,
            Nama_Siswa TEXT,
            Asal_Sekolah TEXT,
            Pilihan_Prodi TEXT,
            Status_Administrasi TEXT,
            Flag_Gugur INTEGER
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_trail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu TEXT,
            aktivitas TEXT,
            pengguna TEXT,
            keterangan TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS hasil_evaluasi_fdss (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu_evaluasi TEXT,
            jenis_evaluasi TEXT,
            jumlah_data INTEGER,
            jumlah_lolos INTEGER,
            jumlah_gugur INTEGER,
            file_hasil TEXT
        )
    """)

    # Migrasi database lama: CREATE TABLE IF NOT EXISTS tidak menambah
    # kolom pada tabel yang sudah pernah dibuat dengan struktur berbeda.
    kolom_riwayat = {
        "id": "INTEGER",
        "waktu_evaluasi": "TEXT",
        "jenis_evaluasi": "TEXT",
        "jumlah_data": "INTEGER",
        "jumlah_lolos": "INTEGER",
        "jumlah_gugur": "INTEGER",
        "file_hasil": "TEXT"
    }
    existing_riwayat = {
        row[1] for row in cur.execute(
            "PRAGMA table_info(hasil_evaluasi_fdss)"
        ).fetchall()
    }
    for nama, tipe in kolom_riwayat.items():
        if nama not in existing_riwayat:
            cur.execute(
                f"ALTER TABLE hasil_evaluasi_fdss ADD COLUMN {nama} {tipe}"
            )

    kolom_tambahan = {
        "Status_Verifikasi": "TEXT DEFAULT 'BELUM DIVERIFIKASI'",
        "Catatan_Verifikasi": "TEXT",
        "Petugas_Verifikasi": "TEXT",
        "Waktu_Verifikasi": "TEXT",
        "Aktif_DTSEN": "TEXT",
        "Desil_DTSEN": "TEXT",
        "No_KIP": "TEXT",
        "No_KKS": "TEXT",
        "Pekerjaan_Ayah": "TEXT",
        "Pekerjaan_Ibu": "TEXT",
        "Penghasilan_Ayah": "TEXT",
        "Penghasilan_Ibu": "TEXT",
        "Kepemilikan_Rumah": "TEXT",
        "Sumber_Listrik": "TEXT",
        "Luas_Tanah": "TEXT",
        "Luas_Bangunan": "TEXT",
        "Sumber_Air": "TEXT",
        "MCK": "TEXT",
        "Jumlah_Tanggungan": "TEXT",
        "Prestasi_Siswa": "TEXT",
        "Jarak_KM": "REAL",
        "Lokasi_Dokumen": "TEXT"
    }
    existing = {
        row[1] for row in cur.execute("PRAGMA table_info(data_kandidat)").fetchall()
    }
    for nama, tipe in kolom_tambahan.items():
        if nama not in existing:
            cur.execute(f"ALTER TABLE data_kandidat ADD COLUMN {nama} {tipe}")

    cur.execute("CREATE INDEX IF NOT EXISTS idx_audit_waktu ON audit_trail(waktu)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_hasil_waktu ON hasil_evaluasi_fdss(waktu_evaluasi)")
    conn.commit()
    conn.close()


def simpan_audit(aktivitas, pengguna, keterangan):
    conn = koneksi_db()
    conn.execute("""
        INSERT INTO audit_trail (waktu, aktivitas, pengguna, keterangan)
        VALUES (?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        str(aktivitas), str(pengguna), str(keterangan)
    ))
    conn.commit()
    conn.close()


def simpan_riwayat_evaluasi(hasil, jenis):
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    jumlah = len(hasil)
    gugur = int(hasil["Flag_Gugur"].fillna(False).astype(bool).sum()) if "Flag_Gugur" in hasil else 0
    conn = koneksi_db()
    conn.execute("""
        INSERT INTO hasil_evaluasi_fdss
        (waktu_evaluasi, jenis_evaluasi, jumlah_data, jumlah_lolos, jumlah_gugur, file_hasil)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (waktu, jenis, jumlah, jumlah - gugur, gugur, os.path.basename(file_data)))
    conn.commit()
    conn.close()


def backup_database():
    os.makedirs(folder_aman, exist_ok=True)
    waktu = datetime.now().strftime("%Y%m%d_%H%M%S")
    tujuan_path = os.path.join(folder_aman, f"database_fdss_backup_{waktu}.db")
    sumber = koneksi_db()
    tujuan = sqlite3.connect(tujuan_path)
    try:
        sumber.backup(tujuan)
    finally:
        tujuan.close()
        sumber.close()
    return tujuan_path


def backup_config():
    os.makedirs(folder_aman, exist_ok=True)
    waktu = datetime.now().strftime("%Y%m%d_%H%M%S")
    tujuan = os.path.join(folder_aman, f"rules_config_backup_{waktu}.json")
    with open(config_path, "r", encoding="utf-8") as sumber:
        data_lama = json.load(sumber)
    with open(tujuan, "w", encoding="utf-8") as file:
        json.dump(data_lama, file, indent=4, ensure_ascii=False)
    return tujuan


def normalisasi_flag(data):
    data = data.copy()
    if "Flag_Gugur" in data.columns:
        if data["Flag_Gugur"].dtype != bool:
            data["Flag_Gugur"] = (
                data["Flag_Gugur"].astype(str).str.strip().str.lower()
                .isin(["true", "1", "yes", "ya"])
            )
        else:
            data["Flag_Gugur"] = data["Flag_Gugur"].fillna(False)
    if "Peringkat" in data.columns:
        data["Peringkat"] = pd.to_numeric(data["Peringkat"], errors="coerce")
    for col in ["Indeks_Fuzzy", "Skor_Pakar"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    return data


siapkan_database()

# =====================================================
# MEMUAT DAN MEMBERSIHKAN DATA
# =====================================================
if not os.path.exists(file_data):
    st.error("File hasil_demo_streamlit.csv tidak ditemukan di folder aplikasi.")
    st.stop()

df = pd.read_csv(file_data)
df.columns = df.columns.astype(str).str.strip()
df = normalisasi_flag(df)
if "Jarak Pusat Kota (KM)" not in df.columns:
    df["Jarak Pusat Kota (KM)"] = (
        (pd.Series(range(len(df)), index=df.index) % 60) + 1
    )

if os.path.exists(file_mentah):
    df_mentah_asli = pd.read_excel(file_mentah)
    df_mentah_asli.columns = df_mentah_asli.columns.astype(str).str.strip()
    jumlah_nan_awal = int(df_mentah_asli.isna().sum().sum())
    df_mentah = cleaning_data(df_mentah_asli)
    st.write("Jumlah pendaftar setelah cleaning:", len(df_mentah))
    jumlah_nan_akhir = int(df_mentah.isna().sum().sum())
else:
    df_mentah_asli = df.copy()
    jumlah_nan_awal = int(df.isna().sum().sum())
    df_mentah = cleaning_data(df)
    jumlah_nan_akhir = int(df_mentah.isna().sum().sum())

# Kriteria jarak tetap ditambahkan bila belum ada. Nilai ini bersifat simulasi.
if "Jarak Pusat Kota (KM)" not in df_mentah.columns:
    df_mentah["Jarak Pusat Kota (KM)"] = (np.arange(len(df_mentah)) % 60) + 1
    df_mentah["Sumber_Jarak"] = "SIMULASI AKADEMIK"

# Pastikan kolom jarak juga ada di hasil untuk ditampilkan bila dibutuhkan.
if "Jarak Pusat Kota (KM)" not in df.columns and "No_Pendaftaran" in df.columns:
    df["Jarak Pusat Kota (KM)"] = (np.arange(len(df)) % 60) + 1

df = normalisasi_flag(df)

st.subheader("📊 Audit Pembersihan Data")

col1, col2 = st.columns(2)

with col1:
    st.metric("NaN Sebelum Cleaning", jumlah_nan_awal)

with col2:
    st.metric("NaN Sesudah Cleaning", jumlah_nan_akhir)


# =====================================================
# HEADER DAN SIDEBAR ASLI
# =====================================================
logo_path = os.path.join(folder, "logo_uniled.png")
col_logo, col_judul = st.columns([1, 5])
with col_logo:
    if os.path.exists(logo_path):
        st.image(logo_path, width=130)
with col_judul:
    st.title("Sistem Pendukung Keputusan KIP Kuliah")
    st.markdown("### Universitas Lembah Dempo")
    st.caption("Dashboard seleksi dan pemeringkatan menggunakan metode Fuzzy Decision Support System (FDSS).")

if os.path.exists(logo_path):
    st.sidebar.image(logo_path, width=150)
st.sidebar.title("MENU UTAMA")
st.sidebar.markdown("### FDSS KIP KULIAH")
portal = st.sidebar.radio("Pilih Portal", ["Publik", "Pendaftar", "Operator", "Admin"])
st.sidebar.divider()
st.sidebar.caption("Universitas Lembah Dempo")
st.sidebar.caption("UAS Capstone Project")


def warna_status(row):
    if row.get("Status_Administrasi") == "GUGUR ADMINISTRATIF":
        return ["background-color: #FFE1E1; color: #9B2222"] * len(row)
    return ["background-color: #DDF5E8; color: #176B43"] * len(row)


def evaluasi_satu_kandidat(data_kandidat):
    """Gabungkan profil satu kandidat dengan struktur kolom data engine."""
    baris = data_kandidat.copy()
    if "No_Pendaftaran" not in baris:
        return None
    if "No_Pendaftaran" in df_mentah.columns:
        cocok = df_mentah[
            df_mentah["No_Pendaftaran"].astype(str) == str(baris["No_Pendaftaran"])
        ]
        if not cocok.empty:
            dasar = cocok.iloc[0].to_dict()
            dasar.update(baris)
            baris = dasar
    padanan = {
        "Aktif DTSEN": "Aktif_DTSEN",
        "Desil DTSEN": "Desil_DTSEN",
        "No. KIP": "No_KIP",
        "No. KKS": "No_KKS",
        "Pekerjaan Ayah": "Pekerjaan_Ayah",
        "Pekerjaan Ibu": "Pekerjaan_Ibu",
        "Penghasilan Ayah": "Penghasilan_Ayah",
        "Penghasilan Ibu": "Penghasilan_Ibu",
        "Kepemilikan Rumah": "Kepemilikan_Rumah",
        "Sumber Listrik": "Sumber_Listrik",
        "Luas Tanah": "Luas_Tanah",
        "Luas Bangunan": "Luas_Bangunan",
        "Sumber Air": "Sumber_Air",
        "Jumlah Tanggungan": "Jumlah_Tanggungan",
        "Prestasi Siswa": "Prestasi_Siswa",
        "Jarak Pusat Kota (KM)": "Jarak_KM",
    
    }
    for tujuan, sumber in padanan.items():
        if tujuan not in baris and sumber in baris:
            baris[tujuan] = baris[sumber]
    defaults = {
        "Aktif DTSEN": "Tidak Diketahui", "Desil DTSEN": "Tidak Diketahui",
        "No. KIP": "-", "No. KKS": "-", "Pekerjaan Ayah": "Tidak Diketahui",
        "Pekerjaan Ibu": "Tidak Diketahui", "Penghasilan Ayah": "Tidak Diketahui",
        "Penghasilan Ibu": "Tidak Diketahui", "Kepemilikan Rumah": "Tidak Diketahui",
        "Sumber Listrik": "Tidak Diketahui", "Luas Tanah": "Tidak Diketahui",
        "Luas Bangunan": "Tidak Diketahui", "Sumber Air": "Tidak Diketahui",
        "MCK": "Tidak Diketahui", "Jumlah Tanggungan": "Tidak Diketahui",
        "Prestasi Siswa": "Tidak Diketahui", "Prioritas Jarak": "P3",
        "Jarak Pusat Kota (KM)": 30,
    }
    for kolom, nilai in defaults.items():
        baris.setdefault(kolom, nilai)
    if "Prioritas Jarak" not in baris:
        jarak = pd.to_numeric(pd.Series([baris.get("Jarak Pusat Kota (KM)")]), errors="coerce").iloc[0]
        if pd.isna(jarak):
            jarak = 30
        baris["Prioritas Jarak"] = "P1" if jarak > 30 else "P2" if jarak >= 21 else "P3" if jarak >= 11 else "P4" if jarak >= 5 else "P5"
    hasil = evaluasi_dataframe(pd.DataFrame([baris]), rules_config)
    return hasil

# =====================================================
# PORTAL PUBLIK
# =====================================================
if portal == "Publik":
    st.header("📊 Dashboard Hasil Seleksi")
    total = len(df)
    gugur = int(df["Flag_Gugur"].sum()) if "Flag_Gugur" in df.columns else 0
    lolos = total - gugur

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"""<div style="background:#38BDF8;padding:20px;border-radius:15px;color:white;text-align:center;"><h3 style="color:white;">👥 Total Kandidat</h3><h1 style="color:white;">{total}</h1><p style="color:white;">Data Simulasi</p></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div style="background:#34D399;padding:20px;border-radius:15px;color:white;text-align:center;"><h3 style="color:white;">✅ Lolos Administrasi</h3><h1 style="color:white;">{lolos}</h1><p style="color:white;">Memenuhi Syarat</p></div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div style="background:#F87171;padding:20px;border-radius:15px;color:white;text-align:center;"><h3 style="color:white;">❌ Gugur Administratif</h3><h1 style="color:white;">{gugur}</h1><p style="color:white;">Tidak Memenuhi Syarat</p></div>""", unsafe_allow_html=True)

    st.subheader("📊 Distribusi Kategori Kelayakan FDSS")
    if "Kategori_Fuzzy" in df.columns:
        kategori = df["Kategori_Fuzzy"].fillna("Tidak Diketahui").value_counts()
        warna = {"SANGAT LAYAK": "#16A34A", "LAYAK": "#38BDF8", "DIPERTIMBANGKAN": "#FACC15", "KURANG LAYAK": "#F87171"}
        fig, ax = plt.subplots(figsize=(9, 4))
        ax.bar(kategori.index, kategori.values, color=[warna.get(x, "#60A5FA") for x in kategori.index])
        ax.set_ylabel("Jumlah Kandidat")
        ax.tick_params(axis="x", rotation=10)
        for i, nilai in enumerate(kategori.values):
            ax.text(i, nilai + 0.2, str(nilai), ha="center")
        fig.patch.set_facecolor("#F2F9FF")
        ax.set_facecolor("#F2F9FF")
        st.pyplot(fig)
        plt.close(fig)

    st.subheader("🏆 Peringkat 10 Besar")
    if "Peringkat" in df.columns:
        top10 = df.dropna(subset=["Peringkat"]).sort_values("Peringkat").head(10)
        kolom = [c for c in ["Peringkat", "No_Pendaftaran", "Indeks_Fuzzy", "Skor_Pakar", "Kategori_Fuzzy"] if c in top10.columns]
        st.dataframe(top10[kolom], use_container_width=True, hide_index=True)
    st.caption("Data yang ditampilkan merupakan data simulasi untuk keperluan akademik.")

    st.divider()
    st.subheader("🔎 Cek Status Kelulusan")
    nomor = st.text_input("Masukkan Nomor Pendaftaran")
    if nomor:
        hasil_cari = df[df["No_Pendaftaran"].astype(str).str.strip() == nomor.strip()]
        if not hasil_cari.empty:
            data = hasil_cari.iloc[0]
            st.success("Data pendaftaran ditemukan.")
            col1, col2 = st.columns(2)
            with col1:
                st.write("**Nomor Pendaftaran:**", data.get("No_Pendaftaran", "-"))
                st.write("**Status Administrasi:**", data.get("Status_Administrasi", "-"))
            with col2:
                st.write("**Kategori Kelayakan:**", data.get("Kategori_Fuzzy", "-"))
                st.write("**Peringkat:**", data.get("Peringkat", "Tidak tersedia"))
            st.caption("NIK tidak ditampilkan untuk menjaga privasi pendaftar.")
        else:
            st.warning("Nomor pendaftaran tidak ditemukan.")

# =====================================================
# PORTAL PENDAFTAR
# =====================================================
elif portal == "Pendaftar":
    st.header("📝 Portal Pendaftar")
    st.write("Formulir pendaftaran mandiri KIP Kuliah.")

    with st.form("form_pendaftaran"):
        nomor = st.text_input("Nomor Pendaftaran")
        nik = st.text_input("NIK", max_chars=16)
        nama = st.text_input("Nama Lengkap")
        sekolah = st.text_input("Asal Sekolah")
        prodi = st.text_input("Pilihan Program Studi")
        kirim = st.form_submit_button("Daftar Sekarang")

    if kirim:
        if not all([nomor.strip(), nik.strip(), nama.strip(), sekolah.strip(), prodi.strip()]):
            st.warning("Semua kolom wajib diisi.")
        elif not nik.strip().isdigit() or len(nik.strip()) != 16:
            st.warning("NIK harus terdiri dari 16 digit angka.")
        else:
            conn = koneksi_db()
            try:
                conn.execute("""
                    INSERT INTO data_kandidat
                    (No_Pendaftaran, NIK, Nama_Siswa, Asal_Sekolah, Pilihan_Prodi, Status_Administrasi, Flag_Gugur)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (nomor.strip(), nik.strip(), nama.strip(), sekolah.strip(), prodi.strip(), "MENUNGGU VERIFIKASI", 0))
                conn.commit()
                simpan_audit("PENDAFTARAN BARU", nomor.strip(), "Pendaftar mengirim formulir pendaftaran.")
                st.success("Pendaftaran berhasil disimpan!")
            except sqlite3.IntegrityError:
                st.error("Nomor pendaftaran sudah terdaftar.")
            finally:
                conn.close()

    st.divider()
    st.subheader("🧾 Pembaruan Profil Ekonomi dan Hunian")
    nomor_profil = st.text_input("Nomor Pendaftaran untuk Pembaruan Profil", key="nomor_profil")
    if nomor_profil.strip():
        with st.form("form_profil_kandidat"):
            aktif = st.selectbox("Aktif DTSEN", ["Aktif", "Tidak Aktif", "Tidak Diketahui"])
            desil = st.selectbox("Desil DTSEN", ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "Tidak Diketahui"])
            kip = st.text_input("Nomor KIP (jika ada)")
            kks = st.text_input("Nomor KKS (jika ada)")
            kerja_ayah = st.text_input("Pekerjaan Ayah")
            kerja_ibu = st.text_input("Pekerjaan Ibu")
            penghasilan_ayah = st.text_input("Penghasilan Ayah")
            penghasilan_ibu = st.text_input("Penghasilan Ibu")
            rumah = st.text_input("Kepemilikan Rumah")
            listrik = st.text_input("Sumber Listrik")
            tanah = st.text_input("Luas Tanah")
            bangunan = st.text_input("Luas Bangunan")
            air = st.text_input("Sumber Air")
            mck = st.text_input("MCK")
            tanggungan = st.text_input("Jumlah Tanggungan")
            prestasi = st.text_input("Prestasi Siswa")
            jarak = st.number_input("Jarak Pusat Kota (KM)", min_value=1.0, max_value=60.0, value=30.0, step=1.0)
            simpan_profil = st.form_submit_button("Simpan dan Hitung Ulang Profil")

        if simpan_profil:
            conn = koneksi_db()
            cur = conn.cursor()
            cur.execute("SELECT No_Pendaftaran FROM data_kandidat WHERE No_Pendaftaran=?", (nomor_profil.strip(),))
            ada = cur.fetchone()
            if not ada:
                st.error("Nomor pendaftaran belum terdaftar. Daftar terlebih dahulu.")
            else:
                cur.execute("""
                    UPDATE data_kandidat SET
                    Aktif_DTSEN=?, Desil_DTSEN=?, No_KIP=?, No_KKS=?,
                    Pekerjaan_Ayah=?, Pekerjaan_Ibu=?, Penghasilan_Ayah=?, Penghasilan_Ibu=?,
                    Kepemilikan_Rumah=?, Sumber_Listrik=?, Luas_Tanah=?, Luas_Bangunan=?,
                    Sumber_Air=?, MCK=?, Jumlah_Tanggungan=?, Prestasi_Siswa=?, Jarak_KM=?
                    WHERE No_Pendaftaran=?
                """, (aktif, desil, kip, kks, kerja_ayah, kerja_ibu, penghasilan_ayah, penghasilan_ibu,
                      rumah, listrik, tanah, bangunan, air, mck, tanggungan, prestasi, jarak, nomor_profil.strip()))
                conn.commit()
                cur.execute("SELECT * FROM data_kandidat WHERE No_Pendaftaran=?", (nomor_profil.strip(),))
                record = cur.fetchone()
                names = [x[0] for x in cur.description]
                conn.close()
                simpan_audit("PEMBARUAN PROFIL", nomor_profil.strip(), "Profil ekonomi dan hunian diperbarui.")
                profil = dict(zip(names, record))
                try:
                    hasil_personal = evaluasi_satu_kandidat(profil)
                    if hasil_personal is not None:
                        st.success("Profil tersimpan dan penilaian real-time berhasil dihitung.")
                        tampil_kolom = [c for c in ["No_Pendaftaran", "Indeks_Fuzzy", "Skor_Pakar", "Kategori_Fuzzy", "Peringkat", "Status_Administrasi"] if c in hasil_personal.columns]
                        st.dataframe(hasil_personal[tampil_kolom], use_container_width=True, hide_index=True)
                except Exception as e:
                    st.warning(f"Profil tersimpan, tetapi penilaian real-time belum dapat dihitung: {e}")

                st.divider()
                st.subheader("📎 Unggah Dokumen Pendukung")
    nomor_dokumen = st.text_input("Nomor Pendaftaran Pemilik Dokumen", key="nomor_dokumen")
    dokumen = st.file_uploader("Unggah dokumen (PDF/JPG/PNG)", type=["pdf", "jpg", "jpeg", "png"])
    if st.button("Simpan Dokumen", key="simpan_dokumen"):
        if not nomor_dokumen.strip() or dokumen is None:
            st.warning("Isi nomor pendaftaran dan pilih dokumen terlebih dahulu.")
        else:
            conn = koneksi_db()
            ada = conn.execute("SELECT 1 FROM data_kandidat WHERE No_Pendaftaran=?", (nomor_dokumen.strip(),)).fetchone()
            conn.close()
            if not ada:
                st.error("Nomor pendaftaran tidak ditemukan.")
            else:
                folder_dokumen = os.path.join(folder_aman, "dokumen_kandidat")
                os.makedirs(folder_dokumen, exist_ok=True)
                nama_aman = re.sub(r"[^A-Za-z0-9_.-]", "_", os.path.basename(dokumen.name))
                tujuan = os.path.join(folder_dokumen, f"{nomor_dokumen.strip()}_{nama_aman}")
                with open(tujuan, "wb") as f:
                    f.write(dokumen.getbuffer())
                conn = koneksi_db()
                conn.execute("UPDATE data_kandidat SET Lokasi_Dokumen=? WHERE No_Pendaftaran=?", (tujuan, nomor_dokumen.strip()))
                conn.commit()
                conn.close()
                simpan_audit("UNGGAH DOKUMEN", nomor_dokumen.strip(), f"Dokumen {nama_aman} diunggah.")
                st.success("Dokumen berhasil disimpan.")
                st.caption("Catatan: penyimpanan lokal Streamlit Community Cloud dapat bersifat sementara saat aplikasi dibangun ulang.")

# =====================================================
# PORTAL OPERATOR
# =====================================================
elif portal == "Operator":
    st.header("🧑‍💻 Portal Operator")
    st.write("Verifikasi berkas lapangan dan pemantauan kandidat.")

    conn = koneksi_db()
    df_pendaftar = pd.read_sql_query("SELECT * FROM data_kandidat ORDER BY No_Pendaftaran", conn)
    conn.close()
    st.subheader("📋 Verifikasi Berkas Lapangan")
    if not df_pendaftar.empty:
        nomor_pendaftar = st.selectbox("Pilih Nomor Pendaftaran", df_pendaftar["No_Pendaftaran"].tolist())
        kandidat = df_pendaftar[df_pendaftar["No_Pendaftaran"] == nomor_pendaftar].iloc[0]
        col1, col2 = st.columns(2)
        with col1:
            st.write("**Nama:**", kandidat.get("Nama_Siswa", "-"))
            st.write("**Asal Sekolah:**", kandidat.get("Asal_Sekolah", "-"))
        with col2:
            st.write("**Program Studi:**", kandidat.get("Pilihan_Prodi", "-"))
            st.write("**Status Saat Ini:**", kandidat.get("Status_Verifikasi", "BELUM DIVERIFIKASI"))
        with st.form("form_verifikasi_lapangan"):
            petugas = st.text_input("Nama Petugas Verifikasi")
            status_verifikasi = st.selectbox("Hasil Verifikasi Berkas", ["TERVERIFIKASI", "PERLU PERBAIKAN", "TIDAK VALID"])
            catatan = st.text_area("Catatan Hasil Verifikasi")
            simpan_verifikasi = st.form_submit_button("Simpan Hasil Verifikasi")
        if simpan_verifikasi:
            if not petugas.strip():
                st.warning("Nama petugas wajib diisi.")
            else:
                conn = koneksi_db()
                waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn.execute("""UPDATE data_kandidat SET Status_Verifikasi=?, Catatan_Verifikasi=?, Petugas_Verifikasi=?, Waktu_Verifikasi=? WHERE No_Pendaftaran=?""",
                             (status_verifikasi, catatan.strip(), petugas.strip(), waktu, nomor_pendaftar))
                conn.commit()
                conn.close()
                simpan_audit("VERIFIKASI BERKAS", petugas.strip(), f"{nomor_pendaftar}: {status_verifikasi}")
                st.success("Hasil verifikasi berhasil disimpan.")
                st.rerun()
        st.subheader("📑 Riwayat Verifikasi Kandidat")
        conn = koneksi_db()
        df_verifikasi = pd.read_sql_query("""SELECT No_Pendaftaran, Nama_Siswa, Status_Verifikasi, Catatan_Verifikasi, Petugas_Verifikasi, Waktu_Verifikasi FROM data_kandidat ORDER BY Waktu_Verifikasi DESC""", conn)
        conn.close()
        st.dataframe(df_verifikasi, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada pendaftar yang tersimpan di database.")

    st.divider()
    st.subheader("📊 Data Hasil Penilaian FDSS")
    pilihan = st.selectbox("Filter Status Administrasi", ["Semua", "LOLOS ADMINISTRASI", "GUGUR ADMINISTRATIF"])
    tampil = df.copy() if pilihan == "Semua" else df[df["Status_Administrasi"] == pilihan].copy()
    st.metric("Jumlah Data Ditampilkan", len(tampil))
    kolom = [c for c in ["No_Pendaftaran", "Status_Administrasi", "Indeks_Fuzzy", "Skor_Pakar", "Kategori_Fuzzy", "Peringkat"] if c in tampil.columns]
    st.dataframe(tampil[kolom].style.apply(warna_status, axis=1), use_container_width=True, hide_index=True)
    st.download_button("⬇️ Unduh Data Hasil Filter", data=tampil.to_csv(index=False).encode("utf-8"), file_name="hasil_filter_fdss.csv", mime="text/csv")

    st.divider()
    st.subheader("🔍 What-If Analysis")
    st.write("Ubah ambang kategori fuzzy dan lihat perubahan jumlah kandidat.")
    batas_asli = rules_config.get("fuzzy_membership", {})
    ambang_sangat = st.slider("Ambang Sangat Layak", 0.50, 1.00, float(batas_asli.get("sangat_layak_min", 0.75)), 0.01)
    ambang_layak = st.slider("Ambang Layak", 0.30, 0.90, float(batas_asli.get("layak_min", 0.55)), 0.01)
    ambang_pertimbangan = st.slider("Ambang Dipertimbangkan", 0.10, 0.70, float(batas_asli.get("dipertimbangkan_min", 0.40)), 0.01)
    if not (ambang_sangat > ambang_layak > ambang_pertimbangan):
        st.warning("Urutan ambang harus: Sangat Layak > Layak > Dipertimbangkan.")
    else:
        cfg_simulasi = json.loads(json.dumps(rules_config))
        cfg_simulasi["fuzzy_membership"] = {"sangat_layak_min": ambang_sangat, "layak_min": ambang_layak, "dipertimbangkan_min": ambang_pertimbangan}
        hasil_simulasi = df.copy()
        hasil_simulasi["Kategori_WhatIf"] = hasil_simulasi["Indeks_Fuzzy"].apply(lambda nilai: kategori_fuzzy(nilai, cfg_simulasi))
        valid_sim = hasil_simulasi[~hasil_simulasi["Flag_Gugur"].astype(bool)]
        jumlah_layak = int(valid_sim["Kategori_WhatIf"].isin(["SANGAT LAYAK", "LAYAK"]).sum())
        jumlah_pertimbangan = int(valid_sim["Kategori_WhatIf"].eq("DIPERTIMBANGKAN").sum())
        jumlah_kurang = int(valid_sim["Kategori_WhatIf"].eq("KURANG LAYAK").sum())
        col1, col2, col3 = st.columns(3)
        col1.metric("Layak", jumlah_layak)
        col2.metric("Dipertimbangkan", jumlah_pertimbangan)
        col3.metric("Kurang Layak", jumlah_kurang)
        st.dataframe(hasil_simulasi[[c for c in ["No_Pendaftaran", "Indeks_Fuzzy", "Kategori_WhatIf"] if c in hasil_simulasi.columns]].sort_values("Indeks_Fuzzy", ascending=False), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("📤 Export Nominasi Calon Penerima")
    batas_kuota = st.number_input("Jumlah kuota penerima", min_value=1, value=20, step=1)
    calon = df[df["Flag_Gugur"] == False].sort_values(["Indeks_Fuzzy", "Skor_Pakar"], ascending=[False, False]).head(int(batas_kuota)).copy()
    st.write("Daftar nominasi berdasarkan peringkat FDSS:")
    st.dataframe(calon, use_container_width=True, hide_index=True)
    if st.button("Simpan Nominasi ke Database"):
        kolom_simpan = [c for c in ["No_Pendaftaran", "Indeks_Fuzzy", "Skor_Pakar", "Kategori_Fuzzy", "Peringkat"] if c in calon.columns]
        conn = koneksi_db()
        conn.execute("""CREATE TABLE IF NOT EXISTS calon_penerima (No_Pendaftaran TEXT PRIMARY KEY, Indeks_Fuzzy REAL, Skor_Pakar REAL, Kategori_Fuzzy TEXT, Peringkat INTEGER)""")
        for _, row in calon[kolom_simpan].iterrows():
            conn.execute("""INSERT INTO calon_penerima (No_Pendaftaran, Indeks_Fuzzy, Skor_Pakar, Kategori_Fuzzy, Peringkat) VALUES (?, ?, ?, ?, ?) ON CONFLICT(No_Pendaftaran) DO UPDATE SET Indeks_Fuzzy=excluded.Indeks_Fuzzy, Skor_Pakar=excluded.Skor_Pakar, Kategori_Fuzzy=excluded.Kategori_Fuzzy, Peringkat=excluded.Peringkat""",
                         (row.get("No_Pendaftaran"), row.get("Indeks_Fuzzy"), row.get("Skor_Pakar"), row.get("Kategori_Fuzzy"), row.get("Peringkat")))
        conn.commit()
        conn.close()
        simpan_audit("EKSPOR NOMINASI", "OPERATOR", f"{len(calon)} kandidat disimpan ke calon_penerima.")
        st.success(f"{len(calon)} kandidat berhasil disimpan ke tabel calon_penerima.")

# =====================================================
# PORTAL ADMIN
# =====================================================
elif portal == "Admin":
    st.header("⚙️ Portal Administrator")
    st.write("Pengelolaan konfigurasi dan data sistem FDSS.")
    a, b = st.columns(2)
    a.metric("Total Kandidat", len(df))
    b.metric("Jumlah Lolos Administrasi", int((~df["Flag_Gugur"].astype(bool)).sum()))

    st.divider()
    st.subheader("🔄 Batch Re-Evaluation")
    st.write("Hitung ulang seluruh pendaftar menggunakan aturan FDSS terbaru.")
    if st.button("🚀 Jalankan Evaluasi Ulang", key="batch_reevaluation"):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                cfg_batch = json.load(f)
            hasil_baru = evaluasi_dataframe(df_mentah.copy(), cfg_batch)
            hasil_baru = normalisasi_flag(hasil_baru)
            hasil_baru.to_csv(file_data, index=False)
            simpan_riwayat_evaluasi(hasil_baru, "BATCH RE-EVALUATION")
            simpan_audit("BATCH RE-EVALUATION", "ADMIN", f"{len(hasil_baru)} data dihitung ulang.")
            st.success(f"Evaluasi ulang berhasil! {len(hasil_baru)} data telah dihitung ulang.")
            
            kolom_tampil = [
                "No_Pendaftaran",
                "Nama Siswa",
                "Desil DTSEN",
                "Status_Administrasi",
                "Indeks_Fuzzy",
                "Kategori_Fuzzy",
                "Skor_Pakar",
                "Peringkat"
            ]

            kolom_tersedia = [
                kolom for kolom in kolom_tampil
                if kolom in hasil_baru.columns
            ]

            st.dataframe(
                hasil_baru[kolom_tersedia],
                use_container_width=True,
                hide_index=True
            )
           
        except Exception as e:
            st.error(f"Evaluasi ulang gagal: {e}")

    st.divider()
    st.subheader("🛠️ Editor Bobot Prioritas FDSS")
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    bobot = config.get("bobot_prioritas_umum", {})
    batas_cfg = config.get("fuzzy_membership", {})
    with st.form("form_editor_bobot"):
        st.write("Ubah nilai bobot prioritas:")
        col1, col2, col3 = st.columns(3)
        with col1:
            p1 = st.number_input("Bobot P1", 0, 500, int(bobot.get("P1", 30)))
            p2 = st.number_input("Bobot P2", 0, 500, int(bobot.get("P2", 25)))
        with col2:
            p3 = st.number_input("Bobot P3", 0, 500, int(bobot.get("P3", 20)))
            p4 = st.number_input("Bobot P4", 0, 500, int(bobot.get("P4", 15)))
        with col3:
            p5 = st.number_input("Bobot P5", 0, 500, int(bobot.get("P5", 10)))
            p6 = st.number_input("Bobot P6", 0, 500, int(bobot.get("P6", 5)))
        st.write("Ambang kategori fuzzy:")
        ambang_admin_sangat = st.number_input("Sangat Layak", 0.0, 1.0, float(batas_cfg.get("sangat_layak_min", 0.75)), 0.01, format="%.2f")
        ambang_admin_layak = st.number_input("Layak", 0.0, 1.0, float(batas_cfg.get("layak_min", 0.55)), 0.01, format="%.2f")
        ambang_admin_pertimbangan = st.number_input("Dipertimbangkan", 0.0, 1.0, float(batas_cfg.get("dipertimbangkan_min", 0.40)), 0.01, format="%.2f")
        simpan_bobot = st.form_submit_button("💾 Simpan Konfigurasi")
    if simpan_bobot:
        if not (ambang_admin_sangat > ambang_admin_layak > ambang_admin_pertimbangan):
            st.error("Urutan ambang fuzzy tidak valid.")
        else:
            try:
                backup_config()
                config["bobot_prioritas_umum"] = {"P1": p1, "P2": p2, "P3": p3, "P4": p4, "P5": p5, "P6": p6}
                config["fuzzy_membership"] = {"sangat_layak_min": ambang_admin_sangat, "layak_min": ambang_admin_layak, "dipertimbangkan_min": ambang_admin_pertimbangan}
                config["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                with open(config_path, "w", encoding="utf-8") as f:
                    json.dump(config, f, indent=4, ensure_ascii=False)
                                        
                # Evaluasi ulang otomatis setelah konfigurasi berubah
                hasil_baru = evaluasi_dataframe(df_mentah.copy(), config)
                hasil_baru = normalisasi_flag(hasil_baru)
                hasil_baru.to_csv(file_data, index=False)

                simpan_riwayat_evaluasi(
                    hasil_baru,
                    "BATCH RE-EVALUATION OTOMATIS"
                )

                simpan_audit(
                    "BATCH RE-EVALUATION OTOMATIS",
                    "ADMIN",
                    f"{len(hasil_baru)} data dihitung ulang setelah perubahan konfigurasi."
                )

                st.success("Konfigurasi disimpan dan evaluasi ulang otomatis berhasil.")
                st.rerun()
            except Exception as e:
                st.error(f"Gagal menyimpan konfigurasi: {e}")
    st.caption("Konfigurasi aktif saat ini:")
    st.json(config)

    st.divider()
    st.subheader("📋 Data Hasil Penilaian")
    df_admin = df.sort_values(by="Peringkat", ascending=True, na_position="last") if "Peringkat" in df.columns else df.copy()
    st.dataframe(df_admin, use_container_width=True)

    st.divider()
    st.subheader("💾 Backup Database")
    if st.button("Buat Backup Database"):
        try:
            hasil_backup = backup_database()
            st.session_state["file_backup"] = hasil_backup
            st.success("Backup database berhasil dibuat!")
        except Exception as e:
            st.error(f"Backup database gagal: {e}")
    if st.session_state.get("file_backup") and os.path.exists(st.session_state["file_backup"]):
        with open(st.session_state["file_backup"], "rb") as file:
            st.download_button(label="⬇️ Download Backup Database", data=file.read(), file_name=os.path.basename(st.session_state["file_backup"]), mime="application/octet-stream")

    st.divider()
    st.subheader("📜 Riwayat Aktivitas Sistem")
    conn = koneksi_db()
    df_audit = pd.read_sql_query("SELECT waktu, aktivitas, pengguna, keterangan FROM audit_trail ORDER BY id DESC", conn)
    conn.close()
    if not df_audit.empty:
        st.dataframe(df_audit, use_container_width=True)
    else:
        st.info("Belum ada riwayat aktivitas.")

    st.divider()
    st.subheader("🗂️ Riwayat Batch Evaluasi")
    conn = koneksi_db()
    try:
        # rowid tetap tersedia pada database lama meskipun kolom id belum ada.
        df_riwayat = pd.read_sql_query(
            "SELECT waktu_evaluasi, jenis_evaluasi, jumlah_data, "
            "jumlah_lolos, jumlah_gugur, file_hasil "
            "FROM hasil_evaluasi_fdss ORDER BY rowid DESC",
            conn
        )
    finally:
        conn.close()
    if not df_riwayat.empty:
        st.dataframe(df_riwayat, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada riwayat batch evaluasi.")

    st.divider()
    st.subheader("📜 Penerbitan SK Penerima KIP Kuliah")
    kuota_sk = st.number_input("Jumlah penerima yang ditetapkan", min_value=1, value=20, step=1, key="kuota_sk")
    kandidat_sk = df[df["Flag_Gugur"].astype(bool) == False].sort_values(["Indeks_Fuzzy", "Skor_Pakar"], ascending=[False, False]).head(int(kuota_sk)).copy()
    kolom_sk = [c for c in ["No_Pendaftaran", "Indeks_Fuzzy", "Kategori_Fuzzy", "Peringkat"] if c in kandidat_sk.columns]
    st.dataframe(kandidat_sk[kolom_sk], use_container_width=True, hide_index=True)
    nomor_sk = st.text_input("Nomor SK Penetapan")
    if st.button("Terbitkan SK Penerima"):
        if not nomor_sk.strip():
            st.warning("Nomor SK wajib diisi.")
        elif kandidat_sk.empty:
            st.warning("Tidak ada kandidat untuk ditetapkan.")
        else:
            conn = koneksi_db()
            conn.execute("""CREATE TABLE IF NOT EXISTS penetapan_final (No_Pendaftaran TEXT PRIMARY KEY, Nomor_SK TEXT, Indeks_Fuzzy REAL, Kategori_Fuzzy TEXT, Peringkat INTEGER, Tanggal_Penetapan TEXT)""")
            conn.execute("DELETE FROM penetapan_final")
            tanggal = datetime.now().strftime("%Y-%m-%d")
            for _, row in kandidat_sk.iterrows():
                conn.execute("""INSERT INTO penetapan_final (No_Pendaftaran, Nomor_SK, Indeks_Fuzzy, Kategori_Fuzzy, Peringkat, Tanggal_Penetapan) VALUES (?, ?, ?, ?, ?, ?)""",
                             (row.get("No_Pendaftaran"), nomor_sk.strip(), row.get("Indeks_Fuzzy"), row.get("Kategori_Fuzzy"), row.get("Peringkat"), tanggal))
            conn.commit()
            conn.close()
            simpan_audit("PENERBITAN SK", "ADMIN", f"SK {nomor_sk.strip()} diterbitkan untuk {len(kandidat_sk)} kandidat.")
            st.success(f"SK {nomor_sk.strip()} berhasil diterbitkan untuk {len(kandidat_sk)} kandidat.")

    # =================================================
    # ANALISIS SENSITIVITAS DAN FDSS VS SAW - ADMIN SAJA
    # =================================================
    st.divider()
    st.header("📊 Analisis Sensitivitas")
    try:
        hasil_baseline, hasil_ekonomi, hasil_jarak = analisis_sensitivitas(df_mentah.copy(), rules_config)
        perbandingan_sensitivitas, ringkasan_spearman = ringkasan_sensitivitas(hasil_baseline, hasil_ekonomi, hasil_jarak)
        hasil_saw = evaluasi_saw(hasil_baseline)
        st.subheader("Perbandingan Peringkat FDSS dan SAW")
        st.dataframe(
    hasil_saw[
        ["No_Pendaftaran", "Nama Siswa", "Peringkat", "Skor_SAW", "Peringkat_SAW"]
    ],
    use_container_width=True,
    hide_index=True
    )

        st.subheader("Perbandingan Korelasi Peringkat Spearman")
        st.dataframe(ringkasan_spearman, use_container_width=True, hide_index=True)
        st.subheader("Perubahan Peringkat Setiap Kandidat")
        st.dataframe(perbandingan_sensitivitas, use_container_width=True, hide_index=True)

        if not perbandingan_sensitivitas.empty:
            kolom_rank = [c for c in perbandingan_sensitivitas.columns if "Rank" in c or "Peringkat" in c]
            if kolom_rank:
                st.line_chart(perbandingan_sensitivitas.set_index("No_Pendaftaran")[kolom_rank] if "No_Pendaftaran" in perbandingan_sensitivitas.columns else perbandingan_sensitivitas[kolom_rank])

        st.subheader("Top 10 Setiap Skenario")
        tab1, tab2, tab3 = st.tabs(["Baseline", "Afirmasi Ekonomi", "Afirmasi Wilayah Terpencil"])
        with tab1:
            st.dataframe(hasil_baseline[hasil_baseline["Peringkat"] <= 10].sort_values("Peringkat"), use_container_width=True)
        with tab2:
            st.dataframe(hasil_ekonomi[hasil_ekonomi["Peringkat"] <= 10].sort_values("Peringkat"), use_container_width=True)
        with tab3:
            st.dataframe(hasil_jarak[hasil_jarak["Peringkat"] <= 10].sort_values("Peringkat"), use_container_width=True)

        st.divider()
       
        st.header("📊 Perbandingan Metode FDSS vs SAW")

        # TOP 10 FDSS DAN SAW
        top10_fdss = hasil_baseline[
            hasil_baseline["Peringkat"] <= 10
        ].sort_values("Peringkat")

        top10_saw = hasil_saw[
            hasil_saw["Peringkat_SAW"] <= 10
        ].sort_values("Peringkat_SAW")

        # PERBANDINGAN PERINGKAT
        kolom_nama = (
            "Nama Siswa"
            if "Nama Siswa" in hasil_baseline.columns
            else "No_Pendaftaran"
        )

        perbandingan_fdss_saw = hasil_baseline[
            ["No_Pendaftaran", kolom_nama, "Peringkat"]
        ].merge(
            hasil_saw[["No_Pendaftaran", "Peringkat_SAW"]],
            on="No_Pendaftaran"
        )

        perbandingan_fdss_saw["Perubahan_Peringkat"] = (
            perbandingan_fdss_saw["Peringkat_SAW"]
            - perbandingan_fdss_saw["Peringkat"]
        )

        perbandingan_fdss_saw = perbandingan_fdss_saw.dropna(
            subset=["Peringkat", "Peringkat_SAW"]
        ).sort_values(
            "Perubahan_Peringkat",
            key=abs,
            ascending=False
        )

        # IDENTIFIKASI RANK REVERSAL
        data_rank = perbandingan_fdss_saw.reset_index(drop=True)
        rank_reversal = []

        for i in range(len(data_rank)):
            for j in range(i + 1, len(data_rank)):
                a_row = data_rank.iloc[i]
                b_row = data_rank.iloc[j]

                if (
                    (a_row["Peringkat"] - b_row["Peringkat"])
                    * (a_row["Peringkat_SAW"] - b_row["Peringkat_SAW"])
                    < 0
                ):
                    rank_reversal.append({
                        "Kandidat_A": a_row[kolom_nama],
                        "Rank_FDSS_A": a_row["Peringkat"],
                        "Rank_SAW_A": a_row["Peringkat_SAW"],
                        "Kandidat_B": b_row[kolom_nama],
                        "Rank_FDSS_B": b_row["Peringkat"],
                        "Rank_SAW_B": b_row["Peringkat_SAW"]
                    })

        df_rank_reversal = pd.DataFrame(rank_reversal)

        # TAMPILAN DALAM TAB
        tab_fdss, tab_saw, tab_reversal = st.tabs([
            "Top 10 FDSS",
            "Top 10 SAW",
            "Rank Reversal"
        ])

        with tab_fdss:
            st.dataframe(
                top10_fdss,
                use_container_width=True
            )

        with tab_saw:
            st.dataframe(
                top10_saw,
                use_container_width=True
            )

        with tab_reversal:
            st.metric(
                "Jumlah Pasangan Rank Reversal",
                len(df_rank_reversal)
            )

            if not df_rank_reversal.empty:
                st.dataframe(
                    df_rank_reversal.head(10),
                    use_container_width=True
                )
            else:
                st.info(
                    "Tidak ditemukan rank reversal pada hasil aktual. "
                    "Hasil ditampilkan apa adanya."
                )

        # TABEL PERUBAHAN PERINGKAT
        st.subheader("Perubahan Peringkat Kandidat")
        st.dataframe(
            perbandingan_fdss_saw,
            use_container_width=True
        )
        st.divider()
        st.subheader("📝 Ringkasan Eksekutif untuk Pimpinan")
        layak_count = int(hasil_baseline[(hasil_baseline["Flag_Gugur"] == False) & hasil_baseline["Kategori_Fuzzy"].isin(["SANGAT LAYAK", "LAYAK"])].shape[0])
        pertimbangkan_count = int(hasil_baseline[(hasil_baseline["Flag_Gugur"] == False) & (hasil_baseline["Kategori_Fuzzy"] == "DIPERTIMBANGKAN")].shape[0])
        st.write(f"Berdasarkan evaluasi FDSS terhadap {len(hasil_baseline)} kandidat, terdapat {layak_count} kandidat valid pada kategori SANGAT LAYAK dan LAYAK. Angka ini dapat menjadi dasar awal pembahasan kuota, dengan keputusan akhir tetap mengikuti kuota resmi dan hasil verifikasi universitas.")
        st.write(f"Sebanyak {pertimbangkan_count} kandidat valid berada pada kategori DIPERTIMBANGKAN. Kandidat pada zona ini direkomendasikan menjalani verifikasi faktual lapangan, termasuk pemeriksaan kondisi hunian dan kesesuaian informasi ekonomi, sebelum penetapan akhir.")
        st.write("Peringkat FDSS perlu dibaca sebagai alat bantu keputusan, bukan pengganti verifikasi administrasi dan kebijakan resmi KIP Kuliah. Seluruh data simulasi dan jarak yang dibangkitkan untuk kebutuhan akademik harus diberi label simulasi.")
    except Exception as e:
        st.error(f"Analisis sensitivitas belum dapat ditampilkan: {e}")

# =====================================================
# PROFILING DATA DAN FOOTER
# =====================================================
st.divider()
st.subheader("🧹 Profiling Data")
col1, col2 = st.columns(2)
col1.metric("Data Kosong Sebelum Cleaning", jumlah_nan_awal)
col2.metric("Data Kosong Setelah Cleaning", jumlah_nan_akhir)
st.caption("Kolom teks kosong dinormalisasi menjadi 'Tidak Diketahui'. Baris pendaftar tidak dihapus.")
st.divider()
st.caption("FDSS KIP Kuliah | Universitas Lembah Dempo | Dataset simulasi UAS")
