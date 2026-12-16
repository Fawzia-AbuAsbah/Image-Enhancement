"""Bounded sequential Exp4 execution using the production registry and formal store."""
from pathlib import Path
import time
import uuid
import math
import statistics as st
import evaluation as ev
from app_services.pipeline import Stage,REGISTRY
from experiments.formal.checkpoint import Store,atomic_json,now,read_json
from experiments.formal.inputs import ROOT,file_hash
from experiments.formal.design import fingerprint
from experiments.formal.numerics import pixels,scores,QUALITY,delta
from experiments.formal.runtime import MemoryMonitor,environment,memory,THREAD_VARIABLES
from .design import plan,counts,configuration,PARAMETERS
from .inputs import destination

def resolve(order):
    result=[]
    for i,s in enumerate(order):
        method,parameters=PARAMETERS[s]
        stage=Stage(str(i+1),method,parameters=parameters)
        result.append((REGISTRY[stage.method].apply,stage.params()))
    return tuple(result)

def iterate(image,functions):
    current=image
    for fn,params in functions:
        output=fn(current,**params)
        if output.shape!=image.shape: raise ValueError('Pipeline changed native shape')
        current=output
        yield current

def sequence(image,order,iterate=False):
    iterator=globals()['iterate'](image,resolve(order))
    if iterate: return iterator
    for output in iterator: pass
    return output

def code_hashes():
    paths=list((ROOT/'experiments/controlled4').glob('*.py'))+list((ROOT/'experiments/formal').glob('*.py'))
    paths += [ROOT/p for p in ['app_services/pipeline.py','app_services/parameters.py','app_services/image_io.py',
        'evaluation.py','spatial_filters.py','degradation.py','generate_degradations.py','src/intensity.py',
        'src/histogram.py','src/frequency_filters.py','src/validation.py','requirements.txt','docs/experiment_4_protocol.md']]
    return {p.relative_to(ROOT).as_posix():file_hash(p) for p in sorted(paths)}

class StageStore(Store):
    def validate(self,payload,case):
        super().validate(payload,case)
        row=payload['row']; hashes=row.get('stage_pixel_sha256')
        expected=0 if case.method=='baseline' else len(case.config_id)
        if not isinstance(hashes,list) or len(hashes)!=expected or any(h is not None and (len(h)!=64 or any(c not in '0123456789abcdef' for c in h)) for h in hashes):
            raise ValueError('Intermediate hash inventory mismatch')
        if hashes and hashes[-1]!=row['output_pixel_sha256']: raise ValueError('Final-stage hash mismatch')
        if row.get('stage_hash_case_ids')!=prefix_ids(case): raise ValueError('Intermediate prefix-control provenance mismatch')
        if row.get('quality_origin')!='new' or row.get('timing_origin')!=('new' if expected else 'not_applicable'):
            raise ValueError('Exp4 quality/timing provenance mismatch')
        for s in payload['samples']:
            if s['attempt_id']!=row['attempt_id'] or s['environment_id']!=row['timing_environment_id']:
                raise ValueError('Timing attempt/environment mismatch')

    def projections(self):
        from experiments.formal.checkpoint import write_csv
        rows=resolved_rows([self.rows[k]['row'] for k in self.cases if k in self.rows])
        write_csv(self.path/'raw_results.csv',[{k:v for k,v in row.items() if k!='case'} for row in rows])
        write_csv(self.path/'runtime_samples.csv',[s for k in self.cases if k in self.rows for s in self.rows[k]['samples']])
        write_csv(self.path/'stage_hash_inventory.csv',[dict(case_id=row['case_id'],stage=i+1,prefix_case_id=cid,
            pixel_sha256=row['stage_pixel_sha256'][i],hash_basis='same-input independently measured prefix control')
            for row in rows for i,cid in enumerate(row['stage_hash_case_ids'])])

def prefix_ids(case):
    return [] if case.method=='baseline' else ['__'.join((case.mode,'exp4',case.variant_id,case.config_id[:i])) for i in range(1,len(case.config_id)+1)]

def resolved_rows(rows):
    by_id={row['case_id']:row for row in rows}; result=[]
    for row in rows:
        hashes=[by_id[cid]['output_pixel_sha256'] if cid in by_id else None for cid in row['stage_hash_case_ids']]
        result.append(dict(row,stage_pixel_sha256=hashes,stage_hash_status='pending_prefix_controls' if any(h is None for h in hashes) else 'complete'))
    return result

def measure(case,reference,reference_edges,image,baseline,env_id,attempt):
    start=time.perf_counter(); durations=[]; stats={f'runtime_{k}_ms':None for k in ('median','mean','min','max','std')}
    output=image
    if case.method!='baseline':
        functions=resolve(case.config_id); calls=0
        def call(original):
            nonlocal calls
            calls+=1
            for result in iterate(original,functions): pass
            return result
        output,durations,*values=ev.measure_runtime(call,image,warmup=1,repetitions=5)
        if calls!=6: raise ValueError('Warmup/repetition contract mismatch')
        stats.update(zip(stats,values))
    filter_wall=time.perf_counter()-start
    phase=time.perf_counter(); ph=pixels(output)
    hashes=[] if case.method=='baseline' else [None]*(len(case.config_id)-1)+[ph]
    hash_seconds=time.perf_counter()-phase
    phase=time.perf_counter(); quality=scores(reference,reference_edges,output); quality_seconds=time.perf_counter()-phase
    row=dict(case_id=case.case_id,case=case.record(),case_status='success',study='exp4',mode=case.mode,
        source_image_id=case.source_id,input_variant_id=case.variant_id,degradation_type=case.degradation,
        severity=case.severity,config_id=case.config_id,processing_method=case.method,parameters_json=case.parameters_json,
        width=case.width,height=case.height,dtype='uint8',record_type='baseline' if case.method=='baseline' else 'restoration',
        quality_origin='new',timing_origin='new' if durations else 'not_applicable',
        timing_environment_id=env_id,quality_environment_id=env_id,attempt_id=attempt,
        output_pixel_sha256=ph,stage_pixel_sha256=hashes,stage_hash_case_ids=prefix_ids(case),filter_wall_seconds=filter_wall,
        quality_seconds=quality_seconds,hash_seconds=hash_seconds,**quality,**stats)
    row['tolerance_gap']=delta(row['edge_f1_t1'],row['edge_f1_t0'])
    for k in QUALITY: row['delta_'+k]=delta(row[k],baseline[k]) if baseline else None
    samples=[dict(case_id=case.case_id,attempt_id=attempt,environment_id=env_id,measurement_origin='new',
        repetition_index=i,runtime_ms=d) for i,d in enumerate(durations,1)]
    return row,samples

def identity(catalog,cases,mode,env):
    return dict(config=configuration(),mode=mode,plan=[c.record() for c in cases],inputs=catalog.manifest(cases),
        code_sha256=code_hashes(),environment=env,stage_hash_policy='independently_measured_same_input_prefix_control_hashes')

def execute(catalog,path,mode,guard,*,resume=False,stop_after=None,export=True):
    path=destination(path,mode); cases=plan(catalog,mode); env=environment()
    if env['opencv_threads']!=1 or any(env['thread_environment'][k]!='1' for k in THREAD_VARIABLES):
        raise ValueError('Configure one thread before numerical imports')
    if stop_after is not None and (type(stop_after)!=int or stop_after<1): raise ValueError('Positive stop-after required')
    import shutil
    available=memory().get('available_system_bytes',4*1024**3)
    if available<4*1024**3 or shutil.disk_usage(ROOT).free<4*1024**3: raise ValueError('At least 4 GiB available RAM and disk required')
    ident=identity(catalog,cases,mode,env); env_id=fingerprint(env); started=time.perf_counter(); committed=0
    store=StageStore(path,ident,cases,resume); monitor=MemoryMonitor()
    try:
        with monitor,store:
            atomic_json(path/'plan.json',[c.record() for c in cases]); atomic_json(path/'input_manifest.json',catalog.manifest(cases))
            atomic_json(path/'environment.json',env); atomic_json(path/'configuration.json',configuration())
            baseline={p['row']['input_variant_id']:p['row'] for p in store.rows.values() if p['row']['record_type']=='baseline'}
            source=edges=image=None; loaded_source=loaded_variant=None; phase_checkpoint=0.; new_calls=0
            c=cases[0]; attempt=None; phase_kind='case'
            try:
                for order,c in enumerate(cases,1):
                    if c.case_id in store.rows: continue
                    attempt=uuid.uuid4().hex; load_started=time.perf_counter()
                    if loaded_source!=c.source_id:
                        source=edges=None; source=catalog.load(c,True); edges=ev.sobel_edges(source,threshold=50.); loaded_source=c.source_id
                    if loaded_variant!=c.variant_id:
                        image=None; image=catalog.load(c); loaded_variant=c.variant_id
                    load_seconds=time.perf_counter()-load_started
                    previous=baseline.get(c.variant_id)
                    if c.method!='baseline' and previous is None: raise ValueError('Missing paired baseline')
                    row,samples=measure(c,source,edges,image,previous,env_id,attempt)
                    v=catalog.variants[c.variant_id]
                    row.update(noise_type=v['noise_type'],intensity_type=v['intensity_type'],split='development',
                        document_id=v['document_id'],source_path=v['source_path'],source_sha256=v['source_sha256'],
                        input_path=str(catalog.path/v['file']),input_sha256=v['output_sha256'],
                        degradation_parameters=v['parameters'],master_seed=v['master_seed'],effective_seed=v['effective_seed'],
                        generation_order=v['generation_order'],execution_order=order,load_seconds=load_seconds)
                    t=time.perf_counter(); store.commit(row,samples); phase_checkpoint+=time.perf_counter()-t
                    if c.method=='baseline': baseline[c.variant_id]=row
                    for failure in store.manifest['failures']:
                        if failure['case_id']==c.case_id and failure.get('kind','case')=='case': failure['resolved_by_attempt']=attempt
                    committed+=1; new_calls+=6 if samples else 0
                    store.manifest['segments'][-1].update(new_commits=committed,algorithm_calls=new_calls,checkpoint_seconds=phase_checkpoint)
                    store.save()
                    print(f'{len(store.rows)}/{len(cases)} {c.case_id} elapsed={time.perf_counter()-started:.2f}s',flush=True)
                    if stop_after is not None and committed>=stop_after:
                        store.manifest['status']='interrupted'; break
                else:
                    store.manifest['status']='numerical_complete'
                source=edges=image=None; store.projections()
                if len(store.rows)==len(cases) and any('resolved_by_attempt' not in f and f.get('kind')!='export' for f in store.manifest['failures']):
                    raise ValueError('Unresolved execution failure')
                if store.manifest['status']=='numerical_complete' and export:
                    from .exports import export as export_representatives
                    phase_kind='export'; attempt='export-'+uuid.uuid4().hex
                    t=time.perf_counter(); export_representatives(store,catalog,cases)
                    store.manifest['segments'][-1]['export_seconds']=time.perf_counter()-t
                    for failure in store.manifest['failures']:
                        if failure.get('kind')=='export': failure['resolved_by_attempt']=attempt
                    store.manifest['status']='complete'
                store.manifest.update(completed_records=len(store.rows),timing_samples=sum(len(p['samples']) for p in store.rows.values()),
                    expected=counts(cases),final_pipeline_frozen=False)
            except BaseException as exc:
                store.manifest['status']='interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed'
                store.manifest['failures'].append(dict(case_id=c.case_id,attempt_id=attempt,time=now(),kind=phase_kind,
                    type=type(exc).__name__,message=str(exc),aborted_calls='unknown if interrupted within call'))
                store.projections(); raise
            finally:
                store.manifest['segments'][-1].update(end=now(),seconds=time.perf_counter()-started,guard=guard.report())
                store.manifest['guard']=guard.report(); store.save()
    finally:
        if hasattr(store,'manifest') and monitor.samples:
            n=len(store.manifest['segments']); atomic_json(path/f'memory_samples_segment_{n:03}.json',monitor.samples)
            atomic_json(path/f'resource_segment_{n:03}.json',dict(seconds=time.perf_counter()-started,
                peak_working_set_bytes=max(s['peak_working_set_bytes'] for s in monitor.samples),guard=guard.report()))
            segments=[read_json(p) for p in path.glob('resource_segment_*.json')]
            atomic_json(path/'resource_summary.json',dict(recorded_segment_seconds=sum(s['seconds'] for s in segments),
                peak_working_set_bytes=max(s['peak_working_set_bytes'] for s in segments),
                successful_design_sequence_calls=sum(6 for p in store.rows.values() if p['samples']),
                primitive_invocations=sum(len(p['row']['config_id'])*6 for p in store.rows.values() if p['samples']),
                bytes=sum(p.stat().st_size for p in path.rglob('*') if p.is_file()),guard=guard.report()))
    return store.manifest
