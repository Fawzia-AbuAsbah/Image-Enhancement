"""Metadata parent with unchanged guard; actual access only in authorized child."""
import argparse
import json
import os
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser(description='Frozen MG Experiment 5; actual reads require separate human authorization.')
    parser.add_argument('command',choices=['plan','authorization-template','full','verify','recover-lock','smoke'])
    parser.add_argument('--output')
    parser.add_argument('--authorization')
    parser.add_argument('--execute-held-out',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--stop-after',type=int)
    parser.add_argument('--lock-scope',choices=['run','inputs'],default='run')
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.stop_after is not None and args.stop_after<1:parser.error('--stop-after must be positive')
    from experiments.formal.runtime import configure_threads
    configure_threads()
    from .design import ROOT,inputs,source_rows,counts,cases
    from .access import confined_output,authorization_template,validate_authorization,ScopedGuard
    from experiments.formal.inputs import HeldoutGuard
    from experiments.formal.checkpoint import read_json,atomic_json,recover_lock
    from .inputs import safe,Catalog
    if not args.worker:parent_guard=HeldoutGuard(ROOT).install()
    if args.worker and args.command not in ('full','verify'):parser.error('Invalid worker operation')
    if args.command=='plan':
        specs=inputs(source_rows());result=counts(specs)
        result['cases']=[c.record() for c in cases(specs,source_rows())]
        print(json.dumps(result,indent=2));return 0
    if not args.output:parser.error('--output required')
    if args.command=='smoke':
        from .synthetic import smoke
        print(json.dumps(smoke(safe(args.output)),indent=2));return 0
    output=confined_output(args.output)
    if args.command=='authorization-template':
        if not args.authorization:parser.error('--authorization target required')
        print(json.dumps(authorization_template(output,args.authorization),indent=2));return 0
    if args.command=='recover-lock':
        target=output if args.lock_scope=='run' else ROOT/'outputs/formal_experiments/experiment_5/inputs'/output.name
        recover_lock(safe(target));return 0
    if not args.execute_held_out or not args.authorization:
        parser.error('Separate approved authorization file and --execute-held-out are both required')
    authorization=read_json(safe(args.authorization))
    allowed=validate_authorization(authorization,output)
    if not args.worker:
        command=[sys.executable,'-B','-m','experiments.heldout5',*sys.argv[1:],'--worker']
        return subprocess.call(command,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    guard=ScopedGuard(ROOT,allowed).install()
    catalog=Catalog(ROOT,output,authorization,guard)
    if args.command=='full':
        from .runner import execute,resource_preflight
        if (output/'run_manifest.json').exists() and read_json(output/'run_manifest.json')['status']=='complete':
            raise ValueError('Completed runs are immutable; use verify')
        if args.resume and not (catalog.path/'generation_manifest.json').exists():
            raise ValueError('No preparation checkpoint to resume')
        resource_preflight(output)
        catalog.prepare(resume=args.resume)
        result=execute(catalog,resume=args.resume and (output/'run_manifest.json').exists(),stop_after=args.stop_after)
        if result['status']!='complete':print('Run status:',result['status']);return 0
    from .verify import verify
    receipt=verify(catalog)
    atomic_json(output/'integrity_verification.json',receipt)
    print(json.dumps(receipt,indent=2));return 0


if __name__=='__main__':
    raise SystemExit(main())
