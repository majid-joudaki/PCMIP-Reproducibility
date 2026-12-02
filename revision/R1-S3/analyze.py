"""Post-review descriptive analysis of stored PCMIP predictions; no inference/holdout reads."""
import argparse, collections, csv, hashlib, io, json, math, pathlib, zipfile
import numpy as np

ARCHIVES=[('5','PCMIP-P3S5-DEVELOPMENT-TRIGGER-LOCK-RESULTS.zip','PCMIP-P3S5-Development-No-Candidate-Audit-v1.0.zip'),('6.1','ORIGINAL-PCMIP-P3S6.1-NESTED-OOF-REMEDIATION-RESULTS.zip','PCMIP-P3S6.1-Nested-OOF-Independent-Audit-v1.0.zip'),('7','ORIGINAL-PCMIP-P3S7-AUTHOR-ROBUST-PREDICATE-TRIGGER-RESULTS.zip','PCMIP-P3S7-Independent-Audit-v1.0.zip'),('8','ORIGINAL-PCMIP-P3S8-AUTHOR-INVARIANT-FACTORIZED-RESULTS.zip','PCMIP-P3S8-Independent-Audit-v1.0.zip')]
SEED=20261130; B=20000

def run(path,out):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True); hashes={}
    def read(z,s):
        assert 'holdout' not in s.lower(); ns=[n for n in z.namelist() if '/.git/' not in n and (n==s or n.endswith('/'+s))];assert len(ns)==1,(s,ns)
        raw=z.read(ns[0]);hashes[s]=hashlib.sha256(raw).hexdigest();return raw
    def nested(z,s):return zipfile.ZipFile(io.BytesIO(read(z,s)))
    def rows(z,s):return [json.loads(x) for x in read(z,s).splitlines()]
    def table(z,s):return list(csv.DictReader(io.StringIO(read(z,s).decode('utf-8-sig'))))
    def save(name,data):
        assert data
        with (out/name).open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    z=zipfile.ZipFile(path);cases=rows(z,'data/p3_s4/frozen/challenge_set.jsonl');ids=sorted(r['case_id'] for r in cases);assert len(set(ids))==128
    case={r['case_id']:r for r in cases}; y=np.array([case[i]['expected_trigger'] for i in ids],bool);s=np.array([case[i]['stratum'] for i in ids]);a=np.array([case[i]['provenance']['author_code'] for i in ids]);assert y.sum()==64 and set(collections.Counter(s).values())=={16} and len(set(a))==4
    rng=np.random.default_rng(SEED)
    def draw(mask,group=True):
        cells=[np.flatnonzero(mask&(a==g)&(y==l)) for g in sorted(set(a)) for l in [False,True]] if group else [np.flatnonzero(mask)]
        return np.concatenate([rng.choice(c,(B,len(c)),replace=True) for c in cells if len(c)],axis=1)
    allmask=np.ones(len(ids),bool);idx=draw(allmask);src_idx={g:draw(a==g) for g in sorted(set(a))};str_idx={g:draw(s==g,False) for g in sorted(set(s))}
    def interval(x):return np.quantile(x,[.025,.975]).tolist()
    def wilson(k,n):
        p=k/n;zz=1.959963984540054;d=1+zz*zz/n;c=(p+zz*zz/(2*n))/d;h=zz*math.sqrt(p*(1-p)/n+zz*zz/(4*n*n))/d;return max(0,c-h),min(1,c+h)
    def row(scope,group,metric,val,mask,ix):
        v=val[mask];lo,hi=interval(val[ix].mean(1));method='case bootstrap'
        if np.all((v==0)|(v==1)):
            lo,hi=wilson(v.sum(),len(v));method='Wilson (conditional case independence)'
        return dict(scope=scope,group=group,metric=metric,n_cases=len(v),estimate=v.mean(),low=lo,high=hi,method=method)
    def ba(v,ix):
        yy=y[ix];return ((v[ix]*yy).sum(1)/yy.sum(1)+(v[ix]*~yy).sum(1)/(~yy).sum(1))/2
    def ba_point(v,m):return (v[m&y].mean()+v[m&~y].mean())/2
    def ba_row(scope,group,v,m,ix):
        lo,hi=interval(ba(v,ix));return dict(scope=scope,group=group,metric='balanced_accuracy',n_cases=int(m.sum()),estimate=ba_point(v,m),low=lo,high=hi,method='source-label stratified case bootstrap')
    f=nested(z,'PCMIP-P3S4.1-Negative-Transfer-Evidence-Freeze-v1.0.zip');t=nested(f,'PCMIP-P3S4-CROSS-BACKBONE-RESULTS.zip');raw=[rows(t,'runs/'+g+'/executions.jsonl') for g in ['primary','secondary']];transfer=[];system=[];contr=[]
    def mat(rr,c,k):
        d={(r['case_id'],r['boundary']):r for r in rr if r['condition_id']==c};assert len(d)==256
        return np.array([[d[i,b][k] for b in ['same_process','process_restart']] for i in ids],float)
    for rr in raw:
        assert len(rr)==1280 and len({(r['case_id'],r['boundary'],r['condition_id']) for r in rr})==1280
        assert all(r['expected_trigger']==case[r['case_id']]['expected_trigger'] and r['stratum']==case[r['case_id']]['stratum'] for r in rr)
        model=rr[0]['backbone_model_id'];assert len({r['backbone_model_id'] for r in rr})==1
        ac={c:mat(rr,c,'system_action_correct').mean(1) for c in ['C0','C1','C2','C3','C4']};pred=mat(rr,'C3','predicted_trigger');p=pred.mean(1);correct=np.where(y,p,1-p);system.append((ac,p));v=ac['C3'];m=mat(rr,'C3','model_action_correct').mean(1)
        for c,cv in ac.items():transfer.append(row(model,c,'system_action_accuracy',cv,allmask,idx))
        transfer.append(ba_row(model,'C3',correct,allmask,idx))
        for name,val,mask in [('sensitivity',p,y),('specificity',1-p,~y),('false_trigger_rate',p,~y),('positive_action_accuracy',v,y),('correct_non_action',v,~y),('model_action_accuracy',m,allmask),('model_positive_action_accuracy',m,y)]:transfer.append(row(model,'C3',name,val,mask,draw(mask)))
        for g in sorted(set(s)):
            mask=s==g
            for k,val in [('trigger_correctness',correct),('system_action_accuracy',v),('model_action_accuracy',m)]:transfer.append(row(model,g,k,val,mask,str_idx[g]))
        for g in sorted(set(a)):
            mask=a==g;ix=src_idx[g];transfer.append(ba_row(model,'Source '+g,correct,mask,ix))
            for k,val,sub in [('sensitivity',p,mask&y),('specificity',1-p,mask&~y),('system_action_accuracy',v,mask)]:transfer.append(row(model,'Source '+g,k,val,sub,draw(sub)))
        for name,val in [('direct_C3_minus_C1',v-ac['C1']),('casewise_utility',v-np.maximum(ac['C0'],ac['C1'])),('restart_minus_same_C3',mat(rr,'C3','system_action_correct')[:,1]-mat(rr,'C3','system_action_correct')[:,0])]:
            lo,hi=interval(val[idx].mean(1));contr.append(dict(model=model,metric=name,estimate=val.mean(),low=lo,high=hi,n_cases=128))
    assert all(np.array_equal(system[0][0][c],system[1][0][c]) for c in system[0][0]) and np.array_equal(system[0][1],system[1][1]);save('transfer_intervals.csv',transfer);save('paired_contrasts.csv',contr)
    # All predictions matched on the same exposed cases; no refits, no global-diagnostic substitutions.
    dev=[];gates=[];scores={};robust={};rank=[];worst=[];source=[];semantic=[];leave=[];synth=[];synth_draw=None;rob_points={};rob_summary=[]
    for phase,archive,audit in ARCHIVES:
        zz=nested(z,archive);aa=nested(z,audit);summ=table(aa,'candidate_summary.csv' if phase=='5' else 'candidate_gate_audit.csv')
        for r in summ:
            cid=r['candidate_id'];short=cid.split('_')[0];rr=rows(zz,cid+('.oof.jsonl' if phase=='5' else '.naturalistic_oof.jsonl'));d={x['case_id']:x for x in rr};assert len(rr)==len(d)==128 and set(d)==set(ids)
            assert all(d[i]['label']==bool(y[j]) and d[i]['author_code']==a[j] and d[i]['stratum']==s[j] for j,i in enumerate(ids))
            p=np.array([d[i]['predicted_trigger' if phase=='8' else 'predicted'] for i in ids],bool);v=(p==y).astype(float);score=ba_point(v,allmask);ref=float(r[{'5':'final_oof_balanced_accuracy','6.1':'nested_oof_balanced_accuracy','7':'oof_ba','8':'oof_balanced_accuracy'}[phase]]);
            if phase=='5':
                diag=np.array([d[i]['score']>=float(r['final_threshold']) for i in ids]);assert abs(ba_point(diag==y,allmask)-ref)<1e-12,(cid,score,ref)
            else:assert abs(score-ref)<1e-12,(cid,score,ref)
            if short=='T0':assert np.array_equal(p,system[0][1])
            scores[short]=ba(v,idx);lo,hi=interval(scores[short]);source_ba=[];sens=[];spec=[];point_ba=[];point_sens=[];point_spec=[]
            for g,ix in src_idx.items():
                mask=a==g;yy=y[ix];sb=ba(v,ix);se=(p[ix]*yy).sum(1)/yy.sum(1);sp=((~p[ix])*~yy).sum(1)/(~yy).sum(1);source_ba.append(sb);sens.append(se);spec.append(sp);point_ba.append(ba_point(v,mask));point_sens.append(p[mask&y].mean());point_spec.append((~p[mask&~y]).mean());source.extend([ba_row(short,'Source '+g,v,mask,ix),row(short,'Source '+g,'sensitivity',p,mask&y,draw(mask&y)),row(short,'Source '+g,'specificity',1-p,mask&~y,draw(mask&~y))]);leave.append(dict(candidate=short,omitted_source=g,balanced_accuracy=ba_point(v,~mask)))
            comps=[np.min(source_ba,axis=0),np.min(sens,axis=0),np.min(spec,axis=0)];pts=[min(point_ba),min(point_sens),min(point_spec)]
            for k,bv,pt in zip(['worst_source_ba','worst_source_sensitivity','worst_source_specificity'],comps,pts):
                l,h=interval(bv);worst.append(dict(candidate=short,metric=k,estimate=pt,low=l,high=h))
            gr=[];gp=[]
            for g,ix in str_idx.items():
                mask=s==g;gr.append(v[ix].mean(1));gp.append(v[mask].mean());semantic.append(row(short,g,'trigger_correctness',v,mask,ix))
            # Historical gate values from independent audits; compare row-derived BA, source and group rates where applicable.
            vals={};add=lambda name,value,floor:vals.update({name:(float(value),floor)})
            if phase=='5':
                if short!='T0':add('synthetic_accuracy',r['synthetic_accuracy'],.95)
            else:
                add('oof_ba',score,.80)
                for name,value,floor in zip(['worst_source_ba','worst_source_sensitivity','worst_source_specificity'],pts,[.70,.65,.65]):add(name,value,floor)
                # Preserve repeated rows; resample the 180 semantic episode IDs, not 360 rows.
                syn=rows(zz,cid+'.synthetic_test.predictions.jsonl');assert len(syn)==360
                sg=collections.defaultdict(list)
                for q in syn:sg[q['case_id']].append(q)
                assert len(sg)==180 and set(map(len,sg.values()))=={2}
                sk=sorted(sg);sy=np.array([[q['label'] for q in sg[k]] for k in sk],bool);sp=np.array([[q['predicted'] for q in sg[k]] for k in sk],bool);sc=sy==sp
                assert sy.sum()==100
                if synth_draw is None:synth_draw=rng.choice(180,(B,180),replace=True)
                for name,mask in [('accuracy',np.ones_like(sy)),('sensitivity',sy),('specificity',~sy)]:
                    num=(sc&mask).sum(1);den=mask.sum(1);value=num.sum()/den.sum();expected=float(r['synthetic_test_'+name] if phase=='6.1' else r['synthetic_'+name]);assert abs(value-expected)<1e-12,(short,name,value,expected)
                    ds=den[synth_draw].sum(1);ns=num[synth_draw].sum(1);lo2,hi2=interval(ns[ds>0]/ds[ds>0]);add('synthetic_'+name,value,.95);synth.append(dict(candidate=short,metric=name,rows=int(den.sum()),clusters=180,estimate=value,low=lo2,high=hi2,method='semantic-episode cluster bootstrap'))
                if phase in ['7','8']:
                    pg=[g for g in sorted(set(s)) if y[s==g][0]];ng=[g for g in sorted(set(s)) if not y[s==g][0]]
                    for k,gg in [('worst_positive_group_sensitivity',pg),('worst_negative_group_specificity',ng)]:add(k,min(v[s==g].mean() for g in gg),.65)
                    action=np.array([d[i]['end_to_end_action_correct' if phase=='8' else 'action_correct'] for i in ids],float);rep=s=='replacement_positive';comp=s=='competing_records_positive';add('replacement_action',action[rep].mean(),1);add('competing_action',action[comp].mean(),.875)
                    for g in pg:semantic.append(row(short,g,'positive_case_end_to_end_action_accuracy',action,s==g,str_idx[g]))
                    if phase=='8':
                        oracle=np.array([d[i]['resolver_correct_oracle_trigger']==True for i in ids]);cond=np.array([d[i]['resolver_correct_conditional_true_positive']==True for i in ids]);tp=y&p
                        for k,m,arr,floor in [('resolver_oracle',y,oracle,.95),('resolver_conditional_tp',tp,cond,.95),('replacement_oracle',rep,oracle,1),('replacement_conditional_tp',rep&tp,cond,1),('competing_oracle',comp,oracle,.875)]:add(k,arr[m].mean(),floor)
                        # Different independent stratum/source resamples cannot be combined into a coherent robustness distribution; use shared case draws instead below.
                        yy=y[idx]; allgrp=[]
                        for g in sorted(set(a)):
                            mask=a[idx]==g;se=(v[idx]*mask*yy).sum(1)/(mask*yy).sum(1);sp=(v[idx]*mask*~yy).sum(1)/(mask*~yy).sum(1);allgrp.extend([(se+sp)/2,se,sp])
                        for g in sorted(set(s)):
                            mask=s[idx]==g;n=mask.sum(1);allgrp.append(np.divide((v[idx]*mask).sum(1),n,out=np.full(B,np.nan),where=n>0))
                        for g in ['replacement_positive','competing_records_positive']:
                            mask=s[idx]==g;n=mask.sum(1);allgrp.append(np.divide((action[idx]*mask).sum(1),n,out=np.full(B,np.nan),where=n>0))
                        assert oracle[y].all() and cond[tp].all()
                        robust[short]=np.min(allgrp,axis=0)
                        rpoint=min(pts+[min(gp),action[rep].mean(),action[comp].mean(),1.0]);assert abs(rpoint-float(r['robustness_floor']))<1e-12
                        rob_points[short]=rpoint;validrob=robust[short][np.isfinite(robust[short])];lr,hr=interval(validrob);rob_summary.append(dict(candidate=short,estimate=rpoint,low=lr,high=hr,valid_draws=len(validrob)))
            # Compare every available independent-audit field with its reconstructed counterpart.
            mapping={'worst_source_ba':'worst_fold_balanced_accuracy' if phase in ['5','6.1'] else 'worst_author_ba' if phase=='7' else 'worst_author_balanced_accuracy','worst_source_sensitivity':'worst_fold_sensitivity' if phase in ['5','6.1'] else 'worst_author_sensitivity','worst_source_specificity':'worst_fold_specificity' if phase in ['5','6.1'] else 'worst_author_specificity','worst_positive_group_sensitivity':'worst_positive_group_sensitivity','worst_negative_group_specificity':'worst_negative_group_specificity','replacement_action':'replacement_action_accuracy' if phase=='7' else 'replacement_end_to_end_action_accuracy','competing_action':'competing_action_accuracy' if phase=='7' else 'competing_end_to_end_action_accuracy','resolver_oracle':'resolver_oracle_accuracy','resolver_conditional_tp':'resolver_conditional_tp_accuracy'}
            for k,(val,floor) in vals.items():
                if k in mapping and mapping[k] in r:assert abs(val-float(r[mapping[k]]))<1e-12,(short,k,val,r[mapping[k]])
                gates.append(dict(candidate=short,phase=phase,gate=k,observed=val,frozen_min=floor,margin=val-floor,passed=val+1e-12>=floor))
            eligible=bool(vals) and all(vv+1e-12>=ff for vv,ff in vals.values());assert not eligible
            dev.append(dict(candidate=short,phase=phase,balanced_accuracy=score,historical_reported_ba=ref,low=lo,high=hi,worst_source_ba=pts[0],worst_source_sensitivity=pts[1],worst_source_specificity=pts[2],failed_gates=sum(vv+1e-12<ff for vv,ff in vals.values()),max_gate_shortfall=max([max(0,ff-vv) for vv,ff in vals.values()],default=0),historically_eligible=False))
    for group,ss in [('all_BA',scores),('final_phase_BA',{k:v for k,v in scores.items() if k in ['T10','T11','T12']}),('final_phase_robustness',robust)]:
        names=list(ss);m=np.stack(list(ss.values()),axis=1);valid=np.isfinite(m).all(1);m=m[valid];ties=np.isclose(m,m.max(1)[:,None],atol=1e-12,rtol=0);shares=(ties/ties.sum(1)[:,None]).mean(0)
        for j,k in enumerate(names):rank.append(dict(criterion=group,candidate=k,valid_draws=len(m),top_tie_split_share=shares[j],top_including_ties=ties[:,j].mean()))
    pair=[]
    for k,l in [('T12','T10'),('T12','T11'),('T12','T1'),('T5','T4')]:
        diff=scores[k]-scores[l];lo,hi=interval(diff);pair.append(dict(contrast=k+'-'+l,estimate=next(x['balanced_accuracy'] for x in dev if x['candidate']==k)-next(x['balanced_accuracy'] for x in dev if x['candidate']==l),low=lo,high=hi))
    for name,data in [('development_intervals.csv',dev),('development_source_intervals.csv',source),('development_stratum_intervals.csv',semantic),('development_worst_source.csv',worst),('rank_stability.csv',rank),('paired_candidate_differences.csv',pair),('leave_one_source_out.csv',leave),('gate_margins.csv',gates),('synthetic_intervals.csv',synth),('final_robustness_intervals.csv',rob_summary)]:save(name,data)
    # Transfer frozen gate values and signed margins, without altering any gate.
    tg=[]
    for r in table(f,'gate_audit.csv'):
        obs=json.loads(r['observed']);th=float(r['threshold']);cmp=r['comparator'];vs=list(obs.values()) if isinstance(obs,dict) else [obs];margin=min((v-th if cmp in ['ge','gt'] else th-v if cmp=='le' else -abs(v-th)) for v in vs);tg.append(dict(gate=r['id'],metric=r['metric'],comparator=cmp,threshold=th,worst_margin=margin,historical_status=r['status']))
    save('transfer_gate_margins.csv',tg)
    # Magnitudes only: number of original shortfalls exceeding a diagnostic distance. Never mark a candidate eligible.
    sens=[]
    for d in dev:
        if d['candidate']=='T0':continue
        gg=[x for x in gates if x['candidate']==d['candidate']]
        for delta in [0,.025,.05,.10,.15,.20,.25]:sens.append(dict(candidate=d['candidate'],diagnostic_distance=delta,shortfalls_exceeding_distance=sum(x['margin'] < -delta-1e-12 for x in gg),original_failed_gates=d['failed_gates'],original_eligible=False))
    save('gate_shortfall_sensitivity.csv',sens);(out/'provenance.json').write_text(json.dumps(dict(seed=SEED,bootstrap_draws=B,input_member_sha256=hashes,case_count=128,models=2,candidate_count=len(dev),numpy=np.__version__,status='POST_REVIEW_DESCRIPTIVE_ONLY'),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('output');args=p.parse_args();run(args.archive,args.output)
