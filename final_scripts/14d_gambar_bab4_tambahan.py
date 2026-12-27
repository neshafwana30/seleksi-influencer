"""Gambar tambahan Bab 4 (6 Des 2026, revisi komentar s.d. hal. 63).
Jalankan dari final_scripts/: python 14d_gambar_bab4_tambahan.py"""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, logging
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
from matplotlib.ticker import FuncFormatter
HERE=Path(__file__).resolve().parent
OUT=HERE/"output"/"gambar_bab4"; OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family":["Arial","Liberation Sans","DejaVu Sans"],"font.size":13,"axes.labelsize":13,
 "xtick.labelsize":12,"ytick.labelsize":12,"legend.fontsize":12,"legend.frameon":False,
 "axes.spines.top":False,"axes.spines.right":False,"savefig.bbox":"tight","savefig.dpi":300})
def idn(x,dec=0):
    s=f"{x:,.{dec}f}"; return s.replace(",","X").replace(".",",").replace("X",".")
# Gambar 4.2 hasil klasifikasi konten kesehatan (6.939 video)
vals=[4449,2490]; labs=["Konten kesehatan","Bukan konten kesehatan"]; cols=["#1f6fb4","#bdbdbd"]
fig,ax=plt.subplots(figsize=(5.2,4.2))
w,_=ax.pie(vals,colors=cols,startangle=90,counterclock=False,wedgeprops=dict(width=0.45,edgecolor="white",linewidth=2))
tot=sum(vals)
ax.text(0,0.08,idn(tot),ha="center",va="center",fontsize=16,fontweight="bold"); ax.text(0,-0.16,"video",ha="center",va="center",fontsize=12)
ax.legend(w,[f"{l}: {idn(v)} ({idn(v/tot*100,1)}%)" for l,v in zip(labs,vals)],loc="upper center",bbox_to_anchor=(0.5,0.02),fontsize=12)
ax.set_aspect("equal")
fig.savefig(OUT/"gambar_4_2_hasil_klasifikasi_konten.png"); plt.close(fig)
# Gambar 4.4 distribusi label: satu grafik, 3 batang per label
lab=["Positif","Netral","Negatif"]
data=[("Anotator 1",[290,1580,130],"#a6cee3"),("Anotator 2",[186,1737,77],"#fdc086"),("Label final",[167,1784,49],"#e7547a")]
fig,ax=plt.subplots(figsize=(6.3,4.0)); wd=0.26
for k,(name,v,c) in enumerate(data):
    xs=[i+(k-1)*wd for i in range(3)]
    bars=ax.bar(xs,v,width=wd,color=c,label=name,edgecolor="none")
    for r,x in zip(bars,v): ax.text(r.get_x()+r.get_width()/2,x+20,idn(x),ha="center",va="bottom",fontsize=10.5)
ax.set_xticks(range(3)); ax.set_xticklabels(lab); ax.set_ylim(0,2000)
ax.set_ylabel("Jumlah komentar"); ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p: idn(v)))
ax.legend(loc="upper right")
fig.savefig(OUT/"gambar_4_4_distribusi_label_manual.png"); plt.close(fig)
print("ok")
