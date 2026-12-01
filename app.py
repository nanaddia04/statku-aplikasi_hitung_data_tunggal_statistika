import streamlit as st
import csv
import io
import math

# ==========================================================
# FUNGSI PERHITUNGAN STATISTIK MANUAL (TANPA LIBRARY STATISTIK)
# ==========================================================

def urutkan_data(data):
    arr = list(data)
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

def hitung_mean(data):
    total = 0.0
    for x in data:
        total += x
    return total / len(data)

def hitung_kuartil_inc(urut, p):
    n = len(urut)
    pos = p * (n - 1)
    bawah = math.floor(pos)
    atas = math.ceil(pos)
    if bawah == atas:
        return urut[bawah]
    return urut[bawah] + (pos - bawah) * (urut[atas] - urut[bawah])

def hitung_modus(urut):
    frek = {}
    for x in urut:
        frek[x] = frek.get(x, 0) + 1
    maks = max(frek.values())
    if maks == 1:
        return "Tidak ada modus"
    daftar = [str(int(k)) if float(k).is_integer() else str(k) for k, v in frek.items() if v == maks]
    return f"{', '.join(daftar)} (frekuensi {maks})"

def hitung_variansi_simpangan(data, mean):
    sq = sum((x - mean) ** 2 for x in data)
    n = len(data)
    var_s = sq / (n - 1)
    var_p = sq / n
    return var_s, math.sqrt(var_s), var_p, math.sqrt(var_p)

def hitung_tabel_sturges(urut):
    n = len(urut)
    k = max(1, math.ceil(1 + 3.322 * math.log10(n)))
    rentang = urut[-1] - urut[0]
    lebar = (rentang / k) if rentang > 0 else 1.0
    tabel = []
    bawah = urut[0]

    for i in range(k):
        atas = bawah + lebar
        if i < k - 1:
            f = sum(1 for x in urut if bawah <= x < atas)
            tutup = ")"
        else:
            f = sum(1 for x in urut if bawah <= x <= atas + 1e-9)
            tutup = "]"
        peluang = f / n
        tabel.append({
            "Kelas": i + 1,
            "Interval Kelas": f"[{bawah:.2f} - {atas:.2f}{tutup}",
            "Frekuensi": f,
            "Frek. Relatif": round(peluang, 4),
            "Persen (%)": f"{peluang * 100:.2f}%",
            "bawah": bawah,
            "atas": atas
        })
        bawah = atas
    return tabel

def buat_svg_histogram(tabel):
    w, h = 620, 340
    pad_k, pad_kn, pad_a, pad_b = 45, 25, 25, 42
    dasar_y = h - pad_b
    area_h = h - pad_a - pad_b
    area_w = w - pad_k - pad_kn
    frek_maks = max((item["Frekuensi"] for item in tabel), default=1) or 1
    jumlah_kelas = len(tabel)
    lebar_b = area_w / jumlah_kelas

    elemen = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="background:#ffffff; border:1px solid #cbd5e1; border-radius:4px;">'
    ]

    # Garis grid horizontal tipis seperti pada kanvas Tkinter
    langkah_grid = max(1, frek_maks)
    for g in range(langkah_grid + 1):
        gy = dasar_y - (g / langkah_grid) * area_h
        elemen.append(
            f'<line x1="{pad_k}" y1="{gy:.2f}" x2="{w - pad_kn}" y2="{gy:.2f}" '
            f'stroke="#e2e8f0" stroke-width="1"/>'
        )

    # Garis sumbu X dan Y hitam
    elemen.append(f'<line x1="{pad_k}" y1="{dasar_y}" x2="{w - pad_kn}" y2="{dasar_y}" stroke="#1e293b" stroke-width="1.5"/>')
    elemen.append(f'<line x1="{pad_k}" y1="{pad_a}" x2="{pad_k}" y2="{dasar_y}" stroke="#1e293b" stroke-width="1.5"/>')

    # Batang histogram biru (#4f86f7 / #3b82f6)
    for idx, item in enumerate(tabel):
        x1 = pad_k + idx * lebar_b
        tinggi_b = (item["Frekuensi"] / frek_maks) * area_h
        y1 = dasar_y - tinggi_b
        elemen.append(
            f'<rect x="{x1:.2f}" y="{y1:.2f}" width="{lebar_b:.2f}" height="{tinggi_b:.2f}" '
            f'fill="#4a86e8" stroke="#1e293b" stroke-width="1.2"/>'
        )
        if item["Frekuensi"] > 0:
            elemen.append(
                f'<text x="{(x1 + lebar_b / 2):.2f}" y="{(y1 - 5):.2f}" text-anchor="middle" '
                f'font-size="11" font-weight="bold" fill="#0f172a">{item["Frekuensi"]}</text>'
            )
        elemen.append(
            f'<text x="{x1:.2f}" y="{dasar_y + 18}" text-anchor="middle" font-size="11" fill="#0f172a">'
            f'{item["bawah"]:.1f}</text>'
        )

    elemen.append(
        f'<text x="{(pad_k + jumlah_kelas * lebar_b):.2f}" y="{dasar_y + 18}" text-anchor="middle" '
        f'font-size="11" fill="#0f172a">{tabel[-1]["atas"]:.1f}</text>'
    )
    elemen.append('</svg>')
    return "\n".join(elemen)


# ==========================================================
# KONFIGURASI TAMPILAN STREAMLIT
# ==========================================================

st.set_page_config(
    page_title="StatKu - Analisis Statistik Deskriptif Data Tunggal",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
    <style>
    /* Latar gradasi pastel pink - putih - biru muda */
    .stApp {
        background: linear-gradient(135deg, #ffd6e7 0%, #ffffff 52%, #a6daff 100%);
    }
    /* Kotak Halaman Pembuka (Start) */
    .hero-box {
        background: linear-gradient(135deg, #ffd6e7 0%, #e0f2fe 55%, #bae6fd 100%);
        padding: 2.5rem 2rem;
        border-radius: 16px;
        text-align: center;
        border: 1.5px solid #93c5fd;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
        max-width: 680px;
        margin: 3rem auto 1.5rem auto;
    }
    /* Header Banner Halaman Utama mirip Tkinter */
    .banner-header {
        background-color: #a6daff;
        padding: 0.9rem 1.4rem;
        border-radius: 6px;
        margin-bottom: 0.8rem;
    }
    /* Container kartu merah muda lembut mirip LabelFrame Tkinter */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffd6e7;
        border: 1.5px solid #f472b6;
        border-radius: 8px;
        padding: 0.7rem 0.9rem;
    }
    .judul-panel {
        font-weight: 700;
        font-size: 14.5px;
        color: #0f172a;
        margin-bottom: 0.4rem;
    }
    /* Kotak teks input data putih bersih */
    .stTextArea textarea {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #94a3b8 !important;
        border-radius: 4px !important;
        font-family: Consolas, monospace !important;
    }
    /* Kotak ringkasan statistik putih monospace mirip Text widget Tkinter */
    .kotak-laporan {
        background-color: #ffffff;
        color: #0f172a;
        border: 1px solid #94a3b8;
        border-radius: 4px;
        padding: 12px 14px;
        font-family: Consolas, "Courier New", monospace;
        font-size: 13px;
        line-height: 1.45;
        white-space: pre;
        overflow-x: auto;
    }
    /* Tabel nomor 3 putih bersih */
    div[data-testid="stDataFrame"] {
        background-color: #ffffff !important;
        border: 1px solid #94a3b8 !important;
        border-radius: 4px;
    }
    /* Styling Tombol sesuai warna Tkinter */
    .btn-hijau button {
        background-color: #2e8b57 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 4px !important;
        font-weight: 600 !important;
    }
    .btn-hijau button:hover {
        background-color: #246b43 !important;
        color: #ffffff !important;
    }
    .btn-biru button {
        background-color: #2563eb !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 4px !important;
        font-weight: 600 !important;
    }
    .btn-biru button:hover {
        background-color: #1d4ed8 !important;
        color: #ffffff !important;
    }
    .btn-merah button {
        background-color: #dc2626 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 4px !important;
        font-weight: 600 !important;
    }
    .btn-merah button:hover {
        background-color: #b91c1c !important;
        color: #ffffff !important;
    }
    .btn-kembali button {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #94a3b8 !important;
        border-radius: 6px !important;
    }
    </style>
""", unsafe_allow_html=True)

if "mulai" not in st.session_state:
    st.session_state.mulai = False
if "input_teks" not in st.session_state:
    st.session_state.input_teks = "34 55 67 78 86 79 90"
if "show_uploader" not in st.session_state:
    st.session_state.show_uploader = False

# ==========================================================
# 1. HALAMAN PEMBUKA (START)
# ==========================================================
if not st.session_state.mulai:
    st.markdown("""
        <div class="hero-box">
            <h1 style="color:#0f172a; margin-bottom:0.2rem; font-size:2.4rem;">📊 StatKu</h1>
            <h4 style="color:#1e293b; margin-top:0; font-weight:600;">Aplikasi Analisis Statistik Deskriptif Data Tunggal</h4>
            <p style="color:#334155; font-size:15px; line-height:1.6; margin-top:1rem;">
                Selamat datang di StatKu, aplikasi web interaktif untuk analisis statistik deskriptif data tunggal.
                Anda dapat mengunggah data numerik, menghitung mean, median, modus, standar deviasi, varians, kuartil,
                dan mendeteksi outlier menggunakan metode Tukey's fences. Dapatkan ringkasan statistik yang akurat
                dan visualisasi data yang informatif dengan mudah dan cepat.
            </p>
        </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1.4, 1, 1.4])
    with col2:
        st.markdown('<div class="btn-hijau">', unsafe_allow_html=True)
        if st.button("🚀 Start Analisis Sekarang", use_container_width=True):
            st.session_state.mulai = True
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

# ==========================================================
# 2. HALAMAN UTAMA KALKULATOR STATISTIK
# ==========================================================
else:
    col_head, col_back = st.columns([6, 1])
    with col_head:
        st.markdown("""
            <div class="banner-header">
                <h3 style="margin:0; color:#0f172a; font-size:1.35rem;">StatKu: Analisis Statistik Deskriptif Data Tunggal</h3>
                <span style="color:#1e293b; font-size:0.88rem;">Manual Tanpa Library Statistik | Kuartil Interpolasi Linear & Aturan Sturges</span>
            </div>
        """, unsafe_allow_html=True)
    with col_back:
        st.write("")
        st.markdown('<div class="btn-kembali">', unsafe_allow_html=True)
        if st.button("⬅️ Awal", use_container_width=True):
            st.session_state.mulai = False
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    panel_kiri, panel_kanan = st.columns([1.05, 1], gap="medium")

    with panel_kiri:
        # KOTAK 1: INPUT DATA TUNGGAL
        with st.container(border=True):
            st.markdown('<div class="judul-panel">Input Data Tunggal (Koma, Spasi, atau Baris Baru)</div>', unsafe_allow_html=True)
            teks_mentah = st.text_area(
                label="Input Data",
                label_visibility="collapsed",
                value=st.session_state.input_teks,
                height=105,
                placeholder="Contoh: 34 55 67 78 86 79 90"
            )
            st.session_state.input_teks = teks_mentah

            # Baris tombol persis seperti Tkinter: [Buka CSV] [Proses Analisis] [spacer] [Bersihkan]
            b1, b2, b_spasi, b3 = st.columns([1.1, 1.45, 0.9, 1.1])
            with b1:
                st.markdown('<div class="btn-biru">', unsafe_allow_html=True)
                klik_csv = st.button("Buka CSV", use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)
            with b2:
                st.markdown('<div class="btn-hijau">', unsafe_allow_html=True)
                proses = st.button("Proses Analisis", use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)
            with b3:
                st.markdown('<div class="btn-merah">', unsafe_allow_html=True)
                bersih_btn = st.button("Bersihkan", use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)

            if klik_csv:
                st.session_state.show_uploader = not st.session_state.show_uploader
            if bersih_btn:
                st.session_state.input_teks = ""
                st.rerun()

            if st.session_state.show_uploader:
                file_csv = st.file_uploader("Pilih file CSV", type=["csv"], label_visibility="collapsed")
                if file_csv is not None:
                    isi = file_csv.getvalue().decode("utf-8-sig")
                    pembaca = csv.reader(io.StringIO(isi))
                    daftar_angka = []
                    for baris in pembaca:
                        for sel in baris:
                            bersih = sel.strip()
                            if bersih:
                                try:
                                    val = float(bersih)
                                    daftar_angka.append(str(int(val)) if val.is_integer() else str(val))
                                except ValueError:
                                    continue
                    if daftar_angka:
                        st.session_state.input_teks = " ".join(daftar_angka)
                        st.session_state.show_uploader = False
                        st.rerun()
                    else:
                        st.warning("Tidak ada angka valid di dalam file CSV.")

    # LOGIKA PERHITUNGAN & OUTPUT
    token = (
        teks_mentah.replace(",", " ")
        .replace(";", " ")
        .replace("\n", " ")
        .split()
    )

    if token:
        try:
            data_asli = [float(item) for item in token]
            if len(data_asli) < 2:
                with panel_kiri:
                    st.warning("Masukkan minimal 2 angka untuk dianalisis.")
            else:
                urut = urutkan_data(data_asli)
                n = len(urut)
                rentang = urut[-1] - urut[0]
                mean = hitung_mean(urut)
                q1 = hitung_kuartil_inc(urut, 0.25)
                q2 = hitung_kuartil_inc(urut, 0.50)
                q3 = hitung_kuartil_inc(urut, 0.75)
                iqr = q3 - q1
                pagar_bawah = q1 - 1.5 * iqr
                pagar_atas = q3 + 1.5 * iqr
                pencilan = [x for x in urut if x < pagar_bawah or x > pagar_atas]
                var_s, std_s, var_p, std_p = hitung_variansi_simpangan(urut, mean)

                pencilan_str = (
                    ", ".join(str(int(x)) if x.is_integer() else f"{x:.4f}" for x in pencilan)
                    if pencilan else "Tidak ada pencilan"
                )

                laporan = (
                    f"Jumlah Data (n)          : {n}\n"
                    f"Minimum / Maksimum       : {urut[0]:.4f} / {urut[-1]:.4f}\n"
                    f"Jangkauan (Range)        : {rentang:.4f}\n"
                    f"--------------------------------------------------\n"
                    f"Rata-rata (Mean)         : {mean:.4f}\n"
                    f"Median (Q2)              : {q2:.4f}\n"
                    f"Modus                    : {hitung_modus(urut)}\n"
                    f"--------------------------------------------------\n"
                    f"Kuartil 1 (Q1)           : {q1:.4f}\n"
                    f"Kuartil 3 (Q3)           : {q3:.4f}\n"
                    f"IQR (Q3 - Q1)            : {iqr:.4f}\n"
                    f"--------------------------------------------------\n"
                    f"Variansi Sampel (s^2)    : {var_s:.4f}\n"
                    f"Simpangan Baku Sampel (s): {std_s:.4f}\n"
                    f"Variansi Populasi (sigma^2): {var_p:.4f}\n"
                    f"Simpangan Baku Pop. (sigma): {std_p:.4f}\n"
                    f"--------------------------------------------------\n"
                    f"Batas Bawah (Q1-1.5*IQR) : {pagar_bawah:.4f}\n"
                    f"Batas Atas (Q3+1.5*IQR)  : {pagar_atas:.4f}\n"
                    f"Pencilan Terdeteksi      : {pencilan_str}"
                )

                with panel_kiri:
                    with st.container(border=True):
                        st.markdown('<div class="judul-panel">Ringkasan Statistik Deskriptif & Pencilan</div>', unsafe_allow_html=True)
                        st.markdown(f'<div class="kotak-laporan">{laporan}</div>', unsafe_allow_html=True)

                tabel = hitung_tabel_sturges(urut)
                tabel_tampil = [
                    {
                        "Kelas": row["Kelas"],
                        "Interval Kelas": row["Interval Kelas"],
                        "Frekuensi": row["Frekuensi"],
                        "Frek. Relatif": f"{row['Frek. Relatif']:.4f}",
                        "Persen (%)": row["Persen (%)"]
                    }
                    for row in tabel
                ]

                with panel_kanan:
                    with st.container(border=True):
                        st.markdown('<div class="judul-panel">Tabel Frekuensi (Sturges), Peluang Empiris & Persentase</div>', unsafe_allow_html=True)
                        st.dataframe(tabel_tampil, use_container_width=True, hide_index=True)

                    with st.container(border=True):
                        st.markdown('<div class="judul-panel">Histogram Distribusi Frekuensi</div>', unsafe_allow_html=True)
                        st.markdown(buat_svg_histogram(tabel), unsafe_allow_html=True)

        except ValueError:
            with panel_kiri:
                st.error("Format Salah: Pastikan semua input berupa angka.")