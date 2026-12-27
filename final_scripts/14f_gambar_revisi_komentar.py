"""Revisi gambar dari komentar Docs 6 Des 2026 malam.
Jalankan dari final_scripts/: python 14f_gambar_revisi_komentar.py"""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, logging
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
HERE=Path(__file__).resolve().parent
OUT=HERE/"output"/"gambar_bab4"; OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family":["Arial","Liberation Sans","DejaVu Sans"],"font.size":13,"axes.labelsize":13,
 "xtick.labelsize":12,"ytick.labelsize":12,"legend.fontsize":12,"legend.frameon":False,
 "axes.spines.top":False,"axes.spines.right":False,"savefig.bbox":"tight","savefig.dpi":300})
def idn(x,dec=0):
    s=f"{x:,.{dec}f}"; return s.replace(",","X").replace(".",",").replace("X",".")
# Gambar 4.2 hasil klasifikasi konten kesehatan: legenda di atas, rapat ke diagram
vals=[4449,2490]; labs=["Konten kesehatan","Bukan konten kesehatan"]; cols=["#1f6fb4","#bdbdbd"]
fig,ax=plt.subplots(figsize=(5.2,4.4))
w,_=ax.pie(vals,colors=cols,startangle=90,counterclock=False,wedgeprops=dict(width=0.45,edgecolor="white",linewidth=2))
tot=sum(vals)
ax.text(0,0.08,idn(tot),ha="center",va="center",fontsize=16,fontweight="bold"); ax.text(0,-0.16,"video",ha="center",va="center",fontsize=12)
ax.legend(w,[f"{l}: {idn(v)} ({idn(v/tot*100,1)}%)" for l,v in zip(labs,vals)],loc="lower center",bbox_to_anchor=(0.5,0.97),fontsize=12,ncol=1,borderaxespad=0.1)
ax.set_aspect("equal")
fig.savefig(OUT/"gambar_4_2_hasil_klasifikasi_konten.png"); plt.close(fig)
# Gambar baru: sebaran kelas pada data latih dan data uji (sebelum data sintetis)
kelas=["Netral","Positif","Negatif"]; latih=[1430,134,104]; uji=[358,33,26]
fig,ax=plt.subplots(figsize=(6.3,3.8)); x=range(3); wd=0.38
b1=ax.bar([i-wd/2 for i in x],latih,width=wd,color="#1f6fb4",label="Data latih (1.668)")
b2=ax.bar([i+wd/2 for i in x],uji,width=wd,color="#fdae61",label="Data uji (417)")
for bars in (b1,b2):
    for b in bars: ax.text(b.get_x()+b.get_width()/2,b.get_height()+20,idn(b.get_height()),ha="center",va="bottom",fontsize=12)
ax.set_xticks(list(x)); ax.set_xticklabels(kelas); ax.set_ylabel("Jumlah komentar"); ax.set_ylim(0,1650)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_: idn(v)))
ax.legend(loc="lower center",bbox_to_anchor=(0.5,1.0),ncol=2)
fig.savefig(OUT/"gambar_4_x_sebaran_kelas_data.png"); plt.close(fig)
print("ok")
