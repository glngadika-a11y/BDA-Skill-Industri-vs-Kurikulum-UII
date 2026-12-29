"""
Kamus skill, bidang kerja, dan kurikulum.
Dipakai oleh 02_analisis_pyspark.py
"""

# skill -> (kelompok, regex). Regex dicocokkan ke teks lowercase.
SKILLS = {
    # bahasa pemrograman
    "python":      ("Bahasa", r"\bpython\b"),
    "java":        ("Bahasa", r"\bjava\b(?!script)"),
    "javascript":  ("Bahasa", r"\bjavascript\b|\bjs\b"),
    "typescript":  ("Bahasa", r"\btypescript\b"),
    "go":          ("Bahasa", r"\bgolang\b|\bgo\b(?= ?[,/)]| developer| engineer)"),
    "rust":        ("Bahasa", r"\brust\b"),
    "c++":         ("Bahasa", r"c\+\+"),
    "c#":          ("Bahasa", r"c#|\.net\b"),
    "kotlin":      ("Bahasa", r"\bkotlin\b"),
    "swift":       ("Bahasa", r"\bswift\b"),
    "php":         ("Bahasa", r"\bphp\b"),
    "ruby":        ("Bahasa", r"\bruby\b|\brails\b"),
    "scala":       ("Bahasa", r"\bscala\b"),
    "sql":         ("Data", r"\bsql\b"),
    # web
    "react":       ("Web", r"\breact\b|\breact\.js\b|\breactjs\b"),
    "vue":         ("Web", r"\bvue\b|\bvue\.js\b"),
    "angular":     ("Web", r"\bangular\b"),
    "node.js":     ("Web", r"\bnode\b|\bnode\.?js\b"),
    "next.js":     ("Web", r"\bnext\.?js\b"),
    "django":      ("Web", r"\bdjango\b"),
    "graphql":     ("Web", r"\bgraphql\b"),
    # mobile
    "android":     ("Mobile", r"\bandroid\b"),
    "ios":         ("Mobile", r"\bios\b"),
    "flutter":     ("Mobile", r"\bflutter\b"),
    "react native":("Mobile", r"\breact native\b"),
    # cloud & devops
    "aws":         ("Cloud/DevOps", r"\baws\b|amazon web services"),
    "gcp":         ("Cloud/DevOps", r"\bgcp\b|google cloud"),
    "azure":       ("Cloud/DevOps", r"\bazure\b"),
    "docker":      ("Cloud/DevOps", r"\bdocker\b"),
    "kubernetes":  ("Cloud/DevOps", r"\bkubernetes\b|\bk8s\b"),
    "terraform":   ("Cloud/DevOps", r"\bterraform\b"),
    "ci/cd":       ("Cloud/DevOps", r"\bci/cd\b|\bcicd\b|github actions|jenkins"),
    "linux":       ("Cloud/DevOps", r"\blinux\b"),
    # data
    "postgresql":  ("Data", r"\bpostgres(ql)?\b"),
    "mongodb":     ("Data", r"\bmongo(db)?\b"),
    "redis":       ("Data", r"\bredis\b"),
    "spark":       ("Data", r"\bspark\b|pyspark"),
    "kafka":       ("Data", r"\bkafka\b"),
    "snowflake":   ("Data", r"\bsnowflake\b"),
    "tableau":     ("Data", r"\btableau\b|power ?bi\b"),
    # AI
    "machine learning": ("AI", r"machine learning|\bml\b"),
    "deep learning":    ("AI", r"deep learning|pytorch|tensorflow"),
    "llm":              ("AI", r"\bllms?\b|large language model|gpt|\bgenai\b|generative ai"),
    "ai agents":        ("AI", r"\bagents?\b.{0,20}\b(ai|llm)|\b(ai|llm|agentic)\b.{0,10}agents?|\bagentic\b"),
    "rag":              ("AI", r"\brag\b|retrieval.augmented"),
    "computer vision":  ("AI", r"computer vision"),
    "nlp":              ("AI", r"\bnlp\b|natural language processing"),
    # security
    "security":    ("Security", r"cyber ?security|\bappsec\b|penetration test|\bsoc\b"),
}

# bidang kerja (label untuk Logistic Regression), ditentukan dari JUDUL lowongan.
# Model kemudian belajar menebak bidang dari DESKRIPSI (bukan judul).
BIDANG = [
    ("Data & AI",       r"\b(data (engineer|scientist|science|analyst|architect|engineering|platform|modeler)|machine learning|ml|ai|analytics engineer|llm|nlp)\b"),
    ("Mobile",          r"\b(ios|android|mobile (app|developer|engineer|application)|flutter)\b"),
    ("DevOps & Cloud",  r"\b(devops|sre|site reliability|platform engineer|infrastructure engineer|cloud (engineer|architect))\b"),
    ("Security",        r"\b((cyber|information|application|network|cloud) security|security (engineer|analyst|architect)|appsec|penetration)\b"),
    ("Frontend",        r"\b(front.?end|ui engineer|web developer)\b"),
    ("Backend",         r"\b(back.?end|api)\b"),
    ("Full Stack",      r"\b(full.?stack)\b"),
]

# Kurikulum 2020 Program Studi Informatika Program Sarjana UII (nama MK resmi):
# https://informatics.uii.ac.id/sarjana/kurikulum-2020/
# Isi materi (bahan kajian) tiap MK: Buku Panduan Akademik Informatika UII 2021/2022, Tabel 5 dan 9
# https://informatics.uii.ac.id/wp-content/uploads/2021/09/Panduan-Akademik-Informatika-20212022.docx-compressed.pdf
# 18 MK teknis wajib (semester 1-5) + 18 MK pilihan dicatat. MK umum (agama, Pancasila, bahasa, dll)
# tidak dicatat karena tidak terkait skill teknis.
# Sumber pemetaan MK -> skill ditandai di komentar:
#   [mhs]     = info dari mahasiswa prodi
#   [panduan] = bahan kajian resmi di Panduan Akademik
#   [web]     = artikel/halaman resmi informatics.uii.ac.id
#   [saran]   = tabel dari mahasiswa berjudul "bahasa utama yang DISARANKAN" untuk MK pilihan;
#               belum tentu yang benar-benar dipakai di kelas, perlu dicek dengan RPS
# Tools yang tidak ada di kamus SKILLS ditulis di komentar saja (tidak dihitung).
# Daftar kosong = MK tidak mengajarkan skill yang ada di kamus SKILLS, atau belum diketahui.
# Format: "Nama MK [kode] (semester)" -> daftar skill dari kamus SKILLS yang diajarkan di MK itu.
KURIKULUM = {
    # --- wajib ---
    "Pemikiran Desain [SIF101] (S1)":                        [],
    "Fundamen Matematika [SIF102] (S1)":                     [],           # [mhs] memakai R (tidak di kamus)
    "Fundamen Informatika [SIF103] (S1)":                    [],
    "Logika Pemrograman [SIF104] (S1)":                      ["python"],   # [mhs]
    "Matematika Lanjut [SIF201] (S2)":                       [],
    "Fundamen Pengembangan Aplikasi [SIF202] (S2)":          ["java"],     # [mhs][web] OOP, GUI, XML
    "Algoritma dan Struktur Data [SIF203] (S2)":             ["java"],     # [mhs]
    "Rekayasa Perangkat Lunak [SIF204] (S2)":                [],           # [mhs] analisis & desain, tanpa bahasa
    "Sistem dan Jaringan Komputer [SIF301] (S3)":            ["linux"],    # [mhs] + Cisco Packet Tracer/IOS (tidak di kamus)
    "Pengembangan Aplikasi Berbasis Web [SIF302] (S3)":      ["javascript", "sql"],   # [mhs] + HTML (tidak di kamus)
    "Manajemen Pengembangan Teknologi Informasi [SIF303] (S3)": [],        # [mhs] manajemen proyek, tanpa bahasa
    "Pengembangan Sistem Informasi [SIF401] (S4)":           ["sql"],      # [panduan] desain basis data relasional; framework & DBMS BELUM PASTI
    "Sistem Cerdas dan Pendukung Keputusan [SIF402] (S4)":   [],           # [panduan] sistem cerdas, SPK, fuzzy; bahasa belum diketahui
    "Fundamen Sains Data [SIF403] (S4)":                     ["machine learning"],   # [panduan] supervised/unsupervised learning, implementasi dengan R (tidak di kamus)
    "Grafika dan Multimedia [SIF404] (S4)":                  ["java"],     # [mhs] Processing (berbasis Java)
    "Pengembangan Aplikasi Bergerak [SIF502] (S5)":          ["android", "kotlin"],   # [mhs] Android Studio
    "Pengembangan Aplikasi Informatika Medis [SIF503] (S5)": ["computer vision"],     # [mhs] MATLAB Online (tidak di kamus), pengolahan citra medis
    "Pengembangan Gim [SIF504] (S5)":                        ["c#"],       # [mhs] Unity (tidak di kamus)
    # --- pilihan ---
    "Big Data [SIF909] (pilihan)":                           ["spark"],    # [panduan] Hadoop, Spark
    "Deep Learning [SIF910] (pilihan)":                      ["deep learning"],   # [panduan]
    "Pengolahan Bahasa Alami [SIF904] (pilihan)":            ["nlp"],      # [panduan]
    "Pengolahan Citra Digital [SIF906] (pilihan)":           ["computer vision"], # [panduan]
    "Keamanan Siber dan Informasi [SIF913] (pilihan)":       ["security"], # [panduan]
    "Forensika Digital [SIF914] (pilihan)":                  ["security"], # [panduan]
    "Intelijen Bisnis [SIF911] (pilihan)":                   [],           # [panduan] gudang & penambangan data; tools tidak disebut
    "Kapita Selekta Informatika Medis [SIF901] (pilihan)":   ["python", "sql", "postgresql"],   # [saran] Colab, PostgreSQL
    "Sistem Pakar [SIF902] (pilihan)":                       ["python"],   # [saran] + Prolog, SWI-Prolog, Colab (tidak di kamus)
    "Komputasi Lunak [SIF903] (pilihan)":                    ["python"],   # [saran] + MATLAB, Colab (tidak di kamus)
    "Gim Serius [SIF905] (pilihan)":                         ["c#"],       # [saran] Unity (tidak di kamus)
    "Arsitektur Perangkat Lunak [SIF907] (pilihan)":         ["java", "python"],   # [saran] + Draw.io, StarUML (tidak di kamus)
    "Pengujian Perangkat Lunak [SIF908] (pilihan)":          ["java", "python", "javascript"],   # [saran] + Selenium, Postman (tidak di kamus)
    "Sistem Enterprise [SIF912] (pilihan)":                  ["sql", "java"],   # [saran] + Odoo, SAP (tidak di kamus)
    "Internet of Things [SIF915] (pilihan)":                 ["c++", "python"],   # [saran] + C, Arduino IDE, Node-RED (tidak di kamus)
    "Teknologi Blockchain [SIF916] (pilihan)":               ["javascript"],   # [saran] + Solidity, Remix, Hardhat (tidak di kamus)
    "Manajemen Teknologi Informasi [SIF917] (pilihan)":      [],           # [saran] tidak wajib coding; Excel, Power BI, Jira (tidak di kamus)
    "Teknologi Informasi untuk Pembangunan [SIF918] (pilihan)": [],        # [saran] tidak wajib coding; QGIS, Excel, Power BI (tidak di kamus)
}
