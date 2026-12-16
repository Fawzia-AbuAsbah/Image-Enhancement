"""Frozen Exp4 matrix, stage definitions and deterministic metadata-only planning."""
from itertools import product
import random
from experiments.formal.design import Case, SOURCES, METRICS, canonical

ORDERS=('MGS','MSG','SMG')
PAIRS=('MG','MS','SM','GS','SG')
CONFIGS=('M','G','S')+PAIRS+ORDERS
CELLS=tuple(sorted(product(('gaussian_noise','salt_and_pepper'),('low_contrast','uneven_illumination'),('moderate','severe'))))
SMOKE=(('dev_clean_002','gaussian_noise','low_contrast','moderate'),
       ('dev_clean_014','salt_and_pepper','uneven_illumination','severe'))
PARAMETERS={'M':('median',{'kernel_size':3}),'G':('gamma',{'gamma':.5}),'S':('contrast_stretching',{})}
MARGINS=dict(min_gain=.005,cell_ssim=-.010,cell_edge=-.020,cell_psnr=-.5,
             simple_ssim=.005,simple_psnr=.5,simple_edge=.010)

def configuration():
    return dict(study='exp4',version=1,source_ids=list(SOURCES),cells=[list(c) for c in CELLS],
        orders=list(ORDERS),controls=list(CONFIGS[:8]),stages=PARAMETERS,metrics=METRICS,
        margins=MARGINS,master_seed=42,order_seed=42,generation_order=['intensity','noise'],
        warmup=1,repetitions=5,opencv_threads=1,expected_records=1536,
        retention=dict(max_triples=37,max_native_images=157,anchor_inputs=[
            ['dev_clean_002','gaussian_noise','low_contrast','moderate'],
            ['dev_clean_008','salt_and_pepper','uneven_illumination','severe'],
            ['dev_clean_012','salt_and_pepper','low_contrast','moderate']]))

def variant_id(sid,noise,intensity,level): return '__'.join((sid,noise,intensity,level))

def stage_records(order):
    return [dict(method=PARAMETERS[s][0],parameters=PARAMETERS[s][1]) for s in order]

def plan(catalog,mode):
    if mode not in ('full','smoke'): raise ValueError('Explicit full or smoke mode required')
    rng=random.Random(42); ids=list(SOURCES if mode=='full' else sorted({c[0] for c in SMOKE})); rng.shuffle(ids)
    cases=[]
    for sid in ids:
        cells=list(CELLS if mode=='full' else [c[1:] for c in SMOKE if c[0]==sid]); rng.shuffle(cells)
        for noise,intensity,level in cells:
            vid=variant_id(sid,noise,intensity,level); v=catalog.variants[vid]
            options=sorted(CONFIGS); rng.shuffle(options)
            for order in ['baseline']+options:
                cases.append(Case(mode,'exp4',sid,vid,noise+'+'+intensity,level,order,
                    'baseline' if order=='baseline' else 'pipeline',
                    canonical({} if order=='baseline' else {'stages':stage_records(order)}),int(v['width']),int(v['height'])))
    expected=1536 if mode=='full' else 24
    if len(cases)!=expected or len({c.case_id for c in cases})!=expected: raise ValueError('Matrix inventory mismatch')
    return cases

def counts(cases):
    processed=sum(c.method!='baseline' for c in cases)
    return dict(records=len(cases),baselines=len(cases)-processed,processed=processed,
        measured_samples=processed*5,successful_sequence_calls=processed*6,
        primitive_invocations=sum(len(c.config_id)*6 for c in cases if c.method!='baseline'))
