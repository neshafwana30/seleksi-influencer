from pathlib import Path
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
root=Path(sys.argv[1]); out=Path(sys.argv[2])
df=pd.read_csv(root/"seleksi-influencer/final_scripts/output/12b_prediksi_data_uji/prediksi_test_binary.csv")
rows=["non-negatif","negatif"]
mat=np.array([[((df.label_asli==r)&(df.prediksi==c)).sum() for c in rows] for r in rows])
print(df.label_asli.unique(), df.prediksi.unique(), mat, mat.sum())
plt.rcParams.update({"font.family":["Arial","Liberation Sans","DejaVu Sans"],"font.size":13,"savefig.bbox":"tight","savefig.dpi":300})
def idn(x): return f"{x:,.0f}".replace(",",".")
lab=["Nonnegatif","Negatif"]
fig,ax=plt.subplots(figsize=(5.6,4.6))
im=ax.imshow(mat,cmap="Blues",vmin=0,vmax=mat.max())
for i in range(2):
    for j in range(2):
        v=mat[i,j]; ax.text(j,i,idn(v),ha="center",va="center",fontsize=15,color="white" if v>mat.max()*0.55 else "#1a1a1a")
ax.set_xticks(range(2)); ax.set_xticklabels(lab); ax.set_yticks(range(2)); ax.set_yticklabels(lab)
ax.set_xlabel("Prediksi"); ax.set_ylabel("Label aktual"); ax.xaxis.set_label_position("top"); ax.xaxis.tick_top()
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0)
cb=fig.colorbar(im,ax=ax,fraction=0.046,pad=0.04); cb.ax.tick_params(labelsize=11); cb.outline.set_visible(False)
cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p: idn(v)))
assert not out.exists()
fig.savefig(out)
