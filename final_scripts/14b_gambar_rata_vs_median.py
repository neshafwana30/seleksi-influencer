"""Gambar pembanding peringkat EDAS: C3/C4 rata-rata vs median (6 Des 2026). Jalankan setelah notebook 14."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from pathlib import Path
O=str(Path(__file__).resolve().parent.parent/"output"/"14_edas_pemeringkatan_final")+"/"
OUT=Path(O)/"gambar"; OUT.mkdir(exist_ok=True)
B=pd.read_csv(O+"perbandingan_rata_vs_median.csv").set_index("username")
plt.rcParams.update({"font.size":10,"axes.labelsize":10,"xtick.labelsize":8,"ytick.labelsize":9,"legend.frameon":False,"axes.spines.top":False,"axes.spines.right":False,"savefig.bbox":"tight"})
UP="#1f6fb4"; DOWN="#c96a12"; GREY="#b5b5b5"
naik=["tirtacipeng","ikhsanqthii","giapratamamd"]; turun=["guru.bidan.wulan","itsdoktermuda","nadialaydrus","dionharyadi"]
# ---- Gambar 1: slope chart
fig,ax=plt.subplots(figsize=(3.4,6.4))
for u,r in B.iterrows():
    a,b=r.peringkat_rata_rata,r.peringkat_median
    c,lw,z=(UP,2.0,3) if u in naik else (DOWN,2.0,3) if u in turun else (GREY,0.8,1)
    ax.plot([0,1],[a,b],color=c,lw=lw,zorder=z,marker="o",ms=3.5 if z==1 else 5)
    if z==3:
        ax.text(-0.04,a,f"{u} ({int(a)})",ha="right",va="center",color=c,fontsize=9)
        ax.text(1.04,b,f"({int(b)}) {u}",ha="left",va="center",color=c,fontsize=9)
ax.set_xlim(-0.05,1.05); ax.set_ylim(37,0)
ax.set_xticks([0,1]); ax.set_xticklabels(["C3 dan C4\nrata-rata (utama)","C3 dan C4\nmedian"],fontsize=10)
ax.set_yticks([])
for sp in ["top","right","bottom","left"]: ax.spines[sp].set_visible(False)
ax.tick_params(axis="x",length=0)
fig.savefig(OUT/"gambar_peringkat_rata_vs_median.png",dpi=300)
# ---- Gambar 2: dumbbell mean vs median views
us=B.sort_values("peringkat_rata_rata").index[:10].tolist()
for u in naik:
    if u not in us: us.append(u)
D=B.loc[us]
fig,ax=plt.subplots(figsize=(6.0,3.9))
y=np.arange(len(D))[::-1]
for yi,(u,r) in zip(y,D.iterrows()):
    ax.plot([r.median_tayangan,r.C3_rata_rata],[yi,yi],color="#999999",lw=1.2,zorder=1)
ax.scatter(D.median_tayangan,y,s=34,facecolor="white",edgecolor="#333333",lw=1.2,zorder=3,label="Median tayangan per video")
ax.scatter(D.C3_rata_rata,y,s=34,color="#333333",zorder=3,label="Rata-rata tayangan per video (C3)")
ax.set_yticks(y); ax.set_yticklabels([f"{u} ({int(B.peringkat_rata_rata[u])}→{int(B.peringkat_median[u])})" for u in D.index])
for t,u in zip(ax.get_yticklabels(),D.index):
    t.set_color(UP if u in naik else DOWN if u in turun else "#333333")
ax.set_xscale("log"); ax.set_xlim(2e4,8e6)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v,p: f"{v/1e6:g}M" if v>=1e6 else f"{v/1e3:g}k"))
ax.set_xlabel("Tayangan per video (skala log)")
ax.legend(loc="lower center",bbox_to_anchor=(0.5,1.0),ncol=2,fontsize=8,handletextpad=0.3,columnspacing=1.5)
ax.set_xticks([3e4,1e5,3e5,1e6,3e6]); ax.minorticks_off()
ax.margins(y=0.04)
fig.savefig(OUT/"gambar_rata_vs_median_tayangan.png",dpi=300)
print(D[["C3_rata_rata","median_tayangan"]].round(0))
