"""
Langkah 2 - Analisis Big Data dengan PySpark
Pertanyaan bisnis: "Skill apa yang perlu ditambah ke kurikulum S1 Informatika tahun depan?"

Input : data/hn_jobs.jsonl              (Hacker News, 2023-2026)
        data/linkedin/postings.csv      (LinkedIn Kaggle, 2023-2024) -- opsional
Output: output/*.csv + output/metrik.json  (dibaca dashboard)
"""
import json, os
from functools import reduce
from pyspark.sql import SparkSession, Window, functions as F
from pyspark.ml import Pipeline
from pyspark.ml.feature import RegexTokenizer, StopWordsRemover, CountVectorizer, IDF, StringIndexer, IndexToString
from pyspark.ml.classification import LogisticRegression, NaiveBayes
from pyspark.ml.evaluation import MulticlassClassificationEvaluator
from pyspark.ml.fpm import FPGrowth
from kamus import SKILLS, BIDANG, KURIKULUM

os.makedirs("output", exist_ok=True)
spark = (SparkSession.builder.appName("SkillVsKurikulum")
         .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", "16")
         .getOrCreate())
spark.sparkContext.setLogLevel("ERROR")


def simpan(df, nama):
    df.toPandas().to_csv(f"output/{nama}.csv", index=False)


# ---------------------------------------------------------------- 1. LOAD DATA
hn = (spark.read.json("data/hn_jobs.jsonl")
      .withColumn("deskripsi", F.regexp_replace("teks", r"^[^\n]*\n?", ""))  # buang baris judul
      .select(F.col("id").cast("string"), "bulan", "sumber", "judul", "deskripsi"))
sumber = [hn]

LI = "data/linkedin/postings.csv"
if os.path.exists(LI):
    li = (spark.read.csv(LI, header=True, multiLine=True, escape='"', inferSchema=False)
          .select(F.col("job_id").alias("id"),
                  F.date_format(F.from_unixtime(F.col("listed_time").cast("double") / 1000), "yyyy-MM").alias("bulan"),
                  F.lit("linkedin").alias("sumber"),
                  F.col("title").alias("judul"),
                  F.col("description").alias("deskripsi"))
          .where(F.col("bulan").isNotNull() & F.col("deskripsi").isNotNull()))
    sumber.append(li)

df = (reduce(lambda a, b: a.unionByName(b), sumber)
      .withColumn("judul_l", F.lower("judul"))
      .withColumn("desk_l", F.lower("deskripsi"))
      .dropDuplicates(["sumber", "id"]))

# ------------------------------------------------- 2. LABEL BIDANG (dari judul)
bidang = F.lit(None)
for nama, pola in reversed(BIDANG):          # urutan pertama = prioritas
    bidang = F.when(F.col("judul_l").rlike(pola), nama).otherwise(bidang)
df = df.withColumn("bidang", bidang)

# LinkedIn berisi semua profesi (perawat, sales, dll) -> ambil yang IT saja
df = df.where((F.col("sumber") == "hackernews") | F.col("bidang").isNotNull())

# --------------------------------------------- 3. EKSTRAKSI SKILL (mirip NER)
teks_all = F.concat_ws(" ", "judul_l", "desk_l")
df = df.withColumn("skills", F.filter(
    F.array(*[F.when(teks_all.rlike(pola), F.lit(s)) for s, (_, pola) in SKILLS.items()]),
    lambda x: x.isNotNull()))
# HN: minimal 1 skill. LinkedIn: minimal 2 skill teknis (buang lowongan non-IT yang nyasar)
df = df.where(F.size("skills") >= F.when(F.col("sumber") == "linkedin", 2).otherwise(1)).cache()

total = df.count()
per_sumber = {r["sumber"]: r["count"] for r in df.groupBy("sumber").count().collect()}
print(f"\n== DATA: {total} lowongan IT  {per_sumber}")

# ------------------------------------------------------- 4. TOP SKILL
skill_long = df.select("id", "sumber", "bulan", F.explode("skills").alias("skill"))
kelompok = spark.createDataFrame([(s, g) for s, (g, _) in SKILLS.items()], ["skill", "kelompok"])
top = (skill_long.groupBy("skill").count()
       .withColumn("persen", F.round(F.col("count") / total * 100, 1))
       .join(kelompok, "skill").orderBy(F.desc("count")))
print("\n== TOP 10 SKILL"); top.show(10, False)
simpan(top, "top_skill")

# ------------------------------------- 5. TREN SKILL + REGRESI LINEAR (HN 48 bulan)
# pakai HN saja agar sumber konsisten dari 2023 s/d 2026
hn_df = df.where(F.col("sumber") == "hackernews")
bln_total = hn_df.groupBy("bulan").agg(F.count("*").alias("n_bulan"))
bulan_idx = (bln_total.select("bulan").distinct()
             .withColumn("t", F.dense_rank().over(Window.orderBy("bulan")) - 1))
hn_skill = skill_long.where(F.col("sumber") == "hackernews").groupBy("bulan", "skill").count()
# semua pasangan bulan x skill, supaya bulan tanpa lowongan dihitung 0%, bukan dilewati
tren = (bln_total.join(bulan_idx, "bulan").crossJoin(hn_skill.select("skill").distinct())
        .join(hn_skill, ["bulan", "skill"], "left").fillna(0, subset=["count"])
        .withColumn("share", F.col("count") / F.col("n_bulan") * 100))
simpan(tren.select("bulan", "skill", "count", "n_bulan", "t", "share").orderBy("bulan", "skill"), "tren_bulanan")

# regresi linear OLS per skill: share = a + b*t   (b = kemiringan per bulan)
slope = (tren.groupBy("skill").agg(
            (F.covar_samp("t", "share") / F.var_samp("t")).alias("slope"),
            F.corr("t", "share").alias("r"),
            F.avg(F.when(F.col("bulan") < "2024-01", F.col("share"))).alias("share_2023"),
            F.avg(F.when(F.col("bulan") >= "2026-01", F.col("share"))).alias("share_2026"))
         .withColumn("r2", F.round(F.col("r") ** 2, 2))
         .withColumn("slope_per_tahun", F.round(F.col("slope") * 12, 2))
         .withColumn("share_2023", F.round("share_2023", 1))
         .withColumn("share_2026", F.round("share_2026", 1))
         .withColumn("arah", F.when((F.col("slope") > 0) & (F.col("r2") >= 0.3), "NAIK")
                              .when((F.col("slope") < 0) & (F.col("r2") >= 0.3), "TURUN")
                              .otherwise("STABIL"))
         .drop("slope", "r").orderBy(F.desc("slope_per_tahun")))
print("\n== TREN (regresi linear, poin persen per tahun)"); slope.show(50, False)
simpan(slope, "tren_slope")

# ------------------------------------ 6. KLASIFIKASI BIDANG: TF-IDF + LOGREG vs NB
data_ml = df.where(F.col("bidang").isNotNull()).select("desk_l", "bidang")
print("\n== DISTRIBUSI BIDANG"); data_ml.groupBy("bidang").count().orderBy(F.desc("count")).show()
train, test = data_ml.randomSplit([0.8, 0.2], seed=42)

prep = [
    RegexTokenizer(inputCol="desk_l", outputCol="tok", pattern=r"[^a-z0-9+#.]+", minTokenLength=2),
    StopWordsRemover(inputCol="tok", outputCol="tok2"),
    CountVectorizer(inputCol="tok2", outputCol="tf", vocabSize=20000, minDF=20),
    IDF(inputCol="tf", outputCol="features"),
    StringIndexer(inputCol="bidang", outputCol="label"),
]
model_def = {
    "Logistic Regression": LogisticRegression(maxIter=100, regParam=0.05, elasticNetParam=0.0),
    "Naive Bayes":         NaiveBayes(smoothing=1.0),
}
ev = lambda m: MulticlassClassificationEvaluator(metricName=m)
hasil_model, lr_model = {}, None
for nama, algo in model_def.items():
    m = Pipeline(stages=prep + [algo]).fit(train)
    pred = m.transform(test)
    hasil_model[nama] = {k: round(ev(k).evaluate(pred), 4) for k in ["accuracy", "f1", "weightedPrecision", "weightedRecall"]}
    print(f"{nama:20s} {hasil_model[nama]}")
    if nama == "Logistic Regression":
        lr_model, lr_pred = m, pred

# precision / recall per bidang (LogReg)
labels = lr_model.stages[4].labels
lr_pred = IndexToString(inputCol="prediction", outputCol="pred_bidang", labels=labels).transform(lr_pred)
per_kelas = (lr_pred.groupBy("bidang").agg(
                F.count("*").alias("n_test"),
                F.sum((F.col("bidang") == F.col("pred_bidang")).cast("int")).alias("benar"))
             .join(lr_pred.groupBy("pred_bidang").count().withColumnRenamed("pred_bidang", "bidang")
                   .withColumnRenamed("count", "n_pred"), "bidang", "left")
             .withColumn("recall", F.round(F.col("benar") / F.col("n_test"), 2))
             .withColumn("precision", F.round(F.col("benar") / F.col("n_pred"), 2)))
print("\n== PER BIDANG (Logistic Regression)"); per_kelas.show()
simpan(per_kelas, "model_per_bidang")
simpan(lr_pred.groupBy("bidang", "pred_bidang").count(), "confusion_matrix")

# kata paling berpengaruh per bidang (bobot LogReg)
vocab = lr_model.stages[2].vocabulary
coef = lr_model.stages[-1].coefficientMatrix.toArray()
import re as _re
ok = [bool(_re.fullmatch(r"[a-z][a-z+#.]*[a-z+#]", w)) and len(w) > 2 for w in vocab]  # kata huruf saja
kata_top = [(labels[i], vocab[j], float(coef[i][j]))
            for i in range(len(labels)) for j in [j for j in coef[i].argsort()[::-1] if ok[j]][:10]]
simpan(spark.createDataFrame(kata_top, ["bidang", "kata", "bobot"]), "kata_penting")

simpan(df.groupBy("bidang").count().na.fill("Lainnya"), "bidang_count")

# --------------------------------------------- 7. FP-GROWTH (skill muncul bareng)
fp = FPGrowth(itemsCol="skills", minSupport=0.02, minConfidence=0.4).fit(df.select("skills"))
rules = (fp.associationRules
         .withColumn("jika", F.concat_ws(", ", "antecedent"))
         .withColumn("maka", F.concat_ws(", ", "consequent"))
         .select("jika", "maka", F.round("confidence", 2).alias("confidence"),
                 F.round("lift", 2).alias("lift"), F.round("support", 3).alias("support"))
         .where("lift > 1.2").orderBy(F.desc("lift")))
print("\n== FP-GROWTH (top 15 aturan)"); rules.show(15, False)
simpan(rules, "fpgrowth_rules")

# --------------------------------------------- 8. CELAH KURIKULUM (keputusan)
diajar = {}
for mk, ss in KURIKULUM.items():
    for s in ss:
        diajar[s] = (diajar[s] + ", " if s in diajar else "") + mk
mk_df = spark.createDataFrame([(s, diajar.get(s, "")) for s in SKILLS], ["skill", "mata_kuliah"])
gap = (top.select("skill", "kelompok", F.col("persen").alias("persen_lowongan"))
       .join(slope.select("skill", "slope_per_tahun", "arah", "share_2023", "share_2026"), "skill", "left")
       .join(mk_df, "skill")
       .withColumn("diajar", F.col("mata_kuliah") != "")
       .withColumn("rekomendasi",
           F.when(~F.col("diajar") & ((F.col("arah") == "NAIK") | ((F.col("persen_lowongan") >= 10) & (F.col("arah") != "TURUN"))), "TAMBAH ke kurikulum")
            .when(F.col("diajar") & (F.col("arah") == "TURUN"), "EVALUASI (permintaan turun)")
            .when(F.col("diajar"), "PERTAHANKAN")
            .otherwise("Pantau"))
       .orderBy(F.desc("persen_lowongan")))
print("\n== CELAH KURIKULUM"); gap.show(50, False)
simpan(gap, "celah_kurikulum")

json.dump({"total_lowongan": total, "per_sumber": per_sumber,
           "jumlah_skill": len(SKILLS), "model": hasil_model,
           "periode": list(df.agg(F.min("bulan"), F.max("bulan")).collect()[0])},
          open("output/metrik.json", "w"), indent=2)
print("\nSelesai. Hasil ada di folder output/")
spark.stop()
