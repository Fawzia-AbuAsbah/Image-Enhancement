"""Experiment 5 tests use isolated synthetic files, never real testing images."""
from copy import deepcopy
from pathlib import Path
import math
import json

import cv2
import numpy as np
import pytest

from app_services.frozen_pipeline import run_frozen,CONFIG_SHA256,FrozenPipelineError
from experiments.formal.checkpoint import read_json,atomic_json
from experiments.formal.design import fingerprint
from experiments.heldout5.design import inputs,cases,counts,configuration,source_rows
from experiments.heldout5.access import validate_authorization,ScopedGuard,provenance
from experiments.heldout5.inputs import Catalog,decode
from experiments.heldout5.runner import execute,sequence,dispatch,quality,change,resource_preflight
from experiments.heldout5.synthetic import fixture,synthetic_catalog
from experiments.heldout5.verify import verify
from experiments.heldout5.exports import selection,summaries


@pytest.fixture
def catalog(tmp_path):
    cv2.setNumThreads(1)
    result=synthetic_catalog(fixture(tmp_path/'fixtures'))
    result.prepare()
    return result


def test_exact_full_matrix_metadata_only(tmp_path):
    root=fixture(tmp_path/'fixtures');rows=source_rows(root);specs=inputs(rows);plan=cases(specs,rows)
    assert counts(specs)==dict(inputs=194,records=388,baselines=194,processed=194,paired_records=384,
        unpaired_records=4,timing_samples=970,benchmark_calls=1164,primitive_calls=2328)
    assert {s:sum(x.stratum==s for x in specs) for s in ('single','mixed','clean','real')}==dict(single=120,mixed=64,clean=8,real=2)
    assert len({c.case_id for c in plan})==388
    assert [c.record() for c in plan]==[c.record() for c in cases(inputs(rows),rows)]
    assert configuration()['frozen_sha256']==CONFIG_SHA256


@pytest.mark.parametrize('edit',['pending','human','phrase','run','provenance','paths','reviewer'])
def test_authorization_rejected(catalog,edit):
    auth=deepcopy(catalog.authorization)
    key,value={'pending':('status','PENDING'),'human':('human_approval',False),'phrase':('confirmation','yes'),
        'run':('run_path','other'),'provenance':('provenance_sha256','0'*64),'paths':('allowed_sources',[]),
        'reviewer':('approved_by','')}[edit]
    auth[key]=value
    with pytest.raises(PermissionError):validate_authorization(auth,catalog.output,catalog.root)


@pytest.mark.parametrize('mode',['w','a','r+'])
def test_guard_rejects_heldout_write_without_open(catalog,mode):
    path=next(iter(catalog.guard.allowed))
    with pytest.raises(PermissionError):catalog.guard.hook('open',(str(path),mode,0))


def test_guard_rejects_unexpected_discovery_and_redirect(catalog):
    held=catalog.root/'dataset/testing'
    with pytest.raises(PermissionError):catalog.guard.hook('open',(str(held/'unexpected.png'),'r',0))
    with pytest.raises(PermissionError):catalog.guard.hook('os.scandir',(str(held),))
    allowed=next(iter(catalog.guard.allowed))
    catalog.guard.hook('open',(str(allowed),'r',0))
    assert str(allowed) in catalog.guard.reads
    with pytest.raises(PermissionError):ScopedGuard(catalog.root,[])


@pytest.mark.parametrize('field,value',[('split','development'),('file_path','../escape.png'),
    ('image_type','clean'),('width','1000000')])
def test_metadata_split_and_path_integrity(tmp_path,field,value):
    import csv
    root=fixture(tmp_path/'fixtures');path=root/'dataset/metadata.csv'
    with path.open(newline='') as f: rows=list(csv.DictReader(f))
    index=-1 if field=='image_type' else 0;rows[index][field]=value
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with pytest.raises(ValueError):source_rows(root)


def test_dispatch_exact_frozen_pixels_and_input_immutable():
    x=np.random.default_rng(31).integers(0,256,(29,33),dtype=np.uint8);before=x.copy()
    assert np.array_equal(sequence(x,dispatch()),run_frozen(x).final)
    assert np.array_equal(x,before)
    stages=sequence(x,dispatch(),True)
    assert len(stages)==2 and np.array_equal(stages[-1],run_frozen(x).final)


def test_frozen_enforcement(monkeypatch):
    import app_services.frozen_pipeline as frozen
    monkeypatch.setattr(frozen,'CONFIG_SHA256','0'*64)
    with pytest.raises(FrozenPipelineError):dispatch()


def test_canonical_quality_and_clean_control_infinities():
    import evaluation as ev
    x=np.tile(np.arange(31,dtype=np.uint8)*7,(31,1));out=x.copy();out[15,15]=0
    q=quality(x,out)
    assert q['mse']==ev.calculate_mse(x,out) and q['psnr_db']==ev.calculate_psnr(x,out)
    assert q['ssim']==ev.calculate_ssim(x,out)
    identity=quality(x,x)
    assert identity['mse']==0 and identity['psnr_db']==math.inf and identity['ssim']==1
    assert change(math.inf,math.inf,'psnr_db')==(None,'perfect_to_perfect')
    assert change(10.,math.inf,'psnr_db')==(-math.inf,'worsened')
    assert change(None,None,'edge_f1_t0')==(None,'unavailable')
    assert quality(np.zeros((9,9),np.uint8),np.zeros((9,9),np.uint8))['edge_f1_t0'] is None


def test_unpaired_does_not_call_metrics(monkeypatch):
    import experiments.heldout5.runner as runner
    monkeypatch.setattr(runner,'scores',lambda *a:(_ for _ in ()).throw(AssertionError('metric called')))
    q=quality(None,np.zeros((9,9),np.uint8))
    assert q['reference_status']=='unavailable_unpaired'
    assert all(q[k] is None for k in ('mse','psnr_db','ssim','edge_f1_t0','edge_f1_t1'))


def test_generation_reproducibility_order_and_parent(catalog):
    before=deepcopy(catalog.variants);catalog.prepare(resume=True)
    assert catalog.variants==before
    from degradation import apply_low_contrast,add_gaussian_noise,PRESETS
    from generate_degradations import effective_seed
    spec=next(s for s in catalog.specs if s.stratum=='mixed')
    clean=catalog.source(spec.source_id);parent=apply_low_contrast(clean,**PRESETS['low_contrast']['moderate'])
    expected=add_gaussian_noise(parent,**PRESETS['gaussian_noise']['moderate'],seed=effective_seed(spec.source_id,'gaussian_noise'))
    assert np.array_equal(catalog.load(spec),expected)
    assert catalog.variants[spec.key]['parent_sha256']


def test_input_mutation_detected(catalog):
    spec=next(s for s in catalog.specs if s.stratum=='single');r=catalog.variants[spec.key]
    with (catalog.root/r['path']).open('ab') as f:f.write(b'changed')
    with pytest.raises(ValueError,match='mutated'):catalog.reopen()


@pytest.fixture
def completed(catalog):
    execute(catalog,mode='synthetic',monitor=False)
    return catalog


def test_four_strata_checkpoint_export_and_verify(completed):
    receipt=verify(completed,'synthetic')
    assert receipt['records']==8 and receipt['timing_samples']==20 and receipt['benchmark_calls']==24
    assert receipt['unpaired_records']==2 and receipt['native_images']<=8
    assert receipt['status']=='verified_complete'
    raw=read_json(completed.output/'run_manifest.json')
    assert raw['status']=='complete'
    assert (completed.output/'visual_assessment_template.csv').is_file()
    real=[p for p in (completed.output/'checkpoints').glob('*.json')
          if read_json(p)['payload']['row']['stratum']=='real']
    assert all(read_json(p)['payload']['row']['mse'] is None for p in real)


def test_pause_resume_duplicate_prevention(catalog):
    paused=execute(catalog,mode='synthetic',monitor=False,stop_after=3)
    assert paused['status']=='paused'
    first={p.name:p.read_bytes() for p in (catalog.output/'checkpoints').glob('*.json')}
    execute(catalog,resume=True,mode='synthetic',monitor=False)
    assert verify(catalog,'synthetic')['records']==8
    assert all((catalog.output/'checkpoints'/name).read_bytes()==raw for name,raw in first.items())
    with pytest.raises(ValueError,match='immutable'):execute(catalog,resume=True,mode='synthetic',monitor=False)


def test_corrupt_checkpoint_rejected(catalog):
    execute(catalog,mode='synthetic',monitor=False,stop_after=1)
    path=next((catalog.output/'checkpoints').glob('*.json'));data=read_json(path);data['sha256']='0'*64;atomic_json(path,data)
    with pytest.raises(ValueError,match='checksum'):execute(catalog,resume=True,mode='synthetic',monitor=False)


def test_configuration_identity_mismatch(catalog):
    execute(catalog,mode='synthetic',monitor=False,stop_after=1)
    manifest=catalog.output/'run_manifest.json';data=read_json(manifest)
    data['identity']['configuration']['repetitions']=1;atomic_json(manifest,data)
    with pytest.raises(ValueError,match='mismatch'):execute(catalog,resume=True,mode='synthetic',monitor=False)


def test_uncommitted_transaction_is_quarantined(catalog):
    execute(catalog,mode='synthetic',monitor=False,stop_after=1)
    path=catalog.output/'checkpoints/aborted.json.part';path.write_text('partial')
    execute(catalog,resume=True,mode='synthetic',monitor=False)
    assert not path.exists() and len(list((catalog.output/'quarantine').iterdir()))==1
    assert verify(catalog,'synthetic')['records']==8


def test_corrupted_csv_and_artifact_rejected(completed):
    path=completed.output/'raw_results.csv';original=path.read_bytes();path.write_bytes(original+b'bad')
    with pytest.raises(ValueError,match='CSV'):verify(completed,'synthetic')
    path.write_bytes(original)
    target=next((completed.output/'representatives').glob('*_stage_2.png'))
    with target.open('ab') as f:f.write(b'changed')
    with pytest.raises(ValueError,match='Artifact'):verify(completed,'synthetic')


def test_representative_full_inventory_bound():
    rows=[]
    source={s:dict(width='31',height='31') for s in
        tuple(f'test_clean_{i:03}' for i in range(1,9))+('test_real_001','test_real_002')}
    for i,s in enumerate(inputs(source)):
        r=dict(case_id=s.key,input_variant_id=s.key,source_image_id=s.source_id,stratum=s.stratum,
            degradation_type=s.degradation,severity=s.severity,config_id='MG')
        for k in ('mse','psnr_db','ssim','edge_f1_t0','edge_f1_t1'):
            r['delta_'+k]=-(i+1)*.001 if k=='mse' else (i+1)*.001
            r['change_'+k]='improved'
        rows.append(r)
    selected=selection(rows)
    assert len(selected)<=62 and len(selected)*2<=124
    for s in inputs(source):
        if s.stratum in ('clean','real'):assert s.key in selected
    assert any('fixed_anchor' in reasons for reasons in selected.values())


def test_resource_gates(monkeypatch,tmp_path):
    import experiments.heldout5.runner as runner
    from collections import namedtuple
    Usage=namedtuple('Usage','total used free')
    monkeypatch.setattr(runner.shutil,'disk_usage',lambda path:Usage(10,0,0))
    with pytest.raises(ValueError,match='disk'):resource_preflight(tmp_path)
    monkeypatch.setattr(runner.shutil,'disk_usage',lambda path:Usage(10**12,0,10**12))
    monkeypatch.setattr(runner,'memory',lambda:dict(available_system_bytes=1))
    with pytest.raises(ValueError,match='RAM'):resource_preflight(tmp_path)


def test_cli_requires_authorization_and_does_not_create_run(tmp_path):
    import subprocess,sys
    from experiments.heldout5.design import ROOT
    output=ROOT/'outputs/formal_experiments/experiment_5/full/unauthorized_test_never_run'
    assert not output.exists()
    result=subprocess.run([sys.executable,'-B','-m','experiments.heldout5','full','--output',str(output)],
                          capture_output=True,text=True,cwd=ROOT)
    assert result.returncode!=0 and 'authorization' in result.stderr
    assert not output.exists()


def test_pending_template_never_authorizes_access(tmp_path):
    from experiments.heldout5.access import authorization_template
    from experiments.heldout5.design import ROOT
    output=ROOT/'outputs/formal_experiments/experiment_5/full/template_test_never_run'
    auth=authorization_template(output,tmp_path/'pending.json')
    assert auth['status']=='PENDING' and auth['human_approval'] is False
    with pytest.raises(PermissionError):validate_authorization(auth,output)
    assert not output.exists()


def test_orphan_prepared_png_recovered_deterministically(catalog):
    manifest=catalog.path/'generation_manifest.json';saved=read_json(manifest)
    spec=next(s for s in catalog.specs if s.stratum=='mixed')
    original=saved['records'].pop(spec.key);atomic_json(manifest,saved)
    catalog.prepare(resume=True)
    assert catalog.variants[spec.key]==original


def test_failed_metric_attempt_retained_and_resumable(catalog,monkeypatch):
    import experiments.heldout5.runner as runner
    original=runner.quality;calls=[]
    def fail_second(ref,image):
        calls.append(1)
        if len(calls)==2:raise RuntimeError('injected metric failure')
        return original(ref,image)
    monkeypatch.setattr(runner,'quality',fail_second)
    with pytest.raises(RuntimeError,match='injected'):execute(catalog,mode='synthetic',monitor=False)
    assert read_json(catalog.output/'run_manifest.json')['status']=='failed'
    attempts=list((catalog.output/'attempts').glob('*.json'))
    assert len(attempts)==1 and len(read_json(attempts[0])['samples'])==5
    monkeypatch.setattr(runner,'quality',original)
    execute(catalog,resume=True,mode='synthetic',monitor=False)
    assert verify(catalog,'synthetic')['status']=='verified_complete'


def test_mutating_algorithm_input_fails_and_records_error(catalog,monkeypatch):
    import experiments.heldout5.runner as runner
    def corrupt(image):
        image.flags.writeable=True;image[0,0]=255-image[0,0];return image
    monkeypatch.setattr(runner,'dispatch',lambda:((corrupt,{}),))
    with pytest.raises(ValueError,match='mutated input'):execute(catalog,mode='synthetic',monitor=False)
    assert read_json(catalog.output/'run_manifest.json')['status']=='failed'


def test_unpaired_checkpoint_cannot_contain_reference_score(completed):
    from experiments.heldout5.runner import EvaluationStore
    state=read_json(completed.output/'run_manifest.json')
    plan=cases(completed.specs,completed.sources,'synthetic');store=EvaluationStore(completed.output,state['identity'],plan)
    payload=next(read_json(p)['payload'] for p in (completed.output/'checkpoints').glob('*.json')
        if read_json(p)['payload']['row']['stratum']=='real')
    payload['row']['mse']=0
    case=next(c for c in plan if c.case_id==payload['row']['case_id'])
    with pytest.raises(ValueError,match='Unpaired'):store.validate(payload,case)


def test_completion_and_guard_history_are_integrity_gates(completed):
    path=completed.output/'run_manifest.json';original=read_json(path);changed=deepcopy(original)
    changed['completed_records']=1;atomic_json(path,changed)
    with pytest.raises(ValueError,match='count mismatch'):verify(completed,'synthetic')
    changed=deepcopy(original);changed['segments'][0]['guard']['denied_attempts']=['synthetic denied path']
    atomic_json(path,changed)
    with pytest.raises(ValueError,match='Guard violation'):verify(completed,'synthetic')


def test_document_weighted_summaries_keep_strata_and_infinities(completed):
    import csv
    def table(name):
        with (completed.output/name).open(newline='') as f:return list(csv.DictReader(f))
    assert {r['stratum'] for r in table('stratum_summary.csv')}=={'single','mixed','clean'}
    assert {r['stratum'] for r in table('runtime_summary.csv')}=={'single','mixed','clean','real'}
    clean=next(r for r in table('stratum_summary.csv') if r['stratum']=='clean')
    assert int(clean['delta_psnr_db_negative_infinite_cases'])==1
    assert table('noise_summary.csv')[0]['stratum']=='mixed'
    assert table('intensity_summary.csv')[0]['stratum']=='mixed'
