"""Exp4 design/recovery/selection contracts; synthetic arrays and metadata only."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import evaluation as ev
from experiments.formal.design import SOURCES,canonical,fingerprint
from experiments.formal.inputs import HeldoutGuard,ROOT
from experiments.formal.checkpoint import read_json
from experiments.controlled4 import design as d,analysis as a,runner as r,inputs as mi
from experiments.controlled4.exports import selection


def metadata():
    return SimpleNamespace(variants={d.variant_id(sid,*cell):{'width':17,'height':19} for sid in SOURCES for cell in d.CELLS})


def test_matrix_schedule_and_all_stage_deletions():
    full=d.plan(metadata(),'full'); smoke=d.plan(metadata(),'smoke')
    assert d.counts(full)==dict(records=1536,baselines=128,processed=1408,measured_samples=7040,successful_sequence_calls=8448,primitive_invocations=16896)
    assert d.counts(smoke)['records']==24 and d.counts(smoke)['measured_samples']==110
    assert full==d.plan(metadata(),'full') and len({c.case_id for c in full})==1536
    assert not {c.case_id for c in full}&{c.case_id for c in smoke}
    assert {x for order in d.ORDERS for x in a.proper(order)}==set(d.PAIRS)
    for c in full:
        if c.method!='baseline': assert c.parameters['stages']==d.stage_records(c.config_id)


@pytest.mark.parametrize('noise',['gaussian_noise','salt_and_pepper'])
@pytest.mark.parametrize('level',['moderate','severe'])
def test_generation_order_seeds_and_reproducibility(noise,level):
    from degradation import METHODS,PRESETS
    from generate_degradations import effective_seed
    clean=np.arange(17*19,dtype=np.uint16).reshape(19,17).astype(np.uint8)
    parent=METHODS['low_contrast'](clean,**PRESETS['low_contrast'][level])
    first=mi.mixed_pixels(parent,'dev_clean_002',noise,level)
    second=mi.mixed_pixels(parent,'dev_clean_002',noise,level)
    expected=METHODS[noise](parent,**PRESETS[noise][level],seed=effective_seed('dev_clean_002',noise))
    np.testing.assert_array_equal(first,second); np.testing.assert_array_equal(first,expected)
    assert first.dtype==np.uint8 and first.shape==clean.shape
    reverse=METHODS['low_contrast'](METHODS[noise](clean,**PRESETS[noise][level],seed=effective_seed('dev_clean_002',noise)),**PRESETS['low_contrast'][level])
    assert not np.array_equal(first,reverse)
    assert effective_seed('dev_clean_002',noise)!=effective_seed('dev_clean_003',noise)


@pytest.mark.parametrize('order',d.CONFIGS)
def test_canonical_stage_order_and_streamed_production_equivalence(order):
    from app_services.pipeline import run,Stage
    image=np.random.default_rng(42).integers(10,230,size=(19,17),dtype=np.uint8)
    expected=run(image,[Stage(str(i),method,parameters=params) for i,s in enumerate(order) for method,params in [d.PARAMETERS[s]]])
    np.testing.assert_array_equal(r.sequence(image,order),expected.final)
    got=list(r.sequence(image,order,iterate=True))
    assert len(got)==len(order)
    for left,right in zip(got,expected.images): np.testing.assert_array_equal(left,right)


def test_gamma_median_commute_but_not_all_orders_forced_distinct():
    image=np.random.default_rng(8).integers(0,256,size=(19,17),dtype=np.uint8)
    np.testing.assert_array_equal(r.sequence(image,'MG'),r.sequence(image,'GM'))
    np.testing.assert_array_equal(r.sequence(image,'MGS'),r.sequence(image,'GMS'))


def measured(order='MGS'):
    case=next(c for c in d.plan(metadata(),'smoke') if c.config_id==order)
    clean=np.arange(19*17,dtype=np.uint16).reshape(19,17).astype(np.uint8)
    image=(clean//2+64).astype(np.uint8); edges=ev.sobel_edges(clean)
    basecase=replace(case,config_id='baseline',method='baseline',parameters_json='{}')
    base,_,=r.measure(basecase,clean,edges,image,None,'env','base')
    return case,r.measure(case,clean,edges,image,base,'env','attempt')


def test_whole_sequence_warmup_five_samples_and_stage_hashes(monkeypatch):
    original=r.iterate; calls=[]
    def spy(image,functions): calls.append(image.copy()); yield from original(image,functions)
    monkeypatch.setattr(r,'iterate',spy)
    case,(row,samples)=measured()
    assert len(calls)==6 and len(samples)==5
    assert len(row['stage_pixel_sha256'])==3 and row['stage_pixel_sha256'][-1]==row['output_pixel_sha256']
    assert all(np.array_equal(calls[0],im) for im in calls)
    assert all(s['measurement_origin']=='new' and s['environment_id']=='env' for s in samples)
    assert row['quality_origin']=='new' and row['reference_status']=='available'


def test_atomic_recovery_duplicate_checksum_and_identity(tmp_path):
    case,(row,samples)=measured('MG'); path=tmp_path/'run'; identity={'config':'approved'}
    with r.StageStore(path,identity,[case]) as store:
        store.commit(row,samples)
        with pytest.raises(ValueError,match='Duplicate'): store.commit(row,samples)
    (path/'checkpoints'/'partial.json.part').write_text('partial')
    with r.StageStore(path,identity,[case],True) as store:
        assert len(store.rows)==1 and list((path/'quarantine').iterdir())
    with pytest.raises(ValueError,match='mismatch'):
        with r.StageStore(path,{'config':'changed'},[case],True): pass
    checkpoint=next((path/'checkpoints').glob('*.json')); bundle=read_json(checkpoint)
    bundle['payload']['row']['mse']+=1; checkpoint.write_text(json.dumps(bundle))
    with pytest.raises(ValueError,match='checksum'):
        with r.StageStore(path,identity,[case],True): pass
    assert not (path/'writer.lock').exists()


def test_incomplete_timing_and_hash_or_provenance_are_rejected(tmp_path):
    case,(row,samples)=measured('MG'); store=r.StageStore(tmp_path/'run',{},[case])
    for badrow,badsamples in [(row,samples[:4]),(dict(row,stage_pixel_sha256=[]),samples),
        (dict(row,quality_origin='historical'),samples),
        (row,[dict(s,environment_id='wrong') for s in samples])]:
        with pytest.raises(ValueError): store.validate({'row':badrow,'samples':badsamples},case)


def observations():
    rows=[]
    for doc in SOURCES:
        for noise,intensity,severity in d.CELLS:
            for config in ('baseline',)+d.CONFIGS:
                rows.append(dict(source_image_id=doc,noise_type=noise,intensity_type=intensity,severity=severity,
                    degradation_type=noise+'+'+intensity,input_variant_id=d.variant_id(doc,noise,intensity,severity),
                    config_id=config,case_id='__'.join((doc,noise,intensity,severity,config)),case_status='success',
                    record_type='baseline' if config=='baseline' else 'restoration',mse=100.,psnr_db=20.,
                    ssim=.5 if config=='baseline' else .6,edge_f1_t0=.8,edge_f1_t1=.95,tolerance_gap=.15,
                    runtime_median_ms=None if config=='baseline' else len(config)*10.,
                    **{'delta_'+m:0. for m in a.QUALITY}))
    return rows


def update(rows,config,**values):
    for row in rows:
        if row['config_id']==config: row.update(values)


def test_selection_simplifies_and_never_freezes():
    rows=observations(); result=a.review_decision(rows)
    assert result['primary']['candidate']=='G'  # stable ID among identical single controls
    assert not result['sensitivity_changed'] and not result['automatic_freeze'] and result['freeze_blocked']


def test_justified_triple_can_advance_but_harm_blocks_it():
    rows=observations(); update(rows,'MGS',ssim=.7)
    assert a.decision(rows,SOURCES)['candidate']=='MGS'
    for row in rows:
        if row['config_id']=='MGS' and a.cell(row)==d.CELLS[0]: row['edge_f1_t0']=.77
    result=a.decision(rows,SOURCES)
    assert result['candidate']!='MGS'
    assert not next(x for x in result['assessments'] if x['config_id']=='MGS')['eligible']


@pytest.mark.parametrize('field,value',[('ssim',.48),('edge_f1_t0',.77),('psnr_db',19.4)])
def test_cell_harm_cannot_be_hidden_by_pooled_gains(field,value):
    rows=observations(); update(rows,'G',ssim=.9)
    for row in rows:
        if row['config_id']=='G' and a.cell(row)==d.CELLS[-1]: row[field]=value
    result=a.decision(rows,SOURCES)
    assert not next(x for x in result['assessments'] if x['config_id']=='G')['eligible']


def test_rejection_missing_nonfinite_and_no_improvement():
    rows=observations(); assert a.decision(rows[:-1],SOURCES)['status']=='blocked'
    assert a.decision(rows+[rows[0]],SOURCES)['status']=='blocked'
    rows[0]['psnr_db']='inf'; assert a.decision(rows,SOURCES)['status']=='blocked'
    rows[0]['psnr_db']=20.; rows[0]['edge_f1_t0']=None; assert a.decision(rows,SOURCES)['status']=='blocked'
    rows=observations()
    for config in d.CONFIGS: update(rows,config,ssim=.501)
    assert a.decision(rows,SOURCES)['candidate']=='baseline'


def test_exact_margin_boundaries_and_simplicity_noninferiority():
    rows=observations(); update(rows,'M',ssim=.605); update(rows,'G',ssim=.6,psnr_db=19.5,edge_f1_t0=.79)
    result=a.decision(rows,SOURCES)
    assert result['candidate']=='M'  # same stage count does not trigger simplicity preference
    update(rows,'MS',ssim=.604)
    assert a.decision(rows,SOURCES)['candidate']=='M'
    for config in d.CONFIGS: update(rows,config,ssim=.505)
    assert a.decision(rows,SOURCES)['candidate']!='baseline'


def test_sensitivity_recomputes_equal_document_means_and_veto():
    rows=observations(); update(rows,'M',ssim=.61)
    for row in rows:
        if row['config_id']=='G': row['ssim']=.9 if row['source_image_id']=='dev_clean_001' else .6
    report=a.review_decision(rows)
    assert report['primary']['candidate']=='G' and report['without_001']['candidate']=='M'
    assert report['sensitivity_changed'] and report['freeze_blocked']
    data=a.tables(rows); assert data['pooled_summary'][0]['documents']==16
    assert data['without_001_pooled_summary'][0]['documents']==15
    assert len(data['paired_differences'])==128*(3+11+9)


def test_representative_bounds_anchors_and_stage_deletions():
    rows=observations(); triples,controls,missing=selection(rows)
    assert len(triples)<=37 and len(triples)*3+len(controls)<=157
    anchor=[r for r in rows if r['source_image_id']=='dev_clean_002' and r['noise_type']=='gaussian_noise' and r['intensity_type']=='low_contrast' and r['severity']=='moderate']
    assert all(r['case_id'] in triples for r in anchor if r['config_id'] in d.ORDERS)
    assert all(r['case_id'] in controls for r in anchor if r['config_id'] in ('M','G','S'))
    assert selection(rows)==selection(list(reversed(rows)))


def test_heldout_rejection_precedes_content_open(tmp_path):
    guard=HeldoutGuard(tmp_path).install()
    try:
        with pytest.raises(PermissionError,match='Held-out'):
            (tmp_path/'dataset/testing/never-created.png').read_bytes()
        assert len(guard.denied)==1
    finally: guard.active=False


def test_output_confinement_and_full_acknowledgement(tmp_path):
    with pytest.raises(ValueError): mi.destination(tmp_path/'historical','full')
    from experiments.controlled4.__main__ import main
    with pytest.raises(SystemExit): main(['full','--inputs','unused','--output','unused'])


def test_mixed_generation_resume_and_tamper_detection(tmp_path,monkeypatch):
    from degradation import METHODS,PRESETS
    clean=np.arange(19*17,dtype=np.uint16).reshape(19,17).astype(np.uint8)
    class Catalog:
        root=tmp_path
        sources={sid:dict(width=17,height=19) for sid in SOURCES}
        variants={f'{sid}__{intensity}__{level}':dict(source_path=f'dataset/development/clean/{sid}.png',
            output_path=f'outputs/degradations/development/{sid}_{intensity}_{level}.png',
            source_sha256='a'*64,output_sha256='b'*64,document_id=sid)
            for sid in SOURCES for intensity in ['low_contrast','uneven_illumination'] for level in ['moderate','severe']}
        def load(self,case,reference=False):
            if reference: return clean.copy()
            _,intensity,level=case.variant_id.split('__')
            return METHODS[intensity](clean,**PRESETS[intensity][level])
    monkeypatch.setattr(mi,'ROOT',tmp_path); monkeypatch.setattr(mi,'Catalog',Catalog)
    monkeypatch.setattr(mi,'generation_identity',lambda root: {'synthetic_identity':1})
    path=tmp_path/'outputs/formal_experiments/experiment_4/inputs/unit'
    first=mi.generate(path)
    assert first['verified_inputs']==128 and first['replay_verified']
    before={p.name:p.read_bytes() for p in path.glob('*.png')}
    with pytest.raises(ValueError,match='resume'): mi.generate(path)
    second=mi.generate(path,resume=True)
    assert second['status']=='complete' and before=={p.name:p.read_bytes() for p in path.glob('*.png')}
    data=read_json(path/'generation_manifest.json'); vid=next(iter(data['records']))
    data['records'][vid]['effective_seed']+=1
    (path/'generation_manifest.json').write_text(json.dumps(data))
    with pytest.raises(ValueError,match='provenance'): mi.MixedCatalog(path)


def test_all_intermediate_hashes_resolve_from_measured_prefix_controls():
    cases=d.plan(metadata(),'smoke'); case=next(c for c in cases if c.config_id=='MGS')
    image=np.random.default_rng(4).integers(0,256,(19,17),dtype=np.uint8)
    rows=[]
    for order in ['MGS','M','MG']:
        c=next(c for c in cases if c.variant_id==case.variant_id and c.config_id==order)
        final=r.sequence(image,order)
        rows.append(dict(case_id=c.case_id,output_pixel_sha256=r.pixels(final),stage_hash_case_ids=r.prefix_ids(c)))
    partial=r.resolved_rows(rows[:1])[0]
    assert partial['stage_hash_status']=='pending_prefix_controls'
    full=r.resolved_rows(rows)[0]
    assert full['stage_hash_status']=='complete'
    assert full['stage_pixel_sha256']==[r.pixels(im) for im in r.sequence(image,'MGS',iterate=True)]


def test_inflight_interruption_restarts_whole_sequence_and_resolves_attempt(tmp_path,monkeypatch):
    from experiments.formal.runtime import THREAD_VARIABLES
    class Catalog:
        variants=metadata().variants
        for vid,v in variants.items():
            sid,noise,intensity,level=vid.split('__')
            v.update(noise_type=noise,intensity_type=intensity,document_id=sid,source_path='synthetic',source_sha256='a'*64,
                file=vid+'.png',output_sha256='b'*64,parameters={},master_seed=42,effective_seed=42,generation_order=['intensity','noise'])
        path=tmp_path/'inputs'
        def manifest(self,cases): return {'synthetic':True}
        def load(self,case,reference=False):
            x=np.arange(19*17,dtype=np.uint16).reshape(19,17).astype(np.uint8)
            return x if reference else x//2+64
    class Monitor:
        samples=[{'peak_working_set_bytes':100}]
        def __enter__(self): return self
        def __exit__(self,*args): pass
    monkeypatch.setattr(r,'destination',lambda path,mode:Path(path))
    monkeypatch.setattr(r,'environment',lambda: {'opencv_threads':1,'thread_environment':{k:'1' for k in THREAD_VARIABLES}})
    monkeypatch.setattr(r,'memory',lambda: {'available_system_bytes':8*1024**3})
    monkeypatch.setattr(r,'code_hashes',lambda: {'synthetic':'frozen'})
    monkeypatch.setattr(r,'MemoryMonitor',Monitor)
    original=r.iterate; calls=[]
    def interrupted(image,functions):
        calls.append(1)
        if len(calls)==3: raise KeyboardInterrupt()
        yield from original(image,functions)
    monkeypatch.setattr(r,'iterate',interrupted)
    path=tmp_path/'smoke'; guard=SimpleNamespace(report=lambda: {'denied_attempts':[]})
    with pytest.raises(KeyboardInterrupt): r.execute(Catalog(),path,'smoke',guard,export=False)
    failed=read_json(path/'run_manifest.json')
    assert failed['status']=='interrupted' and len(list((path/'checkpoints').glob('*.json')))==1
    assert not (path/'writer.lock').exists()
    monkeypatch.setattr(r,'iterate',original)
    resumed=r.execute(Catalog(),path,'smoke',guard,resume=True,export=False)
    assert resumed['completed_records']==24 and resumed['timing_samples']==110
    assert all('resolved_by_attempt' in f for f in resumed['failures'])
    assert resumed['failures'][0]['attempt_id']!=resumed['failures'][0]['resolved_by_attempt']
    # Export recovery must not replay numerical cases or alter their transactions.
    from experiments.controlled4 import exports
    before={p.name:p.read_bytes() for p in (path/'checkpoints').glob('*.json')}
    def broken_export(*args): raise OSError('simulated export interruption')
    monkeypatch.setattr(exports,'export',broken_export)
    def numerical_rerun(*args): pytest.fail('Committed numerical case rerun during export recovery')
    monkeypatch.setattr(r,'measure',numerical_rerun)
    with pytest.raises(OSError,match='simulated export'):
        r.execute(Catalog(),path,'smoke',guard,resume=True)
    monkeypatch.setattr(exports,'export',lambda *args:None)
    exported=r.execute(Catalog(),path,'smoke',guard,resume=True)
    assert exported['status']=='complete' and all('resolved_by_attempt' in f for f in exported['failures'])
    assert before=={p.name:p.read_bytes() for p in (path/'checkpoints').glob('*.json')}
