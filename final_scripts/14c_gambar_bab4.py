"""Gambar Bab 4 (6 Des 2026). Font Arial (fallback Liberation Sans). Jalankan dari final_scripts/: python gambar_bab4.py"""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, logging
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
from matplotlib.ticker import FuncFormatter
HERE=Path(__file__).resolve().parent
O=HERE/"output"/"14_edas_pemeringkatan_final"
if not O.exists(): O=Path("/home/claude/run/seleksi-influencer/final_scripts/output/14_edas_pemeringkatan_final")
OUT=HERE/"output"/"gambar_bab4"; OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family":["Arial","Liberation Sans","DejaVu Sans"],"font.size":13,"axes.labelsize":13,
 "axes.titlesize":13,"xtick.labelsize":12,"ytick.labelsize":12,"legend.fontsize":12,"legend.frameon":False,
 "axes.spines.top":False,"axes.spines.right":False,"savefig.bbox":"tight","savefig.dpi":300,"axes.titlelocation":"center"})
def idn(x,dec=0):
    s=f"{x:,.{dec}f}"; return s.replace(",","X").replace(".",",").replace("X",".")
POS,NET,NEG="#1f6fb4","#6f6f6f","#d1601b"; POSs,NETs,NEGs="#b3cde9","#d4d4d4","#f4c6a8"
def cm(mat,rows,cols,fn,xl="Prediksi",yl="Label aktual",size=(5.6,4.6)):
    mat=np.array(mat); fig,ax=plt.subplots(figsize=size)
    im=ax.imshow(mat,cmap="Blues",vmin=0,vmax=mat.max())
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v=mat[i,j]; ax.text(j,i,idn(v),ha="center",va="center",fontsize=15,color="white" if v>mat.max()*0.55 else "#1a1a1a")
    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols); ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows)
    ax.set_xlabel(xl); ax.set_ylabel(yl); ax.xaxis.set_label_position("top"); ax.xaxis.tick_top()
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
    cb=fig.colorbar(im,ax=ax,fraction=0.046,pad=0.04); cb.ax.tick_params(labelsize=11); cb.outline.set_visible(False)
    cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p: idn(v)))
    fig.savefig(OUT/fn); plt.close(fig)
# 1 confusion matrix klasifikasi konten
cm([[325,41],[65,188]],["Kesehatan","Bukan\nkesehatan"],["Kesehatan","Bukan\nkesehatan"],"gambar_4_1_cm_konten_kesehatan.png")
# 2 sebaran bulan
bln=["Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu"]; n=[109,100,82,94,92,88,78,66]
fig,ax=plt.subplots(figsize=(6.4,3.8)); bars=ax.bar(bln,n,color=POS,width=0.65)
for r,v in zip(bars,n): ax.text(r.get_x()+r.get_width()/2,v+2,str(v),ha="center",va="bottom",fontsize=12)
ax.set_ylabel("Jumlah video"); ax.set_xlabel("Bulan unggah (2026)"); ax.set_ylim(0,125)
fig.savefig(OUT/"gambar_4_2_sebaran_bulan_unggah.png"); plt.close(fig)
# 3 distribusi label 3 panel
lab=["Positif","Netral","Negatif"]; data={"Anotator 1":[290,1580,130],"Anotator 2":[186,1737,77],"Label final":[167,1784,49]}
fig,axs=plt.subplots(1,3,figsize=(6.3,3.6),sharey=True)
for ax,(k,v) in zip(axs,data.items()):
    cols=[POS,NET,NEG] if k=="Label final" else [POSs,NETs,NEGs]
    bars=ax.bar(lab,v,color=cols,width=0.65,edgecolor=["#1f6fb4","#6f6f6f","#d1601b"] if k!="Label final" else "none",linewidth=0.8)
    for r,x in zip(bars,v): ax.text(r.get_x()+r.get_width()/2,x+25,idn(x),ha="center",va="bottom",fontsize=11)
    ax.tick_params(axis="x",labelsize=11)
    ax.set_title(k,fontweight="bold" if k=="Label final" else "normal"); ax.set_ylim(0,2000)
axs[0].set_ylabel("Jumlah komentar"); axs[0].yaxis.set_major_formatter(FuncFormatter(lambda v,p: idn(v)))
fig.tight_layout(w_pad=0.8); fig.savefig(OUT/"gambar_4_3_distribusi_label_manual.png"); plt.close(fig)
# 4 anotator 1 vs 2
cm([[29,101,0],[41,1497,42],[7,139,144]],["Negatif","Netral","Positif"],["Negatif","Netral","Positif"],"gambar_4_4_cm_anotator.png",xl="Anotator 2",yl="Anotator 1")
# 5 data uji
cm([[12,14,0],[23,318,17],[0,8,25]],["Negatif","Netral","Positif"],["Negatif","Netral","Positif"],"gambar_4_5_cm_data_uji.png")
# 6 pie
fig,axs=plt.subplots(1,2,figsize=(6.3,3.9))
def pie(ax,vals,labels,cols,title):
    w,_=ax.pie(vals,colors=cols,startangle=90,counterclock=False,wedgeprops=dict(width=0.45,edgecolor="white",linewidth=2))
    tot=sum(vals)
    ax.legend(w,[f"{l}: {idn(v)} ({idn(v/tot*100,1)}%)" for l,v in zip(labels,vals)],loc="upper center",bbox_to_anchor=(0.5,0.02),fontsize=11)
    ax.set_title(title); ax.text(0,0,idn(tot),ha="center",va="center",fontsize=14,fontweight="bold")
pie(axs[0],[2568,20606,1415],["Positif","Netral","Negatif"],[POS,NETs,NEG],"Skema tiga kelas")
pie(axs[1],[23387,1202],["Nonnegatif","Negatif"],[POSs,NEG],"Skema biner")
fig.savefig(OUT/"gambar_4_6_distribusi_prediksi.png"); plt.close(fig)
# 7 slope, 8 dumbbell
B=pd.read_csv(O/"perbandingan_rata_vs_median.csv").set_index("username")
UP,DOWN,GREY="#1f6fb4","#c96a12","#b5b5b5"
naik=["tirtacipeng","ikhsanqthii","giapratamamd"]; turun=["guru.bidan.wulan","itsdoktermuda","nadialaydrus","dionharyadi"]
fig,ax=plt.subplots(figsize=(3.0,7.0))
for u,r in B.iterrows():
    a,b=r.peringkat_rata_rata,r.peringkat_median
    c,lw,z=(UP,2.4,3) if u in naik else (DOWN,2.4,3) if u in turun else (GREY,1.0,1)
    ax.plot([0,1],[a,b],color=c,lw=lw,zorder=z,marker="o",ms=4 if z==1 else 6)
    if z==3:
        ax.text(-0.05,a,f"{u} ({int(a)})",ha="right",va="center",color=c,fontsize=11)
        ax.text(1.05,b,f"({int(b)}) {u}",ha="left",va="center",color=c,fontsize=11)
ax.set_xlim(-0.05,1.05); ax.set_ylim(37,0); ax.set_yticks([])
for sp in ["top","right","bottom","left"]: ax.spines[sp].set_visible(False)
ax.set_xticks([0,1]); ax.set_xticklabels(["C3 dan C4\nrata-rata","C3 dan C4\nmedian"]); ax.tick_params(axis="x",length=0)
fig.savefig(OUT/"gambar_4_7_peringkat_rata_vs_median.png"); plt.close(fig)
us=B.sort_values("peringkat_rata_rata").index[:10].tolist(); D=B.loc[us]
fig,ax=plt.subplots(figsize=(4.6,4.6)); y=np.arange(len(D))[::-1]
for yi,(u,r) in zip(y,D.iterrows()): ax.plot([r.median_tayangan,r.C3_rata_rata],[yi,yi],color="#999999",lw=1.5,zorder=1)
ax.scatter(D.median_tayangan,y,s=55,facecolor="white",edgecolor="#333333",lw=1.5,zorder=3,label="Median tayangan per video")
ax.scatter(D.C3_rata_rata,y,s=55,color="#333333",zorder=3,label="Rata-rata tayangan per video (C3)")
ax.set_yticks(y); ax.set_yticklabels([f"{u} ({int(B.peringkat_rata_rata[u])}→{int(B.peringkat_median[u])})" for u in D.index])
for t,u in zip(ax.get_yticklabels(),D.index): t.set_color(UP if u in naik else DOWN if u in turun else "#333333")
ax.set_xscale("log"); ax.set_xlim(2e4,8e6); ax.set_xticks([3e4,1e5,3e5,1e6,3e6]); ax.minorticks_off()
ax.xaxis.set_major_formatter(FuncFormatter(lambda v,p: f"{idn(v/1e6,0)} jt" if v>=1e6 else f"{idn(v/1e3,0)} rb"))
ax.set_xlabel("Tayangan per video (skala log)")
ax.legend(loc="lower center",bbox_to_anchor=(0.5,1.0),ncol=1,handletextpad=0.3,fontsize=11)
fig.savefig(OUT/"gambar_4_8_rata_vs_median_tayangan.png"); plt.close(fig)
print("selesai:",sorted(p.name for p in OUT.glob("*.png")))
