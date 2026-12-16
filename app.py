import html, math, datetime as dt
import pandas as pd, streamlit as st

st.set_page_config(page_title="BUY OR BYE", page_icon="🛒", layout="centered")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
.stApp, .stApp p, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp button, .stApp input {font-family: 'Poppins', sans-serif;}
.stApp {background: linear-gradient(160deg, #D9F0FA 0%, #EAF6FB 45%, #E3F7E8 100%);}
.block-container {max-width: 880px; padding-top: 1.6rem;}
[data-testid="stSidebar"] {background: #FFF4E6; border-right: 3px dashed #E8731A55;}
.hero {background: linear-gradient(135deg, #F6A04D, #E8731A 65%); color: #fff; border-radius: 24px;
  padding: 1.5rem 1.8rem; margin-bottom: 1.2rem; box-shadow: 0 8px 20px #E8731A44;}
.hero h1 {color: #fff !important; margin: 0; font-size: 2.1rem; font-weight: 800 !important;}
.hero p {margin: .3rem 0 0; opacity: .95; font-size: 1rem;}
h2, h3 {color: #C95F0E !important; font-weight: 700 !important;}
[data-testid="stForm"], [data-testid="stMetric"], [data-testid="stExpander"] {background: #fff; border-radius: 18px;
  border: 2px solid #E8731A22; padding: .9rem 1rem; box-shadow: 0 4px 12px #E8731A18;}
[data-testid="stMetricValue"] {font-weight: 700;}
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {background: #E8731A; color: #fff; border: 0;
  border-radius: 999px; font-weight: 600; padding: .55rem 1.5rem; transition: all .15s;}
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {background: #C95F0E; color: #fff; transform: translateY(-1px);}
[data-baseweb="tab-list"] {gap: .4rem; background: #ffffffaa; border-radius: 999px; padding: .3rem;}
button[role="tab"] {font-weight: 600; border-radius: 999px; padding: .4rem 1rem;}
button[role="tab"][aria-selected="true"] {background: #E8731A; color: #fff;}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {display: none;}
.verdict {border-radius: 22px; padding: 1.2rem 1.5rem; margin: 1rem 0; border: 2px solid;}
.verdict h2 {margin: 0 0 .2rem; font-size: 1.8rem; color: inherit !important;}
.verdict ul {margin: .4rem 0; padding-left: 1.2rem;}
.verdict.beli {background: #E6F7EC; border-color: #34A853; color: #14532D;}
.verdict.tunda {background: #FFF4D6; border-color: #F2B01E; color: #6B4A00;}
.verdict.hindari {background: #FDE8E6; border-color: #E5483B; color: #7A1A12;}
</style>""", unsafe_allow_html=True)

rp = lambda x: "Rp" + f"{x:,.0f}".replace(",", ".")
TXCOLS = ["Tanggal", "Jenis", "Kategori", "Keterangan", "Jumlah"]
IN_CAT = ["Uang saku", "Gaji", "Hadiah", "Lainnya"]
OUT_CAT = ["Makan & minum", "Transport", "Belanja", "Tagihan", "Hiburan", "Pendidikan", "Tabungan", "Lainnya"]
for k, v in {"log": [], "tx": [], "streak": 0, "best": 0, "last": None}.items():
    st.session_state.setdefault(k, v)

def add_tx(tgl, jenis, kat, ket, jml):
    st.session_state.tx.append({"Tanggal": tgl, "Jenis": jenis, "Kategori": kat, "Keterangan": ket, "Jumlah": jml})

# Bobot aturan = keputusan desain kelompok; kaitkan tiap aturan dengan sumber teori di laporan.
REASON = {"Benar-benar butuh": 0, "Hanya ingin": 1, "Diskon / flash sale": 2,
          "Rekomendasi influencer": 2, "Ikut tren / FOMO": 3}
NEED = {"Kebutuhan pokok": 0, "Penting tapi bisa ditunda": 1, "Keinginan": 2}

def evaluate(price, left, need, reason, owned):
    """Rule-based: tiap aturan menambah skor risiko; alasan ditampilkan (transparan)."""
    if price > left:
        return "HINDARI", ["Harga melebihi sisa anggaran."]
    score, why = 0, []
    ratio = price / left if left > 0 else 1
    if ratio > .5: score += 3; why.append(f"Harga {ratio:.0%} dari sisa anggaran.")
    elif ratio > .25: score += 1; why.append(f"Harga {ratio:.0%} dari sisa anggaran.")
    if NEED[need]: score += NEED[need]; why.append(f"Kategori: {need.lower()}.")
    if REASON[reason]: score += REASON[reason]; why.append(f"Alasan membeli: {reason.lower()}.")
    if owned: score += 2; why.append("Sudah punya barang serupa.")
    return ("BELI" if score <= 2 else "TUNDA" if score <= 5 else "HINDARI"), why or ["Tidak ada sinyal risiko."]

def knapsack(prices, values, cap, unit=1000):
    w = [math.ceil(p / unit) for p in prices]; C = int(cap // unit); n = len(w)
    dp = [[0] * (C + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for c in range(C + 1):
            dp[i][c] = dp[i - 1][c]
            if w[i - 1] <= c:
                dp[i][c] = max(dp[i][c], dp[i - 1][c - w[i - 1]] + values[i - 1])
    chosen, c = [], C
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            chosen.append(i - 1); c -= w[i - 1]
    return chosen

def verdict_card(L):
    v = L["Rekomendasi"]
    cls = {"BELI": "beli", "TUNDA": "tunda", "HINDARI": "hindari"}[v]
    icon = {"BELI": "✅", "TUNDA": "⏳", "HINDARI": "🚫"}[v]
    tip = {"BELI": "Aman untuk dibeli. Jangan lupa dicatat.", "TUNDA": "Tunggu 24 jam atau cari alternatif lebih murah.",
           "HINDARI": "Sebaiknya jangan dibeli sekarang."}[v]
    items = "".join(f"<li>{html.escape(w)}</li>" for w in L["why"])
    st.markdown(f'<div class="verdict {cls}"><h2>{icon} {v}</h2><p><b>{html.escape(L["Barang"])}</b> · {rp(L["Harga"])}</p>'
                f'<ul>{items}</ul><p>💡 {tip}</p></div>', unsafe_allow_html=True)

tx = pd.DataFrame(st.session_state.tx, columns=TXCOLS)
tx["Jumlah"] = pd.to_numeric(tx["Jumlah"])
income = tx.loc[tx["Jenis"] == "Pemasukan", "Jumlah"].sum()
spent = tx.loc[tx["Jenis"] == "Pengeluaran", "Jumlah"].sum()

st.sidebar.markdown("### 💼 Ringkasan keuangan")
budget = st.sidebar.number_input("Anggaran bulan ini (Rp)", 0, value=2_000_000, step=50_000)
left = budget - spent
st.sidebar.metric("Sisa anggaran", rp(left))
st.sidebar.progress(min(max(spent / budget, 0), 1) if budget else 0.0, text=f"Terpakai {rp(spent)}")
st.sidebar.metric("🔥 Streak", st.session_state.streak, help="Berturut-turut mengikuti rekomendasi")
st.sidebar.caption(f"Streak terbaik: {st.session_state.best}")

st.markdown('<div class="hero"><h1>🛒 BUY OR BYE</h1><p>Belanja cerdas, uang aman. '
            'AI untuk mengendalikan impulse buying.</p></div>', unsafe_allow_html=True)
t1, t2, t3, t4 = st.tabs(["🛍️ Evaluasi", "🎯 Prioritas", "💰 Dana Tracker", "📜 Riwayat"])

with t1:
    st.subheader("Mau beli apa hari ini?")
    with st.form("f"):
        name = st.text_input("Nama barang", placeholder="Contoh: Sepatu sneakers")
        c1, c2 = st.columns(2)
        price = c1.number_input("Harga (Rp)", 0, step=10_000, value=100_000)
        need = c2.selectbox("Kategori", list(NEED))
        reason = st.selectbox("Alasan utama membeli", list(REASON))
        owned = st.checkbox("Saya sudah punya barang serupa")
        go = st.form_submit_button("Evaluasi sekarang")
    if go and not name:
        st.warning("Isi nama barang dulu ya.")
    if go and name:
        verdict, why = evaluate(price, left, need, reason, owned)
        st.session_state.last = {"Barang": name, "Harga": price, "Rekomendasi": verdict, "why": why}
    L = st.session_state.last
    if L:
        verdict_card(L)
        st.caption("Catat keputusanmu supaya anggaran dan streak ikut diperbarui:")
        c1, c2 = st.columns(2)
        for col, label, bought in ((c1, "🛒 Saya jadi membeli", True), (c2, "✋ Saya tidak jadi / menunda", False)):
            if col.button(label, width="stretch"):
                followed = bought == (L["Rekomendasi"] == "BELI")
                st.session_state.streak = st.session_state.streak + 1 if followed else 0
                st.session_state.best = max(st.session_state.best, st.session_state.streak)
                st.session_state.log.append({"Barang": L["Barang"], "Harga": L["Harga"],
                    "Rekomendasi": L["Rekomendasi"], "Dibeli": bought, "Sesuai rekomendasi": followed})
                if bought:
                    add_tx(dt.date.today(), "Pengeluaran", "Belanja", L["Barang"], L["Harga"])
                st.session_state.last = None; st.rerun()

with t2:
    st.subheader("Prioritaskan wishlist")
    st.caption("Pilih barang dengan total prioritas terbesar yang masih muat di anggaran (algoritma Knapsack).")
    wl = st.data_editor(pd.DataFrame({"Barang": ["Sepatu", "Buku kuliah", "Headset"],
                                      "Harga": [500_000, 150_000, 350_000], "Prioritas (1-10)": [4, 9, 6]}),
                        num_rows="dynamic", width="stretch")
    cap = st.number_input("Anggaran untuk wishlist (Rp)", 0, value=max(int(left), 0), step=50_000)
    if st.button("🎯 Hitung prioritas") and len(wl):
        idx = knapsack(wl["Harga"].tolist(), wl["Prioritas (1-10)"].tolist(), cap)
        pick = wl.iloc[idx]
        m1, m2 = st.columns(2)
        m1.metric("Total harga dipilih", rp(pick["Harga"].sum()))
        m2.metric("Total skor prioritas", int(pick["Prioritas (1-10)"].sum()))
        st.success("✅ Beli: " + (", ".join(pick["Barang"]) or "-"))
        st.info("⏳ Tunda/lewati: " + (", ".join(wl.drop(wl.index[idx])["Barang"]) or "-"))

with t3:
    st.subheader("Dana Tracker")
    m1, m2, m3 = st.columns(3)
    m1.metric("📥 Pemasukan", rp(income)); m2.metric("📤 Pengeluaran", rp(spent)); m3.metric("💵 Saldo", rp(income - spent))
    if budget:
        pct = spent / budget
        st.progress(min(pct, 1.0), text=f"Anggaran terpakai {pct:.0%}")
        if pct >= 1: st.error("Anggaran bulan ini sudah habis.")
        elif pct >= .8: st.warning("Hati-hati, anggaran hampir habis.")
    with st.expander("➕ Catat transaksi", expanded=tx.empty):
        jenis = st.radio("Jenis", ["Pengeluaran", "Pemasukan"], horizontal=True)
        with st.form("tx_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            tgl = c1.date_input("Tanggal", dt.date.today())
            kat = c2.selectbox("Kategori", OUT_CAT if jenis == "Pengeluaran" else IN_CAT)
            ket = st.text_input("Keterangan", placeholder="Contoh: makan siang")
            jml = st.number_input("Jumlah (Rp)", 0, step=10_000)
            if st.form_submit_button("Simpan transaksi"):
                if jml > 0:
                    add_tx(tgl, jenis, kat, ket, jml); st.rerun()
                else:
                    st.warning("Jumlah harus lebih dari 0.")
    if not tx.empty:
        out = tx[tx["Jenis"] == "Pengeluaran"]
        if not out.empty:
            st.markdown("**Pengeluaran per kategori**")
            st.bar_chart(out.groupby("Kategori")["Jumlah"].sum())
        net = tx.assign(Net=tx["Jumlah"].where(tx["Jenis"] == "Pemasukan", -tx["Jumlah"])).groupby("Tanggal")["Net"].sum().cumsum()
        st.markdown("**Tren saldo**")
        st.line_chart(net)
        st.markdown("**Daftar transaksi**")
        st.dataframe(tx.sort_values("Tanggal", ascending=False), width="stretch", hide_index=True)
        b1, b2 = st.columns(2)
        if b1.button("↩️ Hapus transaksi terakhir"):
            st.session_state.tx.pop(); st.rerun()
        b2.download_button("⬇️ Unduh CSV", tx.to_csv(index=False), "dana_tracker.csv")
    up = st.file_uploader("Muat kembali data dari CSV (data hanya tersimpan selama sesi)", type="csv")
    if up is not None and st.button("Muat data"):
        d = pd.read_csv(up)
        if set(TXCOLS) <= set(d.columns):
            d["Tanggal"] = pd.to_datetime(d["Tanggal"]).dt.date
            st.session_state.tx = d[TXCOLS].to_dict("records"); st.rerun()
        else:
            st.error("Format CSV tidak sesuai.")

with t4:
    st.subheader("Riwayat keputusan")
    if st.session_state.log:
        h = pd.DataFrame(st.session_state.log)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total keputusan", len(h))
        c2.metric("Sesuai rekomendasi", f"{h['Sesuai rekomendasi'].mean():.0%}")
        c3.metric("Streak terbaik", st.session_state.best)
        st.dataframe(h, width="stretch", hide_index=True)
        st.download_button("⬇️ Unduh riwayat (CSV)", h.to_csv(index=False), "riwayat.csv")
    else:
        st.info("Belum ada keputusan yang dicatat. Mulai dari tab Evaluasi.")
