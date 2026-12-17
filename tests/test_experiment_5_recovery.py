"""Saved synthetic transaction fixtures only: no filtering, scoring or benchmarking."""
from copy import deepcopy
from datetime import datetime,timezone,timedelta
import math
import statistics as st

import cv2
import numpy as np
import pytest

import experiments.recover_experiment_5 as recovery
from experiments.formal.checkpoint import atomic_json,write_csv,json_safe
from experiments.formal.design import fingerprint
from experiments.formal.numerics import pixels,QUALITY
from experiments.heldout5.design import Input,cases,counts,configuration
from experiments.heldout5.runner import change
from experiments.heldout5.exports import selection
from app_services.frozen_pipeline import CONFIG_SHA256


@pytest.fixture
def evidence(tmp_path,monkeypatch):
    run=tmp_path/'run';run.mkdir();(run/'checkpoints').mkdir();(run/'attempts').mkdir();(run/'representatives').mkdir()
    specs=[Input('test_clean_001','single','low_contrast','moderate'),
        Input('test_clean_001','mixed','gaussian_noise+low_contrast','moderate','gaussian_noise','low_contrast'),
        Input('test_clean_001','clean','none','none'),Input('test_real_001','real','unpaired','none')]
    sources={sid:dict(width=9,height=9) for sid in ('test_clean_001','test_real_001')}
    plan=cases(specs,sources);array=np.arange(81,dtype=np.uint8).reshape(9,9);pixel=pixels(array)
    variants={s.key:dict(stratum=s.stratum,byte_sha256='2'*64,source_sha256='1'*64,pixel_sha256=pixel) for s in specs}
    ctx=dict(provenance={'synthetic_only':True},environment={'synthetic_only':True},configuration=configuration(),
        authorization={'synthetic_only':True},plan=plan,counts=counts(specs))
    monkeypatch.setattr(recovery,'current_context',lambda run:ctx)
    identity={k:v for k,v in ctx.items() if k not in ('plan','counts')}
    identity.update(inputs=variants,plan=[c.record() for c in plan],mode='full')
    rows=[];samples=[];payloads={};baseline={}
    for c in plan:
        spec=next(s for s in specs if s.key==c.variant_id);aid=fingerprint(c.case_id)[:32]
        score=dict.fromkeys(QUALITY)
        if spec.stratum!='real':
            mse=0 if spec.stratum=='clean' and c.config_id=='baseline' else 4 if c.config_id=='baseline' else 1
            score=dict(mse=mse,psnr_db=math.inf if mse==0 else 10*math.log10(65025/mse),
                ssim=1. if mse==0 else .6 if c.config_id=='baseline' else .8,
                edge_f1_t0=.4 if c.config_id=='baseline' else .5,edge_f1_t1=.5 if c.config_id=='baseline' else .6)
            for tolerance in (0,1):
                score.update({f'edge_precision_t{tolerance}':.5,f'edge_recall_t{tolerance}':.5})
        values=[.1,.2,.3,.4,.5]
        times=[] if c.config_id=='baseline' else [dict(case_id=c.case_id,attempt_id=aid,measurement_origin='new',
            environment_id=fingerprint(ctx['environment']),repetition_index=i,runtime_ms=v) for i,v in enumerate(values,1)]
        row=dict(case_id=c.case_id,case=c.record(),case_status='success',stratum=spec.stratum,
            source_image_id=c.source_id,input_variant_id=c.variant_id,degradation_type=c.degradation,severity=c.severity,
            config_id=c.config_id,parameters_json=c.parameters_json,width=9,height=9,frozen_sha256=CONFIG_SHA256,
            source_sha256='1'*64,input_sha256='2'*64,output_pixel_sha256=pixel,attempt_id=aid,
            reference_status='unavailable_unpaired' if spec.stratum=='real' else 'available',**score)
        for k,fn in [('median',st.median),('mean',st.fmean),('min',min),('max',max),('std',st.pstdev)]:
            row['runtime_'+k+'_ms']=fn(values) if times else None
        for metric in QUALITY:
            d,status=change(row[metric],baseline[c.variant_id][metric],metric) if c.config_id=='MG' else (None,'baseline')
            row['delta_'+metric]=d;row['change_'+metric]=status
        if c.config_id=='baseline':baseline[c.variant_id]=row
        p=json_safe(dict(identity_hash=fingerprint(identity),row=row,samples=times));payloads[c.case_id]=p
        atomic_json(run/'checkpoints'/(fingerprint(c.case_id)+'.json'),dict(payload=p,sha256=fingerprint(p)))
        if times:atomic_json(run/'attempts'/(aid+'.json'),dict(case_id=c.case_id,samples=times))
        rows.append(p['row']);samples+=times
    write_csv(run/'raw_results.csv',[{k:v for k,v in r.items() if k!='case'} for r in rows]);write_csv(run/'runtime_samples.csv',samples)
    for name,key in [('configuration','configuration'),('authorization','authorization'),('plan','plan'),('input_manifest','inputs'),('environment','environment')]:
        atomic_json(run/(name+'.json'),identity[key])
    selected=selection(rows);arts=[]
    for cid in selected:
        for role,stage in [('native_stage',1),('native_stage',2),('page',0),('detail',0),('boundary',0)]:
            ok,encoded=cv2.imencode('.png',array);assert ok
            relative='representatives/'+fingerprint(cid)+'_'+role+'_'+str(stage)+'.png'
            raw=encoded.tobytes();(run/relative).write_bytes(raw)
            a=dict(case_id=cid,role=role,path=relative,byte_sha256=recovery.digest(raw),bytes=len(raw))
            if stage:a.update(stage=stage,pixel_sha256=pixel)
            arts.append(a)
    write_csv(run/'artifact_manifest.csv',arts)
    write_csv(run/'stage_hash_inventory.csv',[dict(case_id=a['case_id'],stage=a['stage'],pixel_sha256=a['pixel_sha256']) for a in arts if a['role']=='native_stage'])
    write_csv(run/'visual_selection.csv',[dict(case_id=k) for k in selected])
    atomic_json(run/'export_summary.json',dict(representative_cases=len(selected),native_images=2*len(selected),
        replay_sequence_calls=len(selected),replay_primitive_calls=2*len(selected),quality_records_added=0,timing_samples_added=0))
    failure_case=next(c.case_id for c in plan if c.config_id=='MG')
    when=(datetime.now(timezone.utc)+timedelta(seconds=10)).isoformat()
    failed=dict(status='failed',identity=json_safe(identity),identity_hash=fingerprint(identity),expected=ctx['counts'],
        completed_records=len(plan),timing_samples=len(samples),segments=[dict(guard={'denied_attempts':[]})],
        failures=[dict(case_id=failure_case,kind='case',type='PermissionError',message='[WinError 5] run_manifest.json.part -> run_manifest.json',time=when),
            dict(case_id=plan[-1].case_id,kind='export',type='ValueError',message='Unresolved failures',time=when)])
    atomic_json(run/'run_manifest.json',failed)
    return run


def test_success_and_exact_preservation(evidence):
    original=(evidence/'run_manifest.json').read_bytes();before=recovery.inventory(evidence)
    result=recovery.finalize(evidence,apply=True)
    current=recovery.read(evidence/'run_manifest.json')
    assert result['status']=='verified_complete_metadata_recovery'
    assert current['status']=='complete' and current['failures']==__import__('json').loads(original)['failures']
    assert (evidence/'recovery/original_run_manifest.json').read_bytes()==original
    assert recovery.inventory(evidence)==before
    assert len(current['recovery_resolutions'])==2 and result['verification']['unresolved_failures']==0


@pytest.mark.parametrize('kind',['missing_checkpoint','corrupt_checkpoint','missing_artifact','corrupt_artifact','timing_csv','attempt'])
def test_bad_evidence_never_finalized(evidence,kind):
    if kind.endswith('checkpoint'):
        target=next((evidence/'checkpoints').glob('*.json'))
    elif kind.endswith('artifact'):target=next((evidence/'representatives').glob('*.png'))
    elif kind=='attempt':target=next((evidence/'attempts').glob('*.json'))
    else:target=evidence/'runtime_samples.csv'
    if kind.startswith('missing'):target.unlink()
    else:target.write_bytes(b'corrupted')
    original=(evidence/'run_manifest.json').read_bytes()
    with pytest.raises((ValueError,KeyError)):recovery.finalize(evidence,apply=True)
    assert (evidence/'run_manifest.json').read_bytes()==original
    assert not (evidence/'recovery/integrity_receipt.json').exists()


def test_provenance_mismatch(evidence):
    path=evidence/'configuration.json';d=recovery.read(path);d['version']=999;atomic_json(path,d)
    with pytest.raises(ValueError,match='provenance'):recovery.finalize(evidence,apply=True)
    assert recovery.read(evidence/'run_manifest.json')['status']=='failed'


def test_genuine_unresolved_failure_rejected(evidence):
    path=evidence/'run_manifest.json';d=recovery.read(path);d['failures'][1]['message']='Actual export pixel mismatch';atomic_json(path,d)
    with pytest.raises(ValueError,match='Genuine unresolved'):recovery.finalize(evidence,apply=True)
    assert recovery.read(path)['status']=='failed'


def test_idempotent_no_rewrites(evidence):
    recovery.finalize(evidence,apply=True)
    before={p.relative_to(evidence).as_posix():p.read_bytes() for p in evidence.rglob('*') if p.is_file()}
    result=recovery.finalize(evidence,apply=True)
    after={p.relative_to(evidence).as_posix():p.read_bytes() for p in evidence.rglob('*') if p.is_file()}
    assert result['idempotent'] and before==after


def test_atomic_manifest_failure_then_retry(evidence,monkeypatch):
    original=(evidence/'run_manifest.json').read_bytes();replace=recovery.os.replace;calls=[]
    def fail_manifest(src,dst):
        if dst==evidence/'run_manifest.json':calls.append(1);raise PermissionError('synthetic locked target')
        return replace(src,dst)
    monkeypatch.setattr(recovery.os,'replace',fail_manifest);monkeypatch.setattr(recovery.time,'sleep',lambda _:None)
    with pytest.raises(PermissionError):recovery.finalize(evidence,apply=True)
    assert len(calls)==6 and (evidence/'run_manifest.json').read_bytes()==original
    assert recovery.read(evidence/'run_manifest.json')['status']=='failed'
    monkeypatch.setattr(recovery.os,'replace',replace)
    assert recovery.finalize(evidence,apply=True)['status']=='verified_complete_metadata_recovery'


def test_existing_lock_not_removed(evidence):
    lock=evidence/'writer.lock';lock.write_text('owner')
    with pytest.raises(ValueError,match='locked'):recovery.finalize(evidence,apply=True)
    assert lock.read_text()=='owner'
