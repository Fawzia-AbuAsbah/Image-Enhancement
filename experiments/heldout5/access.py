"""Explicit per-run authorization; an isolated worker retains deny-by-default access."""
import os
from pathlib import Path
import sys

from experiments.formal.checkpoint import read_json, atomic_json
from experiments.formal.design import fingerprint
from experiments.formal.inputs import file_hash
from .design import ROOT, CONFIRM, configuration, source_rows, inputs


def provenance(root=ROOT):
    root=Path(root)
    paths=list((ROOT/'experiments/heldout5').glob('*.py'))
    paths += [ROOT/p for p in ['evaluation.py','degradation.py','generate_degradations.py',
        'app_services/frozen_pipeline.py','docs/experiment_5_protocol.md']]
    paths += list((ROOT/'experiments/formal').glob('*.py'))
    import platform,importlib.metadata,subprocess
    return dict(configuration=configuration(),metadata_sha256=file_hash(root/'dataset/metadata.csv'),
        repository_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        source_rows=source_rows(root),input_plan=[s.record() for s in inputs(source_rows(root))],
        code_sha256={p.relative_to(ROOT).as_posix():file_hash(p) for p in sorted(set(paths))},
        environment=dict(python=platform.python_version(),packages={n:importlib.metadata.version(n) for n in
            ('numpy','opencv-python','pillow','scikit-image','scipy')}))


def confined_output(path):
    path=Path(path).absolute()
    base=ROOT/'outputs/formal_experiments/experiment_5/full'
    if path.resolve()!=path or not path.is_relative_to(base) or path==base:
        raise ValueError('Use a confined new Experiment 5 full-run directory')
    return path


def authorization_template(output, target):
    output=confined_output(output)
    target=Path(target).absolute()
    if target.resolve()!=target or target.exists(): raise ValueError('Authorization target must be new and canonical')
    target.parent.mkdir(parents=True,exist_ok=True)
    identity=provenance()
    value=dict(schema_version=1,status='PENDING',human_approval=False,approved_by='',confirmation='',
        scope='Experiment 5 frozen MG only; no tuning',run_path=str(output),
        provenance_sha256=fingerprint(identity),allowed_sources=[
            'dataset/'+r['file_path'] for r in source_rows().values()])
    atomic_json(target,value)
    return value


def validate_authorization(auth, output, root=ROOT):
    root=Path(root).absolute(); output=Path(output).absolute()
    if root==ROOT: confined_output(output)
    expected=['dataset/'+r['file_path'] for r in source_rows(root).values()]
    if (auth.get('schema_version')!=1 or auth.get('status')!='APPROVED'
        or auth.get('human_approval') is not True or not str(auth.get('approved_by','')).strip()
        or auth.get('confirmation')!=CONFIRM or auth.get('scope')!='Experiment 5 frozen MG only; no tuning'
        or auth.get('run_path')!=str(output) or output.resolve()!=output
        or auth.get('allowed_sources')!=expected
        or auth.get('provenance_sha256')!=fingerprint(provenance(root))):
        raise PermissionError('Invalid, missing or stale scoped human authorization')
    if root!=ROOT and root.is_relative_to(ROOT/'dataset'):
        raise PermissionError('Synthetic roots cannot target the real dataset')
    return tuple(root/p for p in expected)


class ScopedGuard:
    """Only exact approved source reads; no writes/discovery permissions to testing."""
    def __init__(self, root, allowed):
        self.root=Path(root).absolute(); self.held=self.root/'dataset/testing'
        self.allowed=frozenset(Path(p).absolute() for p in allowed)
        expected={self.root/'dataset'/r['file_path'] for r in source_rows(self.root).values()}
        if self.allowed!=expected: raise PermissionError('Guard requires the exact authorized source inventory')
        self.reads=[];self.denied=[]

    def hook(self,event,args):
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            p=Path(os.fsdecode(args[0])).absolute(); resolved=p.resolve()
            if p.is_relative_to(self.held) or resolved.is_relative_to(self.held):
                mode=args[1]; flags=args[2]
                writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (
                    isinstance(flags,int) and bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)))
                if p!=resolved or p not in self.allowed or writing:
                    self.denied.append(str(p)); raise PermissionError('Unexpected held-out path or write')
                self.reads.append(str(p))
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,Path)):
            p=Path(os.fsdecode(args[0])).absolute()
            if p.is_relative_to(self.held) or p.resolve().is_relative_to(self.held):
                self.denied.append(str(p)); raise PermissionError('Held-out image discovery forbidden')

    def install(self): sys.addaudithook(self.hook);return self
    def report(self): return dict(authorized_source_reads=sorted(set(self.reads)),denied_attempts=self.denied)
