"""14h - Analisis hapus satu kriteria (leave-one-criterion-out), 26 Des 2026.

Skrip baru; tidak mengubah skrip atau keluaran lama. Membaca matriks keputusan skema utama
(output/14_edas_pemeringkatan_final/matriks_utama.csv: 36 alternatif, C1 sudah digeser +1,
C3 dan C4 rata-rata) yang dipakai peringkat utama.

Lima skenario: tanpa C1, tanpa C2, tanpa C3, tanpa C4, tanpa C5. Tiap skenario memakai cara yang
sama dengan skenario "tanpa C1" di skrip 14: bobot Entropy Weight (min-max) dihitung ulang dari
empat kriteria yang tersisa, lalu EDAS. Pembanding: peringkat dasar C1-C5.
Keluaran: output/14h_hapus_satu_kriteria/
"""
import numpy as np
import pandas as pd
from pathlib import Path

try:
    from scipy.stats import spearmanr, kendalltau
    def _spearman(a, b): return spearmanr(a, b).statistic
    def _kendall(a, b): return kendalltau(a, b).statistic
except ImportError:  # cadangan tanpa scipy
    def _spearman(a, b): return float(np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1])
    def _kendall(a, b):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = len(a); c = d = ta = tb = 0
        for i in range(n):
            for j in range(i + 1, n):
                x, y = np.sign(a[i] - a[j]), np.sign(b[i] - b[j])
                if x == 0: ta += 1
                if y == 0: tb += 1
                if x * y > 0: c += 1
                elif x * y < 0: d += 1
        n0 = n * (n - 1) / 2
        return (c - d) / np.sqrt((n0 - ta) * (n0 - tb))

ROOT = Path.cwd() / "output"
OUT = ROOT / "14h_hapus_satu_kriteria"
OUT.mkdir(parents=True, exist_ok=True)
KRITERIA = ["C1", "C2", "C3", "C4", "C5"]


def entropy_weight(M):
    m = len(M); k = 1 / np.log(m); rows = []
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
    df = M.copy(); av = M.mean()
    for c in M.columns:
        df[f"PDA_{c}"] = np.maximum(0, M[c] - av[c]) / av[c]
        df[f"NDA_{c}"] = np.maximum(0, av[c] - M[c]) / av[c]
    df["SP"] = sum(w[c] * df[f"PDA_{c}"] for c in M.columns)
    df["SN"] = sum(w[c] * df[f"NDA_{c}"] for c in M.columns)
    df["NSP"] = df["SP"] / df["SP"].max()
    df["NSN"] = 1 - df["SN"] / df["SN"].max()
    df["AS"] = (df["NSP"] + df["NSN"]) / 2
    df["peringkat"] = df["AS"].rank(ascending=False, method="min").astype(int)
    return df.sort_values("AS", ascending=False)


M = pd.read_csv(ROOT / "14_edas_pemeringkatan_final" / "matriks_utama.csv", index_col="username")[KRITERIA]
W = entropy_weight(M)
H = edas(M, W["bobot"])
dasar = H["peringkat"]
print(f"Alternatif: {len(M)} | bobot dasar: " + ", ".join(f"{c} {W.loc[c, 'bobot']:.4f}" for c in KRITERIA))
print(f"Peringkat 1 dasar: {H.index[0]} (AS {H['AS'].iloc[0]:.4f})")

rows, tabel_rank = [], {"dasar (C1-C5)": dasar}
rows.append({"skenario": "Dasar (C1-C5)", **{f"w_{c}": W.loc[c, "bobot"] for c in KRITERIA},
             "peringkat_1": H.index[0], "peringkat_2": H.index[1], "peringkat_3": H.index[2],
             "spearman": 1.0, "kendall": 1.0, "lima_besar_berubah": 0, "perubahan_peringkat_maks": 0})
for c in KRITERIA:
    sisa = [k for k in KRITERIA if k != c]
    Wc = entropy_weight(M[sisa]); Hc = edas(M[sisa], Wc["bobot"])
    idx = dasar.index
    r = Hc["peringkat"].reindex(idx)
    lima = len(set(dasar.sort_values().index[:5]) - set(r.sort_values().index[:5]))
    rows.append({"skenario": f"Tanpa {c}", **{f"w_{k}": (Wc.loc[k, "bobot"] if k in sisa else np.nan) for k in KRITERIA},
                 "peringkat_1": Hc.index[0], "peringkat_2": Hc.index[1], "peringkat_3": Hc.index[2],
                 "spearman": _spearman(dasar[idx], r), "kendall": _kendall(dasar[idx], r),
                 "lima_besar_berubah": lima, "perubahan_peringkat_maks": int((r - dasar[idx]).abs().max())})
    Wc.to_csv(OUT / f"bobot_entropy_tanpa_{c}.csv"); Hc.to_csv(OUT / f"edas_tanpa_{c}.csv")
    tabel_rank[f"tanpa {c}"] = r

hasil = pd.DataFrame(rows)
hasil.to_csv(OUT / "hapus_satu_kriteria.csv", index=False)
pd.DataFrame(tabel_rank).sort_values("dasar (C1-C5)").to_csv(OUT / "peringkat_semua_skenario.csv")
pd.set_option("display.width", 250)
print(hasil.round(4).to_string())
