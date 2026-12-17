"""Authorized source decoding and separately checkpointed deterministic preparation."""
from pathlib import Path
import os
import socket
from contextlib import contextmanager

from experiments.formal.checkpoint import atomic_json, read_json, now
from experiments.formal.design import fingerprint
from experiments.formal.inputs import file_hash, digest
from experiments.formal.numerics import pixels
from generate_degradations import effective_seed, encode
from degradation import METHODS, PRESETS, STOCHASTIC
from .access import validate_authorization, provenance
from .design import ROOT, inputs


def safe(path):
    path=Path(path).absolute()
    if path.resolve()!=path: raise ValueError('Redirected/traversing artifact path')
    return path


def check_tree(path):
    safe(path)
    for directory,dirs,files in os.walk(path):
        for name in dirs+files: safe(Path(directory)/name)


@contextmanager
def lock(path):
    path=safe(path);path.mkdir(parents=True,exist_ok=True)
    target=safe(path/'writer.lock')
    with target.open('x',encoding='utf-8') as f:
        import json
        json.dump(dict(pid=os.getpid(),host=socket.gethostname(),created=now()),f)
    try: yield
    finally: target.unlink()


def persist(path, raw):
    path=safe(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=safe(path.with_suffix(path.suffix+'.part'))
    with temporary.open('wb') as f: f.write(raw);f.flush();os.fsync(f.fileno())
    os.replace(temporary,path)


def decode(path, byte_hash, shape, pixel_hash=None):
    import cv2,numpy as np
    path=safe(path);raw=path.read_bytes()
    if digest(raw)!=byte_hash: raise ValueError('Input bytes mutated: '+str(path))
    image=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    if image is None or image.dtype!=np.uint8 or image.shape!=shape:
        raise ValueError('Native input shape/dtype mismatch')
    if pixel_hash is not None and pixels(image)!=pixel_hash: raise ValueError('Input pixel mismatch')
    image.flags.writeable=False
    return image


class Catalog:
    def __init__(self, root, output, authorization, guard):
        self.root=safe(root);self.output=safe(output)
        allowed=validate_authorization(authorization,output,self.root)
        if frozenset(allowed)!=guard.allowed: raise PermissionError('Worker guard/authorization mismatch')
        self.guard=guard;self.authorization=authorization;self.identity=provenance(self.root)
        self.sources=self.identity['source_rows'];self.specs=inputs(self.sources)
        self.path=safe(self.root/'outputs/formal_experiments/experiment_5/inputs'/self.output.name)
        if self.path==self.output: raise ValueError('Input/output collision')
        self.variants={}

    def source(self,sid):
        r=self.sources[sid]
        return decode(self.root/'dataset'/r['file_path'],r['sha256'],(int(r['height']),int(r['width'])))

    def transform(self,spec,source):
        if spec.stratum=='single':
            params=dict(PRESETS[spec.degradation][spec.severity])
            if spec.degradation in STOCHASTIC:params['seed']=effective_seed(spec.source_id,spec.degradation)
            return METHODS[spec.degradation](source,**params)
        if spec.stratum=='mixed':
            parent=next(s for s in self.specs if s.source_id==spec.source_id and s.stratum=='single'
                        and s.degradation==spec.intensity and s.severity==spec.severity)
            image=self.load(parent)
            return METHODS[spec.noise](image,**PRESETS[spec.noise][spec.severity],
                seed=effective_seed(spec.source_id,spec.noise))
        return source

    def prepare(self,resume=False):
        import time
        started=time.perf_counter()
        try:
            result=self._prepare(resume)
        except BaseException as exc:
            manifest=self.path/'generation_manifest.json'
            if manifest.exists() and not (self.path/'writer.lock').exists():
                saved=read_json(manifest)
                saved.setdefault('failures',[]).append(dict(time=now(),type=type(exc).__name__,message=str(exc)))
                saved['status']='failed';atomic_json(manifest,saved)
            raise
        manifest=self.path/'generation_manifest.json';saved=read_json(manifest)
        saved.setdefault('preparation_segments',[]).append(dict(seconds=time.perf_counter()-started,resume=resume,guard=self.guard.report()))
        for failure in saved.get('failures',[]):failure['resolved_by']='verified_preparation_complete'
        atomic_json(manifest,saved)
        return result

    def _prepare(self,resume=False):
        check_tree(self.path)
        identity=dict(provenance=self.identity,authorization=self.authorization)
        manifest=self.path/'generation_manifest.json'
        with lock(self.path):
            if manifest.exists():
                if not resume: raise ValueError('Prepared inputs exist; explicit resume required')
                saved=read_json(manifest)
                if saved['identity']!=identity: raise ValueError('Generation identity drift')
                self.variants=saved['records']
            else:
                if resume and any(p.name!='writer.lock' for p in self.path.iterdir()):
                    raise ValueError('Unexpected preparation files')
                if any(p.name!='writer.lock' for p in self.path.iterdir()): raise ValueError('Preparation path is not empty')
                saved=dict(identity=identity,records={},status='preparing',created=now())
                atomic_json(manifest,saved)
            known={s.key for s in self.specs}
            if not set(self.variants)<=known: raise ValueError('Unexpected prepared input keys')
            loaded=None;source=None
            for spec in self.specs:
                if loaded!=spec.source_id: source=self.source(spec.source_id);loaded=spec.source_id
                r=self.sources[spec.source_id]
                relative=('outputs/formal_experiments/experiment_5/inputs/'+self.output.name+'/'+spec.key+'.png'
                          if spec.stratum in ('single','mixed') else 'dataset/'+r['file_path'])
                parents={}
                params={}
                if spec.stratum=='single': params=PRESETS[spec.degradation][spec.severity]
                if spec.stratum=='mixed':
                    parent=next(s for s in self.specs if s.source_id==spec.source_id and s.stratum=='single'
                                and s.degradation==spec.intensity and s.severity==spec.severity)
                    parents=dict(parent_input_id=parent.key,parent_sha256=self.variants[parent.key]['byte_sha256'])
                    params=dict(intensity=PRESETS[spec.intensity][spec.severity],noise=PRESETS[spec.noise][spec.severity])
                noise=spec.noise or (spec.degradation if spec.degradation in STOCHASTIC else '')
                expected=dict(**spec.record(),source_path='dataset/'+r['file_path'],source_sha256=r['sha256'],
                    document_id=r['document_id'],split='testing',path=relative,width=int(r['width']),height=int(r['height']),
                    dtype='uint8',parameters=params,master_seed=42 if noise else None,
                    effective_seed=effective_seed(spec.source_id,noise) if noise else None,
                    generation_order=['intensity','noise'] if spec.stratum=='mixed' else [],**parents)
                image=self.transform(spec,source)
                if spec.key in self.variants:
                    row=self.variants[spec.key]
                    if any(row[k]!=v for k,v in expected.items()): raise ValueError('Input provenance drift')
                    actual=self.load(spec)
                    if pixels(image)!=pixels(actual): raise ValueError('Deterministic input replay mismatch')
                else:
                    target=self.root/relative
                    if spec.stratum in ('single','mixed'):
                        if target.exists():
                            # Recover the crash window between atomic PNG replacement and manifest commit.
                            raw=target.read_bytes()
                            if digest(raw)!=digest(encode(image)):
                                raise ValueError('Unmanifested prepared image differs from deterministic generation')
                        else:persist(target,encode(image))
                    row=dict(expected,byte_sha256=file_hash(target),pixel_sha256=pixels(image))
                    decode(target,row['byte_sha256'],image.shape,row['pixel_sha256'])
                    self.variants[spec.key]=row
                    saved['records']=self.variants;atomic_json(manifest,saved)
                    # Independent deterministic numerical replay before declaring preparation valid.
                    if pixels(self.transform(spec,source))!=row['pixel_sha256']:
                        raise ValueError('Deterministic generation mismatch')
            saved.update(status='complete',verified_inputs=len(self.specs),guard=self.guard.report())
            atomic_json(manifest,saved)
        return self.variants

    def reopen(self):
        check_tree(self.path)
        saved=read_json(self.path/'generation_manifest.json')
        if saved['identity']!=dict(provenance=self.identity,authorization=self.authorization) or saved['status']!='complete':
            raise ValueError('Preparation identity/incomplete inputs')
        self.variants=saved['records']
        if set(self.variants)!={s.key for s in self.specs}: raise ValueError('Prepared inventory mismatch')
        for spec in self.specs:
            self.source(spec.source_id);self.load(spec)
        return self

    def load(self,spec):
        r=self.variants[spec.key]
        expected=(self.path/(spec.key+'.png') if spec.stratum in ('single','mixed')
                  else self.root/'dataset'/self.sources[spec.source_id]['file_path'])
        if self.root/r['path']!=expected: raise ValueError('Prepared path not in allowlist')
        return decode(expected,r['byte_sha256'],(r['height'],r['width']),r['pixel_sha256'])
