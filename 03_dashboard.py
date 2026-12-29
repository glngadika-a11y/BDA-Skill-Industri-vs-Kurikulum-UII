"""
Langkah 3 - Dashboard HTML untuk stakeholder (Kaprodi dan tim kurikulum)

Membaca hasil PySpark di folder output/, lalu membuat satu file dashboard.html.
File itu bisa dibuka dengan klik dua kali, tanpa server dan tanpa internet.

Jalankan: python3 03_dashboard.py
          python3 03_dashboard.py --tanpa-buka   (tidak membuka browser)
"""
import json, re, sys, webbrowser
from pathlib import Path
import pandas as pd

FOLDER = Path(__file__).resolve().parent
O = FOLDER / "output"
HASIL = FOLDER / "dashboard.html"

NAMA = {"ai agents": "AI agents", "llm": "LLM", "rag": "RAG", "nlp": "NLP", "aws": "AWS", "gcp": "GCP",
        "ci/cd": "CI/CD", "sql": "SQL", "php": "PHP", "ios": "iOS", "node.js": "Node.js", "next.js": "Next.js",
        "typescript": "TypeScript", "javascript": "JavaScript", "postgresql": "PostgreSQL", "mongodb": "MongoDB",
        "graphql": "GraphQL", "machine learning": "Machine Learning", "deep learning": "Deep Learning",
        "computer vision": "Computer Vision", "react native": "React Native"}


def nama(s):
    return NAMA.get(s, s[:1].upper() + s[1:])


def persen(v, n=1):
    return f"{v:.{n}f}".replace(".", ",")


def ribuan(v):
    return f"{int(v):,}".replace(",", ".")


# ---------------------------------------------------------------- 1. BACA HASIL PYSPARK
m = json.loads((O / "metrik.json").read_text())
gap = pd.read_csv(O / "celah_kurikulum.csv")
tren = pd.read_csv(O / "tren_bulanan.csv")
slope = pd.read_csv(O / "tren_slope.csv").set_index("skill")
rules = pd.read_csv(O / "fpgrowth_rules.csv")
per_bidang = pd.read_csv(O / "model_per_bidang.csv")
bidang = pd.read_csv(O / "bidang_count.csv")
cm = pd.read_csv(O / "confusion_matrix.csv")
kata = pd.read_csv(O / "kata_penting.csv")

STATUS = {"TAMBAH ke kurikulum": "tambah", "EVALUASI (permintaan turun)": "evaluasi",
          "PERTAHANKAN": "pertahankan", "Pantau": "pantau"}
gap["status"] = gap.rekomendasi.map(STATUS)
gap["r2"] = gap.skill.map(slope.r2)
gap["nama"] = gap.skill.map(nama)
gap["mk"] = gap.mata_kuliah.fillna("").map(lambda s: [x.strip() for x in s.split(", ") if x.strip()])
kosong = lambda v: None if pd.isna(v) else float(v)

# ---------------------------------------------------------------- 2. USULAN PER MATA KULIAH
USULAN = [("ai", "MK baru", "Rekayasa Aplikasi AI/LLM", "Untuk MK baru: Rekayasa Aplikasi AI/LLM"),
          ("cloud", "MK baru", "Cloud Computing & DevOps", "Untuk MK baru: Cloud Computing & DevOps"),
          ("web", "Perbarui MK", "Pengembangan Aplikasi Berbasis Web", "Untuk memperbarui MK Pengembangan Aplikasi Berbasis Web"),
          ("lain", "Materi tambahan", "Materi di MK pilihan", "Cukup jadi materi di MK pilihan")]


def grup(r):
    if r.skill == "typescript" or r.kelompok == "Web":
        return "web"
    return {"AI": "ai", "Cloud/DevOps": "cloud"}.get(r.kelompok, "lain")


tambah = gap[gap.status == "tambah"].sort_values("share_2026", ascending=False)
evaluasi = gap[gap.status == "evaluasi"].sort_values("persen_lowongan", ascending=False)
baris = lambda r: {"nama": r.nama, "a": kosong(r.share_2023), "b": kosong(r.share_2026), "p": float(r.persen_lowongan),
                   "arah": r.arah, "slope": kosong(r.slope_per_tahun), "r2": kosong(r.r2), "status": r.status}
kartu, kelompok = [], []
for kode, label, judul, sub in USULAN:
    d = tambah[tambah.apply(grup, axis=1) == kode]
    if d.empty:
        continue
    kelompok.append({"judul": sub, "baris": [baris(r) for r in d.itertuples()]})
    if kode != "lain":
        t = max(d.itertuples(), key=lambda r: r.share_2026 - r.share_2023) if kode == "ai" else max(d.itertuples(), key=lambda r: r.persen_lowongan)
        alasan = (f"{t.nama} naik dari {persen(t.share_2023)}% ke {persen(t.share_2026)}% lowongan" if kode == "ai"
                  else f"{t.nama} diminta di {persen(t.persen_lowongan)}% lowongan")
        kartu.append({"jenis": "tambah", "label": label, "judul": judul, "skill": ", ".join(d.nama), "alasan": alasan})
if len(evaluasi):
    bagian = []
    for r in evaluasi.itertuples():
        wajib = [x for x in r.mk if "(pilihan)" not in x]
        bagian.append(f"{r.nama}: {len(wajib)} MK wajib" if wajib else f"{r.nama}: {len(r.mk)} MK pilihan")
    kartu.append({"jenis": "evaluasi", "label": "Tinjau ulang", "judul": "Materi " + " dan ".join(evaluasi.nama), "skill": ", ".join(bagian),
                  "alasan": "; ".join(f"{r.nama} turun dari {persen(r.share_2023)}% ke {persen(r.share_2026)}%" for r in evaluasi.itertuples()) + " lowongan"})
if len(evaluasi):
    kelompok.append({"judul": "Sudah diajarkan, tapi permintaannya turun", "baris": [baris(r) for r in evaluasi.itertuples()]})

# ---------------------------------------------------------------- 3. TREN BULANAN (rata-rata 3 bulan)
pv = tren.pivot(index="bulan", columns="skill", values="share").sort_index().fillna(0)  # bulan tanpa lowongan = 0%
halus = pv.rolling(3, 1).mean().round(2)
urut = list(tambah.skill) + list(evaluasi.skill) + sorted(set(pv.columns) - set(tambah.skill) - set(evaluasi.skill), key=nama)

# ---------------------------------------------------------------- 4. PASANGAN SKILL (FP-Growth)
PASANGAN = [({"gcp", "aws"}, "azure"), ({"javascript", "aws", "react"}, "node.js"),
            ({"kubernetes", "aws", "python"}, "docker"), ({"javascript", "typescript", "react"}, "node.js")]
pasangan = []
for kiri, kanan in PASANGAN:
    c = rules[(rules.maka == kanan) & rules.jika.map(lambda s: set(s.split(", ")) == kiri)]
    if len(c):
        r = c.iloc[0]
        n = [nama(x) for x in r.jika.split(", ")]
        pasangan.append({"jika": ", ".join(n[:-1]) + " dan " + n[-1], "maka": nama(kanan),
                         "conf": round(r.confidence * 100), "lift": float(r.lift)})

# ---------------------------------------------------------------- 5. SUSUN DATA HALAMAN
lr, nb = m["model"]["Logistic Regression"], m["model"]["Naive Bayes"]
urutan = per_bidang.sort_values("recall", ascending=False).bidang.tolist()
data = {
    "kartu": kartu, "kelompok": kelompok,
    "bulan": halus.index.tolist(),
    "tren": [{"nama": nama(s), "status": gap.set_index("skill").status.get(s), "y": halus[s].tolist()} for s in urut],
    "top": [baris(r) for r in gap.sort_values("persen_lowongan", ascending=False).head(15).itertuples()],
    "pasangan": pasangan,
    "ajar": [{"nama": r.nama, "p": float(r.persen_lowongan), "status": r.status, "mk": r.mk}
             for r in gap[gap.mk.map(len) > 0].sort_values("persen_lowongan", ascending=False).itertuples()],
    "semua": [baris(r) for r in gap.sort_values("persen_lowongan", ascending=False).itertuples()],
    "model": [{"nama": k, **{x: v[y] for x, y in (("acc", "accuracy"), ("f1", "f1"), ("pre", "weightedPrecision"), ("rec", "weightedRecall"))}}
              for k, v in m["model"].items()],
    "bidang": [{"nama": b, "pre": float(r.precision), "rec": float(r.recall), "n": int(r.n_test),
                "total": int(bidang.set_index("bidang")["count"].get(b, 0)),
                "kata": ", ".join(kata[kata.bidang == b].kata.head(5))}
               for b in urutan for r in [per_bidang.set_index("bidang").loc[b]]],
    "cm": cm.pivot(index="bidang", columns="pred_bidang", values="count").reindex(index=urutan, columns=urutan).fillna(0).astype(int).values.tolist(),
    "aturan": [{"jika": ", ".join(nama(x) for x in r.jika.split(", ")), "maka": nama(r.maka), "conf": float(r.confidence), "lift": float(r.lift)}
               for r in rules.head(20).itertuples()],
}
ev = " dan ".join(evaluasi.nama)
belum = gap.sort_values("persen_lowongan", ascending=False).head(15)
naik = max(tambah.itertuples(), key=lambda r: r.share_2026 - r.share_2023)
TEKS = {
    "JAWABAN": f"Tambah {len(tambah)} skill ke kurikulum" + (f", dan tinjau ulang {ev}" if ev else ""),
    "TOTAL": ribuan(m["total_lowongan"]), "HN": ribuan(m["per_sumber"].get("hackernews", 0)),
    "LI": ribuan(m["per_sumber"].get("linkedin", 0)), "NSKILL": str(m["jumlah_skill"]),
    "AWAL": m["periode"][0][:4], "AKHIR": m["periode"][1][:4],
    "JUDUL_UBAH": f"{naik.nama} naik paling cepat: dari {persen(naik.share_2023)}% ke {persen(naik.share_2026)}% lowongan",
    "JUDUL_TOP": f"{(belum.status == 'tambah').sum()} dari 15 skill terpopuler perlu ditambah",
    "NAJAR": str(int((gap.mk.map(len) > 0).sum())),
    "ACC": persen(lr["accuracy"] * 100 + 1e-9), "ACC10": str(round(lr["accuracy"] * 10)), "NBACC": persen(nb["accuracy"] * 100 + 1e-9),
}

# ---------------------------------------------------------------- 6. HALAMAN HTML
HTML = r"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Skill Industri vs Kurikulum S1 Informatika UII</title>
<style>
:root{color-scheme:light;--bg:#F6F5F0;--card:#fff;--ink:#14213D;--ink2:#4A5568;--ink3:#5F6777;--line:#E2DFD6;--grid:#ECE9E1;--blue:#2558C0;--rust:#B5491A;--teal:#0B8A7A;--gray:#A9AEB9;--muda:#DCDFE6;--blue-bg:#E9EFFB;--rust-bg:#FAEDE6}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 -apple-system,"Segoe UI",Roboto,Arial,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1120px;margin:0 auto;padding:0 28px 72px}
header{background:var(--ink);color:#F6F5F0}
header>div{max-width:1120px;margin:0 auto;padding:36px 28px 88px}
header .q{margin:0;color:#C9D3E6;max-width:80ch}
h1{font-size:clamp(32px,5vw,52px);line-height:1.1;letter-spacing:-.02em;margin:10px 0 14px;max-width:26ch;text-wrap:balance}
h2{font-size:clamp(23px,2.6vw,30px);line-height:1.2;letter-spacing:-.01em;margin:0 0 6px;text-wrap:balance}
h3{font-size:18px;margin:0 0 4px}
.sub{margin:0 0 20px;color:var(--ink2);max-width:80ch}
section{margin-top:64px}
.kartu{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:-60px}
.kartu article{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px}
.kartu h3{font-size:20px;line-height:1.25;margin:12px 0 8px}
.kartu p{margin:0 0 8px;font-size:15px;color:var(--ink2)}.kartu p b{color:var(--ink)}
.tag{display:inline-block;font-size:14px;font-weight:600;border-radius:7px;padding:3px 10px;background:var(--blue-bg);color:#1D479C}
.evaluasi .tag{background:var(--rust-bg);color:#96390F}
.panel{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:24px}
.leg{display:flex;flex-wrap:wrap;gap:8px 20px;font-size:15px;color:var(--ink2);margin:0 0 12px}
.leg i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:7px;vertical-align:-1px}.leg i.k{border-radius:3px}
.g{font-weight:600;font-size:15px;margin:22px 0 4px}.g:first-child{margin-top:0}
.r{display:grid;grid-template-columns:150px minmax(0,1fr) 190px;gap:16px;align-items:center;min-height:36px;border-radius:6px}
.r:hover,.r:focus-visible{background:#F8F7F3;outline:none}.r:focus-visible{box-shadow:0 0 0 2px var(--blue)}
.track{position:relative;height:36px;background:repeating-linear-gradient(to right,var(--grid) 0 1px,transparent 1px calc(100%/var(--n)))}
.track i{position:absolute;top:50%}
.bar{height:20px;margin-top:-10px;left:0;border-radius:0 4px 4px 0}
.v{font-size:15px;color:var(--ink2);white-space:nowrap}.v b{color:var(--ink)}
.ax{display:grid;grid-template-columns:150px minmax(0,1fr) 190px;gap:16px;font-size:13px;color:var(--ink3)}
.ax div{position:relative;height:20px}.ax span{position:absolute;transform:translateX(-50%)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}
button,select{font:inherit;font-size:15px;color:var(--ink);background:#fff;border:1px solid #C9C5B9;border-radius:8px;padding:6px 12px;cursor:pointer;min-height:36px}
button:hover{border-color:var(--ink)}button:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
button[aria-pressed=true]{color:#fff;border-color:transparent;font-weight:600}
.pesan{min-height:24px;font-size:14px;color:var(--ink3);margin:0 0 4px}
svg{display:block;width:100%;height:auto;overflow:visible}svg text{font-family:inherit;fill:var(--ink3);font-size:13px}
.dua{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.pas p{margin:0 0 12px}.meter{height:12px;border-radius:6px;background:#DCE5F7;overflow:hidden}.meter i{display:block;height:100%;background:var(--blue)}
.pas .besar{font-size:34px;font-weight:700;line-height:1;letter-spacing:-.02em}
.gulir{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{padding:9px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
th{font-weight:600;color:var(--ink2);white-space:nowrap}td.n,th.n{text-align:right;white-space:nowrap}
.cm td{text-align:center;border:2px solid #fff;padding:9px 6px}.cm th{font-size:13px;border:0}
details{background:var(--card);border:1px solid var(--line);border-radius:14px;margin-top:12px}
summary{cursor:pointer;padding:18px 24px;font-weight:600;font-size:18px}details>div{padding:0 24px 24px}
details .sub{font-size:15px;margin-bottom:12px}
#tip{position:fixed;z-index:9;pointer-events:none;background:var(--ink);color:#fff;border-radius:8px;padding:9px 12px;font-size:14px;line-height:1.45;max-width:290px;opacity:0}
#tip b{display:block}
ul{margin:0;padding-left:20px}li{margin:6px 0}a{color:var(--blue)}
@media(max-width:900px){.kartu{grid-template-columns:1fr 1fr}}
@media(max-width:640px){main,header>div{padding-left:16px;padding-right:16px}.kartu,.dua{grid-template-columns:1fr}.panel{padding:16px}.r,.ax{grid-template-columns:92px minmax(0,1fr) 96px;gap:8px;font-size:15px}.v{white-space:normal;font-size:13px;line-height:1.25}section{margin-top:48px}}
@media print{body{background:#fff}#tip,.chips{display:none}section,.kartu article{break-inside:avoid}}
</style></head><body>
<header><div>
<p class="q">Skill apa yang perlu ditambah, dipertahankan, atau dievaluasi dalam kurikulum S1 Informatika UII?</p>
<h1>@@JAWABAN@@</h1>
<p class="q">Dari @@TOTAL@@ lowongan kerja IT, @@AWAL@@–@@AKHIR@@, dibandingkan dengan Kurikulum 2020.</p>
</div></header>
<main>
<div class="kartu" id="kartu"></div>

<section><h2>@@JUDUL_UBAH@@</h2>
<p class="sub">Persen lowongan yang meminta tiap skill. Makin ke kanan, makin banyak diminta.</p>
<div class="panel"><div class="leg"><span><i style="background:var(--gray)"></i>@@AWAL@@</span><span><i style="background:var(--blue)"></i>@@AKHIR@@, belum diajarkan</span><span><i style="background:var(--rust)"></i>@@AKHIR@@, sudah diajarkan tapi turun</span></div><div id="ubah"></div></div></section>

<section><h2>Lihat perubahannya bulan demi bulan</h2>
<p class="sub">Pilih sampai 3 skill untuk dibandingkan. Garis abu-abu adalah skill lain dalam rekomendasi.</p>
<div class="panel"><div class="chips" id="chips"></div><p class="pesan" id="pesan" aria-live="polite"></p><div id="tren"></div></div></section>

<section><h2>@@JUDUL_TOP@@</h2>
<p class="sub">15 skill yang paling banyak diminta, dari semua lowongan (Hacker News dan LinkedIn).</p>
<div class="panel"><div class="leg"><span><i class="k" style="background:var(--blue)"></i>Belum diajarkan, perlu ditambah</span><span><i class="k" style="background:var(--gray)"></i>Sudah diajarkan</span><span><i class="k" style="background:var(--muda)"></i>Belum diajarkan, cukup dipantau</span><span><i class="k" style="background:var(--rust)"></i>Sudah diajarkan, permintaan turun</span></div><div id="top"></div></div></section>

<section><h2>Skill cloud dan web diminta sebagai satu paket</h2>
<p class="sub">Karena sering diminta bersamaan, skill dalam satu paket cocok diajarkan di satu mata kuliah.</p>
<div class="dua" id="pas"></div></section>

<section><h2>@@NAJAR@@ skill sudah ada di kurikulum</h2>
<p class="sub">Sebagian pemetaan berasal dari informasi mahasiswa, dan untuk MK pilihan sebagian masih berupa saran. Perlu dicocokkan dengan RPS.</p>
<div class="panel gulir"><table id="ajar"></table></div></section>

<section><h2>Detail teknis</h2><p class="sub">Untuk yang ingin memeriksa cara analisisnya.</p>
<details><summary>Seberapa bisa dipercaya modelnya? Sekitar @@ACC10@@ dari 10 tebakan benar</summary><div>
<p class="sub">Model membaca deskripsi lowongan, lalu menebak bidang kerjanya. Logistic Regression (@@ACC@@%) lebih baik daripada Naive Bayes (@@NBACC@@%).</p>
<div class="gulir"><table id="model"></table></div><h3 style="margin-top:28px">Hasil per bidang</h3>
<p class="sub">Precision: dari semua tebakan bidang itu, berapa yang benar. Recall: dari semua lowongan bidang itu, berapa yang berhasil dikenali.</p>
<div class="gulir"><table id="bidang"></table></div><h3 style="margin-top:28px">Confusion matrix</h3>
<p class="sub">Baris adalah bidang asli, kolom adalah tebakan model. Kotak diagonal berarti tebakan benar.</p>
<div class="gulir"><table class="cm" id="cm"></table></div></div></details>
<details><summary>Peta semua @@NSKILL@@ skill: permintaan dan tren</summary><div>
<p class="sub">Ke kanan: makin banyak diminta. Ke atas: makin naik per tahun (kemiringan regresi linear). Arahkan kursor ke titik untuk melihat nama skill.</p>
<div class="leg"><span><i style="background:var(--blue)"></i>Tambah</span><span><i style="background:var(--rust)"></i>Evaluasi</span><span><i style="background:#fff;border:3px solid var(--ink3)"></i>Pertahankan</span><span><i style="background:#C3C7D0"></i>Pantau</span></div><div id="peta"></div></div></details>
<details><summary>Tabel lengkap @@NSKILL@@ skill</summary><div><p class="sub">Tren disebut naik atau turun hanya jika R² minimal 0,3. Tren dihitung dari Hacker News saja.</p><div class="gulir"><table id="semua"></table></div></div></details>
<details><summary>Aturan FP-Growth dengan lift tertinggi</summary><div><p class="sub">Lift 6 berarti kombinasi itu muncul 6 kali lebih sering daripada kebetulan.</p><div class="gulir"><table id="aturan"></table></div></div></details>
</section>

<section class="dua"><div><h3>Sumber data</h3><ul>
<li><a href="https://news.ycombinator.com/submitted?id=whoishiring">Hacker News “Who is hiring?”</a>: @@HN@@ lowongan, @@AWAL@@–@@AKHIR@@</li>
<li><a href="https://www.kaggle.com/datasets/arshkon/linkedin-job-postings">LinkedIn Job Postings (Kaggle)</a>: @@LI@@ lowongan IT, April 2024</li>
<li><a href="https://informatics.uii.ac.id/sarjana/kurikulum-2020/">Kurikulum 2020 Informatika UII</a></li></ul></div>
<div><h3>Keterbatasan</h3><ul><li>Lowongan berasal dari pasar global dan AS, belum dari Indonesia.</li><li>Tren hanya dari Hacker News, yang condong ke startup teknologi.</li><li>Pemetaan mata kuliah ke skill perlu dicocokkan dengan RPS.</li></ul></div></section>
</main><div id="tip" role="tooltip"></div>
<script id="data" type="application/json">@@DATA@@</script>
<script>
const D=JSON.parse(document.getElementById("data").textContent),$=i=>document.getElementById(i);
const W={tambah:"var(--blue)",evaluasi:"var(--rust)",pertahankan:"var(--gray)",pantau:"var(--muda)"};
const S={tambah:"Tambah",evaluasi:"Evaluasi",pertahankan:"Pertahankan",pantau:"Pantau"};
const A={NAIK:"naik",TURUN:"turun",STABIL:"stabil"};
const f=(v,n=1)=>v==null?"–":v.toFixed(n).replace(".",",").replace("-","−");
const e=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const tip=$("tip");
function show(h,x,y){tip.innerHTML=h;tip.style.opacity=1;const r=tip.getBoundingClientRect();tip.style.left=Math.max(8,Math.min(x+14,innerWidth-r.width-8))+"px";tip.style.top=(y+18+r.height>innerHeight?y-r.height-12:y+18)+"px"}
const hide=()=>tip.style.opacity=0;
function hook(el){el.querySelectorAll("[data-t]").forEach(n=>{n.onmousemove=v=>show(n.dataset.t,v.clientX,v.clientY);n.onmouseleave=n.onblur=hide;n.onfocus=()=>{const r=n.getBoundingClientRect();show(n.dataset.t,r.left+r.width/3,r.top+r.height/2)}})}
addEventListener("scroll",hide,{passive:true});
const isi=r=>`<b>${e(r.nama)}</b>${f(r.a)}% → ${f(r.b)}% lowongan (2023 → 2026)<br>Tren: ${A[r.arah]}, ${r.slope>0?"+":""}${f(r.slope,2)} poin per tahun<br>Rekomendasi: ${S[r.status].toLowerCase()}`;
const sumbu=(max,step)=>{let s="";for(let v=0;v<=max;v+=step)s+=`<span style="left:${v/max*100}%">${v}%</span>`;return `<div class="ax" aria-hidden="true"><b></b><div>${s}</div><b></b></div>`};

$("kartu").innerHTML=D.kartu.map(k=>`<article class="${k.jenis}"><span class="tag">${k.jenis=="evaluasi"?"↓":k.label.startsWith("Perbarui")?"↻":"+"} ${e(k.label)}</span><h3>${e(k.judul)}</h3><p><b>${e(k.skill)}</b></p><p>${e(k.alasan)}</p></article>`).join("");

{const M=35,x=v=>v/M*100;
$("ubah").innerHTML=D.kelompok.map(g=>`<p class="g">${e(g.judul)}</p>`+g.baris.map(r=>{const c=W[r.status];return `<div class="r" tabindex="0" data-t="${e(isi(r))}"><span>${e(r.nama)}</span><div class="track" style="--n:7"><i style="height:4px;margin-top:-2px;left:${x(Math.min(r.a,r.b))}%;width:${x(Math.abs(r.b-r.a))}%;background:${c};opacity:.4"></i><i style="width:12px;height:12px;margin:-6px;border-radius:50%;left:${x(r.a)}%;background:var(--gray);box-shadow:0 0 0 2px #fff"></i><i style="width:16px;height:16px;margin:-8px;border-radius:50%;left:${x(r.b)}%;background:${c};box-shadow:0 0 0 2px #fff"></i></div><span class="v">${f(r.a)}% → <b>${f(r.b)}%</b> ${A[r.arah]}</span></div>`}).join("")).join("")+sumbu(M,5);hook($("ubah"))}

{const M=40;$("top").innerHTML=D.top.map(r=>`<div class="r" tabindex="0" data-t="${e(`<b>${e(r.nama)}</b>Diminta di ${f(r.p)}% dari semua lowongan<br>Rekomendasi: ${S[r.status].toLowerCase()}`)}"><span>${e(r.nama)}</span><div class="track" style="--n:4"><i class="bar" style="width:${r.p/M*100}%;background:${W[r.status]}"></i></div><span class="v"><b>${f(r.p)}%</b> ${r.status=="tambah"?"belum diajarkan":r.status=="pantau"?"cukup dipantau":r.status=="evaluasi"?"diajarkan, turun":"sudah diajarkan"}</span></div>`).join("")+sumbu(M,10);hook($("top"))}

$("pas").innerHTML=D.pasangan.map(p=>`<div class="panel pas"><p><span class="besar">${p.conf}%</span></p><p>lowongan yang meminta <b>${e(p.jika)}</b> juga meminta <b>${e(p.maka)}</b></p><div class="meter" role="img" aria-label="${p.conf} persen"><i style="width:${p.conf}%"></i></div><p style="margin:10px 0 0;font-size:14px;color:var(--ink3)">${f(p.lift)} kali lebih sering daripada kebetulan</p></div>`).join("");

const mk=s=>e(s.replace(/\s*\[.*?\]/,"").replace(/\(S(\d)\)/,"(wajib, semester $1)"));
$("ajar").innerHTML="<thead><tr><th>Skill</th><th class='n'>Diminta</th><th>Diajarkan di</th><th>Rekomendasi</th></tr></thead><tbody>"+D.ajar.map(r=>`<tr><td><b>${e(r.nama)}</b></td><td class="n">${f(r.p)}%</td><td>${r.mk.map(mk).join(", ")}</td><td>${S[r.status]}</td></tr>`).join("")+"</tbody>";
const pc=v=>f(v*100+1e-9)+"%";
$("model").innerHTML="<thead><tr><th>Model</th><th class='n'>Akurasi</th><th class='n'>F1</th><th class='n'>Precision</th><th class='n'>Recall</th></tr></thead><tbody>"+D.model.map((r,i)=>`<tr><td>${i?e(r.nama):"<b>"+e(r.nama)+"</b> (dipilih)"}</td><td class="n">${pc(r.acc)}</td><td class="n">${pc(r.f1)}</td><td class="n">${pc(r.pre)}</td><td class="n">${pc(r.rec)}</td></tr>`).join("")+"</tbody>";
$("bidang").innerHTML="<thead><tr><th>Bidang</th><th class='n'>Jumlah lowongan</th><th class='n'>Precision</th><th class='n'>Recall</th><th>Kata paling berpengaruh</th></tr></thead><tbody>"+D.bidang.map(r=>`<tr><td>${e(r.nama)}</td><td class="n">${r.total.toLocaleString("id-ID")}</td><td class="n">${Math.round(r.pre*100)}%</td><td class="n">${Math.round(r.rec*100)}%</td><td>${e(r.kata)}</td></tr>`).join("")+"</tbody>";
$("cm").innerHTML="<thead><tr><th>Asli \\ Tebakan</th>"+D.bidang.map(b=>`<th style="text-align:center">${e(b.nama)}</th>`).join("")+"</tr></thead><tbody>"+D.cm.map((row,i)=>{const t=row.reduce((a,b)=>a+b,0);return `<tr><th>${e(D.bidang[i].nama)}</th>`+row.map(v=>{const q=v/t;return `<td style="background:color-mix(in srgb,var(--blue) ${Math.round(q*100)}%,#F3F5FA);color:${q>.5?"#fff":"var(--ink)"}">${v}</td>`}).join("")+"</tr>"}).join("")+"</tbody>";
$("semua").innerHTML="<thead><tr><th>Skill</th><th class='n'>Diminta</th><th class='n'>2023</th><th class='n'>2026</th><th class='n'>Poin/tahun</th><th class='n'>R²</th><th>Tren</th><th>Rekomendasi</th></tr></thead><tbody>"+D.semua.map(r=>`<tr><td>${e(r.nama)}</td><td class="n">${f(r.p)}%</td><td class="n">${f(r.a)}${r.a==null?"":"%"}</td><td class="n">${f(r.b)}${r.b==null?"":"%"}</td><td class="n">${r.slope>0?"+":""}${f(r.slope,2)}</td><td class="n">${f(r.r2,2)}</td><td>${A[r.arah]}</td><td>${S[r.status]}</td></tr>`).join("")+"</tbody>";
$("aturan").innerHTML="<thead><tr><th>Jika meminta</th><th>Maka juga meminta</th><th class='n'>Confidence</th><th class='n'>Lift</th></tr></thead><tbody>"+D.aturan.map(r=>`<tr><td>${e(r.jika)}</td><td>${e(r.maka)}</td><td class="n">${Math.round(r.conf*100)}%</td><td class="n">${f(r.lift)}</td></tr>`).join("")+"</tbody>";

const SLOT=["var(--blue)","var(--rust)","var(--teal)"],BL=["Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu","Sep","Okt","Nov","Des"];
const inti=D.tren.filter(t=>t.status=="tambah"||t.status=="evaluasi"),lain=D.tren.filter(t=>!inti.includes(t));
let pilih=["AI agents","Java",null];
const T=n=>D.tren.find(t=>t.nama==n),bln=s=>BL[+s.slice(5)-1]+" "+s.slice(0,4);
function ubahPilih(n){const i=pilih.indexOf(n);$("pesan").textContent="";
 if(i>=0){if(pilih.filter(Boolean).length==1){$("pesan").textContent="Minimal satu skill harus dipilih.";return}pilih[i]=null}
 else{const k=pilih.indexOf(null);if(k<0){$("pesan").textContent="Maksimal 3 skill. Klik salah satu yang aktif untuk melepasnya.";return}pilih[k]=n}chips();gambar()}
function chips(){const ex=pilih.filter(n=>n&&!inti.some(t=>t.nama==n)),fok=document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.n:null;
 $("chips").innerHTML=[...inti.map(t=>t.nama),...ex].map(n=>{const i=pilih.indexOf(n);return `<button type="button" data-n="${e(n)}" aria-pressed="${i>=0}" ${i>=0?`style="background:${SLOT[i]}"`:""}>${e(n)}</button>`}).join("")+`<select aria-label="Tambah skill lain"><option value="">Skill lain…</option>${lain.filter(t=>!ex.includes(t.nama)).map(t=>`<option>${e(t.nama)}</option>`).join("")}</select>`;
 $("chips").querySelectorAll("button").forEach(b=>{b.onclick=()=>ubahPilih(b.dataset.n);if(b.dataset.n===fok)b.focus()});$("chips").querySelector("select").onchange=v=>{if(v.target.value)ubahPilih(v.target.value);if($("pesan").textContent)v.target.value=""}}
function gambar(){const w=Math.max(300,$("tren").clientWidth),kecil=w<600,h=kecil?300:400,L=44,R=kecil?96:150,Tp=12,B=30,n=D.bulan.length;
 const akt=pilih.map((p,i)=>p&&{t:T(p),c:SLOT[i]}).filter(Boolean),max=Math.max(10,Math.ceil(Math.max(...[...inti,...akt.map(a=>a.t)].flatMap(t=>t.y))/10)*10);
 const x=i=>L+i/(n-1)*(w-L-R),y=v=>Tp+(1-v/max)*(h-Tp-B),d=t=>t.y.map((v,i)=>(i?"L":"M")+x(i).toFixed(1)+" "+y(v).toFixed(1)).join("");
 let s="";for(let v=0;v<=max;v+=10)s+=`<line x1="${L}" x2="${w-R}" y1="${y(v)}" y2="${y(v)}" stroke="var(--grid)"/><text x="${L-8}" y="${y(v)+4}" text-anchor="end">${v}%</text>`;
 D.bulan.forEach((b,i)=>{if(b.endsWith("-01"))s+=`<text x="${x(i)}" y="${h-8}" text-anchor="middle">${b.slice(0,4)}</text>`});
 inti.filter(t=>!pilih.includes(t.nama)).forEach(t=>s+=`<path d="${d(t)}" fill="none" stroke="#D5D7DD" stroke-width="1.5"/>`);
 const lb=akt.map(a=>({...a,v:a.t.y[n-1]})).sort((a,b)=>b.v-a.v);let last=-99;lb.forEach(a=>{a.ly=Math.max(y(a.v),last+20);last=a.ly});for(let i=lb.length-1,lim=h-B;i>=0;i--){lb[i].ly=Math.min(lb[i].ly,lim);lim=lb[i].ly-20}
 lb.forEach(a=>s+=`<path d="${d(a.t)}" fill="none" stroke="${a.c}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${x(n-1)}" cy="${y(a.v)}" r="5" fill="${a.c}" stroke="#fff" stroke-width="2"/><text x="${w-R+12}" y="${a.ly+5}" style="fill:var(--ink);font-size:${kecil?13:15}px;font-weight:600">${e(a.t.nama)}${kecil?"":" "+f(a.v)+"%"}</text>`);
 $("tren").innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Persen lowongan per bulan. ${lb.map(a=>e(a.t.nama)+": "+f(a.t.y[0])+"% di "+bln(D.bulan[0])+", "+f(a.v)+"% di "+bln(D.bulan[n-1])).join("; ")}">${s}<line id="cr" y1="${Tp}" y2="${h-B}" stroke="var(--ink3)" visibility="hidden"/><rect x="${L}" y="0" width="${w-L-R}" height="${h-B}" fill="transparent"/></svg><p class="pesan" style="margin-top:8px">Hacker News, rata-rata 3 bulan. Karena itu angka di ujung garis bisa berbeda dari rata-rata setahun di grafik sebelumnya.</p>`;
 const sv=$("tren").firstChild,cr=$("cr"),rc=sv.querySelector("rect");
 rc.onpointermove=v=>{const b=sv.getBoundingClientRect(),i=Math.max(0,Math.min(n-1,Math.round(((v.clientX-b.left)/b.width*w-L)/(w-L-R)*(n-1))));cr.setAttribute("x1",x(i));cr.setAttribute("x2",x(i));cr.setAttribute("visibility","visible");show(`<b>${bln(D.bulan[i])}</b>`+[...akt].sort((a,b)=>b.t.y[i]-a.t.y[i]).map(a=>`${e(a.t.nama)}: ${f(a.t.y[i])}%`).join("<br>"),v.clientX,v.clientY)};
 rc.onpointerleave=()=>{cr.setAttribute("visibility","hidden");hide()}}
function peta(){const el=$("peta"),w=el.clientWidth;if(!w)return;const h=440,L=48,R=20,Tp=16,B=44,xm=40,y0=-2,y1=9;
 const x=v=>L+v/xm*(w-L-R),y=v=>Tp+(y1-v)/(y1-y0)*(h-Tp-B);let s="";
 for(let v=-2;v<=8;v+=2)s+=`<line x1="${L}" x2="${w-R}" y1="${y(v)}" y2="${y(v)}" stroke="${v?"var(--grid)":"var(--ink3)"}"/><text x="${L-8}" y="${y(v)+4}" text-anchor="end">${v>0?"+":""}${f(v,0)}</text>`;
 for(let v=0;v<=xm;v+=10)s+=`<text x="${x(v)}" y="${h-24}" text-anchor="middle">${v}%</text>`;
 s+=`<text x="${(L+w-R)/2}" y="${h-4}" text-anchor="middle">Persen lowongan yang meminta</text>`;
 const nm=w<600?["AI agents","LLM","Python","Java"]:["AI agents","LLM","TypeScript","PostgreSQL","Python","React","AWS","Next.js","Rust","RAG","Java","JavaScript","Machine Learning"];
 [...D.semua].sort((a,b)=>(a.status=="pantau"?0:1)-(b.status=="pantau"?0:1)).forEach(r=>{const o=r.status=="pertahankan";s+=`<g data-t="${e(isi(r)+"<br>Diminta di "+f(r.p)+"% lowongan")}"><circle cx="${x(r.p)}" cy="${y(r.slope||0)}" r="13" fill="transparent"/><circle cx="${x(r.p)}" cy="${y(r.slope||0)}" r="${o?5:6}" fill="${o?"#fff":r.status=="pantau"?"#C3C7D0":W[r.status]}" stroke="${o?"var(--ink3)":"#fff"}" stroke-width="${o?3:2}"/></g>`;
 if(nm.includes(r.nama)){const bw=["Java","Machine Learning"].includes(r.nama);s+=`<text x="${x(r.p)}" y="${y(r.slope||0)+(bw?21:-11)}" text-anchor="middle" style="fill:var(--ink)">${e(r.nama)}</text>`}});
 el.innerHTML=`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Peta skill menurut persen lowongan dan tren per tahun. Angka lengkap ada di tabel berikutnya.">${s}</svg>`;hook(el)}
chips();gambar();$("peta").closest("details").addEventListener("toggle",peta);
let lw=innerWidth;addEventListener("resize",()=>{if(innerWidth!=lw){lw=innerWidth;gambar();peta()}});
</script></body></html>
"""

for k, v in TEKS.items():
    HTML = HTML.replace(f"@@{k}@@", v.replace("&", "&amp;").replace("<", "&lt;"))
HTML = HTML.replace("@@DATA@@", json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", "<\\/"))
HASIL.write_text(HTML, encoding="utf-8")
print(f"Selesai. Dashboard tersimpan di {HASIL.name} ({HASIL.stat().st_size // 1024} KB)")
if "--tanpa-buka" not in sys.argv:
    webbrowser.open(HASIL.as_uri())
