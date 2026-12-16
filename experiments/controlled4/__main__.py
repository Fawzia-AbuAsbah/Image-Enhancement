"""Explicit Exp4 plan/inputs/smoke/full/verify/analyze/recover-lock commands."""
import argparse
from pathlib import Path
import json

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); subs=p.add_subparsers(dest='action',required=True)
    a=subs.add_parser('plan'); a.add_argument('--mode',choices=['full','smoke'],default='full')
    a=subs.add_parser('inputs'); a.add_argument('--output',type=Path,required=True); a.add_argument('--resume',action='store_true')
    for name in ['smoke','full']:
        a=subs.add_parser(name); a.add_argument('--inputs',type=Path,required=True); a.add_argument('--output',type=Path,required=True)
        a.add_argument('--resume',action='store_true'); a.add_argument('--stop-after',type=int)
        if name=='full': a.add_argument('--execute-full',action='store_true')
    for name in ['verify','analyze']:
        a=subs.add_parser(name); a.add_argument('--inputs',type=Path,required=True); a.add_argument('--run',type=Path,required=True)
        if name=='verify': a.add_argument('--mode',choices=['full','smoke'],required=True)
        else: a.add_argument('--output',type=Path,required=True)
    a=subs.add_parser('recover-lock'); a.add_argument('--output',type=Path,required=True)
    args=p.parse_args(argv)
    if args.action=='full' and not args.execute_full: p.error('Full execution requires --execute-full')
    if getattr(args,'stop_after',None) is not None and args.stop_after<1: p.error('Positive stop-after required')
    from experiments.formal.inputs import HeldoutGuard,ROOT,Catalog
    guard=HeldoutGuard().install()
    from experiments.formal.runtime import configure_threads
    configure_threads()
    from experiments.formal.checkpoint import atomic_json,recover_lock,write_csv
    from .inputs import MixedCatalog,generate
    from .design import plan,counts,CELLS,variant_id
    if args.action=='recover-lock':
        out=args.output.absolute(); base=ROOT/'outputs/formal_experiments/experiment_4'
        if out.resolve()!=out or not out.is_relative_to(base) or out==base: raise ValueError('Invalid Exp4 lock directory')
        recover_lock(out); return 0
    if args.action=='inputs':
        result=generate(args.output,resume=args.resume,guard=guard)
        print(json.dumps(dict(status=result['status'],verified_inputs=result['verified_inputs'],
            preparation=result['last_preparation'],denied_attempts=guard.report()['denied_attempts']),indent=2)); return 0
    if args.action=='plan':
        from types import SimpleNamespace
        original=Catalog()
        catalog=SimpleNamespace(variants={variant_id(sid,*cell):{'width':r['width'],'height':r['height']}
            for sid,r in original.sources.items() for cell in CELLS})
        print(json.dumps(counts(plan(catalog,args.mode)),indent=2)); return 0
    catalog=MixedCatalog(args.inputs)
    if args.action in ('smoke','full'):
        from .runner import execute
        result=execute(catalog,args.output,args.action,guard,resume=args.resume,stop_after=args.stop_after)
        print('Run status:',result['status']); return 0
    from .verify import verify
    rows,samples,report=verify(catalog,args.run,args.mode if args.action=='verify' else 'full')
    if args.action=='verify':
        print(json.dumps({k:v for k,v in report.items() if k!='raw_hashes'},indent=2)); return 0
    out=args.output.absolute(); base=ROOT/'outputs/formal_experiments/experiment_4_analysis'
    if out.resolve()!=out or not out.is_relative_to(base) or out==base or out.exists(): raise ValueError('Use a new Exp4 analysis sibling directory')
    from .analysis import tables,review_decision
    from experiments.formal.inputs import file_hash
    out.mkdir(parents=True)
    for name,data in tables(rows).items(): write_csv(out/(name+'.csv'),data)
    atomic_json(out/'development_review.json',review_decision(rows))
    atomic_json(out/'integrity_verification.json',report)
    atomic_json(out/'analysis_manifest.json',dict(status='complete',raw_hashes=report['raw_hashes'],guard=guard.report(),
        files={p.name:file_hash(p) for p in out.iterdir() if p.is_file()},pipeline_frozen=False))
    return 0

if __name__=='__main__': raise SystemExit(main())
