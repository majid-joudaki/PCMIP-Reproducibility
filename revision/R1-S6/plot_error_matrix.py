"""Render aggregate historical T12 trigger-error counts. No inference."""
import argparse,csv,pathlib
import matplotlib.pyplot as plt
import numpy as np
p=argparse.ArgumentParser();p.add_argument('table',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
with a.table.open() as f:rows=list(csv.DictReader(f))
keys=['expiry_negative','hedged_future_negative','near_miss_negative','cancellation_negative','competing_records_positive','direct_positive','indirect_positive','replacement_positive']
labels=['Expiry (−)','Hedged future (−)','Near miss (−)','Cancellation (−)','Competing records (+)','Direct (+)','Indirect / paraphrase (+)','Replacement (+)']
m=np.array([[int(r[k]) for k in keys] for r in rows]);assert m.shape==(4,8) and m.sum()==20
fig,ax=plt.subplots(figsize=(10.5,4.0),layout='constrained');im=ax.imshow(m,cmap='Blues',vmin=0,vmax=3,aspect='auto');ax.set_yticks(range(4),['Source '+r['source'] for r in rows]);ax.set_xticks(range(8),labels,rotation=35,ha='right');ax.set_xlabel('Semantic group');ax.set_ylabel('Held-out source');ax.set_title('T12 development-only trigger errors by source and semantic group',loc='left',fontsize=11,fontweight='bold')
for i in range(4):
    for j in range(8):
        rgba=im.cmap(im.norm(m[i,j]));lum=.2126*rgba[0]+.7152*rgba[1]+.0722*rgba[2];ax.text(j,i,str(m[i,j]),ha='center',va='center',color='white' if lum<.48 else 'black',fontweight='bold',fontsize=12)
fig.colorbar(im,ax=ax,ticks=[0,1,2,3],label='Error count');fig.savefig(a.output/'S6-Figure7-T12-errors.png',dpi=350,facecolor='white');fig.savefig(a.output/'S6-Figure7-T12-errors.svg',facecolor='white');plt.close(fig)
