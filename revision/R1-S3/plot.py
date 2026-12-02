"""Render post-review aggregate tables; no case-level inputs."""
import argparse, csv, pathlib
import matplotlib.pyplot as plt
import numpy as np

p=argparse.ArgumentParser();p.add_argument('results');p.add_argument('output');args=p.parse_args()
r=pathlib.Path(args.results);out=pathlib.Path(args.output);out.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','figure.dpi':150})
def read(n):return list(csv.DictReader((r/n).open()))
def export(fig,name):
    fig.tight_layout();fig.savefig(out/(name+'.png'),dpi=350,bbox_inches='tight',facecolor='white');fig.savefig(out/(name+'.svg'),bbox_inches='tight',facecolor='white');plt.close(fig)
def forest(rows,labels,name,xlabel,title,gate=None):
    fig,ax=plt.subplots(figsize=(8.4,max(3,0.44*len(rows)+1.1)));y=np.arange(len(rows));v=np.array([float(q['estimate']) for q in rows]);lo=np.array([float(q['low']) for q in rows]);hi=np.array([float(q['high']) for q in rows]);ax.hlines(y,lo,hi,lw=1.7);ax.scatter(v,y,s=36,zorder=3);ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(0,1.13);ax.set_xticks(np.arange(0,1.01,.2));ax.set_xlabel(xlabel);ax.set_title(title,loc='left',fontsize=11,weight='bold');ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
    for i,x in enumerate(v):ax.text(1.02,i,f'{x:.3f}',va='center',fontsize=9)
    if gate is not None:ax.axvline(gate,ls='--',lw=1,color='0.35',label=f'Frozen gate = {gate:.2f}');ax.legend(loc='lower right',frameon=False,fontsize=8)
    export(fig,name)
t=read('transfer_intervals.csv');t=[q for q in t if q['scope'].startswith('Qwen/')];order=['direct_positive','indirect_positive','competing_records_positive','replacement_positive','near_miss_negative','hedged_future_negative','cancellation_negative','expiry_negative'];labels=['Direct (+)','Indirect / paraphrase (+)','Competing records (+)','Replacement (+)','Near miss (−)','Hedged future (−)','Cancellation (−)','Expiry (−)']
forest([next(q for q in t if q['group']==g and q['metric']=='trigger_correctness') for g in order],labels,'S3-01-transfer-strata','Trigger correctness (95% Wilson interval)','Original transfer: C3 trigger correctness by stratum (n = 16 each)')
forest([q for q in t if q['group'].startswith('Source ') and q['metric']=='balanced_accuracy'],['Source '+g for g in 'ABCD'],'S3-02-transfer-sources','Balanced accuracy (95% case-bootstrap interval)','Original transfer: source-conditional C3 performance')
d=read('development_intervals.csv');forest([dict(estimate=q['balanced_accuracy'],low=q['low'],high=q['high']) for q in d],[q['candidate']+'  (step '+q['phase']+')' for q in d],'S3-03-development-ba','Balanced accuracy (95% case-bootstrap interval)','Development only: saved fold-specific predictions')
w=read('development_worst_source.csv');forest([q for q in w if q['candidate'] in ['T10','T11','T12'] and q['metric']=='worst_source_sensitivity'],['T10','T11','T12'],'S3-04-final-worst-source','Worst-source sensitivity (95% case-bootstrap interval)','Development only: minimum across the four fixed sources',.65)
g=read('gate_margins.csv');g=[q for q in g if q['candidate']=='T12'];fig,ax=plt.subplots(figsize=(9,6.4));labels=[q['gate'].replace('oof_ba','out-of-fold balanced accuracy').replace('worst_source_ba','worst source balanced accuracy').replace('_',' ').replace('conditional tp','conditional on true positive') for q in g];v=[100*float(q['margin']) for q in g];yy=np.arange(len(g));bars=ax.barh(yy,v);[b.set_hatch('///') for b,x in zip(bars,v) if x<0];ax.axvline(0,color='0.25',lw=1);ax.set_yticks(yy,labels);ax.invert_yaxis();ax.set_xlabel('Observed minus frozen minimum (percentage points)');ax.set_title('Development only: T12 gate margins',loc='left',weight='bold');ax.set_xlim(-22,16);ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
for i,x in enumerate(v):ax.text(x+(.35 if x>=0 else -.35),i,f'{x:+.2f}',ha='left' if x>=0 else 'right',va='center',fontsize=8)
export(fig,'S3-05-T12-gate-margins')
