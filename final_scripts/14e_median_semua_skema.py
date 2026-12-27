"""14e - Skenario median untuk semua skema C1 & analisis sensitivitas median (6–7 Des 2026).

Memperluas Blok G notebook 14: C3 dan C4 memakai median per influencer (nilai dari matriks_median.csv)
pada skema utama, biner, hanya positif, dan tanpa C1, serta analisis sensitivitas bobot untuk median skema utama.
Peringkat utama tidak berubah. Rumus entropy_weight, edas, dan sensitivitas sama persis dengan notebook 14.

Jalankan dari folder final_scripts:  python 14e_median_semua_skema.py
Masukan : output/14_edas_pemeringkatan_final/matriks_{utama,biner,hanya_positif,median}.csv, edas_*.csv
Keluaran: edas_median_{utama,biner,hanya_positif,tanpa_C1}.csv, bobot_entropy_median_*.csv,
          peringkat_rata_rata_semua_skema.csv, peringkat_median_semua_skema.csv,
          urutan_influencer_rata_rata_semua_skema.csv, urutan_influencer_median_semua_skema.csv,
          evaluasi_median_semua_skema.csv, analisis_sensitivitas_median.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd() / "output" / "14_edas_pemeringkatan_final"
KRITERIA = ["C1", "C2", "C3", "C4", "C5"]
SKEMA = ["utama", "biner", "hanya_positif", "tanpa_C1"]


def entropy_weight(M):
    m = len(M)
    k = 1 / np.log(m)
    rows = []
    for c in M.columns:
        x = M[c].astype(float).values
        r = (x - x.min()) / (x.max() - x.min())
        p = r / r.sum()
        e = -k * np.sum(p[p > 0] * np.log(p[p > 0]))
        rows.append({"kriteria": c, "entropi": e, "divergensi": 1 - e})
    d = pd.DataFrame(rows).set_index("kriteria")
    d["bobot"] = d["divergensi"] / d["divergensi"].sum()
    return d


def edas(M, w):
    df = M.copy()
    av = M.mean()
    for c in M.columns:
        df[f"PDA_{c}"] = np.maximum(0, M[c] - av[c]) / av[c]
        df[f"NDA_{c}"] = np.maximum(0, av[c] - M[c]) / av[c]
    df["SP"] = sum(w[c] * df[f"PDA_{c}"] for c in M.columns)
    df["SN"] = sum(w[c] * df[f"NDA_{c}"] for c in M.columns)
    df["NSP"] = df["SP"] / df["SP"].max() if df["SP"].max() > 0 else 0.0
    df["NSN"] = 1 - (df["SN"] / df["SN"].max() if df["SN"].max() > 0 else 0.0)
    df["AS"] = (df["NSP"] + df["NSN"]) / 2
    df["peringkat"] = df["AS"].rank(ascending=False, method="min").astype(int)
    return df.sort_values("AS", ascending=False)


def bandingkan(a, b):
    idx = a.index.intersection(b.index)
    rho = spearmanr(a[idx], b[idx]).statistic
    tau = kendalltau(a[idx], b[idx]).statistic
    top_a = set(a.sort_values().index[:5])
    top_b = set(b.sort_values().index[:5])
    return rho, tau, len(top_a - top_b), len(top_a & top_b)


med = pd.read_csv(ROOT / "matriks_median.csv", index_col=0)
rata = {s: pd.read_csv(ROOT / f"matriks_{s}.csv", index_col=0) for s in ["utama", "biner", "hanya_positif"]}
rata["tanpa_C1"] = rata["utama"][["C2", "C3", "C4", "C5"]]

hasil_rata, hasil_med = {}, {}
for s in SKEMA:
    hasil_rata[s] = pd.read_csv(ROOT / f"edas_{s}.csv", index_col=0)
    M = rata[s].copy()
    M["C3"] = med.loc[M.index, "C3"]
    M["C4"] = med.loc[M.index, "C4"]
    W = entropy_weight(M)
    H = edas(M, W["bobot"])
    hasil_med[s] = H
    M.to_csv(ROOT / f"matriks_median_{s}.csv")
    W.to_csv(ROOT / f"bobot_entropy_median_{s}.csv")
    H.to_csv(ROOT / f"edas_median_{s}.csv")
    print(f"\nBobot median {s}:\n", W["bobot"].round(4).to_string())

# Pemeriksaan: median skema utama harus sama dengan edas_median.csv dari Blok G
cek = pd.read_csv(ROOT / "edas_median.csv", index_col=0)["peringkat"]
assert (hasil_med["utama"]["peringkat"].reindex(cek.index) == cek).all(), "median utama tidak sama dengan Blok G"

nama = {"utama": "Utama", "biner": "Biner", "hanya_positif": "Hanya Positif", "tanpa_C1": "Tanpa C1"}
nama_kolom_urut = {"utama": "Skema Utama", "hanya_positif": "Hanya Positif", "biner": "Biner", "tanpa_C1": "Tanpa C1"}
for label, hs in [("rata_rata", hasil_rata), ("median", hasil_med)]:
    t = pd.DataFrame({nama[s]: hs[s]["peringkat"] for s in SKEMA}).sort_index(key=lambda i: i.str.lower())
    t.to_csv(ROOT / f"peringkat_{label}_semua_skema.csv")

    urut = pd.DataFrame({"Peringkat": range(1, len(t) + 1)})
    for s, kol in nama_kolom_urut.items():
        df_s = hs[s].sort_values(["peringkat", "AS"], ascending=[True, False])
        assert list(df_s["peringkat"]) == list(range(1, len(t) + 1)), f"Ada peringkat kembar pada {label} {s}"
        urut[kol] = df_s.index.values
    urut.to_csv(ROOT / f"urutan_influencer_{label}_semua_skema.csv", index=False)

rows = []
for s in SKEMA:
    rho, tau, ganti, irisan = bandingkan(hasil_rata[s]["peringkat"], hasil_med[s]["peringkat"])
    rows.append({"perbandingan": f"{nama[s]}: rata-rata vs median", "spearman": rho, "kendall": tau,
                 "lima_besar_berubah": ganti, "irisan_lima_besar": irisan})
for a, b in [("utama", "biner"), ("utama", "hanya_positif"), ("utama", "tanpa_C1"),
             ("biner", "hanya_positif"), ("biner", "tanpa_C1"), ("hanya_positif", "tanpa_C1")]:
    rho, tau, ganti, irisan = bandingkan(hasil_med[a]["peringkat"], hasil_med[b]["peringkat"])
    rows.append({"perbandingan": f"Median: {nama[a]} vs {nama[b]}", "spearman": rho, "kendall": tau,
                 "lima_besar_berubah": ganti, "irisan_lima_besar": irisan})
ev = pd.DataFrame(rows)
ev.to_csv(ROOT / "evaluasi_median_semua_skema.csv", index=False)
print("\n", ev.round(4).to_string())

# Analisis sensitivitas bobot untuk skenario median (skema utama), identik dengan Blok F notebook 14
SENSITIVITAS_DELTA = 0.20
M_med = pd.read_csv(ROOT / "matriks_median_utama.csv", index_col=0)[KRITERIA]
w_dasar_med = pd.read_csv(ROOT / "bobot_entropy_median_utama.csv", index_col=0)["bobot"]
dasar_med = hasil_med["utama"]["peringkat"]
skenario_med = {
    "Bobot entropy (dasar)": w_dasar_med,
    "Bobot sama rata": pd.Series(1 / len(KRITERIA), index=KRITERIA),
}
for c in KRITERIA:
    for arah, f in [("+", 1 + SENSITIVITAS_DELTA), ("−", 1 - SENSITIVITAS_DELTA)]:
        w = w_dasar_med.copy()
        w[c] = w_dasar_med[c] * f
        sisa = w_dasar_med.drop(c)
        w[sisa.index] = sisa / sisa.sum() * (1 - w[c])
        skenario_med[f"{c} {arah}{int(SENSITIVITAS_DELTA * 100)}%"] = w

sens_rows = []
for nama_sk, w in skenario_med.items():
    H = edas(M_med, w)
    rho, tau, ganti, _ = bandingkan(dasar_med, H["peringkat"])
    sens_rows.append({
        "skenario": nama_sk,
        **{f"w_{c}": w[c] for c in KRITERIA},
        "peringkat_1": H.index[0],
        "peringkat_2": H.index[1],
        "peringkat_3": H.index[2],
        "spearman": rho,
        "kendall": tau,
        "lima_besar_berubah": ganti,
    })
sens_med = pd.DataFrame(sens_rows)
sens_med.to_csv(ROOT / "analisis_sensitivitas_median.csv", index=False)
print("\nSensitivitas Median (Skema Utama):\n", sens_med.drop(columns=[f"w_{c}" for c in KRITERIA]).round(4).to_string())

for s in SKEMA:
    print(f"\nLima besar median {nama[s]}:", list(hasil_med[s].index[:5]))
    print(f"Lima besar rata-rata {nama[s]}:", list(hasil_rata[s].sort_values('peringkat').index[:5]))
