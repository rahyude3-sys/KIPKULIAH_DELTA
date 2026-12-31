
import itertools
import re
import numpy as np
import pandas as pd


# =========================================================
# FUNGSI MEMBERSHIP FUZZY
# =========================================================

def triangular_mf(x, a, b, c):
    x = np.asarray(x, dtype=float)

    kiri = np.zeros_like(x, dtype=float)
    kanan = np.zeros_like(x, dtype=float)

    if b != a:
        kiri = np.clip((x - a) / (b - a), 0, 1)

    if c != b:
        kanan = np.clip((c - x) / (c - b), 0, 1)

    hasil = np.minimum(kiri, kanan)
    return float(hasil) if hasil.ndim == 0 else hasil


def trapezoidal_mf(x, a, b, c, d):
    x = np.asarray(x, dtype=float)

    kiri = np.zeros_like(x, dtype=float)
    kanan = np.zeros_like(x, dtype=float)

    if b != a:
        kiri = np.clip((x - a) / (b - a), 0, 1)
    else:
        kiri = np.where(x >= b, 1.0, 0.0)

    if d != c:
        kanan = np.clip((d - x) / (d - c), 0, 1)
    else:
        kanan = np.where(x <= c, 1.0, 0.0)

    hasil = np.minimum(kiri, kanan)
    return float(hasil) if hasil.ndim == 0 else hasil


def _angka(nilai, default=np.nan):
    hasil = pd.to_numeric(
        pd.Series([nilai]), errors="coerce"
    ).iloc[0]

    return default if pd.isna(hasil) else float(hasil)


def _teks(nilai):
    if pd.isna(nilai):
        return ""
    return re.sub(r"\s+", " ", str(nilai)).strip()


# =========================================================
# PENILAIAN C1: ADMINISTRASI DAN DESIL DTSEN
# =========================================================

def hitung_c1(row, cfg):
    bobot = cfg["bobot_khusus"]

    aktif_text = _teks(row.get("Aktif DTSEN", "")).lower()
    aktif = aktif_text in ["aktif", "ya", "iya", "1", "true"]

    def kartu_tidak_ada(nilai):
        teks = _teks(nilai).lower()
        return teks in [
            "", "-", "tidak diketahui", "nan",
            "none", "null", "tidak ada"
        ]

    kip = kartu_tidak_ada(row.get("No. KIP", ""))
    kks = kartu_tidak_ada(row.get("No. KKS", ""))

    desil_text = _teks(row.get("Desil DTSEN", ""))

    angka = pd.to_numeric(
        pd.Series([desil_text]).str.extract(r"(\d+)")[0],
        errors="coerce"
    ).iloc[0]

    desil = int(angka) if pd.notna(angka) else 0

    faktor_kartu = float(cfg.get("faktor_bobot_kartu", 1.0))

    skor_dtsen = float(bobot["aktif_dtsen"]) if aktif else 0.0
    skor_kip = float(bobot["no_kip"]) * faktor_kartu if kip else 0.0
    skor_kks = float(bobot["no_kks"]) * faktor_kartu if kks else 0.0
    skor_desil = float(bobot["desil"].get(str(desil), 0))

    skor = skor_dtsen + skor_kip + skor_kks + skor_desil

    # Batas maksimum dihitung dari konfigurasi aktif.
    maksimum_desil = max(
        [float(v) for v in bobot["desil"].values()] + [0.0]
    )

    skor_maksimum = (
        float(bobot["aktif_dtsen"])
        + float(bobot["no_kip"]) * faktor_kartu
        + float(bobot["no_kks"]) * faktor_kartu
        + maksimum_desil
    )

    indeks = skor / skor_maksimum if skor_maksimum > 0 else 0.0
    indeks = float(np.clip(indeks, 0, 1))

    return {
        "Skor_DTSEN": skor_dtsen,
        "Skor_KIP": skor_kip,
        "Skor_KKS": skor_kks,
        "Skor_Desil": skor_desil,
        "Skor_C1": skor,
        "Indeks_C1": indeks,
        "Angka_Desil": desil,
        "Flag_Gugur": 5 <= desil <= 10
    }


# =========================================================
# PENILAIAN C2: KONDISI EKONOMI KELUARGA
# =========================================================

def nilai_pekerjaan(nilai):
    nilai = _teks(nilai).casefold()
    
    if nilai in ["belum / tidak bekerja", "ibu rumah tangga"]:
        return 100
    elif nilai in [
        "buruh harian lepas",
        "buruh tani / perkebunan",
        "pembantu rumah tangga"
    ]:
        return 90
    elif nilai in [
        "tukang batu", "tukang kayu", "tukang jahit",
        "petani / pekebun", "sopir", "mekanik"
    ]:
        return 75
    elif nilai in ["pedagang", "penata rias", "karyawan honorer"]:
        return 60
    elif nilai in ["guru", "bidan", "karyawan swasta"]:
        return 40
    elif nilai == "pensiunan":
        return 60

    return 50


def nilai_penghasilan(nilai):
    nilai = str(nilai).lower().strip()

    if "tidak berpenghasilan" in nilai:
        return 100
    elif "< rp 1.000.000" in nilai:
        return 90
    elif "rp 1.000.000" in nilai and "rp 2.500.000" in nilai:
        return 70
    elif "rp 2.500.001" in nilai and "rp 4.000.000" in nilai:
        return 40
    elif "> rp 4.000.000" in nilai:
        return 20

    return 50


def hitung_c2(row, cfg=None):
    pekerjaan_ayah = nilai_pekerjaan(
        row.get("Pekerjaan Ayah", "")
    )
    pekerjaan_ibu = nilai_pekerjaan(
        row.get("Pekerjaan Ibu", "")
    )

    penghasilan_ayah = nilai_penghasilan(
        row.get("Penghasilan Ayah", "")
    )
    penghasilan_ibu = nilai_penghasilan(
        row.get("Penghasilan Ibu", "")
    )

    skor_pekerjaan = (pekerjaan_ayah + pekerjaan_ibu) / 2
    skor_penghasilan = (penghasilan_ayah + penghasilan_ibu) / 2

    faktor_ekonomi = (
        cfg.get("faktor_bobot_ekonomi", 1.0)
        if cfg else 1.0
    )

    skor_dasar = (skor_pekerjaan + skor_penghasilan) / 2
    skor = min(100, skor_dasar * faktor_ekonomi)

    return {
        "Skor_Pekerjaan_Ayah": pekerjaan_ayah,
        "Skor_Pekerjaan_Ibu": pekerjaan_ibu,
        "Skor_Penghasilan_Ayah": penghasilan_ayah,
        "Skor_Penghasilan_Ibu": penghasilan_ibu,
        "Skor_Pekerjaan": skor_pekerjaan,
        "Skor_Penghasilan": skor_penghasilan,
        "Skor_C2": skor,
        "Indeks_C2": skor / 100
    }


# =========================================================
# PENILAIAN C3: KONDISI TEMPAT TINGGAL
# =========================================================

SKOR_RUMAH = {
    "Bebas Sewa / Menumpang": 100,
    "Rumah Dinas": 80,
    "Kontrak / Sewa": 90,
    "Milik Sendiri": 40
}

SKOR_LISTRIK = {
    "Tidak Ada Listrik": 100,
    "Genset / Mandiri": 80,
    "Menumpang (Sambungan Dari Pihak Lain)": 60,
    "Pln": 20
}

SKOR_TANAH = {
    "Tidak Memiliki Tanah (0 M2)": 100,
    "Sangat Sempit / Padat (< 50 M2)": 90,
    "Sederhana / Standar Subsidi (50-100 M2)": 70,
    "Menengah Luas (101-200 M2)": 40,
    "Sangat Luas (> 200 M2)": 20
}

SKOR_BANGUNAN = {
    "Sangat Sempit / Hunian Darurat (< 21 M2)": 100,
    "Kecil / Standar Mbr (21 - 36 M2)": 80,
    "Sederhana Menengah (37-60 M2)": 60,
    "Menengah Luas (61-100 M2)": 40,
    "Besar (> 100 M2)": 20
}

SKOR_AIR = {
    "Sungai / Danau / Waduk": 100,
    "Air Hujan": 80,
    "Sumur Gali Terlindung": 60,
    "Mata Air": 50,
    "Sumur Bor / Pompa Listrik": 30,
    "Leding / Pdam": 20
}

SKOR_MCK = {
    "Berbagi Pakai": 100,
    "Kepemilikan Sendiri Diluar": 60,
    "Kepemilikan Sendiri Didalam": 20
}


def _cari_skor(nilai, aturan):
    teks = _teks(nilai).casefold()

    for kategori, skor in aturan.items():
        if teks == kategori.casefold():
            return float(skor)

    return np.nan


def hitung_c3(row):
    rumah = _cari_skor(
        row.get("Kepemilikan Rumah", ""), SKOR_RUMAH
    )
    listrik = _cari_skor(
        row.get("Sumber Listrik", ""), SKOR_LISTRIK
    )
    tanah = _cari_skor(
        row.get("Luas Tanah", ""), SKOR_TANAH
    )
    bangunan = _cari_skor(
        row.get("Luas Bangunan", ""), SKOR_BANGUNAN
    )
    air = _cari_skor(
        row.get("Sumber Air", ""), SKOR_AIR
    )
    mck = _cari_skor(
        row.get("MCK", ""), SKOR_MCK
    )

    nilai = np.array(
        [rumah, listrik, tanah, bangunan, air, mck],
        dtype=float
    )

    valid = nilai[np.isfinite(nilai)]

    # Jika semua data tempat tinggal kosong/tidak dikenal,
    # gunakan nilai netral agar indeks tidak menjadi NaN.
    skor = float(np.mean(valid)) if len(valid) else 50.0

    return {
        "Skor_Rumah": rumah,
        "Skor_Listrik": listrik,
        "Skor_Tanah": tanah,
        "Skor_Bangunan": bangunan,
        "Skor_Air": air,
        "Skor_MCK": mck,
        "Skor_C3": skor,
        "Indeks_C3": skor / 100
    }


# =========================================================
# PENILAIAN C4: TANGGUNGAN, PRESTASI, DAN JARAK
# =========================================================

SKOR_TANGGUNGAN = {
    "1": 20, "2": 30, "3": 40,
    "4": 60, "5": 80, ">6": 100
}

SKOR_PRESTASI = {
    "Tidak Ada Prestasi": 20,
    "Tingkat Sekolah": 40,
    "Tingkat Kabupaten/Kota": 60,
    "Tingkat Provinsi": 80,
    "Tingkat Nasional": 100
}

SKOR_JARAK = {
    "P1": 30, "P2": 25, "P3": 20,
    "P4": 15, "P5": 10
}



def nilai_jarak_pusat_kota(jarak, cfg=None):
    if pd.isna(jarak):
        return np.nan

    jarak = float(jarak)

    konfigurasi = (cfg or {}).get(
        "kriteria_15_jarak_km", {}
    )

    minimal = float(konfigurasi.get("minimal_km", 1))
    maksimal = float(konfigurasi.get("maksimal_km", 60))

    if not minimal <= jarak <= maksimal:
        return np.nan

    aturan_jarak = konfigurasi.get("aturan", [])

    for aturan in aturan_jarak:
        kondisi = str(aturan.get("kondisi", "")).strip()
        poin = aturan.get("poin")
        prioritas = aturan.get("prioritas")
        bobot_prioritas = (cfg or {}).get("bobot_prioritas_umum", {})
        # Nilai dari editor Admin menjadi sumber utama; poin aturan hanya fallback.
        poin_aktif = bobot_prioritas.get(prioritas, poin)

        if poin_aktif is None:
            continue

        if kondisi.startswith(">"):
            batas = _angka(kondisi[1:])
            if batas is not None and jarak > batas:
                return float(poin_aktif)

        elif kondisi.startswith("<"):
            batas = _angka(kondisi[1:])
            if batas is not None and jarak < batas:
                return float(poin_aktif)

        elif "-" in kondisi:
            angka_batas = re.findall(r"\d+(?:\.\d+)?", kondisi)

            if len(angka_batas) == 2:
                bawah, atas = map(float, angka_batas)
                

                if bawah <= jarak <= atas:
                    return float(poin_aktif)

    return np.nan


    # Fallback jika konfigurasi aturan tidak tersedia.
    
def tentukan_prioritas_jarak(row, cfg):
    jarak = pd.to_numeric(
        row.get("Jarak Pusat Kota (KM)", np.nan),
        errors="coerce"
    )

    if pd.notna(jarak):
        konfigurasi = (cfg or {}).get(
            "kriteria_15_jarak_km", {}
        )

        minimal = float(konfigurasi.get("minimal_km", 1))
        maksimal = float(konfigurasi.get("maksimal_km", 60))

        if not minimal <= jarak <= maksimal:
            return None

        aturan_jarak = konfigurasi.get("aturan", [])

        for aturan in aturan_jarak:
            kondisi = str(
                aturan.get("kondisi", "")
            ).strip()
            prioritas = aturan.get("prioritas")

            if kondisi.startswith(">"):
                batas = _angka(kondisi[1:])
                if batas is not None and jarak > batas:
                    return prioritas

            elif kondisi.startswith("<"):
                batas = _angka(kondisi[1:])
                if batas is not None and jarak < batas:
                    return prioritas

            elif "-" in kondisi:
                angka_batas = re.findall(
                    r"\d+(?:\.\d+)?", kondisi
                )

                if len(angka_batas) == 2:
                    bawah, atas = map(float, angka_batas)

                    if bawah <= jarak <= atas:
                        return prioritas

    prioritas_lama = _teks(row.get("Prioritas Jarak", "")).upper()
    if prioritas_lama in SKOR_JARAK:
        return prioritas_lama

    return None



def hitung_c4(row, cfg=None):
    tanggungan = _cari_skor(
        row.get("Jumlah Tanggungan", ""),
        SKOR_TANGGUNGAN
    )

    prestasi = _cari_skor(
        row.get("Prestasi Siswa", ""),
        SKOR_PRESTASI
    )

    jarak_km = pd.to_numeric(
        row.get("Jarak Pusat Kota (KM)", np.nan),
        errors="coerce"
    )

    jarak = nilai_jarak_pusat_kota(jarak_km, cfg)
    prioritas = tentukan_prioritas_jarak(row, cfg or {})

    faktor_jarak = (
        cfg.get("faktor_bobot_jarak", 1.0)
        if cfg else 1.0
    )

    nilai = np.array(
        [tanggungan, prestasi, jarak],
        dtype=float
    )
    bobot = np.array(
        [1.0, 1.0, faktor_jarak],
        dtype=float
    )

    valid = np.isfinite(nilai) & (bobot > 0)

    if valid.any():
        skor = float(
            np.average(nilai[valid], weights=bobot[valid])
        )
    else:
        skor = 50.0

    return {
        "Prioritas_Jarak": prioritas,
        "Skor_Tanggungan": tanggungan,
        "Skor_Prestasi": prestasi,
        "Skor_Jarak": jarak,
        "Skor_C4": skor,
        "Indeks_C4": skor / 100
    }


# =========================================================
# FUZZIFIKASI, INFERENSI 81 ATURAN, DAN CENTROID
# =========================================================

def trimf(x, a, b, c):
    if x <= a or x >= c:
        return 0.0

    if x == b:
        return 1.0

    if x < b:
        return (x - a) / (b - a)

    return (c - x) / (c - b)


def trapmf(x, a, b, c, d):
    if b <= x <= c:
        return 1.0

    if a < x < b:
        return (x - a) / (b - a)

    if c < x < d:
        return (d - x) / (d - c)

    return 0.0


def fuzzifikasi(x):
    x = float(np.clip(x, 0, 1))

    return {
        "rendah": trapmf(x, -0.2, 0.0, 0.25, 0.5),
        "sedang": trimf(x, 0.25, 0.5, 0.75),
        "tinggi": trapmf(x, 0.5, 0.75, 1.0, 1.2)
    }


KATEGORI = ["rendah", "sedang", "tinggi"]

KOMBINASI_ATURAN = list(
    itertools.product(KATEGORI, repeat=4)
)

SEMESTA_OUTPUT = np.linspace(0, 1, 101)

OUTPUT_MF = {
    "rendah": np.array([
        trapmf(x, -0.2, 0.0, 0.25, 0.5)
        for x in SEMESTA_OUTPUT
    ]),
    "sedang": np.array([
        trimf(x, 0.25, 0.5, 0.75)
        for x in SEMESTA_OUTPUT
    ]),
    "tinggi": np.array([
        trapmf(x, 0.5, 0.75, 1.0, 1.2)
        for x in SEMESTA_OUTPUT
    ])
}


def tentukan_output(aturan):
    nilai = [KATEGORI.index(x) for x in aturan]
    rata_rata = np.mean(nilai)

    if rata_rata < 0.67:
        return "rendah"
    elif rata_rata < 1.34:
        return "sedang"

    return "tinggi"


def hitung_centroid(row):
    nilai_input = []

    for kolom in [
        "Indeks_C1",
        "Indeks_C2",
        "Indeks_C3",
        "Indeks_C4"
    ]:
        nilai = _angka(row.get(kolom), default=0.5)
        nilai_input.append(float(np.clip(nilai, 0, 1)))

    keanggotaan = [
        fuzzifikasi(x) for x in nilai_input
    ]

    agregasi = np.zeros(len(SEMESTA_OUTPUT))

    for aturan in KOMBINASI_ATURAN:
        kekuatan = min(
            keanggotaan[i][aturan[i]]
            for i in range(4)
        )

        output = tentukan_output(aturan)

        hasil_potong = np.minimum(
            kekuatan,
            OUTPUT_MF[output]
        )

        agregasi = np.maximum(
            agregasi,
            hasil_potong
        )

    penyebut = np.sum(agregasi)

    if penyebut == 0:
        return float(np.mean(nilai_input))

    return float(
        np.sum(SEMESTA_OUTPUT * agregasi) / penyebut
    )


def kategori_fuzzy(nilai, cfg=None):
    batas = (cfg or {}).get("fuzzy_membership", {})

    sangat = float(batas.get("sangat_layak_min", 0.75))
    layak = float(batas.get("layak_min", 0.55))
    pertimbangkan = float(
        batas.get("dipertimbangkan_min", 0.40)
    )

    if pd.isna(nilai):
        return "KURANG LAYAK"

    if nilai >= sangat:
        return "SANGAT LAYAK"
    elif nilai >= layak:
        return "LAYAK"
    elif nilai >= pertimbangkan:
        return "DIPERTIMBANGKAN"

    return "KURANG LAYAK"


# =========================================================
# FUNGSI PERINGKAT DENGAN METODE MIN
# =========================================================

def _peringkat_multi_kriteria(data, kolom_skor):
    """
    Peringkat berdasarkan beberapa kriteria secara berurutan.
    Kandidat dengan seluruh nilai kriteria sama memperoleh
    peringkat seri menggunakan metode min.
    """
    hasil_rank = pd.Series(
        np.nan,
        index=data.index,
        dtype=float
    )

    if data.empty:
        return hasil_rank

    unik = (
        data[kolom_skor]
        .drop_duplicates()
        .sort_values(
            kolom_skor,
            ascending=[False] * len(kolom_skor)
        )
        .reset_index(drop=True)
    )

    unik["Kode_Peringkat"] = np.arange(1, len(unik) + 1)

    peta = {
        tuple(row[kolom] for kolom in kolom_skor): row["Kode_Peringkat"]
        for _, row in unik.iterrows()
    }

    kode = data[kolom_skor].apply(
        lambda row: peta[tuple(row)],
        axis=1
    )

    hasil_rank.loc[data.index] = kode.rank(
        ascending=True,
        method="min"
    )

    return hasil_rank


# =========================================================
# PROSES PENILAIAN SELURUH DATA
# =========================================================

def evaluasi_dataframe(data, cfg):
    hasil = data.copy()

    # Membersihkan nama kolom.
    hasil.columns = hasil.columns.astype(str).str.strip()

    # Normalisasi teks untuk konsistensi penilaian.
    for kolom in hasil.select_dtypes(include=["object"]).columns:
        hasil[kolom] = (
            hasil[kolom]
            .astype(str)
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

    hasil_c1 = hasil.apply(
        lambda row: pd.Series(hitung_c1(row, cfg)),
        axis=1
    )

    hasil_c2 = hasil.apply(
        lambda row: pd.Series(hitung_c2(row, cfg)),
        axis=1
    )

    hasil_c3 = hasil.apply(
        lambda row: pd.Series(hitung_c3(row)),
        axis=1
    )

    hasil_c4 = hasil.apply(
        lambda row: pd.Series(hitung_c4(row, cfg)),
        axis=1
    )

    for bagian in [
        hasil_c1,
        hasil_c2,
        hasil_c3,
        hasil_c4
    ]:
        for kolom in bagian.columns:
            hasil[kolom] = bagian[kolom]

    hasil["Status_Administrasi"] = hasil["Flag_Gugur"].map({
        True: "GUGUR ADMINISTRATIF",
        False: "LOLOS ADMINISTRASI"
    })

    hasil["Indeks_Fuzzy"] = hasil.apply(
        hitung_centroid,
        axis=1
    )

    hasil["Kategori_Fuzzy"] = hasil["Indeks_Fuzzy"].apply(
        lambda nilai: kategori_fuzzy(nilai, cfg)
    )

    hasil["Skor_Pakar"] = (
        hasil[
            [
                "Indeks_C1",
                "Indeks_C2",
                "Indeks_C3",
                "Indeks_C4"
            ]
        ].mean(axis=1) * 100
    ).round(2)

    # Kandidat gugur tidak mendapatkan peringkat.
    hasil["Peringkat"] = np.nan

    lolos = hasil[
        hasil["Flag_Gugur"] == False
    ].copy()

    if not lolos.empty:
        lolos["Peringkat"] = _peringkat_multi_kriteria(
            lolos,
            ["Indeks_Fuzzy", "Skor_Pakar"]
        )

        hasil.loc[lolos.index, "Peringkat"] = lolos["Peringkat"]

    return hasil


# =========================================================
# ANALISIS SENSITIVITAS 3 SKENARIO
# =========================================================

def analisis_sensitivitas(data, cfg):
    import copy

    # SKENARIO 1: BASELINE
    cfg_baseline = copy.deepcopy(cfg)

    baseline = evaluasi_dataframe(
        data.copy(),
        cfg_baseline
    )

    # SKENARIO 2: AFIRMASI EKONOMI
    cfg_ekonomi = copy.deepcopy(cfg)

    cfg_ekonomi["faktor_bobot_ekonomi"] = 1.5
    cfg_ekonomi["faktor_bobot_kartu"] = 0.7

    ekonomi = evaluasi_dataframe(
        data.copy(),
        cfg_ekonomi
    )

    # SKENARIO 3: AFIRMASI WILAYAH TERPENCIL
    cfg_jarak = copy.deepcopy(cfg)

    cfg_jarak["faktor_bobot_jarak"] = 2.0

    jarak = evaluasi_dataframe(
        data.copy(),
        cfg_jarak
    )

    return baseline, ekonomi, jarak


# =========================================================
# PERBANDINGAN PERINGKAT DAN SPEARMAN
# =========================================================

def ringkasan_sensitivitas(baseline, ekonomi, jarak):
    kolom_id = "No_Pendaftaran"

    dasar = baseline[
        [kolom_id, "Peringkat"]
    ].rename(
        columns={"Peringkat": "Rank_Baseline"}
    )

    hasil = dasar.merge(
        ekonomi[
            [kolom_id, "Peringkat"]
        ].rename(
            columns={"Peringkat": "Rank_Ekonomi"}
        ),
        on=kolom_id,
        how="inner"
    )

    hasil = hasil.merge(
        jarak[
            [kolom_id, "Peringkat"]
        ].rename(
            columns={"Peringkat": "Rank_Jarak"}
        ),
        on=kolom_id,
        how="inner"
    )

    # Hanya kandidat yang memperoleh peringkat di semua skenario.
    hasil = hasil.dropna(
        subset=[
            "Rank_Baseline",
            "Rank_Ekonomi",
            "Rank_Jarak"
        ]
    ).copy()

    def hitung_spearman(kolom_a, kolom_b):
        if len(hasil) < 2:
            return np.nan

        return hasil[kolom_a].corr(
            hasil[kolom_b],
            method="spearman"
        )

    rho_ekonomi = hitung_spearman(
        "Rank_Baseline",
        "Rank_Ekonomi"
    )

    rho_jarak = hitung_spearman(
        "Rank_Baseline",
        "Rank_Jarak"
    )

    hasil["Perubahan_Ekonomi"] = (
        hasil["Rank_Ekonomi"]
        - hasil["Rank_Baseline"]
    )

    hasil["Perubahan_Jarak"] = (
        hasil["Rank_Jarak"]
        - hasil["Rank_Baseline"]
    )

    ringkasan = pd.DataFrame({
        "Perbandingan": [
            "Baseline vs Afirmasi Ekonomi",
            "Baseline vs Afirmasi Wilayah Terpencil"
        ],
        "Spearman_Rho": [
            rho_ekonomi,
            rho_jarak
        ]
    })

    return hasil, ringkasan


# =========================================================
# METODE SAW KLASIK
# =========================================================

def evaluasi_saw(data):
    hasil = data.copy()

    kolom_kriteria = [
        "Indeks_C1",
        "Indeks_C2",
        "Indeks_C3",
        "Indeks_C4"
    ]

    hasil["Skor_SAW"] = (
        hasil[kolom_kriteria]
        .mean(axis=1, skipna=False)
    )

    hasil["Peringkat_SAW"] = np.nan

    lolos = hasil[
        (hasil["Flag_Gugur"] == False)
        & (hasil["Skor_SAW"].notna())
    ].copy()

    if not lolos.empty:
        lolos["Peringkat_SAW"] = lolos[
            "Skor_SAW"
        ].rank(
            ascending=False,
            method="min"
        )

        hasil.loc[
            lolos.index,
            "Peringkat_SAW"
        ] = lolos["Peringkat_SAW"]

    return hasil
