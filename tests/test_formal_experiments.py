"""Synthetic/metadata-only checks; no held-out image content or full experiment."""
from dataclasses import replace
import json
from pathlib import Path
import sys

import numpy as np
import pytest
import evaluation as ev
from experiments.formal import checkpoint as cp
from experiments.formal.design import (Case, SOURCES, PILOT_SOURCES, candidates,canonical,
    cutoff,default_config,fingerprint,load_config,plan,validate_config)
from experiments.formal.inputs import Catalog,HeldoutGuard,ROOT,confined
from experiments.formal import numerics

@pytest.fixture(scope='module')
def catalog(): return Catalog()

@pytest.mark.parametrize('study,total,base,rest', [('exp1',768,96,672),('exp3',1536,96,1440)])
def test_full_inventory(catalog,study,total,base,rest):
    cfg=load_config(ROOT/'experiments/formal/configs'/f'{study}.json')
    cases=plan(cfg,catalog,'full')
    assert len(cases)==total
    assert sum(c.method=='baseline' for c in cases)==base
    assert sum(c.method!='baseline' for c in cases)==rest
    assert set(c.source_id for c in cases)==set(SOURCES)
    assert len({c.case_id for c in cases})==total
    assert cases==plan(cfg,catalog,'full')
    for c in cases:
        if c.c is not None:
            assert c.resolved_cutoff==(c.c/700)*min(c.height,c.width)
            assert c.parameters=={'cutoff':c.resolved_cutoff,'filter_type':c.method}
    if study=='exp3':
        assert sum(c.method in ('mean','median','gaussian') for c in cases)==864
        assert sum(c.c is not None for c in cases)==576
        assert not any('highpass' in c.method for c in cases)

def test_pilot_matrix(catalog):
    cases=[c for s in ('exp1','exp3') for c in plan(default_config(s),catalog,'pilot')]
    assert len(cases)==144
    assert sum(c.method=='baseline' for c in cases)==12
    assert sum(c.method!='baseline' for c in cases)*5==660
    assert sum(c.method!='baseline' for c in cases)*6==792
    assert {c.source_id for c in cases}==set(PILOT_SOURCES)
    assert {(c.degradation,c.severity) for c in cases}=={
        ('low_contrast','moderate'),('uneven_illumination','severe'),
        ('gaussian_noise','moderate'),('salt_and_pepper','severe')}
    assert sum(c.c is not None for c in cases)==36
    full={c.case_id for s in ('exp1','exp3') for c in plan(default_config(s),catalog,'full')}
    assert not full.intersection(c.case_id for c in cases)

def test_parameter_grids():
    assert [p['gamma'] for _,m,p in candidates('exp1') if m=='gamma']==[.5,.8,1.,1.5,2.]
    assert len(candidates('exp1'))==7 and len(candidates('exp3'))==15
    for m in ('mean','median','gaussian'):
        assert [p['kernel_size'] for _,method,p in candidates('exp3') if method==m]==[3,5,7]

@pytest.mark.parametrize('shape', [(900,700),(3295,2551),(1739,1171)])
@pytest.mark.parametrize('c',[40,80,160])
def test_cutoff_policy(shape,c): assert cutoff(shape,c)==c/700*min(shape)

@pytest.mark.parametrize('shape,c',[((0,10),40),((10,10),True),((10,10),41),((10.,10),40)])
def test_cutoff_invalid(shape,c):
    with pytest.raises(ValueError): cutoff(shape,c)

@pytest.mark.parametrize('field,value',[('source_ids',['test_clean_001']),('order_seed',True),
    ('timing',{'warmup':0,'repetitions':1,'opencv_threads':1}),('extra','unknown')])
def test_config_rejects_unapproved(field,value):
    config=default_config('exp1'); config[field]=value
    with pytest.raises(ValueError): validate_config(config)

def test_json_duplicate_fields_rejected(tmp_path):
    path=tmp_path/'config.json'; path.write_text('{"study":"exp1","study":"exp3"}')
    with pytest.raises(ValueError,match='Duplicate'): load_config(path)

@pytest.mark.parametrize('path',['dataset/testing/clean/x.png','dataset/development/clean/../../testing/x.png',
    '../dataset/development/clean/x.png','dataset\\development\\clean\\x.png'])
def test_heldout_and_traversal_rejected(tmp_path,path):
    with pytest.raises(ValueError): confined(tmp_path,path,'dataset/development/clean')

def test_guard_rejects_before_open(tmp_path):
    # Calls the hook with a hypothetical path. It NEVER opens a real held-out file.
    guard=HeldoutGuard(tmp_path)
    with pytest.raises(PermissionError): guard.hook('open',(str(tmp_path/'dataset/testing/never-open.png'),'r',0))
    assert len(guard.denied)==1

@pytest.fixture
def synthetic():
    ref=np.tile(np.arange(16,dtype=np.uint8)*16,(16,1))
    image=ref.copy(); image[4,4]=255
    ref.flags.writeable=image.flags.writeable=False
    return ref,image

def small_case(method='gamma',params=None):
    return Case('pilot','exp1','dev_clean_002','dev_clean_002__low_contrast__moderate',
        'low_contrast','moderate','gamma_1',method,canonical(params if params is not None else {'gamma':1.}),16,16)

def measured(case,synthetic):
    ref,image=synthetic
    return numerics.measure(case,ref,ev.sobel_edges(ref),image,None,'test-env','attempt')

def test_metric_dispatch_and_immutability(monkeypatch,synthetic):
    calls=[]; original=ev.evaluate_image
    def wrapped(*args): calls.append(1); return original(*args)
    monkeypatch.setattr(ev,'evaluate_image',wrapped)
    ref,image=synthetic; before=(ref.copy(),image.copy())
    row,times,out=measured(small_case(),synthetic)
    assert len(calls)==1 and len(times)==5
    expected=original(ref,image)
    assert row['mse']==expected['mse'] and row['ssim']==expected['ssim'] and row['psnr_db']==expected['psnr']
    for t in (0,1): assert row[f'edge_f1_t{t}']==ev.calculate_edge_metrics(ref,image,tolerance=t)['edge_f1']
    np.testing.assert_array_equal(image,before[1]); np.testing.assert_array_equal(ref,before[0])
    np.testing.assert_array_equal(out,image)

def test_exact_six_algorithm_calls(monkeypatch,synthetic):
    calls=[]
    def fn(image,**kw): calls.append(1); return image.copy()
    monkeypatch.setitem(numerics.FUNCTIONS,'gamma',fn)
    row,times,_=measured(small_case(),synthetic)
    assert len(calls)==6 and len(times)==5
    assert all(s['measurement_origin']=='new' for s in times)

def test_baseline_is_untimed(synthetic):
    row,times,_=measured(small_case('baseline',{}),synthetic)
    assert times==[] and row['runtime_median_ms'] is None

def test_checkpoint_resume_duplicate_and_config(tmp_path,synthetic):
    c=small_case(); row,samples,_=measured(c,synthetic)
    with cp.Store(tmp_path,{'config':'A'},[c]) as store:
        store.commit(row,samples)
        with pytest.raises(ValueError,match='Duplicate'): store.commit(row,samples)
    with cp.Store(tmp_path,{'config':'A'},[c],resume=True) as store:
        assert list(store.rows)==[c.case_id]
        store.projections(); first=(tmp_path/'raw_results.csv').read_bytes()
        store.projections(); assert (tmp_path/'raw_results.csv').read_bytes()==first
    with pytest.raises(ValueError,match='mismatch'):
        with cp.Store(tmp_path,{'config':'B'},[c],resume=True): pass

def test_corrupt_checkpoint(tmp_path,synthetic):
    c=small_case(); row,samples,_=measured(c,synthetic)
    with cp.Store(tmp_path,{},[c]) as store: store.commit(row,samples)
    path=tmp_path/'checkpoints'/cp.Store.filename(c.case_id)
    bundle=cp.read_json(path); bundle['payload']['row']['mse']=100
    cp.atomic_json(path,bundle)
    with pytest.raises(ValueError,match='checksum'):
        with cp.Store(tmp_path,{},[c],resume=True): pass

def test_semantically_corrupt_samples(tmp_path,synthetic):
    c=small_case(); row,samples,_=measured(c,synthetic)
    with cp.Store(tmp_path,{},[c]) as store:
        with pytest.raises(ValueError,match='Incomplete'): store.commit(row,samples[:-1])

def test_incomplete_temp_is_quarantined(tmp_path):
    c=small_case()
    with cp.Store(tmp_path,{},[c]): pass
    (tmp_path/'checkpoints'/'interrupted.json.part').write_text('partial')
    with cp.Store(tmp_path,{},[c],resume=True) as store: assert not store.rows
    assert len(list((tmp_path/'quarantine').iterdir()))==1

def test_complete_run_and_active_lock_rejected(tmp_path):
    c=small_case()
    with cp.Store(tmp_path,{},[c]) as store:
        with pytest.raises(ValueError,match='locked'):
            with cp.Store(tmp_path,{},[c],resume=True): pass
        store.manifest['status']='complete'; store.save()
    with pytest.raises(ValueError,match='immutable'):
        with cp.Store(tmp_path,{},[c],resume=True): pass

def test_full_is_explicit_before_import_or_run(monkeypatch):
    from experiments.formal.__main__ import main
    with pytest.raises(SystemExit) as exc: main(['full','--study','exp1','--output','unused'])
    assert exc.value.code==2

def test_import_does_not_execute(monkeypatch):
    import importlib
    from experiments.formal import runner
    monkeypatch.setattr(runner,'execute',lambda *a,**k:pytest.fail('Import executed a run'))
    import experiments.formal.__main__ as cli
    importlib.reload(cli)

def test_select_and_export_reproduction(tmp_path,synthetic,monkeypatch):
    from experiments.formal import exports
    c=small_case(); row,samples,_=measured(c,synthetic)
    class FakeCatalog:
        def load(self,case,reference=False): return synthetic[0 if reference else 1]
    monkeypatch.setattr(exports,'select',lambda rows,mode:{c.case_id:['synthetic_selected']})
    with cp.Store(tmp_path,{},[c]) as store:
        store.commit(row,samples)
        exports.export_representatives(store,FakeCatalog(),[c],'pilot')
    summary=cp.read_json(tmp_path/'export_summary.json')
    assert summary['selected_outputs']==1 and summary['pixel_reproduction']=='passed'
    import cv2
    png=next((tmp_path/'representatives').glob('[0-9a-f]'*64+'.png'))
    restored=cv2.imdecode(np.frombuffer(png.read_bytes(),np.uint8),-1)
    assert numerics.pixels(restored)==row['output_pixel_sha256']

def test_pilot_selection_has_exact_calibration_set(catalog):
    from experiments.formal.exports import select
    cases=[c for s in ('exp1','exp3') for c in plan(default_config(s),catalog,'pilot')]
    rows=[dict(case_id=c.case_id,record_type='baseline' if c.method=='baseline' else 'restoration',
        study=c.study,source_image_id=c.source_id,degradation_type=c.degradation,severity=c.severity) for c in cases]
    assert len(select(rows,'pilot'))==22

def test_strict_infinite_and_nan_serialization():
    assert cp.json_safe({'x':float('inf'),'y':float('-inf')})=={'x':'inf','y':'-inf'}
    with pytest.raises(ValueError,match='NaN'): cp.json_safe(float('nan'))

def test_nested_metric_config_is_not_shared():
    config=default_config('exp1'); config['metrics']['ssim']['win_size']=3
    with pytest.raises(ValueError): validate_config(config)

def test_engine_midcase_failure_and_resume(tmp_path,monkeypatch,catalog,synthetic):
    """Execute only tiny synthetic fixtures, with the complete pilot key inventory."""
    from experiments.formal import runner
    from experiments.formal.runtime import THREAD_VARIABLES
    plans={s:[replace(c,width=16,height=16) for c in plan(default_config(s),catalog,'pilot')] for s in ('exp1','exp3')}
    monkeypatch.setattr(runner,'plan',lambda cfg,cat,mode:plans[cfg['study']])
    monkeypatch.setattr(runner,'environment',lambda:{'opencv_threads':1,'thread_environment':{k:'1' for k in THREAD_VARIABLES}})
    class Monitor:
        samples=[{'peak_working_set_bytes':1}]
        def __enter__(self): return self
        def __exit__(self,*a): pass
    monkeypatch.setattr(runner,'MemoryMonitor',Monitor)
    class FakeCatalog:
        root=tmp_path
        variants=catalog.variants
        def manifest(self,cases): return {'synthetic':True}
        def load(self,case,reference=False): return synthetic[0 if reference else 1]
    calls=[]
    def fail_midcall(image,**parameters):
        calls.append(1)
        if len(calls)==8: raise RuntimeError('controlled in-flight failure')
        return image.copy()
    for method in numerics.FUNCTIONS: monkeypatch.setitem(numerics.FUNCTIONS,method,fail_midcall)
    out=tmp_path/'outputs/formal_experiments/pilot/synthetic'
    cfgs=[default_config(s) for s in ('exp1','exp3')]
    guard=HeldoutGuard(tmp_path)
    with pytest.raises(RuntimeError,match='controlled'):
        runner.execute(cfgs,FakeCatalog(),'pilot',out,guard,export=False)
    state=cp.read_json(out/'run_manifest.json')
    assert state['status']=='failed' and len(state['failures'])==1
    committed={p.name:p.read_bytes() for p in (out/'checkpoints').glob('*.json')}
    assert len(committed)>=2 and not (out/'writer.lock').exists()
    def healthy(image,**params): return image.copy()
    for method in numerics.FUNCTIONS: monkeypatch.setitem(numerics.FUNCTIONS,method,healthy)
    result=runner.execute(cfgs,FakeCatalog(),'pilot',out,guard,resume=True,export=False)
    assert result['completed_records']==144 and result['timing_samples']==660
    assert len(list((out/'checkpoints').glob('*.json')))==144
    assert all((out/'checkpoints'/p).read_bytes()==data for p,data in committed.items())
    assert len(cp.read_json(out/'run_manifest.json')['segments'])==2

def test_inherited_quality_excludes_historical_timing(tmp_path):
    from experiments.formal import history
    receipt=tmp_path/'verified.json'
    cp.atomic_json(receipt,{'status':'passed','historical_files':history.inventory(),
        'contract_hashes':history.contract_hashes(),'guard':{'denied_attempts':[]},
        'dataset_metadata_sha256':history.DATA_HASH,'variant_metadata_sha256':history.VARIANT_HASH})
    quality,_=history.load_quality(receipt)
    assert len(quality)==960
    assert all(not any('runtime' in k for k in entry['scores']) for entry in quality.values())
    assert all(len(entry['pixel_hash'])==64 and entry['historical_case_id'] for entry in quality.values())
    report=cp.read_json(receipt); report['contract_hashes']['evaluation.py']='changed'
    cp.atomic_json(receipt,report)
    with pytest.raises(ValueError,match='contract changed'): history.load_quality(receipt)

def test_cost_estimator_refuses_incomplete_pilot(tmp_path):
    from experiments.formal.estimate import estimate
    cp.atomic_json(tmp_path/'run_manifest.json',{'status':'interrupted','identity':{'mode':'pilot'}})
    with pytest.raises(ValueError,match='Completed isolated pilot'): estimate(tmp_path,tmp_path/'unused.json')

def test_formal_visual_selection_objective_and_deterministic():
    from experiments.formal.exports import select
    def row(cid,method,k,ssim,psnr,f1):
        return dict(case_id=cid,record_type='restoration',study='exp3',source_image_id='dev_clean_014',
            input_variant_id='variant',degradation_type='gaussian_noise',severity='severe',
            processing_method=method,config_id=f'{method}_{k}',c=None,
            delta_ssim=ssim,delta_psnr_db=psnr,delta_edge_f1_t0=f1-.8,
            psnr_db=30+psnr,edge_f1_t0=f1,edge_f1_t1=.95)
    data=[row('first','mean',3,.1,-1,.85),row('last','mean',7,.2,1,.6),row('other','median',3,-.1,-2,.5)]
    selected=select(data,'full')
    assert selected==select(list(reversed(data)),'full')
    assert 'kernel_loss_paired_k3' in selected['first'] and 'kernel_loss_k7' in selected['last']
    assert 'failure_min_ssim_gain' in selected['other']
    assert 'psnr_loss_despite_ssim_gain' in selected['first']
