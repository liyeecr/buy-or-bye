import math
import pandas as pd, streamlit as st

st.set_page_config(page_title="BUY OR BYE", page_icon="🛒", layout="centered")
st.markdown("""<style>
.stApp {background: linear-gradient(160deg, #D9F0FA 0%, #EAF6FB 45%, #E3F7E8 100%);}
[data-testid="stSidebar"] {background: #FFF4E6; border-right: 3px dashed #E8731A55;}
h1 {color: #E8731A !important; font-weight: 900 !important; letter-spacing: 1px;}
[data-testid="stForm"], [data-testid="stMetric"] {background: #FFFFFF; border-radius: 18px;
  border: 2px solid #E8731A33; padding: 1rem; box-shadow: 0 4px 12px #E8731A22;}
.stButton > button, .stFormSubmitButton > button {background: #E8731A; color: #fff; border: 0;
  border-radius: 999px; font-weight: 700; padding: .5rem 1.4rem;}
.stButton > button:hover, .stFormSubmitButton > button:hover {background: #C95F0E; color: #fff;}
button[role="tab"] {font-weight: 700;}
</style>""", unsafe_allow_html=True)
rp = lambda x: "Rp" + f"{x:,.0f}".replace(",", ".")
for k, v in {"log": [], "streak": 0, "best": 0, "last": None}.items():
    st.session_state.setdefault(k, v)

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

st.title("🛒 BUY OR BYE")
st.caption("AI untuk mengendalikan impulse buying")
budget = st.sidebar.number_input("Anggaran bulan ini (Rp)", 0, value=2_000_000, step=50_000)
spent = sum(r["Harga"] for r in st.session_state.log if r["Dibeli"])
left = budget - spent
st.sidebar.metric("Sisa anggaran", rp(left))
st.sidebar.progress(min(max(spent / budget, 0), 1) if budget else 0.0)
st.sidebar.metric("🔥 Streak", st.session_state.streak, help="Berturut-turut mengikuti rekomendasi")
st.sidebar.caption(f"Streak terbaik: {st.session_state.best}")

t1, t2, t3, t4 = st.tabs(["Evaluasi Pembelian", "Prioritas (Knapsack)", "Riwayat", "Uji Skenario"])

with t1:
    with st.form("f"):
        name = st.text_input("Nama barang")
        price = st.number_input("Harga (Rp)", 0, step=10_000, value=100_000)
        need = st.selectbox("Kategori", list(NEED))
        reason = st.selectbox("Alasan utama membeli", list(REASON))
        owned = st.checkbox("Saya sudah punya barang serupa")
        go = st.form_submit_button("Evaluasi")
    if go and name:
        verdict, why = evaluate(price, left, need, reason, owned)
        st.session_state.last = {"Barang": name, "Harga": price, "Rekomendasi": verdict, "why": why}
    L = st.session_state.last
    if L:
        {"BELI": st.success, "TUNDA": st.warning, "HINDARI": st.error}[L["Rekomendasi"]](
            f"**{L['Rekomendasi']}** — {L['Barang']} ({rp(L['Harga'])})")
        for w in L["why"]: st.write("•", w)
        if L["Rekomendasi"] == "TUNDA": st.info("Tunggu 24 jam atau cari alternatif lebih murah.")
        c1, c2 = st.columns(2)
        for col, label, bought in ((c1, "Saya jadi membeli", True), (c2, "Saya tidak jadi / menunda", False)):
            if col.button(label):
                followed = bought == (L["Rekomendasi"] == "BELI")
                st.session_state.streak = st.session_state.streak + 1 if followed else 0
                st.session_state.best = max(st.session_state.best, st.session_state.streak)
                st.session_state.log.append({"Barang": L["Barang"], "Harga": L["Harga"],
                    "Rekomendasi": L["Rekomendasi"], "Dibeli": bought, "Sesuai rekomendasi": followed})
                st.session_state.last = None; st.rerun()

with t2:
    st.write("Pilih barang wishlist yang memberi **total prioritas terbesar** dalam batas anggaran.")
    wl = st.data_editor(pd.DataFrame({"Barang": ["Sepatu", "Buku kuliah", "Headset"],
                                      "Harga": [500_000, 150_000, 350_000], "Prioritas (1-10)": [4, 9, 6]}),
                        num_rows="dynamic", width="stretch")
    cap = st.number_input("Anggaran untuk wishlist (Rp)", 0, value=max(left, 0), step=50_000)
    if st.button("Hitung prioritas") and len(wl):
        idx = knapsack(wl["Harga"].tolist(), wl["Prioritas (1-10)"].tolist(), cap)
        pick = wl.iloc[idx]
        st.success(f"Beli: {', '.join(pick['Barang']) or '-'} | total {rp(pick['Harga'].sum())}, "
                   f"skor prioritas {pick['Prioritas (1-10)'].sum()}")
        st.write("Tunda/lewati:", ", ".join(wl.drop(wl.index[idx])["Barang"]) or "-")

with t3:
    if st.session_state.log:
        h = pd.DataFrame(st.session_state.log)
        st.dataframe(h, width="stretch")
        st.download_button("Unduh riwayat (CSV)", h.to_csv(index=False), "riwayat.csv")
    else:
        st.caption("Belum ada riwayat.")

with t4:
    st.write("**Uji akurasi rekomendasi.** Kolom *Jawaban ideal* diisi dari penilaian responden "
             "(mayoritas suara), **bukan** dari keluaran aplikasi. Tambah baris hingga 20–30 skenario.")
    base = pd.DataFrame({
        "Barang": ["Kaos diskon", "Buku wajib kuliah", "Headset baru", "Sepatu tren", "Beras", "Skin care viral",
                   "Tas influencer", "Charger rusak", "Game in-app", "Jaket flash sale"],
        "Harga": [150_000, 120_000, 600_000, 900_000, 80_000, 250_000, 1_200_000, 100_000, 300_000, 400_000],
        "Sisa anggaran": [1_000_000, 1_000_000, 1_000_000, 1_500_000, 500_000, 800_000, 1_000_000, 700_000, 600_000, 900_000],
        "Kategori": ["Keinginan", "Penting tapi bisa ditunda", "Keinginan", "Keinginan", "Kebutuhan pokok",
                     "Keinginan", "Keinginan", "Kebutuhan pokok", "Keinginan", "Keinginan"],
        "Alasan": ["Diskon / flash sale", "Benar-benar butuh", "Hanya ingin", "Ikut tren / FOMO", "Benar-benar butuh",
                   "Rekomendasi influencer", "Rekomendasi influencer", "Benar-benar butuh", "Hanya ingin", "Diskon / flash sale"],
        "Sudah punya": [True, False, True, True, False, False, False, False, False, True],
        "Jawaban ideal": [None] * 10})
    ed = st.data_editor(base, num_rows="dynamic", width="stretch", key="skenario", column_config={
        "Kategori": st.column_config.SelectboxColumn(options=list(NEED)),
        "Alasan": st.column_config.SelectboxColumn(options=list(REASON)),
        "Jawaban ideal": st.column_config.SelectboxColumn(options=["BELI", "TUNDA", "HINDARI"])})
    ok = ed.dropna(subset=["Harga", "Sisa anggaran", "Kategori", "Alasan"]).copy()
    ok["Keluaran aplikasi"] = [evaluate(r["Harga"], r["Sisa anggaran"], r["Kategori"], r["Alasan"],
                                        bool(r["Sudah punya"]))[0] for _, r in ok.iterrows()]
    done = ok.dropna(subset=["Jawaban ideal"])
    if len(done):
        match = (done["Keluaran aplikasi"] == done["Jawaban ideal"]).sum()
        st.metric("Akurasi kesesuaian", f"{match / len(done):.1%}", f"{match} dari {len(done)} skenario")
        st.dataframe(done[["Barang", "Jawaban ideal", "Keluaran aplikasi"]], width="stretch")
        st.download_button("Unduh hasil uji (CSV)", done.to_csv(index=False), "hasil_uji.csv")
    else:
        st.caption("Isi kolom Jawaban ideal untuk melihat akurasi.")
