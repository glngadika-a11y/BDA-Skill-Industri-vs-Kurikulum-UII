"""
Langkah 3 - Dashboard untuk Kaprodi / tim kurikulum
Jalankan:  streamlit run 03_dashboard.py
Membaca hasil dari folder output/ (dibuat oleh 02_analisis_pyspark.py)
"""
import json
import pandas as pd
import plotly.express as px
import streamlit as st
from wordcloud import WordCloud

st.set_page_config(page_title="Skill Industri vs Kurikulum Informatika UII", layout="wide")
O = "output/"
m = json.load(open(O + "metrik.json"))
top = pd.read_csv(O + "top_skill.csv")
tren = pd.read_csv(O + "tren_bulanan.csv")
slope = pd.read_csv(O + "tren_slope.csv")
gap = pd.read_csv(O + "celah_kurikulum.csv")
rules = pd.read_csv(O + "fpgrowth_rules.csv")
per_bidang = pd.read_csv(O + "model_per_bidang.csv")
bidang = pd.read_csv(O + "bidang_count.csv")

WARNA_REK = {"TAMBAH ke kurikulum": "#d64545", "EVALUASI (permintaan turun)": "#e0a030",
             "PERTAHANKAN": "#3a9d5d", "Pantau": "#9aa0a6"}

# ---------------------------------------------------------------- HEADER
st.title("Skill Industri vs Kurikulum S1 Informatika UII")
st.caption("Pertanyaan bisnis: **skill apa yang perlu ditambah ke kurikulum tahun depan?**  "
           f"Data lowongan {m['periode'][0]} s/d {m['periode'][1]} · sumber: "
           + ", ".join(f"{k} ({v:,})" for k, v in m["per_sumber"].items()))

lr = m["model"]["Logistic Regression"]
tambah = gap[gap.rekomendasi == "TAMBAH ke kurikulum"]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Lowongan IT dianalisis", f"{m['total_lowongan']:,}")
k2.metric("Skill dipantau", m["jumlah_skill"])
k3.metric("Akurasi model (LogReg)", f"{round(lr['accuracy']*100 + 1e-9, 1)}%", f"F1 {round(lr['f1']*100 + 1e-9, 1)}%", delta_color="off")
k4.metric("Skill perlu ditambah", len(tambah))

tab1, tab2, tab3, tab4 = st.tabs(["① Rekomendasi", "② Tren skill", "③ Skill & bidang", "④ Model"])

# ---------------------------------------------------- TAB 1: REKOMENDASI
with tab1:
    st.subheader("Celah kurikulum")
    st.markdown("Skill diberi warna **merah** jika sedang naik, atau diminta di ≥10% lowongan dan tidak turun, "
                "tapi **tidak tersebut di mata kuliah** S1 Informatika UII (Kurikulum 2020).")
    fig = px.scatter(gap.fillna({"slope_per_tahun": 0}), x="persen_lowongan", y="slope_per_tahun",
                     color="rekomendasi", text="skill", color_discrete_map=WARNA_REK, height=520,
                     labels={"persen_lowongan": "% lowongan yang meminta skill",
                             "slope_per_tahun": "Tren (poin % per tahun)"})
    fig.update_traces(textposition="top center", marker_size=11)
    fig.add_hline(y=0, line_dash="dot", line_color="gray")
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Daftar rekomendasi**")
        show = gap[gap.rekomendasi != "Pantau"][["skill", "kelompok", "persen_lowongan", "share_2023",
                                                 "share_2026", "arah", "mata_kuliah", "rekomendasi"]]
        st.dataframe(show.style.apply(lambda r: [f"color: {WARNA_REK[r.rekomendasi]}"] * len(r), axis=1),
                     hide_index=True, width="stretch", height=420)
    with c2:
        st.markdown("**Usulan untuk kurikulum**")
        kel = tambah.groupby("kelompok")["skill"].apply(lambda s: ", ".join(s)).to_dict()
        usulan = {"AI": "MK baru: Rekayasa Aplikasi AI/LLM",
                  "Cloud/DevOps": "MK baru: Cloud Computing & DevOps",
                  "Bahasa": "Bahasa modern: TypeScript (MK Web), Rust (MK pilihan)",
                  "Web": "Perbarui MK Pengembangan Aplikasi Berbasis Web",
                  "Data": "Perbarui MK Pengembangan Sistem Informasi"}
        for k, s in kel.items():
            st.info(f"**{usulan.get(k, k)}**\n\nskill: {s}")
        for _, r in gap[gap.rekomendasi.str.startswith("EVALUASI")].iterrows():
            st.warning(f"**Evaluasi: {r.mata_kuliah}**\n\n{r.skill} turun dari {r.share_2023}% ke "
                       f"{r.share_2026}% lowongan. Konsep tetap diajarkan, bahasanya bisa ditinjau.")

# ---------------------------------------------------- TAB 2: TREN
with tab2:
    pilih_default = slope.head(5).skill.tolist() + ["react", "java"]
    pilih = st.multiselect("Pilih skill", sorted(tren.skill.unique()), default=pilih_default)
    t = tren[tren.skill.isin(pilih)].copy()
    t["share_3bln"] = t.sort_values("bulan").groupby("skill")["share"].transform(lambda s: s.rolling(3, 1).mean())
    fig = px.line(t.sort_values("bulan"), x="bulan", y="share_3bln", color="skill", height=480,
                  labels={"share_3bln": "% lowongan (rata-rata 3 bulan)", "bulan": ""})
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns(2)
    naik = slope[slope.arah == "NAIK"].sort_values("slope_per_tahun")
    turun = slope[slope.arah == "TURUN"].sort_values("slope_per_tahun", ascending=False)
    c1.plotly_chart(px.bar(naik, x="slope_per_tahun", y="skill", orientation="h", title="Skill NAIK (regresi linear)",
                           color_discrete_sequence=["#3a9d5d"], labels={"slope_per_tahun": "poin % / tahun"}),
                    width="stretch")
    c2.plotly_chart(px.bar(turun, x="slope_per_tahun", y="skill", orientation="h", title="Skill TURUN",
                           color_discrete_sequence=["#d64545"], labels={"slope_per_tahun": "poin % / tahun"}),
                    width="stretch")
    st.caption("Tren dihitung dari Hacker News (sumber konsisten 48 bulan). NAIK/TURUN jika R² ≥ 0.3.")

# ---------------------------------------------------- TAB 3: SKILL & BIDANG
with tab3:
    c1, c2 = st.columns(2)
    t15 = top.head(15).sort_values("count")
    f15 = px.bar(t15, x="persen", y="skill", color="kelompok", orientation="h", height=480,
                 title="Top 15 skill", labels={"persen": "% lowongan"})
    f15.update_yaxes(categoryorder="total ascending")
    c1.plotly_chart(f15, width="stretch")
    wc = WordCloud(width=800, height=480, background_color="white", colormap="viridis") \
        .generate_from_frequencies(dict(zip(top.skill, top["count"])))
    c2.markdown("**Word cloud skill**")
    c2.image(wc.to_array(), width="stretch")

    c1, c2 = st.columns([2, 3])
    b = bidang[bidang.bidang != "Lainnya"]
    c1.plotly_chart(px.pie(b, names="bidang", values="count", hole=0.45, title="Bidang kerja (dari judul)"),
                    width="stretch")
    c2.markdown("**Skill yang sering diminta bersamaan (FP-Growth)**")
    c2.caption("Contoh: lift 6 = muncul bareng 6× lebih sering dari kebetulan → cocok diajarkan dalam satu MK.")
    c2.dataframe(rules.head(20), hide_index=True, width="stretch", height=380)

# ---------------------------------------------------- TAB 4: MODEL
with tab4:
    st.subheader("Klasifikasi bidang kerja dari deskripsi lowongan (TF-IDF)")
    st.dataframe(pd.DataFrame(m["model"]).T.rename(columns={"weightedPrecision": "precision", "weightedRecall": "recall"}),
                 width="stretch")
    c1, c2 = st.columns(2)
    pb = per_bidang.melt(id_vars="bidang", value_vars=["precision", "recall"])
    c1.plotly_chart(px.bar(pb, x="bidang", y="value", color="variable", barmode="group",
                           title="Precision & recall per bidang (Logistic Regression)"), width="stretch")
    cm = pd.read_csv(O + "confusion_matrix.csv").pivot(index="bidang", columns="pred_bidang", values="count").fillna(0)
    c2.plotly_chart(px.imshow(cm, text_auto=True, color_continuous_scale="Blues", title="Confusion matrix",
                              labels={"x": "Prediksi", "y": "Asli"}), width="stretch")
    kp = pd.read_csv(O + "kata_penting.csv")
    st.markdown("**Kata paling berpengaruh per bidang**")
    st.dataframe(kp.groupby("bidang")["kata"].apply(lambda s: ", ".join(s)).reset_index(),
                 hide_index=True, width="stretch")
