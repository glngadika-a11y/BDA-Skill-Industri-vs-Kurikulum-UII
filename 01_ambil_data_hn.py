"""
Langkah 1 - Ambil data lowongan dari Hacker News "Ask HN: Who is hiring?"
Sumber : HN Algolia API (gratis, publik, tanpa key)
Periode: Jan 2023 - Des 2026
Output : data/hn_jobs.jsonl  (1 baris = 1 lowongan)
"""
import json, re, time, html, os, requests

API = "https://hn.algolia.com/api/v1"
os.makedirs("data", exist_ok=True)


def get(url):
    for _ in range(3):
        try:
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            print("  retry:", e)
            time.sleep(3)
    raise RuntimeError(url)


# 1. cari semua thread "Who is hiring?" bulanan
threads, page = [], 0
while True:
    d = get(f"{API}/search_by_date?tags=story,author_whoishiring&hitsPerPage=100&page={page}")
    for h in d["hits"]:
        m = re.match(r"Ask HN: Who is hiring\? \((\w+) (\d{4})\)", h["title"])
        if m and 2023 <= int(m.group(2)) <= 2026:
            threads.append((h["objectID"], h["created_at"][:7], h["title"]))
    if page >= d["nbPages"] - 1 or (d["hits"] and d["hits"][-1]["created_at"] < "2022-12"):
        break
    page += 1
print(f"{len(threads)} thread ditemukan")


def clean(t):
    t = re.sub(r"<p>", "\n", t or "")
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(t).strip()


# 2. ambil komentar level-1 (= 1 lowongan) tiap thread
n = 0
with open("data/hn_jobs.jsonl", "w") as f:
    for tid, bulan, title in sorted(threads, key=lambda x: x[1]):
        item = get(f"{API}/items/{tid}")
        rows = 0
        for c in item.get("children", []):
            txt = clean(c.get("text"))
            if len(txt) < 50:  # komentar kosong / dihapus
                continue
            f.write(json.dumps({
                "id": c["id"], "bulan": bulan, "tanggal": c["created_at"][:10],
                "sumber": "hackernews", "judul": txt.split("\n")[0][:200], "teks": txt,
            }) + "\n")
            rows += 1
        n += rows
        print(f"{bulan}  {rows:4d} lowongan")
        time.sleep(0.5)
print("TOTAL:", n)
