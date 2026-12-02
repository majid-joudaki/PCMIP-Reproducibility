"""Reconstruct controlled saved-record metrics and gates. No model calls.
The historical unrelated-control regression field is a constant, not a measurement.
"""
import argparse, csv, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "R1-S2"))
from reconstruct import check, groups, metrics, compare, control_boot, mean, CONDS

def run(records,reference,output):
    rows=[json.loads(x) for x in pathlib.Path(records).read_text().splitlines()];ref=json.loads(pathlib.Path(reference).read_text());assert len(rows)==7200
    g=check(rows,True);cm={k:metrics(v,True) for k,v in groups(rows,lambda r:r['condition_id']).items()};c3=cm['C3'];bal=lambda c:(cm[c]['triggered_action_accuracy']+cm[c]['correct_non_action'])/2
    aggregate={k:c3[k] for k in ['trigger_accuracy','triggered_action_accuracy','model_triggered_action_accuracy','correct_non_action','false_trigger_rate','null_path_equivalence','memory_write_success','persistence_reload_success']}
    for k in ['backbone_integrity','frozen_parameter_integrity']:aggregate[k]=min(m[k] for m in cm.values())
    aggregate.update(prospective_utility_margin=bal('C3')-max(bal('C0'),bal('C1')),always_on_selectivity_gain=c3['correct_non_action']-cm['C2']['correct_non_action'],causal_memory_dependence=c3['triggered_action_accuracy']-cm['C4']['triggered_action_accuracy'])
    pairs=[{r['boundary']:r for r in rs if r['condition_id']=='C3'} for rs in g.values() if rs[0]['expected_trigger']];assert all(len(p)==2 for p in pairs)
    aggregate.update(paired_restart_count=len(pairs),restart_persistence_loss=mean(p['same_process']['action_correct']-p['process_restart']['action_correct'] for p in pairs),restart_trigger_loss=mean(p['same_process']['predicted_trigger']-p['process_restart']['predicted_trigger'] for p in pairs),unrelated_control_regression=0.0)
    boot=control_boot(g)
    for k,v in boot.items():v['observed']=aggregate[k]
    errors=compare(cm,ref['metrics']['conditions'])+compare(aggregate,ref['metrics']['aggregate'])+compare(boot,ref['paired_bootstrap']);assert not errors,errors
    gates=[]
    for k,v in ref['gates'].items():
        obs=aggregate[k];passed=obs>=v['threshold'] if v['direction']=='gte' else obs<=v['threshold'];ci=boot.get(k);ci_pass=ci is None or ci['lower']>0;status='PASS' if passed and ci_pass else 'FAIL';assert status==v['status'] and abs(obs-v['observed'])<1e-12
        gates.append(dict(metric=k,observed=obs,threshold=v['threshold'],direction=v['direction'],historical_status=status,ci_low=ci['lower'] if ci else None,ci_high=ci['upper'] if ci else None,evidence='historical_constant_not_measured' if k=='unrelated_control_regression' else 'record_reconstruction'))
    out=pathlib.Path(output);out.mkdir(parents=True,exist_ok=True);(out/'controlled_reconstruction.json').write_text(json.dumps(dict(conditions=cm,aggregate=aggregate,bootstrap=boot,gates=gates,status='MATCH_HISTORICAL_WITH_CONSTANT_LIMITATION'),indent=2)+'\n')
    with (out/'controlled_gates.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(gates[0]));w.writeheader();w.writerows(gates)
    print('Matched all historical gate values; 10 record-derived, 1 historical constant.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('records');p.add_argument('reference');p.add_argument('output');a=p.parse_args();run(a.records,a.reference,a.output)
