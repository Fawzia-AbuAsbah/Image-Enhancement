"""Frozen scientific designs and metadata-only deterministic planning."""
from dataclasses import asdict, dataclass
import hashlib
import json
import random

DATA_HASH = '1de7da5ea17e4db930e34fb8e1fa50ca636c7c49c3514a9bae24f39064bf682e'
VARIANT_HASH = 'bfdbe7b5274c4bcb2c9a26b8e53403da47885bedb035ad97a730385e936bf712'
SOURCES = tuple(f'dev_clean_{i:03}' for i in range(1, 17))
PILOT_SOURCES = ('dev_clean_002', 'dev_clean_008', 'dev_clean_014')
LEVELS = ('mild', 'moderate', 'severe')
PILOT_INPUTS = {'exp1': (('low_contrast', 'moderate'), ('uneven_illumination', 'severe')),
                'exp3': (('gaussian_noise', 'moderate'), ('salt_and_pepper', 'severe'))}
METRICS = {'ssim': {'win_size': 7, 'data_range': 255, 'channel_axis': None,
                   'gaussian_weights': False, 'use_sample_covariance': True, 'K1': .01, 'K2': .03},
           'edge': {'threshold': 50.0, 'sobel': 3, 'border': 'REFLECT_101', 'tolerances': [0, 1]}}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)

def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def candidates(study):
    if study == 'exp1':
        return [(f'gamma_{g:g}', 'gamma', {'gamma': g}) for g in (.5, .8, 1., 1.5, 2.)] + [
            ('contrast_stretching', 'contrast_stretching', {}),
            ('histogram_equalization', 'histogram_equalization', {})]
    if study == 'exp3':
        return [(f'{m}_{k}', m, dict(kernel_size=k, **({'sigma': 0.0} if m == 'gaussian' else {})))
                for m in ('mean', 'median', 'gaussian') for k in (3, 5, 7)] + [
            (f'{m}_{c}', m, {'c': c}) for m in ('ideal_lowpass', 'gaussian_lowpass') for c in (40, 80, 160)]
    raise ValueError('Study must be exp1 or exp3')

def default_config(study):
    return dict(schema_version=1, study=study, split='development', source_ids=list(SOURCES),
                metadata_sha256={'dataset': DATA_HASH, 'variants': VARIANT_HASH},
                levels=list(LEVELS), degradations=[p[0] for p in PILOT_INPUTS[study]],
                candidates=[dict(config_id=i, method=m, parameters=p) for i, m, p in candidates(study)],
                cutoff_policy={'formula': '(c/700)*min(H,W)', 'reference_extent': 700, 'values': [40,80,160]},
                metrics=json.loads(canonical(METRICS)), timing={'warmup': 1, 'repetitions': 5, 'opencv_threads': 1},
                order_seed=42, quality_reuse='verified_CE2_for_full_exp3',
                retention='protocol_representatives', expected_records=768 if study=='exp1' else 1536)

def validate_config(config):
    if not isinstance(config, dict) or config.get('study') not in ('exp1','exp3'):
        raise ValueError('Invalid study configuration')
    if canonical(config) != canonical(default_config(config['study'])):
        raise ValueError('Configuration differs from the approved frozen design')
    return config

def load_config(path):
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result: raise ValueError('Duplicate configuration field: '+k)
            result[k]=v
        return result
    return validate_config(json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique))

def cutoff(shape, c):
    if type(c) not in (int, float) or c not in (40,80,160):
        raise ValueError('Unapproved relative cutoff')
    if len(shape)!=2 or any(type(n) is not int or n<=0 for n in shape):
        raise ValueError('Invalid native shape')
    return (c / 700) * min(shape)

@dataclass(frozen=True)
class Case:
    mode: str
    study: str
    source_id: str
    variant_id: str
    degradation: str
    severity: str
    config_id: str
    method: str
    parameters_json: str
    width: int
    height: int
    c: int | None = None
    resolved_cutoff: float | None = None

    @property
    def case_id(self):
        return '__'.join((self.mode, self.study, self.variant_id, self.config_id))

    @property
    def parameters(self): return json.loads(self.parameters_json)

    def record(self): return dict(asdict(self), case_id=self.case_id)

def plan(config, catalog, mode):
    validate_config(config)
    if mode not in ('pilot','full'): raise ValueError('Invalid execution mode')
    study=config['study']
    rng=random.Random(42)
    ids=list(PILOT_SOURCES if mode=='pilot' else SOURCES)
    rng.shuffle(ids)
    result=[]
    for sid in ids:
        pairs=list(PILOT_INPUTS[study] if mode=='pilot' else
                   ((d,s) for d in config['degradations'] for s in LEVELS))
        rng.shuffle(pairs)
        for d,s in pairs:
            v=catalog.variants[f'{sid}__{d}__{s}']
            shape=(int(v['height']),int(v['width']))
            options=candidates(study)
            rng.shuffle(options)
            for cid,method,params in [('baseline','baseline',{})]+options:
                c=params.get('c')
                actual={'cutoff':cutoff(shape,c), 'filter_type':method} if c is not None else params
                result.append(Case(mode,study,sid,v['variant_id'],d,s,cid,method,canonical(actual),
                                   shape[1],shape[0],c,cutoff(shape,c) if c is not None else None))
    expected=(48 if study=='exp1' else 96) if mode=='pilot' else config['expected_records']
    if len(result)!=expected or len({x.case_id for x in result})!=expected:
        raise ValueError('Incomplete or duplicate design')
    return result
