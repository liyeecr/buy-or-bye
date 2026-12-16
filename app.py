import math
import datetime as dt

import pandas as pd
import streamlit as st


# -----------------------------
# Pengaturan halaman
# -----------------------------
st.set_page_config(
    page_title="BUY OR BYE",
    page_icon="🛒",
    layout="centered"
)

# Warna sederhana agar sesuai dengan tema kelompok
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700;800;900&family=Poppins:wght@500;600;700;800&display=swap');

:root {
    --ink: #34334A;
    --muted: #77758B;
    --coral: #FF806B;
    --coral-dark: #F16E5B;
    --peach: #FFF0E9;
    --lilac: #F0EDFF;
    --mint: #E4F7EF;
    --sky: #EAF5FF;
}

html, body, [class*="css"], .stApp {
    font-family: 'Nunito', sans-serif;
    color: var(--ink);
}
.stApp {
    background: linear-gradient(145deg, #FFF8F3 0%, #F4F2FF 52%, #EFF8FF 100%);
}
[data-testid="stSidebar"] {
    background: #FFF1E9;
    border-right: 1px solid #F6DED3;
}
[data-testid="stSidebar"] * { font-family: 'Nunito', sans-serif; }
h1, h2, h3, h4 {
    font-family: 'Poppins', sans-serif !important;
    color: #39364F;
    letter-spacing: -0.5px;
}
p, label, .stCaption { color: var(--muted); }
[data-testid="stMetric"] {
    background: rgba(255,255,255,0.82);
    border: 1px solid #F1E7E4;
    border-radius: 18px;
    padding: 14px 16px;
    box-shadow: 0 5px 18px rgba(78, 62, 91, 0.05);
}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {
    background: var(--coral);
    color: white;
    border: 0;
    border-radius: 14px;
    padding: 0.55rem 1.1rem;
    font-family: 'Nunito', sans-serif;
    font-weight: 800;
    transition: all 0.2s ease;
}
.stButton button:hover, .stDownloadButton button:hover, [data-testid="stFormSubmitButton"] button:hover {
    background: var(--coral-dark);
    color: white;
    transform: translateY(-2px);
    box-shadow: 0 6px 14px rgba(241, 110, 91, 0.22);
}
.stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div,
.stTextArea textarea, .stDateInput input {
    border-radius: 13px;
}
button[data-baseweb="tab"] {
    font-family: 'Nunito', sans-serif;
    font-weight: 800;
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--coral); }
hr { border-color: #EDE5E8; }
</style>
""", unsafe_allow_html=True)


# -----------------------------
# Data awal dan kategori
# -----------------------------
TX_COLUMNS = ["Tanggal", "Jenis", "Kategori", "Keterangan", "Jumlah"]

KATEGORI_MASUK = ["Uang saku", "Gaji", "Hadiah", "Lainnya"]
KATEGORI_KELUAR = [
    "Makan & minum", "Transport", "Belanja", "Tagihan",
    "Hiburan", "Pendidikan", "Tabungan", "Lainnya"
]

# Angka menunjukkan tambahan skor risiko.
SKOR_ALASAN = {
    "Benar-benar butuh": 0,
    "Hanya ingin": 1,
    "Diskon / flash sale": 2,
    "Rekomendasi influencer": 2,
    "Ikut tren / FOMO": 3
}

SKOR_KEBUTUHAN = {
    "Kebutuhan pokok": 0,
    "Penting tapi bisa ditunda": 1,
    "Keinginan": 2
}

# Menyimpan data sementara selama aplikasi dibuka.
if "riwayat" not in st.session_state:
    st.session_state.riwayat = []

if "transaksi" not in st.session_state:
    st.session_state.transaksi = []

if "rekomendasi_terakhir" not in st.session_state:
    st.session_state.rekomendasi_terakhir = None

if "streak" not in st.session_state:
    st.session_state.streak = 0

if "streak_terbaik" not in st.session_state:
    st.session_state.streak_terbaik = 0


# -----------------------------
# Fungsi bantuan
# -----------------------------
def rupiah(angka):
    """Mengubah angka menjadi format Rupiah."""
    return "Rp" + format(int(angka), ",").replace(",", ".")


def tambah_transaksi(tanggal, jenis, kategori, keterangan, jumlah):
    """Menyimpan satu transaksi ke Dana Tracker."""
    transaksi_baru = {
        "Tanggal": tanggal,
        "Jenis": jenis,
        "Kategori": kategori,
        "Keterangan": keterangan,
        "Jumlah": jumlah
    }
    st.session_state.transaksi.append(transaksi_baru)


def evaluasi_barang(harga, sisa_anggaran, kebutuhan, alasan, sudah_punya):
    """Menentukan BELI, TUNDA, atau HINDARI berdasarkan aturan."""
    if harga > sisa_anggaran:
        return "HINDARI", ["Harga melebihi sisa anggaran."]

    skor = 0
    alasan_hasil = []

    if sisa_anggaran > 0:
        persentase = harga / sisa_anggaran
    else:
        persentase = 1

    if persentase > 0.5:
        skor += 3
        alasan_hasil.append(
            f"Harga menggunakan {persentase:.0%} dari sisa anggaran."
        )
    elif persentase > 0.25:
        skor += 1
        alasan_hasil.append(
            f"Harga menggunakan {persentase:.0%} dari sisa anggaran."
        )

    skor += SKOR_KEBUTUHAN[kebutuhan]
    if SKOR_KEBUTUHAN[kebutuhan] > 0:
        alasan_hasil.append("Kategori barang: " + kebutuhan.lower() + ".")

    skor += SKOR_ALASAN[alasan]
    if SKOR_ALASAN[alasan] > 0:
        alasan_hasil.append("Alasan membeli: " + alasan.lower() + ".")

    if sudah_punya:
        skor += 2
        alasan_hasil.append("Kamu sudah memiliki barang yang serupa.")

    if skor <= 2:
        hasil = "BELI"
    elif skor <= 5:
        hasil = "TUNDA"
    else:
        hasil = "HINDARI"

    if len(alasan_hasil) == 0:
        alasan_hasil.append("Tidak ada tanda risiko dari pilihan yang dimasukkan.")

    return hasil, alasan_hasil


def pilih_wishlist(daftar_harga, daftar_prioritas, anggaran):
    """Memilih barang dengan prioritas terbesar menggunakan Knapsack 0/1."""
    satuan = 1000
    jumlah_barang = len(daftar_harga)
    kapasitas = int(anggaran // satuan)

    # Mengubah harga menjadi satuan ribuan Rupiah.
    berat = []
    for harga in daftar_harga:
        berat.append(math.ceil(harga / satuan))

    # Tabel untuk menyimpan hasil terbaik sementara.
    tabel = []
    for baris in range(jumlah_barang + 1):
        tabel.append([0] * (kapasitas + 1))

    # Menghitung nilai terbaik untuk setiap kapasitas anggaran.
    for i in range(1, jumlah_barang + 1):
        for sisa in range(kapasitas + 1):
            tabel[i][sisa] = tabel[i - 1][sisa]

            if berat[i - 1] <= sisa:
                nilai_baru = (
                    tabel[i - 1][sisa - berat[i - 1]]
                    + daftar_prioritas[i - 1]
                )

                if nilai_baru > tabel[i][sisa]:
                    tabel[i][sisa] = nilai_baru

    # Menelusuri tabel untuk mengetahui barang yang dipilih.
    barang_dipilih = []
    sisa = kapasitas

    for i in range(jumlah_barang, 0, -1):
        if tabel[i][sisa] != tabel[i - 1][sisa]:
            barang_dipilih.append(i - 1)
            sisa -= berat[i - 1]

    return barang_dipilih


def tampilkan_rekomendasi(data):
    """Menampilkan hasil evaluasi dengan warna yang berbeda."""
    hasil = data["Rekomendasi"]

    if hasil == "BELI":
        st.success("✅ BELI — Barang masih sesuai dengan aturan anggaran.")
        tips = "Tetap pertimbangkan kebutuhan dan catat pembelian."
    elif hasil == "TUNDA":
        st.warning("⏳ TUNDA — Sebaiknya pikirkan kembali sebelum membeli.")
        tips = "Tunggu 24 jam atau cari pilihan yang lebih murah."
    else:
        st.error("🚫 HINDARI — Pembelian memiliki risiko terlalu tinggi.")
        tips = "Sebaiknya jangan membeli barang ini sekarang."

    st.markdown("**Barang:** " + data["Barang"])
    st.markdown("**Harga:** " + rupiah(data["Harga"]))
    st.markdown("**Alasan rekomendasi:**")
    for alasan in data["Alasan"]:
        st.write("- " + alasan)

    st.info("Tips: " + tips)


# -----------------------------
# Menghitung kondisi keuangan
# -----------------------------
data_transaksi = pd.DataFrame(
    st.session_state.transaksi,
    columns=TX_COLUMNS
)

pemasukan = data_transaksi.loc[
    data_transaksi["Jenis"] == "Pemasukan", "Jumlah"
].sum()

pengeluaran = data_transaksi.loc[
    data_transaksi["Jenis"] == "Pengeluaran", "Jumlah"
].sum()


# -----------------------------
# Sidebar
# -----------------------------
st.sidebar.title("💼 Ringkasan Keuangan")

anggaran = st.sidebar.number_input(
    "Anggaran bulan ini (Rp)",
    min_value=0,
    value=2000000,
    step=50000
)

sisa_anggaran = anggaran - pengeluaran

st.sidebar.metric("Sisa anggaran", rupiah(sisa_anggaran))

if anggaran > 0:
    persen_terpakai = pengeluaran / anggaran
else:
    persen_terpakai = 0

st.sidebar.progress(
    min(max(persen_terpakai, 0), 1),
    text="Anggaran terpakai: " + rupiah(pengeluaran)
)

st.sidebar.metric("Streak", st.session_state.streak)
st.sidebar.caption(
    "Streak terbaik: " + str(st.session_state.streak_terbaik)
)


# -----------------------------
# Judul dan tab aplikasi
# -----------------------------
st.markdown(
    "<div style='background:linear-gradient(115deg,#FF806B,#FFAA91); "
    "color:white;padding:22px 24px;border-radius:22px; "
    "box-shadow:0 9px 22px rgba(241,110,91,.18);'>"
    "<div style='font-size:13px;font-weight:800;letter-spacing:2px;opacity:.95;'>"
    "SMART SPENDING, HAPPY LIVING ✨</div>"
    "<div style='font-family:Poppins,sans-serif;font-size:34px;font-weight:800;'>"
    "🛒 BUY OR BYE</div>"
    "<div style='font-size:15px;font-weight:700;'>Pause dulu, checkout kemudian!</div></div>",
    unsafe_allow_html=True
)
st.write("Biar wishlist tetap happy, tapi dompet juga aman. Yuk, belanja lebih mindful! 💗")

tab_evaluasi, tab_prioritas, tab_dana, tab_riwayat = st.tabs([
    "🛍️ Evaluasi",
    "🎯 Prioritas",
    "💰 Dana Tracker",
    "📜 Riwayat"
])


# -----------------------------
# TAB 1: EVALUASI
# -----------------------------
with tab_evaluasi:
    st.subheader("Mau beli apa hari ini?")

    with st.form("form_evaluasi"):
        nama_barang = st.text_input(
            "Nama barang",
            placeholder="Contoh: Sepatu sneakers"
        )

        kolom1, kolom2 = st.columns(2)

        harga_barang = kolom1.number_input(
            "Harga (Rp)",
            min_value=0,
            value=100000,
            step=10000
        )

        kebutuhan = kolom2.selectbox(
            "Kategori kebutuhan",
            list(SKOR_KEBUTUHAN.keys())
        )

        alasan_beli = st.selectbox(
            "Alasan utama membeli",
            list(SKOR_ALASAN.keys())
        )

        sudah_punya = st.checkbox(
            "Saya sudah punya barang serupa"
        )

        tombol_evaluasi = st.form_submit_button("Evaluasi sekarang")

    if tombol_evaluasi:
        if nama_barang.strip() == "":
            st.warning("Nama barang harus diisi.")
        else:
            hasil, alasan_hasil = evaluasi_barang(
                harga_barang,
                sisa_anggaran,
                kebutuhan,
                alasan_beli,
                sudah_punya
            )

            st.session_state.rekomendasi_terakhir = {
                "Barang": nama_barang,
                "Harga": harga_barang,
                "Rekomendasi": hasil,
                "Alasan": alasan_hasil
            }

    data_terakhir = st.session_state.rekomendasi_terakhir

    if data_terakhir is not None:
        st.divider()
        tampilkan_rekomendasi(data_terakhir)

        st.write("Apa keputusan kamu?")
        kolom_beli, kolom_tunda = st.columns(2)

        if kolom_beli.button("🛒 Saya jadi membeli"):
            sesuai = data_terakhir["Rekomendasi"] == "BELI"

            if sesuai:
                st.session_state.streak += 1
            else:
                st.session_state.streak = 0

            if st.session_state.streak > st.session_state.streak_terbaik:
                st.session_state.streak_terbaik = st.session_state.streak

            st.session_state.riwayat.append({
                "Barang": data_terakhir["Barang"],
                "Harga": data_terakhir["Harga"],
                "Rekomendasi": data_terakhir["Rekomendasi"],
                "Dibeli": "Ya",
                "Sesuai rekomendasi": sesuai
            })

            tambah_transaksi(
                dt.date.today(),
                "Pengeluaran",
                "Belanja",
                data_terakhir["Barang"],
                data_terakhir["Harga"]
            )

            st.session_state.rekomendasi_terakhir = None
            st.rerun()

        if kolom_tunda.button("✋ Tidak jadi / menunda"):
            sesuai = data_terakhir["Rekomendasi"] != "BELI"

            if sesuai:
                st.session_state.streak += 1
            else:
                st.session_state.streak = 0

            if st.session_state.streak > st.session_state.streak_terbaik:
                st.session_state.streak_terbaik = st.session_state.streak

            st.session_state.riwayat.append({
                "Barang": data_terakhir["Barang"],
                "Harga": data_terakhir["Harga"],
                "Rekomendasi": data_terakhir["Rekomendasi"],
                "Dibeli": "Tidak",
                "Sesuai rekomendasi": sesuai
            })

            st.session_state.rekomendasi_terakhir = None
            st.rerun()


# -----------------------------
# TAB 2: PRIORITAS WISHLIST
# -----------------------------
with tab_prioritas:
    st.subheader("Prioritaskan wishlist")
    st.write(
        "Masukkan barang, harga, dan nilai prioritas. "
        "Nilai prioritas 1 berarti rendah dan 10 berarti tinggi."
    )

    daftar_wishlist = st.data_editor(
        pd.DataFrame({
            "Barang": ["Sepatu", "Buku kuliah", "Headset"],
            "Harga": [500000, 150000, 350000],
            "Prioritas": [4, 9, 6]
        }),
        num_rows="dynamic",
        width="stretch"
    )

    anggaran_wishlist = st.number_input(
        "Anggaran untuk wishlist (Rp)",
        min_value=0,
        value=max(int(sisa_anggaran), 0),
        step=50000
    )

    if st.button("🎯 Hitung prioritas"):
        if daftar_wishlist.empty:
            st.warning("Masukkan minimal satu barang.")
        elif (daftar_wishlist["Harga"] < 0).any():
            st.warning("Harga barang tidak boleh negatif.")
        elif (daftar_wishlist["Prioritas"] < 1).any() or (
            daftar_wishlist["Prioritas"] > 10
        ).any():
            st.warning("Prioritas harus berada di antara 1 sampai 10.")
        else:
            indeks_dipilih = pilih_wishlist(
                daftar_wishlist["Harga"].astype(int).tolist(),
                daftar_wishlist["Prioritas"].astype(int).tolist(),
                anggaran_wishlist
            )

            barang_dipilih = daftar_wishlist.iloc[indeks_dipilih]
            barang_lain = daftar_wishlist.drop(indeks_dipilih)

            total_harga = barang_dipilih["Harga"].sum()
            total_prioritas = barang_dipilih["Prioritas"].sum()

            kolom1, kolom2 = st.columns(2)
            kolom1.metric("Total harga pilihan", rupiah(total_harga))
            kolom2.metric("Total prioritas", int(total_prioritas))

            nama_dipilih = ", ".join(barang_dipilih["Barang"].astype(str))
            nama_lain = ", ".join(barang_lain["Barang"].astype(str))

            st.success("Barang yang dipilih: " + (nama_dipilih or "-"))
            st.info("Barang yang ditunda: " + (nama_lain or "-"))


# -----------------------------
# TAB 3: DANA TRACKER
# -----------------------------
with tab_dana:
    st.subheader("Dana Tracker")

    kolom1, kolom2, kolom3 = st.columns(3)
    kolom1.metric("📥 Pemasukan", rupiah(pemasukan))
    kolom2.metric("📤 Pengeluaran", rupiah(pengeluaran))
    kolom3.metric("💵 Saldo", rupiah(pemasukan - pengeluaran))

    if anggaran > 0:
        st.progress(
            min(persen_terpakai, 1),
            text=f"Anggaran terpakai: {persen_terpakai:.0%}"
        )

        if persen_terpakai >= 1:
            st.error("Anggaran bulan ini sudah habis.")
        elif persen_terpakai >= 0.8:
            st.warning("Hati-hati, anggaran hampir habis.")

    with st.expander("➕ Catat transaksi", expanded=data_transaksi.empty):
        jenis_transaksi = st.radio(
            "Jenis transaksi",
            ["Pengeluaran", "Pemasukan"],
            horizontal=True
        )

        with st.form("form_transaksi"):
            kolom1, kolom2 = st.columns(2)

            tanggal = kolom1.date_input("Tanggal", dt.date.today())

            if jenis_transaksi == "Pemasukan":
                pilihan_kategori = KATEGORI_MASUK
            else:
                pilihan_kategori = KATEGORI_KELUAR

            kategori = kolom2.selectbox(
                "Kategori",
                pilihan_kategori
            )

            keterangan = st.text_input(
                "Keterangan",
                placeholder="Contoh: makan siang"
            )

            jumlah = st.number_input(
                "Jumlah (Rp)",
                min_value=0,
                step=10000
            )

            tombol_simpan = st.form_submit_button("Simpan transaksi")

            if tombol_simpan:
                if jumlah > 0:
                    tambah_transaksi(
                        tanggal,
                        jenis_transaksi,
                        kategori,
                        keterangan,
                        jumlah
                    )
                    st.success("Transaksi berhasil disimpan.")
                    st.rerun()
                else:
                    st.warning("Jumlah harus lebih dari 0.")

    # Tampilkan grafik dan tabel jika sudah ada transaksi.
    data_transaksi = pd.DataFrame(
        st.session_state.transaksi,
        columns=TX_COLUMNS
    )

    if not data_transaksi.empty:
        pengeluaran_data = data_transaksi[
            data_transaksi["Jenis"] == "Pengeluaran"
        ]

        if not pengeluaran_data.empty:
            st.markdown("**Pengeluaran per kategori**")
            grafik_kategori = pengeluaran_data.groupby("Kategori")[
                "Jumlah"
            ].sum()
            st.bar_chart(grafik_kategori)

        st.markdown("**Daftar transaksi**")
        st.dataframe(
            data_transaksi.sort_values("Tanggal", ascending=False),
            width="stretch",
            hide_index=True
        )

        kolom1, kolom2 = st.columns(2)

        if kolom1.button("↩️ Hapus transaksi terakhir"):
            if len(st.session_state.transaksi) > 0:
                st.session_state.transaksi.pop()
                st.rerun()

        csv_transaksi = data_transaksi.to_csv(index=False).encode("utf-8")
        kolom2.download_button(
            "⬇️ Unduh CSV",
            csv_transaksi,
            "dana_tracker.csv",
            "text/csv"
        )

    file_csv = st.file_uploader(
        "Muat data transaksi dari CSV",
        type=["csv"]
    )

    if file_csv is not None and st.button("Muat data CSV"):
        data_csv = pd.read_csv(file_csv)

        if all(kolom in data_csv.columns for kolom in TX_COLUMNS):
            data_csv["Tanggal"] = pd.to_datetime(
                data_csv["Tanggal"]
            ).dt.date

            st.session_state.transaksi = data_csv[
                TX_COLUMNS
            ].to_dict("records")

            st.success("Data transaksi berhasil dimuat.")
            st.rerun()
        else:
            st.error("Kolom pada file CSV tidak sesuai.")


# -----------------------------
# TAB 4: RIWAYAT KEPUTUSAN
# -----------------------------
with tab_riwayat:
    st.subheader("Riwayat keputusan")

    if len(st.session_state.riwayat) > 0:
        data_riwayat = pd.DataFrame(st.session_state.riwayat)

        kolom1, kolom2, kolom3 = st.columns(3)
        kolom1.metric("Total keputusan", len(data_riwayat))

        jumlah_sesuai = data_riwayat[
            "Sesuai rekomendasi"
        ].sum()

        persentase_sesuai = jumlah_sesuai / len(data_riwayat)
        kolom2.metric("Sesuai rekomendasi", f"{persentase_sesuai:.0%}")
        kolom3.metric("Streak terbaik", st.session_state.streak_terbaik)

        st.dataframe(
            data_riwayat,
            width="stretch",
            hide_index=True
        )

        csv_riwayat = data_riwayat.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Unduh riwayat CSV",
            csv_riwayat,
            "riwayat_buy_or_bye.csv",
            "text/csv"
        )
    else:
        st.info("Belum ada riwayat. Coba evaluasi barang terlebih dahulu.")


# Catatan untuk pengguna
st.caption(
    "Catatan: data disimpan sementara selama sesi aplikasi. "
    "Unduh CSV agar data dapat disimpan dan dibuka kembali."
)
