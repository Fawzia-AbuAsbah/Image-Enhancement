"""Metadata-only approved matrix and immutable numerical identity."""
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path
import csv
import re

from experiments.formal.design import Case, METRICS, canonical, fingerprint
from app_services.frozen_pipeline import CONFIG_SHA256, frozen_stages
from degradation import PRESETS

ROOT = Path(__file__).resolve().parents[2]
CLEAN = tuple(f'test_clean_{i:03}' for i in range(1, 9))
REAL = ('test_real_001', 'test_real_002')
SINGLES = ('gaussian_noise','salt_and_pepper','low_contrast','uneven_illumination','gaussian_blur')
MIXED = tuple(product(('gaussian_noise','salt_and_pepper'), ('low_contrast','uneven_illumination'), ('moderate','severe')))
CONFIRM = 'AUTHORIZE FROZEN MG EXPERIMENT 5 HELD-OUT READS'


def source_rows(root=ROOT):
    root = Path(root).absolute()
    with (root/'dataset/metadata.csv').open(encoding='utf-8', newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['split']=='testing']
    expected = dict.fromkeys(CLEAN, 'clean') | dict.fromkeys(REAL, 'real_degraded')
    if len(rows)!=10 or {r['image_id'] for r in rows}!=set(expected):
        raise ValueError('Held-out metadata inventory mismatch')
    if len({r['document_id'] for r in rows})!=10:
        raise ValueError('Source documents are not independent IDs')
    for r in rows:
        sid = r['image_id']; relative = f"testing/{expected[sid]}/{sid}.png"
        path = root/'dataset'/relative
        if r['image_type']!=expected[sid] or r['file_path']!=relative or path.resolve()!=path:
            raise ValueError('Unexpected split/path or redirected source')
        if not re.fullmatch('[a-f0-9]{64}', r['sha256']):
            raise ValueError('Invalid stored source hash')
        h,w = int(r['height']),int(r['width'])
        if min(h,w)<7 or max(h,w)>16384 or h*w>10000000:
            raise ValueError('Metadata violates frozen/metric shape contract')
    return {r['image_id']:r for r in sorted(rows,key=lambda r:r['image_id'])}


@dataclass(frozen=True)
class Input:
    source_id: str
    stratum: str
    degradation: str
    severity: str
    noise: str = ''
    intensity: str = ''

    @property
    def key(self):
        return '__'.join((self.source_id,self.stratum,self.degradation,self.severity))

    def record(self): return dict(asdict(self), input_id=self.key)


def inputs(rows):
    result=[]
    for sid in CLEAN:
        result += [Input(sid,'single',m,l) for m in SINGLES for l in ('mild','moderate','severe')]
        result += [Input(sid,'mixed',n+'+'+i,l,n,i) for n,i,l in MIXED]
        result.append(Input(sid,'clean','none','none'))
    result += [Input(sid,'real','unpaired','none') for sid in REAL]
    if set(rows)!=set(CLEAN+REAL): raise ValueError('Unapproved source set')
    return tuple(result)


def stages_record():
    return [dict(method=s.method,parameters=s.params()) for s in frozen_stages()]


def configuration():
    return dict(study='exp5',version=1,frozen_sha256=CONFIG_SHA256,stages=stages_record(),
        clean_ids=list(CLEAN),real_ids=list(REAL),single_presets=PRESETS,mixed=[list(c) for c in MIXED],
        generation_order=['intensity','noise'],master_seed=42,metrics=METRICS,
        warmup=1,repetitions=5,opencv_threads=1,max_representatives=62,max_native_images=124,
        required_available_memory=4*1024**3,required_free_disk=6*1024**3)


def cases(specs, rows, mode='full'):
    result=[]
    parameters=canonical({'stages':stages_record()})
    for spec in specs:
        r=rows[spec.source_id]
        for candidate in ('baseline','MG'):
            result.append(Case(mode,'exp5',spec.source_id,spec.key,spec.degradation,spec.severity,
                candidate,'baseline' if candidate=='baseline' else 'pipeline',
                '{}' if candidate=='baseline' else parameters,int(r['width']),int(r['height'])))
    if len({c.case_id for c in result})!=len(result): raise ValueError('Duplicate cases')
    return result


def counts(specs):
    n=len(specs)
    return dict(inputs=n,records=2*n,baselines=n,processed=n,paired_records=2*sum(s.stratum!='real' for s in specs),
                unpaired_records=2*sum(s.stratum=='real' for s in specs),timing_samples=5*n,
                benchmark_calls=6*n,primitive_calls=12*n)
