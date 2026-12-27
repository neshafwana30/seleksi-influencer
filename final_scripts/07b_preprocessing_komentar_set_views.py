"""
[TIDAK DIPAKAI LAGI - 5 Des 2026]
Tahap ini memakai komentar putaran 1 (hasil_07_comments_01) karena data views lama salah
ambil sumber. Sejak 5 Des 2026 views diambil ulang untuk set final 709 video (tahap 06b),
jadi tahap 13 & 14 kembali memakai output/07_preprocessing_komentar/. File ini disimpan
sebagai riwayat saja, JANGAN dijalankan.
"""
"""
07b - Prapemrosesan Komentar Set Views (untuk skor sentimen & EDAS)
=====================================================================
Data views (video_views.csv, 628 video) berasal dari sampel komentar
putaran pertama (01_pengumpulan_data/05_scrap_komentar/hasil_07_comments_01,
656 video, 23 Sep 2026), bukan dari set final 709 video (tahap 06).
Supaya kriteria C1 (sentimen) dan C3/C5 (views) dihitung dari video yang
sama, skor sentimen dan EDAS memakai set komentar ini.

Langkah prapemrosesan SAMA PERSIS dengan tahap 07 (5 langkah):
1) komentar kosong, 2) hapus URL/mention lalu buang yang jadi kosong,
3) duplikat (video+akun+teks), 4) tanpa huruf, 5) kurang dari 2 kata.

Output: output/07b_preprocessing_set_views/
- komentar_bersih.csv
- log_praprocessing.csv
- ringkasan_per_influencer.csv
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
COMMENTS_CSV = REPO / "01_pengumpulan_data" / "05_scrap_komentar" / "hasil_07_comments_01" / "comments.csv"
VIEWS_CSV = ROOT / "output" / "06_scraping_komentar" / "video_views.csv"
# views hasil cek manual (video yang gagal di-scrape otomatis)
VIEWS_MANUAL_CSV = ROOT / "output" / "06_scraping_komentar" / "video_views_manual.csv"
OUT = ROOT / "output" / "07b_preprocessing_set_views"

MIN_WORDS = 2
URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
MENTION_RE = re.compile(r"@[A-Za-z0-9_.]+")
SPACE_RE = re.compile(r"\s+")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(COMMENTS_CSV, dtype=str, keep_default_na=False, encoding="utf-8")
    raw = df.copy()
    df["comment_text_raw"] = df["comment_text"]
    awal = len(df)
    log = []

    def catat(langkah, sebelum, sesudah):
        log.append({"langkah": langkah, "sebelum": sebelum, "sesudah": sesudah,
                    "dibuang": sebelum - sesudah, "total_awal": awal,
                    "total_dibersihkan": awal - sesudah, "total_akhir": sesudah})
        print(f"{langkah}: {sebelum:,} -> {sesudah:,} (dibuang {sebelum - sesudah:,})")

    catat("0. Data mentah", len(df), len(df))
    n0 = len(df); df = df[df["comment_text"].str.strip() != ""]; catat("1. Komentar kosong", n0, len(df))
    n0 = len(df)
    df = df.assign(comment_text=(df["comment_text"].str.replace(URL_RE, " ", regex=True)
                                 .str.replace(MENTION_RE, " ", regex=True)
                                 .str.replace(SPACE_RE, " ", regex=True).str.strip()))
    df = df[df["comment_text"] != ""]; catat("2. Hapus URL/mention, jadi kosong", n0, len(df))
    n0 = len(df); df = df.drop_duplicates(subset=["video_id", "commenter_username", "comment_text"], keep="first")
    catat("3. Duplikat (video+akun+teks sama)", n0, len(df))
    n0 = len(df); df = df[df["comment_text"].str.contains(r"[A-Za-z]", regex=True)]
    catat("4. Tanpa huruf (emoji/tanda baca saja)", n0, len(df))
    n0 = len(df); df = df[df["comment_text"].str.split().str.len() >= MIN_WORDS]
    catat(f"5. Kurang dari {MIN_WORDS} kata", n0, len(df))

    bersih = df[["username", "video_id", "commenter_username", "comment_text_raw", "comment_text"]] \
        .rename(columns={"comment_text": "comment_text_clean"})
    bersih.to_csv(OUT / "komentar_bersih.csv", index=False, encoding="utf-8")
    pd.DataFrame(log).to_csv(OUT / "log_praprocessing.csv", index=False, encoding="utf-8")

    views = pd.read_csv(VIEWS_CSV, dtype=str)
    if VIEWS_MANUAL_CSV.exists():
        views = pd.concat([views, pd.read_csv(VIEWS_MANUAL_CSV, dtype=str)], ignore_index=True)
    vid_views = set(views["video_id"])
    per_vid = bersih.drop_duplicates(["username", "video_id"]).copy()
    per_vid["punya_views"] = per_vid["video_id"].isin(vid_views)
    ring = pd.DataFrame({
        "video_mentah": raw.drop_duplicates(["username", "video_id"]).groupby("username").size(),
        "komentar_mentah": raw.groupby("username").size(),
        "video_bersih": per_vid.groupby("username").size(),
        "komentar_bersih": bersih.groupby("username").size(),
        "video_bertayangan": per_vid.groupby("username")["punya_views"].sum(),
    }).fillna(0).astype(int).sort_values("komentar_bersih", ascending=False)
    ring.to_csv(OUT / "ringkasan_per_influencer.csv", encoding="utf-8")
    print(f"Komentar bersih: {len(bersih):,} | video: {per_vid.shape[0]} | influencer: {bersih.username.nunique()}")


if __name__ == "__main__":
    main()
