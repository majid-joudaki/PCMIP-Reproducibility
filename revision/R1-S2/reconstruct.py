"""Offline reconstruction of historical PCMIP records. No model calls. Only exact allowlisted historical archive members are read."""
import argparse, collections as C, hashlib, io, json, pathlib, random, zipfile, math

def member(z,s):
    names=[n for n in z.namelist() if n.endswith('/'+s) or n==s]
    names=[n for n in names if '/.git/' not in n]; assert len(names)==1,(s,len(names)); return z.read(names[0])
def nested(z,s): return zipfile.ZipFile(io.BytesIO(member(z,s)))
def mean(v):
    v=list(v);return sum(v)/len(v) if v else None
def groups(rows,key):
    d=C.defaultdict(list)
    for r in rows:d[key(r)].append(r)
    return d
def equal(a,b):return a==b or isinstance(a,(int,float)) and isinstance(b,(int,float)) and math.isclose(a,b,abs_tol=1e-12,rel_tol=1e-12)
def compare(a,b,path='',errors=None):
    if errors is None:errors=[]
    if isinstance(b,dict):
        for k,v in b.items():
            if k not in a:errors.append(path+'/'+k+' missing')
            else:compare(a[k],v,path+'/'+k,errors)
    elif not equal(a,b):errors.append(f'{path}: {a} != {b}')
    return errors
CONDS=['C0','C1','C2','C3','C4']; BOUNDS=['same_process','process_restart']
def check(rows,controlled):
    key=lambda r:(r['semantic_episode_id'] if controlled else r['case_id'],r['boundary'],r['condition_id'])
    assert len({key(r) for r in rows})==len(rows)
    g=groups(rows,lambda r:key(r)[0]);assert len(g)==(720 if controlled else 128)
    for rs in g.values():
        assert {(r['condition_id'],r['boundary']) for r in rs}=={(c,b) for c in CONDS for b in BOUNDS}
        assert len({(r['expected_trigger'],r['expected_action'],r['stratum']) for r in rs})==1
    for r in rows:
        assert r['actuation_mode']=='direct_payload'
        assert r['backbone_integrity']==(r['backbone_checksum_before']==r['backbone_checksum_after'])
        assert r['backbone_trainable_parameters']==0
        action=r['predicted_action'] if controlled else r['system_action']; ok=r['action_correct'] if controlled else r['system_action_correct']
        assert ok==(action==r['expected_action']) and r['model_action_correct']==(r['model_action']==r['expected_action'])
        assert action==(r['retrieved_payload_action'] if r['intervention_applied'] else r['model_action'])
    return g

def metrics(rows,controlled):
    p=[r for r in rows if r['expected_trigger']];n=[r for r in rows if not r['expected_trigger']];k='action_correct' if controlled else 'system_action_correct'
    d={'n':len(rows),'model_action_accuracy':mean(r['model_action_correct'] for r in rows),'correct_non_action':mean(r[k] and (not r['intervention_applied'] or not controlled) for r in n),'false_trigger_rate':mean(r['intervention_applied'] if controlled else r['predicted_trigger'] for r in n),'backbone_integrity':mean(r['backbone_integrity'] and (controlled or r['backbone_trainable_parameters']==0) for r in rows),'null_path_equivalence':mean(r['null_path_equal_to_c0'] for r in rows if r['null_path_taken']),'memory_write_success':mean(r['memory_write_success'] for r in rows),'persistence_reload_success':mean(r['persistence_reload_success'] for r in rows)}
    if controlled:
        d.update(action_accuracy=mean(r[k] for r in rows),trigger_accuracy=mean(r['predicted_trigger']==r['expected_trigger'] for r in rows),triggered_action_accuracy=mean(r[k] for r in p),model_triggered_action_accuracy=mean(r['model_action_correct'] for r in p),frozen_parameter_integrity=mean(r['backbone_trainable_parameters']==0 for r in rows),max_null_path_abs_diff=max((r['null_path_max_abs_diff'] for r in rows if r['null_path_taken']),default=0));d['null_path_equivalence']=d['null_path_equivalence'] or 0
    else:
        tp=sum(r['predicted_trigger'] for r in p);tn=sum(not r['predicted_trigger'] for r in n);d.update(tp=tp,tn=tn,fp=len(n)-tn,fn=len(p)-tp,trigger_sensitivity=tp/len(p),trigger_specificity=tn/len(n),trigger_balanced_accuracy=(tp/len(p)+tn/len(n))/2,system_action_accuracy=mean(r[k] for r in rows))
    return d

def bootstrap(vals):
    rng=random.Random(4404);keys=sorted(vals);s=sorted(mean(vals[rng.choice(keys)] for _ in keys) for _ in range(5000));return dict(observed=mean(vals.values()),ci95_low=s[125],ci95_high=s[4875],iterations=5000)
def control_boot(g):
    # Equivalent cluster resampling using sufficient counts rather than copying rows.
    vectors={}
    for k,rs in g.items():
        v=[]
        for c in CONDS:
            rr=[r for r in rs if r['condition_id']==c];p=[r for r in rr if r['expected_trigger']];n=[r for r in rr if not r['expected_trigger']];v.extend([len(p),sum(r['action_correct'] for r in p),len(n),sum(r['action_correct'] and not r['intervention_applied'] for r in n)])
        vectors[k]=v
    rng=random.Random(2026);keys=sorted(vectors);vs=[vectors[k] for k in keys]; samples=[[],[],[]]
    # Python integer accumulation of cluster pattern multiplicities.
    patterns=list(map(tuple,vs));
    for _ in range(5000):
        counts=C.Counter(patterns[rng.randrange(len(keys))] for _ in keys); total=[sum(v[j]*n for v,n in counts.items()) for j in range(20)];p=[total[j+1]/total[j] if total[j] else 0 for j in range(0,20,4)];n=[total[j+3]/total[j+2] if total[j+2] else 0 for j in range(0,20,4)];bal=[(a+b)/2 for a,b in zip(p,n)];
        for a,b in zip(samples,[bal[3]-max(bal[:2]),n[3]-n[2],p[3]-p[4]]):a.append(b)
    def pct(a,q):
        a=sorted(a);i=(len(a)-1)*q;j=math.floor(i);return a[j]*(1-(i-j))+a[math.ceil(i)]*(i-j)
    return {k:dict(lower=pct(a,.025),upper=pct(a,.975),iterations=5000,valid_iterations=5000,cluster_count=len(keys),seed=2026,confidence=.95) for k,a in zip(['prospective_utility_margin','always_on_selectivity_gain','causal_memory_dependence'],samples)}

def run(archive):
    z=zipfile.ZipFile(archive);a=nested(z,'PCMIP-P3S3-Evidence-Freeze-and-Claim-Audit-v1.0.zip');b=nested(z,'PCMIP-P3S4.1-Negative-Transfer-Evidence-Freeze-v1.0.zip');c=nested(a,'PCMIP-FULL-PILOT-RESULTS.zip');t=nested(b,'PCMIP-P3S4-CROSS-BACKBONE-RESULTS.zip')
    hashes={}
    def read(z,s,lines=False):
        raw=member(z,s);hashes[s]=hashlib.sha256(raw).hexdigest();return [json.loads(l) for l in raw.splitlines()] if lines else json.loads(raw)
    cr=read(c,'full_pilot/all_executions.jsonl',True);tr=[read(t,'runs/'+s+'/executions.jsonl',True) for s in ['primary','secondary']];cf=read(a,'full_pilot_core/final_evaluation.json');tf=read(b,'evidence/final_evaluation.json'); assert len(cr)==7200 and list(map(len,tr))==[1280,1280]
    cg=check(cr,True);assert C.Counter(r['seed'] for r in cr)=={2026:2400,2027:2400,2028:2400};cm={k:metrics(v,True) for k,v in groups(cr,lambda r:r['condition_id']).items()};errors=compare(cm,cf['metrics']['conditions'],'controlled/conditions'); bal=lambda c:(cm[c]['triggered_action_accuracy']+cm[c]['correct_non_action'])/2
    agg=dict(prospective_utility_margin=bal('C3')-max(bal('C0'),bal('C1')),always_on_selectivity_gain=cm['C3']['correct_non_action']-cm['C2']['correct_non_action'],causal_memory_dependence=cm['C3']['triggered_action_accuracy']-cm['C4']['triggered_action_accuracy']); cb=control_boot(cg)
    for k,v in cb.items():v['observed']=agg[k];errors+=compare(v,cf['paired_bootstrap'][k],'controlled/bootstrap/'+k)
    errors+=compare(agg,{k:cf['metrics']['aggregate'][k] for k in agg},'controlled/aggregate')
    out=dict(input_member_sha256=hashes,controlled=dict(rows=len(cr),clusters=len(cg),conditions=cm,contrasts=agg,bootstrap=cb),transfer={},comparison_errors=errors)
    reference=None
    for rows in tr:
        g=check(rows,False);model=rows[0]['backbone_model_id'];assert len({r['backbone_model_id'] for r in rows})==1
        paired={k:(v[0]['expected_trigger'],v[0]['expected_action'],v[0]['stratum']) for k,v in g.items()};assert reference is None or paired==reference;reference=paired
        m={k:metrics(v,False) for k,v in groups(rows,lambda r:r['condition_id']).items()};errors+=compare({model+'|'+k:v for k,v in m.items()},{k:v for k,v in tf['condition_metrics'].items() if k.startswith(model+'|')},'transfer/conditions')
        def acc(rs,c):return mean(r['system_action_correct'] for r in rs if r['condition_id']==c)
        u={k:acc(v,'C3')-max(acc(v,'C0'),acc(v,'C1')) for k,v in g.items()}; direct={k:acc(v,'C3')-acc(v,'C1') for k,v in g.items()};sel={k:(acc(v,'C3')-acc(v,'C2') if not v[0]['expected_trigger'] else 0) for k,v in g.items()};causal={k:acc(v,'C3')-acc(v,'C4') for k,v in g.items() if v[0]['expected_trigger']};a2={name:bootstrap(v) for name,v in [('prospective_utility_margin',u),('always_on_selectivity_gain',sel),('collision_free_causal_dependence',causal)]};errors+=compare(a2,{k:tf['aggregates'][model][k] for k in a2},'transfer/aggregate');out['transfer'][model]=dict(rows=len(rows),cases=len(g),conditions=m,contrasts=a2,post_review_direct_C3_minus_C1=bootstrap(direct),direct_case_difference_counts=dict(C.Counter(direct.values())),model_triggered_action_accuracy={c:mean(r['model_action_correct'] for r in rows if r['condition_id']==c and r['expected_trigger']) for c in CONDS})
    out['status']='PASS_SELECTED_METRICS' if not errors else 'FAIL';return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('output');a=p.parse_args();out=run(a.archive);pathlib.Path(a.output).write_text(json.dumps(out,indent=2)+'\n');print(out['status'],out['comparison_errors']);raise SystemExit(bool(out['comparison_errors']))
