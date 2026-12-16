"""Canonical path allowlists and frozen byte provenance; no held-out decoding."""
import csv
import hashlib
from pathlib import Path
import sys

from .design import DATA_HASH, VARIANT_HASH, SOURCES

ROOT = Path(__file__).resolve().parents[2]

def digest(data): return hashlib.sha256(data).hexdigest()

def file_hash(path): return digest(path.read_bytes())

def read_csv(path):
    with path.open(encoding='utf-8',newline='') as stream: return list(csv.DictReader(stream))

class HeldoutGuard:
    """Install before imports/reads in CLI; tests may intentionally exercise denial."""
    def __init__(self, root=ROOT):
        self.root=Path(root).resolve()
        self.held=self.root/'dataset/testing'
        self.denied=[]
        self.reads=set()
        self.active=True

    def hook(self,event,args):
        if not self.active or event!='open' or not isinstance(args[0],(str,bytes,Path)): return
        import os
        path=Path(os.fsdecode(args[0])).absolute()
        # Resolve links too, before the content open; pathlib resolution reads no file bytes.
        if path.is_relative_to(self.held) or path.resolve().is_relative_to(self.held):
            self.denied.append(str(path))
            raise PermissionError('Held-out content access forbidden')
        if path.is_relative_to(self.root/'dataset/development') or path.is_relative_to(self.root/'outputs/degradations/development'):
            self.reads.add(path.relative_to(self.root).as_posix())

    def install(self): sys.addaudithook(self.hook); return self

    def report(self): return {'denied_attempts':self.denied,'development_paths_read':sorted(self.reads)}

def confined(root, relative, prefix):
    root=Path(root).resolve()
    path=root/relative
    if not isinstance(relative,str) or '\\' in relative or not relative.startswith(prefix+'/'):
        raise ValueError('Path is outside the development allowlist')
    if path.absolute()!=path.resolve() or not path.resolve().is_relative_to(root/prefix):
        raise ValueError('Redirected or traversing development path')
    return path

class Catalog:
    def __init__(self,root=ROOT):
        self.root=Path(root).resolve()
        if file_hash(self.root/'dataset/metadata.csv')!=DATA_HASH or file_hash(self.root/'outputs/degradations/degradation_metadata.csv')!=VARIANT_HASH:
            raise ValueError('Frozen metadata mismatch')
        source_rows=read_csv(self.root/'dataset/metadata.csv')
        self.sources={r['image_id']:r for r in source_rows if r['split']=='development' and r['image_type']=='clean'}
        if set(self.sources)!=set(SOURCES): raise ValueError('Development reference inventory mismatch')
        from generate_degradations import case
        from degradation import METHODS,LEVELS
        expected={r['variant_id']:r for src in self.sources.values() for m in METHODS for lev in LEVELS for r in [case(src,m,lev)]}
        records=read_csv(self.root/'outputs/degradations/degradation_metadata.csv')
        self.variants={r['variant_id']:r for r in records}
        if len(records)!=240 or set(self.variants)!=set(expected): raise ValueError('Variant inventory mismatch')
        for k,r in self.variants.items():
            if any(r[a]!=b for a,b in expected[k].items()): raise ValueError('Variant association/preset mismatch: '+k)
            confined(self.root,r['source_path'],'dataset/development/clean')
            confined(self.root,r['output_path'],'outputs/degradations/development')

    def load(self,case,reference=False):
        import cv2
        import numpy as np
        r=self.variants[case.variant_id]
        relative=r['source_path'] if reference else r['output_path']
        prefix='dataset/development/clean' if reference else 'outputs/degradations/development'
        path=confined(self.root,relative,prefix)
        raw=path.read_bytes()
        expected=r['source_sha256'] if reference else r['output_sha256']
        if digest(raw)!=expected: raise ValueError('Input byte hash mismatch: '+relative)
        image=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
        if image is None or image.shape!=(case.height,case.width) or image.dtype!=np.uint8:
            raise ValueError('Native image contract mismatch')
        image.flags.writeable=False
        return image

    def manifest(self,cases):
        return {'sources':{c.source_id:self.sources[c.source_id] for c in cases},
                'variants':{c.variant_id:self.variants[c.variant_id] for c in cases},
                'dataset_metadata_sha256':DATA_HASH,'variant_metadata_sha256':VARIANT_HASH}
