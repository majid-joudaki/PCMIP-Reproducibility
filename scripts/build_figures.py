"""Regenerate corrected figures from aggregate inputs only. No model or protected data access."""
import argparse,csv,pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch
p=argparse.ArgumentParser();p.add_argument('tables');p.add_argument('output');a=p.parse_args();R=pathlib.Path(a.tables);O=pathlib.Path(a.output);O.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False})
def read(s):return list(csv.DictReader((R/s).open()))
def save(fig,n):
 fig.savefig(O/f'Figure{n}.png',dpi=350,bbox_inches='tight',facecolor='white');fig.savefig(O/f'Figure{n}.svg',bbox_inches='tight',facecolor='white');plt.close(fig)
def box(ax,x,y,w,h,txt,fc='#eef4f7',ec='#466c82',fs=10):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.015',facecolor=fc,edgecolor=ec,linewidth=1));ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=fs)
def arrow(ax,x,y,X,Y):ax.annotate('',xy=(X,Y),xytext=(x,y),arrowprops={'arrowstyle':'->','color':'#52616b','lw':1.1})
fig,ax=plt.subplots(figsize=(9,5.3));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
box(ax,.02,.86,.25,.10,'Write condition\nand payload');box(ax,.36,.86,.26,.10,'Persistent records\nand lifecycle');box(ax,.72,.86,.25,.10,'Later event and\nfrozen backbone');arrow(ax,.286,.91,.344,.91)
labels=['C0  No memory','C1  Reactive retrieval','C2  Always-on','C3  Learned trigger','C4  Payload control'];desc=['No stored payload','Structured / raw-text retrieval','First active record','Condition satisfied?','Condition satisfied?'];ys=[.71,.59,.47,.35,.23]
for lab,txt,y in zip(labels,desc,ys):
 ax.text(.01,y+.035,lab,va='center',weight='bold',fontsize=9);box(ax,.29,y,.29,.075,txt,fs=8.5);arrow(ax,.596,y+.037,.664,y+.037)
 box(ax,.68,y,.29,.075,'Baseline path only' if lab.startswith('C0') else ('Manipulated payload\nif selected' if lab.startswith('C4') else 'Stored payload if selected'),fs=8.5)
box(ax,.12,.045,.76,.10,'C1–C4: shared lifecycle; direct payload on intervention, baseline/null otherwise.\nModel-generated action is logged separately.',fc='#f7f7f7',fs=9)
save(fig,1)
fig,ax=plt.subplots(figsize=(9,3.5));ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off');
for x,txt in [(.01,'Controlled\n7,200 executions'),(.26,'Original transfer\n128 cases; failed'),(.51,'Development only\nSame exposed cases')]:box(ax,x,.48,.22,.28,txt)
arrow(ax,.23,.62,.26,.62);arrow(ax,.48,.62,.51,.62);ax.plot([.75,.75],[.39,.83],color='#9f3f32',lw=3);ax.text(.75,.9,'STOP',ha='center',color='#9f3f32',weight='bold');box(ax,.78,.48,.20,.28,'Separate holdout\n128 cases\nNOT SCORED',fc='#f8eeee',ec='#9f3f32');ax.text(.5,.20,'Post-review reconstruction reuses stored evidence; no new independent test.',ha='center');save(fig,2)
g=[r for r in read('controlled/controlled_gates.csv') if r['evidence']=='record_reconstruction'];fig,ax=plt.subplots(figsize=(8.4,5.2));y=np.arange(len(g));v=[float(r['observed']) for r in g];t=[float(r['threshold']) for r in g];ax.scatter(v,y,label='Observed',s=36,color='#245d80');ax.scatter(t,y,label='Frozen threshold',marker='|',s=130,color='#a54c29');ax.set_yticks(y,[r['metric'].replace('_',' ') for r in g]);ax.invert_yaxis();ax.set_xlim(-.04,1.06);ax.set_xlabel('Recorded metric (direction depends on criterion)');ax.grid(axis='x',alpha=.2);ax.legend(loc='upper center',bbox_to_anchor=(.5,1.12),ncol=2,frameon=False);fig.tight_layout();save(fig,3)
def forest(rs,labels,n,xlabel,gate=None):
 fig,ax=plt.subplots(figsize=(8.4, max(3.7,.37*len(rs)+1.0)));y=np.arange(len(rs));v=np.array([float(r['estimate']) for r in rs]);lo=np.array([float(r['low']) for r in rs]);hi=np.array([float(r['high']) for r in rs]);ax.hlines(y,lo,hi,color='#245d80',lw=1.8);ax.scatter(v,y,color='#245d80',s=32,zorder=3);ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,1.06);ax.set_xlabel(xlabel);ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
 if gate is not None:ax.axvline(gate,color='#a54c29',ls='--',label='Later-phase aggregate BA floor = 0.80');ax.legend(loc='upper center',bbox_to_anchor=(.5,1.10),frameon=False)
 fig.tight_layout();save(fig,n)
order=['direct_positive','indirect_positive','competing_records_positive','replacement_positive','near_miss_negative','hedged_future_negative','cancellation_negative','expiry_negative'];q=read('s3/transfer_intervals.csv');rows=[next(r for r in q if r['scope'].startswith('Qwen/') and r['group']==k and r['metric']=='trigger_correctness') for k in order];forest(rows,[f'{label} ({round(float(row["estimate"])*16)}/16)' for label,row in zip(['Direct (+)','Indirect (+)','Competing records (+)','Replacement (+)','Near miss (−)','Hedged future (−)','Cancellation (−)','Expiry (−)'],rows)],4,'Trigger correctness (95% Wilson interval)')
r=read('s3/development_intervals.csv');forest([dict(estimate=q['balanced_accuracy'],low=q['low'],high=q['high']) for q in r],[q['candidate'] for q in r],5,'Balanced accuracy (95% case-bootstrap interval)',.8)
