"""Vẽ docs/img/concoction-0.5-vs-1.0.png (cần matplotlib). Số 0.5 từ PoB, số 1.0 lv1/lv20 từ patch notes, giữa là nội suy."""
import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
oldm=[0.7,0.77,0.84,0.92,0.99,1.05,1.12,1.18,1.23,1.28,1.34,1.39,1.44,1.5,1.55,1.61,1.67,1.73,1.79,1.85]
oldd=[(14,21),(23,35),(36,54),(50,74),(64,96),(79,119),(95,143),(112,169),(130,195),(149,224),(169,253),(189,284),(210,316),(233,349),(256,383),(280,419),(304,457),(330,495),(357,535),(384,576)]
L=list(range(1,21))
oavg=[(a+b)/2 for a,b in oldd]
navg=[x*1.2 for x in oavg]; navg[0]=21.0; navg[-1]=576.0
newm=[1.0+(m-0.7)/(1.85-0.7)*3.08 for m in oldm]
G=100
oadd=[m*G for m in oldm]; nadd=[m*G for m in newm]
json.dump({"L":L,"oavg":oavg,"navg":[round(x) for x in navg],"oldm":oldm,"newm":[round(x,2) for x in newm]},open('/tmp/concoction-data.json','w'))
NEW="#f47230"; OLD="#8a8a8a"; TXT="#191919"; SUB="#666666"; GRID="#e6e6e6"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.edgecolor":GRID,"axes.labelcolor":SUB,"xtick.color":SUB,"ytick.color":SUB})
fig,axs=plt.subplots(1,2,figsize=(12,5.2))
def panel(ax,o,n,title,yl,fmt):
    ax.plot(L,o,color=OLD,lw=2,ls=(0,(4,3)),marker="o",ms=4,label="0.5 (bản cũ)")
    ax.plot(L,n,color=NEW,lw=2.4,marker="o",ms=4,label="1.0 (bản mới)")
    ax.set_title(title,loc="left",color=TXT,fontsize=13,fontweight="bold",pad=10)
    ax.set_xlabel("Level gem"); ax.set_ylabel(yl)
    ax.set_xticks([1,5,10,15,20]); ax.grid(axis="y",color=GRID,lw=1); ax.set_axisbelow(True)
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.set_xlim(0.5,22.8); ax.set_ylim(0,None)
    ax.annotate(fmt(n[-1])+" (1.0)",(20,n[-1]),xytext=(6,0),textcoords="offset points",va="center",color=TXT,fontsize=10)
    ax.annotate(fmt(o[-1])+" (0.5)",(20,o[-1]),xytext=(6,0),textcoords="offset points",va="center",color=SUB,fontsize=10)
    ax.legend(frameon=False,loc="upper left",labelcolor=TXT)
panel(axs[0],oavg,navg,"Sát thương Fire gốc của gem (trung bình)","Sát thương mỗi lần ném",lambda v:f"{v:.0f}")
panel(axs[1],oadd,nadd,"Đồ cộng 100 \"Adds # to Attacks\" thành bao nhiêu","Sát thương cộng thêm thực nhận",lambda v:f"{v:.0f}")
fig.suptitle("Explosive Concoction: bản 0.5 so với 1.0 theo level gem",x=0.06,ha="left",fontsize=15,fontweight="bold",color=TXT)
fig.text(0.06,0.005,"Nguồn: dữ liệu Path of Building (0.5) + patch notes 1.0. Số 1.0 ở lv1 và lv20 lấy từ patch notes; các level giữa là nội suy theo đường của bản 0.5.",fontsize=9,color=SUB)
fig.tight_layout(rect=(0,0.03,1,0.95))
fig.savefig("docs/img/concoction-0.5-vs-1.0.png",dpi=200,facecolor="white")
for i in (0,9,19): print(L[i],round(oavg[i]),round(navg[i]),oldm[i],round(newm[i],2))
