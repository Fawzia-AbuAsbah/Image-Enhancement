"""Separate, hash-verified mixed inputs; frozen dataset/index are never written."""
from dataclasses import replace
from pathlib import Path
import os
from experiments.formal.inputs import ROOT, Catalog, digest, file_hash
from experiments.formal.design import Case, DATA_HASH, VARIANT_HASH, canonical, fingerprint, SOURCES
from experiments.formal.checkpoint import atomic_json, read_json, write_csv, now
from .design import CELLS, variant_id

def destination(path,kind):
    path=Path(path).absolute(); base=ROOT/'outputs/formal_experiments/experiment_4'/kind
    if path.resolve()!=path or not path.is_relative_to(base) or path==base:
        raise ValueError('Use a new, confined Experiment 4 '+kind+' directory')
    return path

def generation_identity(root):
    from degradation import PRESETS
    import numpy,cv2
    paths=['degradation.py','generate_degradations.py','experiments/controlled4/design.py','experiments/controlled4/inputs.py']
    return dict(dataset=DATA_HASH,variants=VARIANT_HASH,order=['intensity','noise'],master_seed=42,
        sources=list(SOURCES),cells=[list(c) for c in CELLS],presets=PRESETS,
        numerical_environment={'numpy':numpy.__version__,'opencv':cv2.__version__},
        code_sha256={p:file_hash(root/p) for p in paths})

def mixed_pixels(parent,source_id,noise,level):
    from generate_degradations import effective_seed
    from degradation import METHODS,PRESETS
    return METHODS[noise](parent,**PRESETS[noise][level],seed=effective_seed(source_id,noise))

def parent_case(sid,noise,intensity,level,source):
    return Case('full','exp4',sid,f'{sid}__{intensity}__{level}',noise+'+'+intensity,level,
        'baseline','baseline','{}',int(source['width']),int(source['height']))

def generate(path,*,resume=False,guard=None):
    import time,shutil
    started=time.perf_counter()
    if shutil.disk_usage(ROOT).free<4*1024**3: raise ValueError('Reserve at least 4 GiB for Exp4 inputs and evidence')
    path=destination(path,'inputs'); original=Catalog(); ident=generation_identity(original.root)
    path.mkdir(parents=True,exist_ok=True)
    lock=path/'writer.lock'
    with lock.open('x',encoding='utf-8') as f:
        import socket
        import json
        json.dump(dict(pid=os.getpid(),host=socket.gethostname(),created=now()),f)
    try:
        state=path/'generation_manifest.json'
        if state.exists():
            if not resume: raise ValueError('Existing mixed inputs require --resume')
            saved=read_json(state)
            if saved['identity']!=__import__('json').loads(canonical(ident)): raise ValueError('Mixed generation identity mismatch')
            records=saved['records']
        else:
            if resume: raise ValueError('No generation manifest to resume')
            if any(p.name!='writer.lock' for p in path.iterdir()): raise ValueError('Input directory is not empty')
            records={}; saved=dict(identity=ident,status='generating',records=records,created=now())
            atomic_json(state,saved)
        from generate_degradations import encode,effective_seed
        from degradation import PRESETS
        from experiments.formal.numerics import pixels
        newly_written=0
        for sid in SOURCES:
            for noise,intensity,level in CELLS:
                c=parent_case(sid,noise,intensity,level,original.sources[sid])
                vid=variant_id(sid,noise,intensity,level); parent=original.variants[c.variant_id]
                expected=dict(variant_id=vid,source_image_id=sid,document_id=parent['document_id'],
                    source_path=parent['source_path'],source_sha256=parent['source_sha256'],
                    parent_variant_id=c.variant_id,parent_path=parent['output_path'],parent_sha256=parent['output_sha256'],
                    split='development',noise_type=noise,intensity_type=intensity,severity=level,
                    parameters={'intensity':PRESETS[intensity][level],'noise':PRESETS[noise][level]},
                    generation_order=['intensity','noise'],master_seed=42,effective_seed=effective_seed(sid,noise),
                    width=c.width,height=c.height,dtype='uint8',file=vid+'.png')
                if vid not in records:
                    reference=original.load(c,reference=True); del reference
                    parent_pixels=original.load(c); image=mixed_pixels(parent_pixels,sid,noise,level)
                    raw=encode(image); target=path/expected['file']
                    if target.is_symlink(): raise ValueError('Redirected mixed output')
                    temp=target.with_suffix('.png.part')
                    if temp.is_symlink(): raise ValueError('Redirected mixed temporary')
                    with temp.open('wb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
                    os.replace(temp,target)
                    records[vid]=dict(expected,output_sha256=digest(raw),output_pixel_sha256=pixels(image))
                    newly_written+=1
                    atomic_json(state,saved); del parent_pixels,image,raw
                if any(records[vid][k]!=v for k,v in expected.items()): raise ValueError('Mixed input provenance mismatch')
            print(f'Mixed generation {sid}: {len(records)}/128 inputs',flush=True)
        catalog=MixedCatalog(path,require_complete=False)
        # Independent deterministic replay, never trust byte hashes alone.
        for vid,r in records.items():
            c=parent_case(r['source_image_id'],r['noise_type'],r['intensity_type'],r['severity'],original.sources[r['source_image_id']])
            parent_pixels=original.load(c); expected=mixed_pixels(parent_pixels,c.source_id,r['noise_type'],c.severity)
            actual=catalog.decode(vid)
            if pixels(expected)!=pixels(actual): raise ValueError('Mixed deterministic replay mismatch')
            del parent_pixels,expected,actual
        if len(records)!=128: raise ValueError('Mixed inventory incomplete')
        saved.update(status='complete',verified_inputs=128,replay_verified=True,
            last_preparation=dict(seconds=time.perf_counter()-started,new_inputs_written=newly_written,
                deterministic_replays=128,png_bytes=sum(p.stat().st_size for p in path.glob('*.png'))),
            guard=guard.report() if guard else {'denied_attempts':[],'scope':'synthetic fixture'})
        atomic_json(state,saved); write_csv(path/'combined_manifest.csv',[records[k] for k in sorted(records)])
        return saved
    finally: lock.unlink()

class MixedCatalog:
    def __init__(self,path,require_complete=True):
        self.path=destination(path,'inputs'); self.root=ROOT; self.original=Catalog()
        m=read_json(self.path/'generation_manifest.json')
        import json
        if m['identity']!=json.loads(canonical(generation_identity(ROOT))): raise ValueError('Mixed input configuration/code mismatch')
        if require_complete and (m['status']!='complete' or not m.get('replay_verified')): raise ValueError('Inputs not completely verified')
        self.sources=self.original.sources; self.variants=m['records']; self.identity_hash=fingerprint({'identity':m['identity'],'records':m['records']})
        expected={variant_id(sid,*cell) for sid in SOURCES for cell in CELLS}
        if set(self.variants)!=expected: raise ValueError('Unexpected mixed input inventory')
        for vid,r in self.variants.items():
            if r['variant_id']!=vid or r['file']!=vid+'.png' or r['split']!='development': raise ValueError('Unsafe mixed association')
            c=parent_case(r['source_image_id'],r['noise_type'],r['intensity_type'],r['severity'],self.sources[r['source_image_id']])
            parent=self.original.variants[c.variant_id]
            from degradation import PRESETS
            from generate_degradations import effective_seed
            expected=dict(source_image_id=c.source_id,noise_type=r['noise_type'],intensity_type=r['intensity_type'],severity=c.severity,
                document_id=parent['document_id'],source_path=parent['source_path'],parent_path=parent['output_path'],
                parent_variant_id=c.variant_id,parameters={'intensity':PRESETS[r['intensity_type']][c.severity],
                    'noise':PRESETS[r['noise_type']][c.severity]},generation_order=['intensity','noise'],
                master_seed=42,effective_seed=effective_seed(c.source_id,r['noise_type']),width=c.width,height=c.height,dtype='uint8')
            if variant_id(c.source_id,r['noise_type'],r['intensity_type'],c.severity)!=vid or any(r.get(k)!=v for k,v in expected.items()):
                raise ValueError('Mixed generation provenance/parameter mismatch')
            if r['source_sha256']!=parent['source_sha256'] or r['parent_sha256']!=parent['output_sha256']:
                raise ValueError('Mixed source/parent hash mismatch')
            self.decode(vid)
        if require_complete:
            from experiments.formal.inputs import read_csv
            from experiments.analyze_formal_experiment_1 import compare_csv
            compare_csv(read_csv(self.path/'combined_manifest.csv'),[self.variants[k] for k in sorted(self.variants)])

    def decode(self,vid):
        import cv2,numpy as np
        from experiments.formal.numerics import pixels
        r=self.variants[vid]; p=self.path/r['file']
        if p.resolve()!=p.absolute() or not p.is_relative_to(self.path): raise ValueError('Redirected mixed input')
        raw=p.read_bytes()
        if digest(raw)!=r['output_sha256']: raise ValueError('Mixed input byte hash mismatch')
        a=cv2.imdecode(np.frombuffer(raw,np.uint8),-1)
        if a is None or a.dtype!=np.uint8 or a.shape!=(r['height'],r['width']) or pixels(a)!=r['output_pixel_sha256']:
            raise ValueError('Mixed input pixel contract mismatch')
        a.flags.writeable=False; return a

    def load(self,case,reference=False):
        if not reference: return self.decode(case.variant_id)
        r=self.variants[case.variant_id]
        return self.original.load(replace(case,variant_id=r['parent_variant_id']),reference=True)

    def manifest(self,cases):
        return dict(mixed_generation_fingerprint=self.identity_hash,
            sources={c.source_id:self.sources[c.source_id] for c in cases},
            variants={c.variant_id:self.variants[c.variant_id] for c in cases})
