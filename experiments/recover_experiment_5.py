"""Approved metadata-only finalization. Never calls the execution/catalog paths.

The original manifest is the before-image; its publication with a receipt hash is
the single commit point. Historical failure objects remain exactly unchanged.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import socket
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
APPROVAL = 'Phase 8C owner approval: metadata-only recovery and existing export verification; no source reads or processing'


def require(condition, message):
    if not condition: raise ValueError(message)


def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def digest(raw): return hashlib.sha256(raw).hexdigest()
def sha(path): return digest(Path(path).read_bytes())
def read(path): return json.loads(Path(path).read_bytes())
def utc(): return datetime.now(timezone.utc).isoformat()


def safe(path):
    path=Path(path).absolute()
    require(path.resolve()==path,'Redirected evidence path')
    return path


def atomic_bytes(path,raw):
    """Bounded retries only for PermissionError; leave old target intact on failure."""
    path=safe(path);temp=safe(path.with_name(path.name+'.recovery.part'))
    with temp.open('wb') as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    for retry in range(6):
        try:os.replace(temp,path);return
        except PermissionError:
            if retry==5:raise
            time.sleep(.05*(2**retry))


def immutable_bytes(path,raw):
    if path.exists(): require(path.read_bytes()==raw,'Existing recovery artifact mismatch: '+path.name)
    else:atomic_bytes(path,raw)


def current_context(run):
    # Metadata/configuration validation only; none of these functions decode images.
    from experiments.formal.runtime import configure_threads,environment
    configure_threads()
    from app_services.frozen_pipeline import frozen_stages
    frozen_stages()
    from experiments.heldout5.design import source_rows,inputs,cases,configuration,counts
    from experiments.heldout5.access import provenance,validate_authorization
    rows=source_rows();specs=inputs(rows)
    auth=read(run/'authorization.json');validate_authorization(auth,run)
    generation_path=ROOT/'outputs/formal_experiments/experiment_5/inputs'/run.name/'generation_manifest.json'
    return dict(provenance=provenance(),environment=environment(),configuration=configuration(),
                authorization=auth,plan=cases(specs,rows),counts=counts(specs),
                generation=read(generation_path),generation_sha256=sha(generation_path))


def inventory(run):
    result={}
    for directory,dirs,files in os.walk(run):
        if Path(directory)==run:dirs[:]=[d for d in dirs if d!='recovery']
        for name in dirs:safe(Path(directory)/name)
        for name in files:
            p=safe(Path(directory)/name)
            if p.name in ('run_manifest.json','run_manifest.json.recovery.part','metadata_recovery.lock','writer.lock'):continue
            result[p.relative_to(run).as_posix()]=sha(p)
    return dict(sorted(result.items()))


def verify_evidence(run,original):
    """Independent checks over saved metadata and authorized exported pixels only."""
    from experiments.formal.design import fingerprint
    from experiments.formal.checkpoint import json_safe
    from experiments.heldout5.runner import EvaluationStore,change
    from experiments.heldout5.verify import csv_rows,projection
    from experiments.heldout5.exports import selection
    from experiments.formal.numerics import pixels,QUALITY
    ctx=current_context(run);ident=original['identity'];plan=ctx['plan'];expected={c.case_id:c for c in plan}
    require(original['status']=='failed','Recovery requires the failed before-image')
    require(fingerprint(ident)==original['identity_hash'],'Execution identity checksum mismatch')
    for key in ('provenance','environment','configuration','authorization'):
        require(ident[key]==json_safe(ctx[key]),'Original provenance mismatch: '+key)
    require(ident['plan']==[c.record() for c in plan],'Original plan mismatch')
    if 'generation' in ctx:
        generation=ctx['generation']
        require(generation['status']=='complete' and generation['records']==ident['inputs'],
                'Preparation metadata mismatch')
        require(generation['identity']==dict(provenance=ident['provenance'],authorization=ident['authorization']),
                'Preparation provenance mismatch')
        require(not any(s.get('guard',{}).get('denied_attempts') for s in generation.get('preparation_segments',[])),
                'Preparation guard violation')
    for name,value in [('configuration.json',ident['configuration']),('authorization.json',ident['authorization']),
        ('plan.json',ident['plan']),('input_manifest.json',ident['inputs']),('environment.json',ident['environment'])]:
        require(read(run/name)==value,'Immutable provenance file mismatch: '+name)
    require(original['expected']==ctx['counts'],'Expected matrix mismatch')
    require(original['completed_records']==len(plan),'Incomplete numerical records')
    store=EvaluationStore(run,ident,plan);payloads={};paths={}
    for target in sorted((run/'checkpoints').glob('*.json')):
        safe(target);bundle=read(target);p=bundle['payload'];cid=p['row']['case_id']
        require(cid in expected and cid not in payloads,'Unexpected/duplicate checkpoint')
        require(bundle['sha256']==fingerprint(p),'Checkpoint checksum mismatch')
        require(p['identity_hash']==original['identity_hash'],'Checkpoint identity mismatch')
        require(target.name==store.filename(cid),'Checkpoint filename mismatch')
        store.validate(p,expected[cid]);payloads[cid]=p;paths[cid]=target
    require(set(payloads)==set(expected),'Missing checkpoint')
    rows=[payloads[c.case_id]['row'] for c in plan]
    samples=[s for c in plan for s in payloads[c.case_id]['samples']]
    require(len(samples)==ctx['counts']['timing_samples']==original['timing_samples'],'Timing sample count mismatch')
    require(len({(s['case_id'],s['repetition_index']) for s in samples})==len(samples),'Duplicate timing sample')
    require(all(s['environment_id']==fingerprint(ident['environment']) for s in samples),'Timing environment mismatch')
    raw=[{k:v for k,v in r.items() if k!='case'} for r in rows]
    require(csv_rows(run/'raw_results.csv')==projection(raw),'Numerical CSV ordering/value mismatch')
    require(csv_rows(run/'runtime_samples.csv')==projection(samples),'Timing CSV ordering/value mismatch')
    baselines={r['input_variant_id']:r for r in rows if r['config_id']=='baseline'}
    attempt_ids=set()
    for r in rows:
        if r['reference_status']=='available':
            mse=float(r['mse']);psnr=float(r['psnr_db'])
            require((mse==0 and psnr==math.inf) or (mse>0 and math.isclose(psnr,10*math.log10(65025/mse),rel_tol=1e-12,abs_tol=1e-12)),
                'Saved PSNR/MSE algebra mismatch')
        if r['config_id']=='MG':
            baseline=baselines[r['input_variant_id']]
            for metric in QUALITY:
                d,status=change(r[metric],baseline[metric],metric)
                require(json_safe(d)==r['delta_'+metric] and status==r['change_'+metric],'Saved metric-change mismatch')
            aid=r['attempt_id'];attempt_ids.add(aid);a=read(safe(run/'attempts'/(aid+'.json')))
            require(a['case_id']==r['case_id'] and a['samples']==payloads[r['case_id']]['samples'],'Original attempt mismatch')
    require({p.stem for p in (run/'attempts').glob('*.json')}==attempt_ids,'Missing/unexpected original benchmark attempt')
    selected=selection(rows);artifacts=csv_rows(run/'artifact_manifest.csv')
    required={(cid,role,str(stage) if role=='native_stage' else '') for cid in selected
        for role,stage in [('native_stage',1),('native_stage',2),('page',0),('detail',0),('boundary',0)]}
    require(len(selected)<=62 and len(artifacts)==len(required)==5*len(selected),'Export count mismatch')
    require({(a['case_id'],a['role'],a.get('stage','')) for a in artifacts}==required,'Export inventory mismatch')
    import cv2,numpy as np
    checked=[];native=[]
    for a in artifacts:
        relative=Path(a['path']);target=safe(run/relative)
        require(not relative.is_absolute() and '..' not in relative.parts and target.is_relative_to(run/'representatives'),
                'Unsafe export path')
        require(target.is_file(),'Missing exported artifact')
        raw=target.read_bytes()
        require(len(raw)==int(a['bytes']) and digest(raw)==a['byte_sha256'],'Export byte hash mismatch')
        item=dict(path=a['path'],byte_sha256=a['byte_sha256'],role=a['role'],case_id=a['case_id'])
        if a['role']=='native_stage':
            image=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);case=expected[a['case_id']]
            require(image is not None and image.dtype==np.uint8 and image.shape==(case.height,case.width),'Saved native contract mismatch')
            require(pixels(image)==a['pixel_sha256'],'Saved native pixel hash mismatch')
            if a['stage']=='2':require(a['pixel_sha256']==payloads[a['case_id']]['row']['output_pixel_sha256'],'Saved final/quality hash mismatch')
            item['pixel_sha256']=a['pixel_sha256'];native.append(a)
            del image
        checked.append(item)
    require(csv_rows(run/'stage_hash_inventory.csv')==projection([dict(case_id=a['case_id'],stage=int(a['stage']),
        pixel_sha256=a['pixel_sha256']) for a in native]),'Saved-stage inventory mismatch')
    visual=csv_rows(run/'visual_selection.csv')
    require(len(visual)==len(selected) and {r['case_id'] for r in visual}==set(selected),'Visual selection mismatch')
    exported=read(run/'export_summary.json')
    for key,value in dict(representative_cases=len(selected),native_images=len(native),replay_sequence_calls=len(selected),
        replay_primitive_calls=2*len(selected),quality_records_added=0,timing_samples_added=0).items():
        require(exported.get(key)==value,'Export completion count mismatch: '+key)
    guards=[s.get('guard',{}) for s in original['segments']]
    require(not any(g.get('denied_attempts') for g in guards),'Unresolved execution guard violation')
    # Only this precisely evidenced two-failure incident is recoverable by this tool.
    failures=original['failures'];require(len(failures)==2,'Genuine unresolved/unrecognized failure history')
    f0,f1=failures
    require(f0.get('kind')=='case' and f0.get('type')=='PermissionError' and '[WinError 5]' in f0.get('message','')
        and 'run_manifest.json.part' in f0['message'] and 'run_manifest.json' in f0['message'],
        'Not the approved metadata-replacement incident')
    require(f0['case_id'] in payloads,'Original failed case is not successfully checkpointed')
    require(f1.get('kind')=='export' and f1.get('type')=='ValueError' and f1.get('message')=='Unresolved failures',
        'Genuine unresolved export failure')
    p=payloads[f0['case_id']];aid=p['row']['attempt_id']
    require(len(p['samples'])==5 and aid in attempt_ids,'Missing incident attempt evidence')
    failure_time=datetime.fromisoformat(f0['time']).timestamp()
    require(paths[f0['case_id']].stat().st_mtime<=failure_time,'Checkpoint was not durable before recorded metadata failure')
    resolutions=[dict(failure_index=0,original_failure_sha256=fingerprint(f0),classification='checkpoint_committed_before_manifest_failure',
        checkpoint_path=paths[f0['case_id']].relative_to(run).as_posix(),checkpoint_sha256=sha(paths[f0['case_id']]),
        original_attempt_id=aid,action='retained existing successful checkpoint; no recomputation'),
        dict(failure_index=1,original_failure_sha256=fingerprint(f1),classification='secondary_failure_gate_after_completed_exports',
        artifact_manifest_sha256=sha(run/'artifact_manifest.csv'),verified_artifacts=len(artifacts),action='verified existing exports; no replay')]
    return dict(counts=ctx['counts'],checkpoints=len(payloads),attempt_files=len(attempt_ids),
        representative_cases=len(selected),native_stage_images=len(native),artifact_entries=len(artifacts),
        verified_artifacts=checked,resolutions=resolutions,unresolved_failures=0,
        generation_metadata_sha256=ctx.get('generation_sha256'))


def finalize(run,*,apply=False):
    run=safe(run);require(not (run/'writer.lock').exists(),'Original run writer is locked')
    lock=safe(run/'metadata_recovery.lock')
    with lock.open('x',encoding='utf-8') as stream:
        json.dump(dict(pid=os.getpid(),host=socket.gethostname(),time=utc()),stream)
    owned_writer=False
    try:
        with (run/'writer.lock').open('x',encoding='utf-8') as stream:
            json.dump(dict(pid=os.getpid(),host=socket.gethostname(),time=utc(),operation='metadata_recovery'),stream)
        owned_writer=True
        recovery=safe(run/'recovery');manifest=run/'run_manifest.json';current=manifest.read_bytes()
        state=json.loads(current)
        if state.get('recovery'):
            require(state['status']=='complete','Invalid recovery publication state')
            old=(recovery/'original_run_manifest.json').read_bytes();original=json.loads(old)
        else:
            require(state['status']=='failed','Only the approved failed run may be finalized')
            old=current;original=state
        before=inventory(run)
        verification=verify_evidence(run,original)
        require(inventory(run)==before,'Evidence changed during independent verification')
        if state.get('recovery'):
            require(read(recovery/'preservation_inventory.json')==before,'Original evidence changed after recovery')
            receipt=read(recovery/'integrity_receipt.json')
            require(sha(recovery/'integrity_receipt.json')==state['recovery']['receipt_sha256'],'Recovery receipt digest mismatch')
            require(receipt['original_manifest_sha256']==digest(old) and receipt['verification']==verification,'Recovery evidence mismatch')
            require(receipt['preservation_inventory_sha256']==sha(recovery/'preservation_inventory.json'),
                    'Preservation inventory receipt mismatch')
            require(state['recovery']==dict(method='metadata_only_recovery_not_ordinary_verification',
                original_manifest_sha256=digest(old),receipt_path='recovery/integrity_receipt.json',
                receipt_sha256=sha(recovery/'integrity_receipt.json')),'Recovery publication identity mismatch')
            expected=dict(original,status='complete',recovery=state['recovery'],recovery_resolutions=verification['resolutions'])
            require(state==expected,'Recovered manifest changed historical fields')
            return dict(status='verified_complete_metadata_recovery',idempotent=True,verification=verification,
                        receipt=str(recovery/'integrity_receipt.json'))
        if not apply:return dict(status='verified_ready_for_metadata_recovery',verification=verification)
        recovery.mkdir(exist_ok=True)
        immutable_bytes(recovery/'original_run_manifest.json',old)
        immutable_bytes(recovery/'preservation_inventory.json',canonical(before))
        require(manifest.read_bytes()==old,'Manifest changed during recovery verification')
        require(inventory(run)==before,'Evidence changed during recovery verification')
        receipt_path=recovery/'integrity_receipt.json'
        if receipt_path.exists():
            receipt=read(receipt_path)
            require(receipt['verification']==verification and receipt['original_manifest_sha256']==digest(old),
                'Prepared recovery receipt does not match current evidence')
            require(receipt['tool']['sha256']==sha(Path(__file__)) and receipt['approval']==APPROVAL,
                    'Prepared recovery tool/approval identity mismatch')
        else:
            receipt=dict(schema_version=1,method='metadata_only_recovery_not_ordinary_verification',
                status='verified_complete_metadata_recovery',approval=APPROVAL,verified_at=utc(),
                original_manifest_sha256=digest(old),preservation_inventory_sha256=sha(recovery/'preservation_inventory.json'),
                original_execution_identity_sha256=original['identity_hash'],original_failures_preserved=True,
                tool=dict(path='experiments/recover_experiment_5.py',sha256=sha(Path(__file__))),
                verification=verification,restoration_calls=0,metric_evaluations=0,runtime_measurements=0,
                original_source_image_reads=0,prepared_input_image_reads=0,
                limitations=['Original source/generated input pixels not reverified','No metric rescoring',
                    'No Median-stage replay; saved pixels checked against recorded export hashes','Human visual assessment remains pending'],
                publication_rule='Effective only when run_manifest.status is complete and recovery.receipt_sha256 matches this receipt')
            immutable_bytes(receipt_path,canonical(receipt))
        require(inventory(run)==before,'Evidence changed before recovery commit')
        require(manifest.read_bytes()==old,'Manifest changed before recovery commit')
        updated=dict(original,status='complete',recovery_resolutions=verification['resolutions'],recovery=dict(
            method='metadata_only_recovery_not_ordinary_verification',original_manifest_sha256=digest(old),
            receipt_path='recovery/integrity_receipt.json',receipt_sha256=sha(receipt_path)))
        atomic_bytes(manifest,canonical(updated))  # Final single publication/commit point.
        require(read(manifest)==updated,'Final recovery publication mismatch')
        return dict(status='verified_complete_metadata_recovery',idempotent=False,verification=verification,receipt=str(receipt_path))
    finally:
        if owned_writer:(run/'writer.lock').unlink()
        lock.unlink()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',required=True)
    parser.add_argument('--apply-approved-metadata-recovery',action='store_true')
    args=parser.parse_args()
    from experiments.formal.inputs import HeldoutGuard
    HeldoutGuard(ROOT).install()
    run=safe(args.run);base=ROOT/'outputs/formal_experiments/experiment_5/full'
    require(run.is_relative_to(base) and run!=base,'Recovery is confined to existing Experiment 5 run directories')
    import csv
    with (run/'artifact_manifest.csv').open(encoding='utf-8',newline='') as f:
        allowed={safe(run/r['path']) for r in csv.DictReader(f)}
    require(all(p.is_relative_to(run/'representatives') for p in allowed),'Export read allowlist is not confined')
    def restrict(event,values):
        if event=='open' and isinstance(values[0],(str,bytes,Path)):
            p=Path(os.fsdecode(values[0])).absolute().resolve()
            if p.suffix.lower() in ('.png','.jpg','.jpeg','.tif','.tiff','.bmp','.webp') and p.is_relative_to(ROOT):
                if p not in allowed:raise PermissionError('Recovery permits existing approved export images only')
    sys.addaudithook(restrict)
    result=finalize(run,apply=args.apply_approved_metadata_recovery)
    summary={k:v for k,v in result.items() if k!='verification'}
    summary['verification']={k:v for k,v in result['verification'].items() if k!='verified_artifacts'}
    print(json.dumps(summary,indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
