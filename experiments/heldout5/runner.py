"""Transactional final evaluation; canonical dispatch/metrics and bounded memory."""
from pathlib import Path
import math
import shutil
import statistics as st
import time
import uuid

from app_services.frozen_pipeline import CONFIG_SHA256, frozen_stages
from app_services.pipeline import REGISTRY
import evaluation as ev
from experiments.formal.checkpoint import Store, atomic_json, read_json, now
from experiments.formal.design import fingerprint
from experiments.formal.numerics import QUALITY, scores, pixels, delta
from experiments.formal.runtime import MemoryMonitor, memory, environment
from .design import cases, counts, configuration
from .inputs import check_tree, safe


def sequence(image, functions, intermediates=False):
    current=image;results=[]
    for fn,params in functions:
        current=fn(current,**params)
        if current.shape!=image.shape or current.dtype!=image.dtype: raise ValueError('Frozen output contract failure')
        if intermediates: results.append(current)
    return tuple(results) if intermediates else current


def dispatch():
    return tuple((REGISTRY[s.method].apply,s.params()) for s in frozen_stages())


def change(value,baseline,metric):
    d=delta(value,baseline)
    if value is None or baseline is None: return d,'unavailable'
    v,b=float(value),float(baseline)
    if v==b and math.isinf(v):return None,'perfect_to_perfect'
    if d is None:return None,'unavailable'
    if abs(d)<=1e-12:return d,'tied'
    return d,('improved' if (d<0 if metric=='mse' else d>0) else 'worsened')


def quality(reference,image):
    if reference is None:
        return dict(reference_status='unavailable_unpaired',**dict.fromkeys(QUALITY))
    return scores(reference,ev.sobel_edges(reference,threshold=50.),image)


class EvaluationStore(Store):
    def validate(self,payload,case):
        row=payload['row'];samples=payload['samples'];spec=self.identity['inputs'][case.variant_id]
        if (row.get('input_sha256')!=spec['byte_sha256'] or row.get('frozen_sha256')!=CONFIG_SHA256
            or row.get('stratum')!=spec['stratum'] or row.get('source_sha256')!=spec['source_sha256']):
            raise ValueError('Checkpoint input/freeze provenance mismatch')
        if spec['stratum']!='real':
            super().validate(payload,case)
        else:
            if row.get('case')!=case.record() or row.get('case_status')!='success': raise ValueError('Case mismatch')
            if row.get('reference_status')!='unavailable_unpaired' or any(row.get(k) is not None for k in QUALITY):
                raise ValueError('Unpaired full-reference scores forbidden')
            if row.get('parameters_json')!=case.parameters_json or (row['width'],row['height'])!=(case.width,case.height):
                raise ValueError('Unpaired contract mismatch')
            expected=0 if case.method=='baseline' else 5
            if len(samples)!=expected or [s['repetition_index'] for s in samples]!=list(range(1,expected+1)):
                raise ValueError('Incomplete timing set')
            for sample in samples:
                if (sample['case_id']!=case.case_id or sample['measurement_origin']!='new'
                    or not math.isfinite(sample['runtime_ms']) or sample['runtime_ms']<=0):
                    raise ValueError('Invalid timing sample')
            if len(row.get('output_pixel_sha256',''))!=64:raise ValueError('Invalid output hash')
            if samples:
                values=[s['runtime_ms'] for s in samples]
                for k,fn in [('median',st.median),('mean',st.fmean),('min',min),('max',max),('std',st.pstdev)]:
                    if not math.isclose(row['runtime_'+k+'_ms'],fn(values),rel_tol=1e-12): raise ValueError('Timing summary mismatch')
        if row['config_id']!=case.config_id or row['input_variant_id']!=case.variant_id:
            raise ValueError('Unexpected row identity')
        if any(s.get('attempt_id')!=row['attempt_id'] for s in samples):
            raise ValueError('Timing attempt association mismatch')
        if row['config_id']=='baseline' and row['output_pixel_sha256']!=spec['pixel_sha256']:
            raise ValueError('Baseline pixels mismatch')


def resource_preflight(path):
    report=memory();free=shutil.disk_usage(Path(path).anchor).free
    if free<6*1024**3: raise ValueError('At least 6 GiB free disk required')
    if report.get('available_system_bytes',0)<4*1024**3:
        raise ValueError('At least 4 GiB available RAM required; platform must support measurement')
    return dict(**report,free_disk_bytes=free)


def immutable(path,value):
    from experiments.formal.checkpoint import json_safe
    value=json_safe(value)
    if path.exists():
        if read_json(path)!=value: raise ValueError('Immutable manifest mismatch: '+path.name)
    else:atomic_json(path,value)


def identity(catalog,planned,mode):
    import cv2
    if cv2.getNumThreads()!=1: raise ValueError('Set OpenCV threads=1 before evaluation')
    dispatch()
    return dict(provenance=catalog.identity,authorization=catalog.authorization,configuration=configuration(),
        inputs=catalog.variants,plan=[c.record() for c in planned],mode=mode,
        environment=environment())


def execute(catalog,*,resume=False,stop_after=None,mode='full',monitor=True):
    from .exports import export
    catalog.reopen();check_tree(catalog.output)
    if mode=='full':
        if counts(catalog.specs)['inputs']!=194:raise ValueError('Full matrix cannot be reduced')
        resource_preflight(catalog.output)
    elif mode!='synthetic' or catalog.root==__import__('experiments.heldout5.design',fromlist=['ROOT']).ROOT:
        raise PermissionError('Synthetic execution cannot target real project inputs')
    planned=cases(catalog.specs,catalog.sources,mode);ident=identity(catalog,planned,mode)
    store=EvaluationStore(catalog.output,ident,planned,resume)
    start=time.perf_counter();monitoring=MemoryMonitor() if monitor else None
    if not monitor and mode!='synthetic':raise ValueError('Monitoring required')
    if monitoring: monitoring.__enter__()
    try:
        with store:
            immutable(store.path/'configuration.json',configuration())
            immutable(store.path/'authorization.json',catalog.authorization)
            immutable(store.path/'plan.json',[c.record() for c in planned])
            immutable(store.path/'input_manifest.json',catalog.variants)
            immutable(store.path/'environment.json',ident['environment'])
            baselines={p['row']['input_variant_id']:p['row'] for p in store.rows.values() if p['row']['config_id']=='baseline'}
            n=0;specs={s.key:s for s in catalog.specs};phase='case';current=None
            try:
                for c in planned:
                    current=c
                    if c.case_id in store.rows:continue
                    spec=specs[c.variant_id];v=catalog.variants[spec.key];t=time.perf_counter()
                    image=catalog.load(spec);reference=None if spec.stratum=='real' else catalog.source(spec.source_id)
                    load_s=time.perf_counter()-t;input_hash=pixels(image)
                    functions=dispatch();attempt=uuid.uuid4().hex;t=time.perf_counter()
                    stats=dict.fromkeys(['runtime_'+k+'_ms' for k in ('median','mean','min','max','std')]);samples=[]
                    output=image
                    if c.config_id=='MG':
                        if spec.key not in baselines: raise ValueError('Baseline missing')
                        timing=ev.measure_runtime(sequence,image,functions,warmup=1,repetitions=5)
                        output,values,*numbers=timing
                        stats.update(zip(stats,numbers))
                        samples=[dict(case_id=c.case_id,attempt_id=attempt,repetition_index=i,runtime_ms=v,
                            measurement_origin='new',environment_id=fingerprint(ident['environment'])) for i,v in enumerate(values,1)]
                    algorithm_s=time.perf_counter()-t
                    if samples:
                        attempts=store.path/'attempts';attempts.mkdir(exist_ok=True)
                        atomic_json(attempts/(attempt+'.json'),dict(case_id=c.case_id,samples=samples,
                            status='benchmark_returned',algorithm_phase_seconds=algorithm_s))
                    if pixels(image)!=input_hash or image.flags.writeable:
                        raise ValueError('Restoration mutated input or its read-only contract')
                    t=time.perf_counter();score=quality(reference,output);metric_s=time.perf_counter()-t
                    row=dict(case_id=c.case_id,case=c.record(),case_status='success',study='exp5',mode=mode,
                        stratum=spec.stratum,source_image_id=spec.source_id,document_id=v['document_id'],split='testing',
                        input_variant_id=spec.key,degradation_type=spec.degradation,severity=spec.severity,
                        noise_type=spec.noise or (spec.degradation if spec.degradation in ('gaussian_noise','salt_and_pepper') else ''),
                        intensity_type=spec.intensity or (spec.degradation if spec.degradation in ('low_contrast','uneven_illumination') else ''),
                        config_id=c.config_id,parameters_json=c.parameters_json,width=c.width,height=c.height,dtype='uint8',
                        source_sha256=v['source_sha256'],input_sha256=v['byte_sha256'],frozen_sha256=CONFIG_SHA256,
                        input_path=v['path'],output_pixel_sha256=pixels(output),quality_origin='new' if reference is not None else 'unpaired',
                        timing_origin='new' if samples else 'not_applicable',attempt_id=attempt,
                        load_seconds=load_s,algorithm_phase_seconds=algorithm_s,quality_seconds=metric_s,**score,**stats)
                    base=baselines.get(spec.key)
                    for k in QUALITY:
                        row['delta_'+k],row['change_'+k]=change(row[k],base[k],k) if base else (None,'baseline')
                    t=time.perf_counter();store.commit(row,samples);checkpoint_s=time.perf_counter()-t
                    if c.config_id=='baseline':baselines[spec.key]=row
                    n+=1
                    for failure in store.manifest['failures']:
                        if failure.get('case_id')==c.case_id:failure['resolved_by_attempt']=attempt
                    store.manifest.update(status='running',completed_records=len(store.rows),expected=counts(catalog.specs),
                        timing_samples=sum(len(p['samples']) for p in store.rows.values()),last_elapsed_seconds=time.perf_counter()-start)
                    store.manifest['segments'][-1]['checkpoint_seconds']=store.manifest['segments'][-1].get('checkpoint_seconds',0)+checkpoint_s
                    store.save()
                    print(f'{len(store.rows)}/{len(planned)} {c.case_id} elapsed={time.perf_counter()-start:.2f}s',flush=True)
                    del image,reference,output
                    if stop_after is not None and n>=stop_after:
                        store.manifest['status']='paused';break
                else:store.manifest['status']='numerical_complete'
                store.projections()
                if len(store.rows)==len(planned):
                    phase='export'
                    if mode=='full':resource_preflight(catalog.output)
                    t=time.perf_counter();export(store,catalog)
                    store.manifest['segments'][-1]['export_seconds']=time.perf_counter()-t
                    for f in store.manifest['failures']:
                        if f.get('kind')=='export':f['resolved_by_attempt']='export-complete'
                    if any('resolved_by_attempt' not in f for f in store.manifest['failures']):raise ValueError('Unresolved failures')
                    store.manifest['status']='complete'
                return store.manifest
            except BaseException as exc:
                store.manifest['status']='paused' if isinstance(exc,KeyboardInterrupt) else 'failed'
                store.manifest['failures'].append(dict(case_id=current.case_id if current else None,kind=phase,
                    time=now(),type=type(exc).__name__,message=str(exc),partial_calls='not authoritative; inspect attempt context'))
                store.projections();raise
            finally:
                store.manifest['segments'][-1].update(end=now(),seconds=time.perf_counter()-start,guard=catalog.guard.report())
                store.manifest.update(completed_records=len(store.rows),expected=counts(catalog.specs),
                    timing_samples=sum(len(p['samples']) for p in store.rows.values()),last_elapsed_seconds=time.perf_counter()-start)
                store.save()
    finally:
        if monitoring:
            monitoring.__exit__(None,None,None)
        if hasattr(store,'manifest'):
            segment=len(store.manifest['segments']);samples=monitoring.samples if monitoring else []
            atomic_json(store.path/f'resource_segment_{segment:03}.json',dict(seconds=time.perf_counter()-start,
                samples=samples,guard=catalog.guard.report(),synthetic=mode=='synthetic'))
            resources=[read_json(p) for p in store.path.glob('resource_segment_*.json')]
            atomic_json(store.path/'resource_summary.json',dict(segments=len(resources),
                recorded_segment_seconds=sum(r['seconds'] for r in resources),
                peak_working_set_bytes=max((s['peak_working_set_bytes'] for r in resources for s in r['samples']),default=None),
                successful_design_benchmark_calls=6*sum(bool(p['samples']) for p in store.rows.values()),
                bytes=sum(p.stat().st_size for p in store.path.rglob('*') if p.is_file())))
            atomic_json(store.path/'timing_phases.json',dict(
                scope='successful authoritative cases; failed known samples retained separately in attempts/',
                load_seconds=sum(p['row']['load_seconds'] for p in store.rows.values()),
                algorithm_phase_seconds=sum(p['row']['algorithm_phase_seconds'] for p in store.rows.values()),
                metric_seconds=sum(p['row']['quality_seconds'] for p in store.rows.values()),
                checkpoint_seconds=sum(s.get('checkpoint_seconds',0) for s in store.manifest['segments']),
                export_seconds=sum(s.get('export_seconds',0) for s in store.manifest['segments']),
                recorded_execution_seconds=sum(r['seconds'] for r in resources),
                preparation_segments=read_json(catalog.path/'generation_manifest.json').get('preparation_segments',[])))
