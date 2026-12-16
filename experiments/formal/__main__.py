"""Explicit plan/pilot/full commands. No default action or import-time execution."""
import argparse
from pathlib import Path
import sys

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('plan'); p.add_argument('--study',choices=['exp1','exp3','both'],default='both'); p.add_argument('--mode',choices=['full','pilot'],default='full'); p.add_argument('--output',type=Path)
    for name in ('pilot','full'):
        p=sub.add_parser(name); p.add_argument('--output',type=Path,required=True); p.add_argument('--resume',action='store_true'); p.add_argument('--stop-after',type=int)
        if name=='full':
            p.add_argument('--study',choices=['exp1','exp3'],required=True)
            p.add_argument('--execute-full',action='store_true',help='Explicit full-run execution acknowledgement')
            p.add_argument('--ce2-verification',type=Path)
    p=sub.add_parser('verify-ce2'); p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('recover-lock'); p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('estimate'); p.add_argument('--pilot',type=Path,required=True); p.add_argument('--inventory',type=Path,required=True)
    args=parser.parse_args(argv)
    if args.action=='full' and not args.execute_full: parser.error('Full runs require --execute-full')
    if getattr(args,'stop_after',None) is not None and args.stop_after<=0: parser.error('--stop-after must be positive')
    from .inputs import ROOT, HeldoutGuard, Catalog
    guard=HeldoutGuard().install()
    from .runtime import configure_threads
    configure_threads()
    from .checkpoint import atomic_json, recover_lock
    from .design import load_config,plan
    if args.action=='estimate':
        path=args.pilot.absolute()
        if path.resolve()!=path or not path.is_relative_to(ROOT/'outputs/formal_experiments/pilot'): raise ValueError('Use the isolated pilot directory')
        from .estimate import estimate
        import json
        print(json.dumps(estimate(path,args.inventory),indent=2)); return 0
    if args.action=='recover-lock':
        target=args.output.absolute()
        if target.resolve()!=target or not target.is_relative_to(ROOT/'outputs/formal_experiments'): raise ValueError('Invalid run path')
        recover_lock(target); return 0
    if args.action=='verify-ce2':
        from .history import verify
        verify(args.output,guard); return 0
    catalog=Catalog()
    studies=['exp1','exp3'] if args.action=='pilot' or args.study=='both' else [args.study]
    configs=[load_config(Path(__file__).with_name('configs')/(s+'.json')) for s in studies]
    if args.action=='plan':
        cases=[c for cfg in configs for c in plan(cfg,catalog,args.mode)]
        record=dict(mode=args.mode,cases=[c.record() for c in cases],records=len(cases),
                    baselines=sum(c.method=='baseline' for c in cases),restorations=sum(c.method!='baseline' for c in cases),
                    measured_samples=sum(c.method!='baseline' for c in cases)*5,
                    algorithm_calls=sum(c.method!='baseline' for c in cases)*6)
        import json
        print(json.dumps({k:v for k,v in record.items() if k!='cases'},indent=2))
        if args.output:
            out=args.output.absolute()
            if out.resolve()!=out or not out.is_relative_to(ROOT/'outputs/formal_experiments'): raise ValueError('Planning output must be separate from historical artifacts')
            out.parent.mkdir(parents=True,exist_ok=True)
            if out.exists(): raise ValueError('Refuse to overwrite existing planning inventory')
            atomic_json(out,record)
        return 0
    from .runner import execute
    result=execute(configs,catalog,args.action,args.output,guard,resume=args.resume,stop_after=args.stop_after,
                   receipt=getattr(args,'ce2_verification',None))
    print('Run status:',result['status'])
    return 0

if __name__=='__main__': sys.exit(main())
