"""Run stored-record reconstruction only. No neural inference or data download."""
import argparse, json, os, pathlib, subprocess, sys, zipfile
from hashlib import sha256

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def run(argv=None):
    p=argparse.ArgumentParser();p.add_argument('output',type=pathlib.Path);p.add_argument('--candidate-root',type=pathlib.Path,default=ROOT);p.add_argument('--restricted-projection',type=pathlib.Path);p.add_argument('--original-archive',type=pathlib.Path);p.add_argument('--full-s4-script',type=pathlib.Path);a=p.parse_args(argv)
    if sys.flags.optimize:raise SystemExit('Do not disable assertions')
    if a.restricted_projection and a.original_archive:p.error('Select one replay input')
    if a.full_s4_script and not a.original_archive:p.error('Full S4 requires authorized original archive')
    out=a.output.resolve();root=a.candidate_root.resolve();expected=root/'expected'
    if out==root or root in out.parents:p.error('Use an output directory outside the candidate')
    if out.exists() and any(out.iterdir()):p.error('Output directory must be empty')
    out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg')
    def cmd(script,*args,stdout=None):
        subprocess.run([sys.executable,'-B',str(script),*map(str,args)],check=True,cwd=out,env=env,stdout=stdout)
    def same_json(p,q,drop=()):
        x=json.loads(p.read_text());y=json.loads(q.read_text())
        for k in drop:x.pop(k,None);y.pop(k,None)
        assert x==y,(p.name,'numeric JSON comparison failed')
    def same_tables(folder,ref,exclude=()):
        paths=[x for x in sorted(ref.glob('*.csv')) if x.name not in exclude];assert paths
        for f in paths:assert (folder/f.name).read_bytes()==f.read_bytes(),f.name
        return len(paths)
    report={}
    cmd(HERE/'controlled_replay.py',root/'data/controlled/controlled.jsonl',root/'data/controlled/controlled_reference.json',out/'controlled')
    same_json(out/'controlled/controlled_reconstruction.json',expected/'controlled/controlled_reconstruction.json');report['controlled_csv_matches']=same_tables(out/'controlled',expected/'controlled')
    archive=a.restricted_projection or a.original_archive
    if archive:
        with zipfile.ZipFile(archive) as z:
            marked='PROJECTION-NOT-ORIGINAL.txt' in z.namelist()
            assert marked==bool(a.restricted_projection),'Incorrect archive mode'
        cmd(HERE.parent/'R1-S2/reconstruct.py',archive,out/'s2.json');same_json(out/'s2.json',expected/'s2/reconstruction_metrics.json',('input_member_sha256',));report['s2_metrics_match']=True
        cmd(HERE.parent/'R1-S3/analyze.py',archive,out/'s3');report['s3_csv_matches']=same_tables(out/'s3',expected/'s3')
        with (out/'s4-core.json').open('w') as f:cmd(HERE.parent/'R1-S4/reconstruct_core.py',archive,stdout=f)
        same_json(out/'s4-core.json',expected/'s4/core-reconstruction.json');report['s4_core_match']=True
        if a.full_s4_script:
            cmd(a.full_s4_script,archive,out/'s4');report['s4_full_csv_matches']=same_tables(out/'s4',expected/'s4',('t12_source_stratum_errors.csv',))
    report.update(mode='restricted_projection' if a.restricted_projection else 'authorized_original' if a.original_archive else 'controlled_only',new_inference=False,holdout_access=False,status='PASS_SCOPED_RECORD_RECONSTRUCTION')
    (out/'replay_receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':run()
