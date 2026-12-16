"""Sequential execution. Full execution is reachable only by an explicit CLI mode."""
import os
from pathlib import Path
import time
import uuid

import evaluation as ev
from .checkpoint import Store, atomic_json, now
from .design import fingerprint, plan, validate_config
from .inputs import ROOT, file_hash
from .numerics import measure, pixels
from .runtime import MemoryMonitor, environment

def code_hashes(root=ROOT):
    paths=list((root/'experiments/formal').rglob('*.py'))+[root/p for p in
        ['evaluation.py','spatial_filters.py','src/validation.py','src/intensity.py','src/histogram.py',
         'src/frequency_filters.py','degradation.py','generate_degradations.py','requirements.txt']]
    return {p.relative_to(root).as_posix():file_hash(p) for p in sorted(paths)}

def execute(configs,catalog,mode,destination,guard,*,resume=False,stop_after=None,receipt=None,export=True):
    if mode not in ('pilot','full'): raise ValueError('Explicit execution mode required')
    if mode=='full' and len(configs)!=1: raise ValueError('Full runs execute one study only')
    if mode=='pilot' and [c['study'] for c in configs]!=['exp1','exp3']: raise ValueError('Pilot must include both studies')
    for cfg in configs: validate_config(cfg)
    cases=[c for cfg in configs for c in plan(cfg,catalog,mode)]
    if mode=='pilot' and (len(cases)!=144 or sum(c.method!='baseline' for c in cases)!=132):
        raise ValueError('Approved pilot matrix mismatch')
    allowed=catalog.root/'outputs/formal_experiments'/('pilot' if mode=='pilot' else 'experiment_'+configs[0]['study'][-1])
    destination=Path(destination).absolute()
    if destination.resolve()!=destination or not destination.is_relative_to(allowed) or destination==allowed:
        raise ValueError('Output must be a new run inside the matching formal/pilot directory')
    env=environment()
    if env['opencv_threads']!=1: raise ValueError('Fresh benchmark requires process-local OpenCV threads=1')
    if any(v!='1' for v in env['thread_environment'].values()): raise ValueError('Thread environment must be frozen before numerical imports')
    env_id=fingerprint(env)
    inputs=catalog.manifest(cases)
    inherited={}; historical=None
    if mode=='full' and configs[0]['study']=='exp3':
        if receipt is None: raise ValueError('Full Exp3 requires a current CE2 verification receipt')
        from .history import load_quality
        inherited,historical=load_quality(receipt,catalog.root)
    identity=dict(configs=configs,mode=mode,plan=[c.record() for c in cases],input_manifest=inputs,
                  code_sha256=code_hashes(),environment=env,
                  historical_verification_sha256=file_hash(Path(receipt)) if historical else None)
    start=time.perf_counter(); new_calls=0; new_scores=0
    with MemoryMonitor() as monitor, Store(destination,identity,cases,resume) as store:
        atomic_json(destination/'environment.json',env)
        atomic_json(destination/'input_manifest.json',inputs)
        atomic_json(destination/'plan.json',[c.record() for c in cases])
        atomic_json(destination/'configurations.json',configs)
        committed=0; loaded_source=loaded_variant=None; baseline={}
        for payload in store.rows.values():
            r=payload['row']
            if r['record_type']=='baseline': baseline[(r['study'],r['input_variant_id'])]=r
        source=source_edges=image=output=None
        c=cases[0]; attempt=None
        try:
            for order,c in enumerate(cases,1):
                if c.case_id in store.rows: continue
                attempt=uuid.uuid4().hex
                phase=time.perf_counter()
                if c.source_id!=loaded_source:
                    source=source_edges=None
                    source=catalog.load(c,reference=True)
                    source_edges=ev.sobel_edges(source,threshold=50.)
                    loaded_source=c.source_id
                if c.variant_id!=loaded_variant:
                    image=None; image=catalog.load(c); loaded_variant=c.variant_id
                load_seconds=time.perf_counter()-phase
                previous=baseline.get((c.study,c.variant_id))
                if c.method!='baseline' and previous is None: raise ValueError('Missing paired baseline')
                old=inherited.get((c.variant_id,c.config_id))
                row,times,output=measure(c,source,source_edges,image,previous,env_id,attempt,
                                         inherited=old['scores'] if old else None)
                if old and row['output_pixel_sha256']!=old['pixel_hash']: raise ValueError('Historical quality reuse pixel mismatch')
                v=catalog.variants[c.variant_id]
                if old and (v['source_sha256']!=old['source_sha256'] or v['output_sha256']!=old['input_sha256']):
                    raise ValueError('Historical source/input mismatch')
                row.update(document_id=v['document_id'],source_path=v['source_path'],source_sha256=v['source_sha256'],
                    input_path=v['output_path'],input_sha256=v['output_sha256'],split='development',
                    degradation_parameters=v['parameters'],master_seed=v['master_seed'],effective_seed=v['effective_seed'],
                    execution_order=order,load_seconds=load_seconds,
                    quality_environment_id=fingerprint(historical['historical_environment']) if old else env_id,
                    reused_from_case=old['historical_case_id'] if old else None)
                if c.method=='histogram_equalization':
                    # Separate correctness reference, never an eighth candidate or timed call.
                    import cv2, numpy as np
                    ref=cv2.equalizeHist(image)
                    diff=np.abs(output.astype(np.int16)-ref.astype(np.int16))
                    row['opencv_verification']={'exact':bool(not diff.any()),'max_abs':int(diff.max()),
                                                'mean_abs':float(diff.mean()),'different_pixels':int(np.count_nonzero(diff))}
                    del ref,diff
                output=None
                phase=time.perf_counter(); store.commit(row,times)
                checkpoint_seconds=time.perf_counter()-phase
                if c.method=='baseline': baseline[(c.study,c.variant_id)]=row
                committed+=1; new_calls+=6 if times else 0; new_scores+=old is None
                elapsed=time.perf_counter()-start
                print(f'{now()} {len(store.rows)}/{len(cases)} {c.case_id} elapsed={elapsed:.2f}s eta~{elapsed/committed*(len(cases)-len(store.rows)):.1f}s',flush=True)
                store.manifest['segments'][-1].update(last_case=c.case_id,new_commits=committed,
                    seconds=elapsed,algorithm_calls=new_calls,new_quality_records=new_scores,
                    checkpoint_seconds=store.manifest['segments'][-1].get('checkpoint_seconds',0)+checkpoint_seconds)
                store.save()
                if stop_after is not None and committed>=stop_after:
                    store.manifest['status']='interrupted'; break
            else: store.manifest['status']='numerical_complete'
            source=source_edges=image=output=None
            store.projections()
            if store.manifest['status']=='numerical_complete' and export:
                from .exports import export_representatives
                export_representatives(store,catalog,cases,mode)
                store.manifest['status']='complete'
            store.manifest['completed_records']=len(store.rows)
            store.manifest['timing_samples']=sum(len(p['samples']) for p in store.rows.values())
        except BaseException as exc:
            store.manifest['status']='interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed'
            store.manifest['failures'].append(dict(time=now(),case_id=c.case_id,attempt_id=attempt,
                type=type(exc).__name__,message=str(exc),aborted_calls='unknown if interrupted within function'))
            store.projections()
            raise
        finally:
            store.manifest['segments'][-1].update(end=now(),seconds=time.perf_counter()-start,
                algorithm_calls=new_calls,new_quality_records=new_scores,guard=guard.report())
            store.manifest['guard']=guard.report()
            store.save()
    segment=len(store.manifest['segments'])
    atomic_json(destination/f'memory_samples_segment_{segment:03}.json',monitor.samples)
    atomic_json(destination/f'resource_segment_{segment:03}.json',dict(wall_seconds=time.perf_counter()-start,
        peak_working_set_bytes=max(s['peak_working_set_bytes'] for s in monitor.samples),guard=guard.report()))
    segment_resources=[__import__('json').loads(p.read_text()) for p in destination.glob('resource_segment_*.json')]
    usage={'bytes':sum(p.stat().st_size for p in destination.rglob('*') if p.is_file()),
           'files':sum(p.is_file() for p in destination.rglob('*'))}
    atomic_json(destination/'resource_summary.json',dict(wall_seconds=time.perf_counter()-start,
        total_recorded_segment_seconds=sum(s['seconds'] for s in store.manifest['segments']),
        peak_working_set_bytes=max(s['peak_working_set_bytes'] for s in segment_resources),storage=usage,
        successful_design_algorithm_calls=sum(6 for c in cases if c.method!='baseline' and c.case_id in store.rows),
        guard=guard.report()))
    return store.manifest
