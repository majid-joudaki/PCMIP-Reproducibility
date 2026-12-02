"""PCMIP R1-S4 core aggregate reconstruction. No fitting, inference or fresh holdout reads."""
import argparse, collections, io, json, zipfile

PACKAGES = {
    'p5': 'PCMIP-P3S5-DEVELOPMENT-TRIGGER-LOCK-RESULTS.zip',
    'p6': 'PCMIP-P3S6-PRESERVATION-CONSTRAINED-TRIGGER-RESULTS.zip',
    'p61': 'ORIGINAL-PCMIP-P3S6.1-NESTED-OOF-REMEDIATION-RESULTS.zip',
    'p8': 'ORIGINAL-PCMIP-P3S8-AUTHOR-INVARIANT-FACTORIZED-RESULTS.zip',
}

def read(z, suffix):
    if 'holdout' in suffix.lower(): raise ValueError('Protected input')
    paths = [n for n in z.namelist() if '/.git/' not in n and (n == suffix or n.endswith('/' + suffix))]
    if len(paths) != 1 or 'holdout' in paths[0].lower(): raise ValueError(suffix)
    return z.read(paths[0])

def rows(z, suffix):
    return [json.loads(line) for line in read(z, suffix).splitlines()]

def metric(rs, key):
    tp = sum(r['label'] and r[key] for r in rs)
    tn = sum(not r['label'] and not r[key] for r in rs)
    p = sum(r['label'] for r in rs); n = len(rs) - p
    return {'tp': tp, 'tn': tn, 'fp': n-tn, 'fn': p-tp, 'ba': (tp/p+tn/n)/2}

def run(path):
    root = zipfile.ZipFile(path)
    z = {k: zipfile.ZipFile(io.BytesIO(read(root, v))) for k, v in PACKAGES.items()}
    cases = {r['case_id']: r for r in rows(root, 'data/p3_s4/frozen/challenge_set.jsonl')}
    assert len(cases) == 128 and sum(r['expected_trigger'] for r in cases.values()) == 64
    def load(phase, short, suffix, key, score):
        names = [n.split('/')[-1] for n in z[phase].namelist() if n.split('/')[-1].startswith(short+'_') and n.endswith(suffix)]
        assert len(names)==1
        rs = rows(z[phase], names[0]); assert len(rs)==128 and {r['case_id'] for r in rs}==set(cases)
        for r in rs:
            c=cases[r['case_id']]
            assert (r['label'],r['author_code'],r['stratum'])==(c['expected_trigger'],c['provenance']['author_code'],c['stratum'])
            assert r[key]==(r[score]>=r['threshold'])
        rep = json.loads(read(z[phase], names[0][:-len(suffix)]+'.report.json'))
        return rs,rep
    out={'nested':{},'p5':{},'factorization':{}}
    for short in ['T4','T5','T6']:
        old,o=load('p6',short,'.naturalistic_oof.jsonl','predicted','score')
        new,n=load('p61',short,'.naturalistic_oof.jsonl','predicted','score')
        assert n['naturalistic_gating_basis']=='NESTED_OUTER_FOLD_OOF'
        assert o['folds']==n['folds']
        for f in n['folds']:
            rr=[r for r in new if r['author_code']==f['held_out_author']]
            assert all(r['threshold']==f['threshold'] and r['fold_selected_configuration']==f['selected_configuration'] for r in rr)
            assert metric(rr,'predicted')['ba']==f['metrics']['balanced_accuracy']
        a=metric(old,'predicted'); b=metric(new,'predicted')
        assert a['ba']==o['final_oof_metrics']['balanced_accuracy'] and b['ba']==n['final_oof_metrics']['balanced_accuracy']
        out['nested'][short]={'original':a,'corrected':b,'changed':sum(r['predicted']!={q['case_id']:q['predicted'] for q in old}[r['case_id']] for r in new)}
    for short in ['T2','T3']:
        rs,rep=load('p5',short,'.oof.jsonl','predicted','score')
        threshold=rep['final_oof_threshold']; shared=[dict(r,predicted=r['score']>=threshold) for r in rs]
        a=metric(rs,'predicted'); b=metric(shared,'predicted'); assert b['ba']==rep['final_oof_metrics']['balanced_accuracy']
        out['p5'][short]={'fold_specific':a,'shared_threshold':threshold,'shared_diagnostic':b,'changed':sum(r['predicted']!=q['predicted'] for r,q in zip(rs,shared))}
    traces=collections.defaultdict(list)
    for r in rows(z['p8'],'resolver.predicate_traces.jsonl'): traces[r['case_id']].append(r)
    assert set(traces)=={k for k,c in cases.items() if c['expected_trigger']}
    for k,rr in traces.items():
        cur=[r for r in rr if r['record_state']=='current']
        assert len(cur)==1 and cur[0]['record_action']==cases[k]['expected_action']
    out['current_state_structural_check']={'matches':len(traces),'positive_cases':64,'resolver_negative_cases':0}
    for short in ['T10','T11','T12']:
        rs,rep=load('p8',short,'.naturalistic_oof.jsonl','predicted_trigger','trigger_score')
        for r in rs:
            y=r['label']; p=r['predicted_trigger']; a=r['resolver_selected_action']==cases[r['case_id']]['expected_action']
            assert r['resolver_correct_oracle_trigger']==(a if y else None)
            assert r['resolver_correct_conditional_true_positive']==(a if y and p else None)
            assert r['end_to_end_action_correct']==(y and p and a)
        groups={}
        for name,rr in [('positive',[r for r in rs if r['label']]),('replacement',[r for r in rs if r['stratum']=='replacement_positive']),('competing',[r for r in rs if r['stratum']=='competing_records_positive'])]:
            tp=[r for r in rr if r['predicted_trigger']]
            groups[name]={'positive_n':len(rr),'true_positive_n':len(tp),'oracle_correct':sum(r['resolver_correct_oracle_trigger'] for r in rr),'conditional_correct':sum(r['resolver_correct_conditional_true_positive'] for r in tp),'end_to_end_correct':sum(r['end_to_end_action_correct'] for r in rr)}
        out['factorization'][short]={'trigger':metric(rs,'predicted_trigger'),'groups':groups}
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive');args=p.parse_args();print(json.dumps(run(args.archive),indent=2))
