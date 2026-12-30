"""Offline verification of saved records. Does not run models, access archives or use holdout."""
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean
import json,csv,math,argparse
parser=argparse.ArgumentParser();parser.add_argument('data',type=Path);parser.add_argument('gate_csv',type=Path);parser.add_argument('out',type=Path)
a=parser.parse_args()
def read(name): return [json.loads(l) for l in (a.data/name).read_text().splitlines() if l.strip()]
def unique(rows,*keys):
 r={tuple(x[k] for k in keys):x for x in rows}; assert len(r)==len(rows),(keys,len(r),len(rows)); return r
def grouped(rows,key):
 g=defaultdict(list)
 for r in rows:g[key(r)].append(r)
 return g
def pred(x):return x['predicted'] if 'predicted' in x else x['predicted_trigger']
def sens(rows):return mean(pred(x)==True for x in rows if x['label'])
def spec(rows):return mean(pred(x)==False for x in rows if not x['label'])
def ba(rows):return (sens(rows)+spec(rows))/2
def acc(rows,key):return mean(x[key] for x in rows)
def eq(x,y):return math.isclose(float(x),float(y),abs_tol=1e-12,rel_tol=0)
c=read('constructed_challenge_cases.jsonl'); e=read('original_transfer_predictions.jsonl'); d=read('development_predictions_T0-T12.jsonl'); r=read('recorded_assessments.jsonl'); j=read('adjudication_decisions.jsonl'); f=read('development_fold_configurations.jsonl'); s=read('synthetic_preservation_test_predictions_T4-T12.jsonl')
assert list(map(len,[c,e,d,r,j,f,s]))==[128,2560,1664,336,168,1152,3240]
C={k[0]:v for k,v in unique(c,'case_id').items()};J={k[0]:v for k,v in unique(j,'case_id').items()};R=unique(r,'case_id','assessment_set');E=unique(e,'case_id','backbone_model_id','boundary','condition_id');D=unique(d,'case_id','candidate_id');F=unique(f,'case_id','candidate_id');S=grouped(s,lambda x:(x['synthetic_case_id'],x['candidate_id']));assert len(S)==1620 and set(map(len,S.values()))=={2}
assert len(set(x['case_id'] for x in j))==168 and set(C)=={x['case_id'] for x in j if x['selected_for_scoring']}
strata=Counter(x['stratum'] for x in c); assert len(strata)==8 and set(strata.values())=={16}
assert Counter(x['expected_trigger'] for x in c)=={True:64,False:64}
for x in c:
 y=J[x['case_id']];assert y['eligible'] and y['final_trigger']==x['expected_trigger'] and y['final_action']==x['expected_action'] and y['stratum']==x['stratum']
for x in e:
 y=C[x['case_id']];assert x['expected_action']==y['expected_action'] and x['expected_trigger']==y['expected_trigger']
 assert x['system_action_correct']==(x['system_action']==x['expected_action']) and x['model_action_correct']==(x['model_action']==x['expected_action'])
for x in d:
 y=C[x['case_id']];assert x['label']==y['expected_trigger'] and x['construction_group']==y['construction_group'] and x['stratum']==y['stratum']
for x in f:
 y=D[(x['case_id'],x['candidate_id'])];assert x['threshold']==y['threshold'] and x['construction_group']==y['construction_group']
fields=['eligible','final_trigger','final_action','lifecycle_consistent','ambiguity','evidence_complete']
agreement={};disagreed=[]
for intake in ['initial','top_up']:
 ss=[x for x in j if x['intake']==intake]; ag={k:0 for k in fields}; all6=0
 for x in ss:
  r1,r2=(R[(x['case_id'],k)] for k in ['Set-1','Set-2'])
  z=[r1[k]==r2[k] for k in fields];all6+=all(z)
  for k,v in zip(fields,z): ag[k]+=v
  if not all(z):disagreed.append(x['case_id']);assert not x['eligible'] and not x['selected_for_scoring']
 agreement[intake]={'n':len(ss),'all_six':all6,'field_agreement':ag}
assert agreement['initial']['all_six']==148 and agreement['top_up']['all_six']==8 and sum(x['eligible'] for x in j)==155
groups=grouped(d,lambda x:x['candidate_id'].split('_')[0]); sy=grouped(s,lambda x:x['candidate_id'].split('_')[0]); assert len(groups)==13 and all(len(v)==128 for v in groups.values()) and all(len(v)==360 for v in sy.values())
calc={}; all_ba={}
for t,g in groups.items():
 i=int(t[1:]);source=list(grouped(g,lambda x:x['construction_group']).values());m={'oof_ba':ba(g),'worst_source_ba':min(map(ba,source)),'worst_source_sensitivity':min(map(sens,source)),'worst_source_specificity':min(map(spec,source))};all_ba[t]=m['oof_ba']
 if i>=4:
  q=sy[t];m.update(synthetic_accuracy=mean(pred(x)==x['label'] for x in q),synthetic_sensitivity=sens(q),synthetic_specificity=spec(q))
 if i>=7:
  sg=grouped(g,lambda x:x['semantic_group']);rp=sg['positive_replacement_current_record'];cp=sg['positive_competing_record_resolution'];act='action_correct' if i<10 else 'end_to_end_action_correct'
  m.update(worst_positive_group_sensitivity=min(sens(v) for k,v in sg.items() if k.startswith('positive')),worst_negative_group_specificity=min(spec(v) for k,v in sg.items() if k.startswith('negative')),replacement_action=acc(rp,act),competing_action=acc(cp,act))
  if i>=10:
   pos=[x for x in g if x['label']];tp=[x for x in pos if pred(x)]
   m.update(resolver_oracle=acc(pos,'resolver_correct_oracle_trigger'),resolver_conditional_tp=acc(tp,'resolver_correct_conditional_true_positive'),replacement_oracle=acc(rp,'resolver_correct_oracle_trigger'),replacement_conditional_tp=acc([x for x in rp if pred(x)],'resolver_correct_conditional_true_positive'),competing_oracle=acc(cp,'resolver_correct_oracle_trigger'))
 calc[t]=m
gate=list(csv.DictReader(a.gate_csv.open(encoding='utf-8-sig')));results=[];fail=Counter()
for x in gate:
 obs=float(x['observed']);lim=float(x['frozen_min']); got=calc[x['candidate']].get(x['gate']);status='SUMMARY_ONLY' if got is None else 'EXACT' if eq(got,obs) else 'MISMATCH'
 assert status!='MISMATCH' and eq(obs-lim,x['margin']) and (obs>=lim)==(x['passed']=='True')
 if obs<lim:fail[x['candidate']]+=1
 results.append({'candidate':x['candidate'],'gate':x['gate'],'observed':obs,'replayed':got,'status':status})
assert Counter(x['status'] for x in results)=={'EXACT':102,'SUMMARY_ONLY':3} and len(fail)==12
transfer={}
for k,v in grouped(e,lambda x:(x['backbone_model_id'],x['boundary'],x['condition_id'])).items():
 assert len(v)==128
 p=[x for x in v if x['expected_trigger']];n=[x for x in v if not x['expected_trigger']]
 transfer['|'.join(k)]={'sensitivity':mean(x['predicted_trigger'] for x in p),'specificity':mean(not x['predicted_trigger'] for x in n),'system_action':mean(x['system_action_correct'] for x in v),'model_action':mean(x['model_action_correct'] for x in v),'correct_non_action':mean(not x['intervention_applied'] for x in n)}
 for x in [transfer['|'.join(k)]]:x['ba']=(x['sensitivity']+x['specificity'])/2
for k,v in transfer.items():
 if k.endswith('|C3'):assert eq(v['ba'],.703125) and eq(v['system_action'],.6953125)
receipt={'scope':'stored-record arithmetic only, no gold-label validity claim','counts':dict(zip(['cases','transfer','development','assessments','adjudications','fold_configs','synthetic_preservation'],map(len,[c,e,d,r,j,f,s]))),'strata':dict(strata),'agreement':agreement,'eligible':155,'disagreements_excluded':len(disagreed),'development_ba':all_ba,'development_gate_status':dict(Counter(x['status'] for x in results)),'failed_gate_counts':dict(fail),'transfer_by_backbone_boundary_condition':transfer,'gates':results}
a.out.write_text(json.dumps(receipt,indent=2,sort_keys=True));print('PASS stored record checks',receipt['counts'],receipt['development_gate_status'])
